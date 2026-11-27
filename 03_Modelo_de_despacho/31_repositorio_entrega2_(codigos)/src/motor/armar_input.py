"""Arma el input del backtesting: una fila por barra y hora, 2024-2025, Crucero 220 y
Cardones 220, con todo lo que necesitan los casos. También construye las bandas
P10/P90 a partir de los errores pasados del pronóstico.

Fuentes (rutas desde la raíz del repositorio):
    datos_origen/09_adicional_resultados_entrenamiento/09_adicional_resultados_entrenamiento/resultados_entrenamiento.parquet
        pronóstico del modelo base del motor (origen reconstruir_tiempo), precio real,
        persistencia de 24 h
    datos_origen/pcp_gap/pcp_crucero_cardones_2024_2025.csv   (de unir_pcp.py)
        PCP vigente a las 12:00 del día anterior (pcp_asof) y del propio día (pcp_dia)
    datos/perfil_solar_crucero.parquet y datos/perfil_solar_cardones.parquet
        potencia de la planta en cada hora

Convención de horas: todo queda unido por el INICIO de cada hora en UTC
(columna fecha_hora). El script lo verifica antes de unir:
  - en el pronóstico, que fecha_hora pasada a hora de Chile coincida con hora_local
  - en el sol, que se use inicio_utc (su fecha_hora marca el fin de la hora)
  - en el PCP, que calce con el precio real sin desfase

Bandas (P10 y P90) para cada uno de los tres pronósticos:
  Para el día D se toman los errores (real - pronóstico) de los últimos 60 días
  completos hasta el día D-2 (lo que se conoce a las 12:00 del día D-1), se calculan
  sus percentiles 10 y 90 por hora del día y se suman al pronóstico. Hacen falta al
  menos 30 días de errores; antes de eso (enero de 2024) la banda queda vacía.

Columnas del archivo de salida (datos/input_backtesting.parquet):
    barra, fecha_hora (UTC, inicio), inicio_local, dia, hora
    cmg_real                     precio real definitivo
    pred_lightgbm, pred_ridge, pred_hist_gbm
    p10_<modelo>, p90_<modelo>   bandas de cada pronóstico
    persistencia_24h             precio real de la misma hora del día anterior (información completa)
    persistencia_corte           precio real conocido a las 12:00 del día anterior:
                                 hora < 12 -> día anterior; hora >= 12 -> dos días antes
    pcp_asof, pcp_dia, pcp_hora_dudosa
    pv_mw                        potencia de la planta sin límite de inyección
    pv_relleno                   True si la radiación de esa hora fue rellenada
    mediana_sistema              mediana horaria del precio real de los nodos del archivo
    congestion                   |cmg_real - mediana_sistema| > 5 USD/MWh (definición de las bases)
    dia_completo                 el día tiene todas sus horas con precio, pronóstico y sol

Uso (desde la raíz del repositorio):
    python src/motor/armar_input.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

CARPETA = Path(__file__).resolve().parent
RUTA_RESULTADOS = CARPETA.parents[1] / "datos_origen" / "09_adicional_resultados_entrenamiento" / "09_adicional_resultados_entrenamiento"  / "resultados_entrenamiento.parquet"
RUTA_PCP = CARPETA.parents[1] / "datos_origen" / "pcp_gap" / "pcp_crucero_cardones_2024_2025.csv"
CARPETA_SOLAR = CARPETA.parents[1] / "datos"
RUTA_SALIDA = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"

BARRAS = {"CRUCERO_______220": "crucero", "CARDONES______220": "cardones"}
MODELOS = ["lightgbm", "ridge", "hist_gbm"]
ZONA = "America/Santiago"
INICIO, FIN = "2024-01-01", "2026-01-01"  # hora de Chile
VENTANA_BANDAS_DIAS = 60
MIN_DIAS_BANDAS = 30
UMBRAL_CONGESTION = 5.0


def a_utc(serie):
    s = pd.to_datetime(serie)
    return s.dt.tz_localize("UTC") if s.dt.tz is None else s.dt.tz_convert("UTC")


# ---------------------------------------------------------------- lectura

def leer_resultados():
    cols = ["origen", "modelo", "barra", "fecha_hora", "hora_local", "pred", "cmg_real", "persistencia_24h"]
    d = pd.read_parquet(RUTA_RESULTADOS, columns=cols, filters=[("origen", "==", "reconstruir_tiempo")])
    d["fecha_hora"] = a_utc(d["fecha_hora"])
    return d


def leer_pcp():
    p = pd.read_csv(RUTA_PCP)
    p["fecha_hora"] = a_utc(p["fecha_hora"])
    return p[["barra", "fecha_hora", "pcp_asof", "pcp_dia", "hora_dudosa"]].rename(
        columns={"hora_dudosa": "pcp_hora_dudosa"})


def leer_perfil_solar(nodo):
    s = pd.read_parquet(CARPETA_SOLAR / f"perfil_solar_{nodo}.parquet")
    s["inicio_utc"] = a_utc(s["inicio_utc"])
    return s


# ---------------------------------------------------------------- verificaciones

def verificar_pronostico(res):
    """fecha_hora del pronóstico: ¿inicio o fin de la hora?"""
    hora_inicio = res.fecha_hora.dt.tz_convert(ZONA).dt.hour
    hora_fin = (res.fecha_hora - pd.Timedelta(hours=1)).dt.tz_convert(ZONA).dt.hour
    a, b = (hora_inicio == res.hora_local).mean(), (hora_fin == res.hora_local).mean()
    print(f"  Pronóstico: hora_local coincide con fecha_hora como inicio en {a:.1%} y como fin en {b:.1%}")
    if a >= b:
        return res
    print("  -> fecha_hora marca el fin de la hora; se corre 1 h para usar el inicio")
    return res.assign(fecha_hora=res.fecha_hora - pd.Timedelta(hours=1))


def verificar_pcp(base):
    print("  PCP vs precio real (diferencia media según desfase):")
    mejor = None
    for k in (-1, 0, 1):
        x = base[["barra", "fecha_hora", "cmg_real"]].assign(fecha_hora=lambda d: d.fecha_hora + pd.Timedelta(hours=k))
        m = x.merge(base[["barra", "fecha_hora", "pcp_asof"]], on=["barra", "fecha_hora"]).dropna()
        dif = (m.cmg_real - m.pcp_asof).abs().mean()
        print(f"    desfase {k:+d} h: {dif:.2f} USD/MWh en {len(m)} horas")
        mejor = (k, dif) if mejor is None or dif < mejor[1] else mejor
    if mejor[0] != 0:
        raise SystemExit(f"El PCP calza mejor con desfase {mejor[0]:+d} h: revisar la convención antes de seguir.")
    print("  OK: PCP y precio real calzan sin desfase.")


def unir_solar(base):
    partes = []
    for barra, nodo in BARRAS.items():
        s = leer_perfil_solar(nodo)
        hora_sol = s.inicio_utc.dt.tz_convert(ZONA).dt.hour
        if "inicio_local" in s.columns:
            hl = pd.to_datetime(s.inicio_local.astype(str).str[:19]).dt.hour
            print(f"  Sol {nodo}: inicio_utc pasado a Chile coincide con inicio_local en {(hora_sol == hl).mean():.1%}")
        partes.append(s.assign(barra=barra).rename(columns={"inicio_utc": "fecha_hora", "fecha_hora": "etiqueta_solar"})
                      [["barra", "fecha_hora", "pv_potencial_mw", "relleno"]])
    sol = pd.concat(partes).rename(columns={"pv_potencial_mw": "pv_mw", "relleno": "pv_relleno"})
    return base.merge(sol, on=["barra", "fecha_hora"], how="left")


# ---------------------------------------------------------------- construcción

def persistencia_corte(base):
    """Precio conocido a las 12:00 del día anterior: horas < 12 del día anterior, el resto de dos días antes."""
    real = base.set_index(["barra", "fecha_hora"]).cmg_real
    h24 = real.rename(lambda t: t + pd.Timedelta(hours=24), level=1)
    h48 = real.rename(lambda t: t + pd.Timedelta(hours=48), level=1)
    clave = pd.MultiIndex.from_frame(base[["barra", "fecha_hora"]])
    v24 = h24[~h24.index.duplicated()].reindex(clave).to_numpy()
    v48 = h48[~h48.index.duplicated()].reindex(clave).to_numpy()
    return np.where(base.hora.to_numpy() < 12, v24, v48)


def bandas(base, modelo):
    """Percentiles 10 y 90 del error de los últimos 60 días hasta D-2, por hora del día."""
    p10 = np.full(len(base), np.nan)
    p90 = np.full(len(base), np.nan)
    for barra, g in base.groupby("barra"):
        err = (g.cmg_real - g[f"pred_{modelo}"])
        tabla = pd.DataFrame({"dia": g.dia, "hora": g.hora, "err": err}).pivot_table(
            index="dia", columns="hora", values="err", aggfunc="mean").reindex(columns=range(24))
        dias = tabla.index.to_numpy()
        matriz = tabla.to_numpy()
        q10 = pd.DataFrame(np.nan, index=tabla.index, columns=range(24))
        q90 = q10.copy()
        for i, dia in enumerate(dias):
            fin = dia - pd.Timedelta(days=2)
            ini = dia - pd.Timedelta(days=VENTANA_BANDAS_DIAS + 1)
            sel = (dias >= ini) & (dias <= fin)
            ventana = matriz[sel]
            completos = (~np.isnan(ventana)).sum(axis=0)
            if sel.sum() == 0:
                continue
            lo = np.nanquantile(ventana, 0.10, axis=0) if np.any(completos) else np.full(24, np.nan)
            hi = np.nanquantile(ventana, 0.90, axis=0) if np.any(completos) else np.full(24, np.nan)
            lo[completos < MIN_DIAS_BANDAS] = np.nan
            hi[completos < MIN_DIAS_BANDAS] = np.nan
            q10.iloc[i], q90.iloc[i] = lo, hi
        idx = g.index
        q10s = q10.stack(future_stack=True).rename("q").reset_index()
        q90s = q90.stack(future_stack=True).rename("q").reset_index()
        q10s.columns = q90s.columns = ["dia", "hora", "q"]
        lado = g[["dia", "hora"]].reset_index()
        a = lado.merge(q10s, on=["dia", "hora"], how="left").set_index("index").q
        b = lado.merge(q90s, on=["dia", "hora"], how="left").set_index("index").q
        p10[base.index.get_indexer(idx)] = (g[f"pred_{modelo}"] + a.reindex(idx)).to_numpy()
        p90[base.index.get_indexer(idx)] = (g[f"pred_{modelo}"] + b.reindex(idx)).to_numpy()
    return p10, p90


def horas_esperadas(dias):
    ini = pd.DatetimeIndex(dias).tz_localize(ZONA, nonexistent="shift_forward", ambiguous=True)
    fin = (pd.DatetimeIndex(dias) + pd.Timedelta(days=1)).tz_localize(ZONA, nonexistent="shift_forward", ambiguous=True)
    return pd.Series(((fin.tz_convert("UTC") - ini.tz_convert("UTC")).total_seconds() / 3600).astype(int),
                     index=pd.DatetimeIndex(dias))


def main():
    print("1. Pronóstico y precio real")
    res = verificar_pronostico(leer_resultados())

    mediana = (res[res.modelo == "lightgbm"].groupby("fecha_hora").cmg_real.median().rename("mediana_sistema"))
    res = res[res.barra.isin(BARRAS)]
    base = res.pivot_table(index=["barra", "fecha_hora"], columns="modelo", values="pred").add_prefix("pred_")
    otros = res[res.modelo == "lightgbm"].set_index(["barra", "fecha_hora"])[["cmg_real", "persistencia_24h"]]
    base = otros.join(base).reset_index()
    base = base.merge(mediana.reset_index(), on="fecha_hora", how="left")

    local = base.fecha_hora.dt.tz_convert(ZONA)
    base["inicio_local"] = local
    base["dia"] = pd.to_datetime(local.dt.strftime("%Y-%m-%d"))
    base["hora"] = local.dt.hour
    base = base[(local >= pd.Timestamp(INICIO, tz=ZONA)) & (local < pd.Timestamp(FIN, tz=ZONA))].reset_index(drop=True)
    print(f"  {len(base)} horas-barra entre {base.dia.min().date()} y {base.dia.max().date()}")

    print("\n2. PCP")
    base = base.merge(leer_pcp(), on=["barra", "fecha_hora"], how="left")
    verificar_pcp(base)

    print("\n3. Sol")
    base = unir_solar(base)

    print("\n4. Persistencia que respeta el corte, congestión y bandas")
    base = base.sort_values(["barra", "fecha_hora"]).reset_index(drop=True)
    base["persistencia_corte"] = persistencia_corte(base)
    base["congestion"] = (base.cmg_real - base.mediana_sistema).abs() > UMBRAL_CONGESTION
    for m in MODELOS:
        if f"pred_{m}" in base:
            base[f"p10_{m}"], base[f"p90_{m}"] = bandas(base, m)
            print(f"  bandas de {m} listas")

    esenciales = ["cmg_real", "pred_lightgbm", "pv_mw"]
    ok = base.groupby(["barra", "dia"]).apply(
        lambda g: pd.Series({"n": len(g), "llenas": g[esenciales].notna().all(axis=1).sum()}), include_groups=False)
    ok["esperadas"] = horas_esperadas(ok.index.get_level_values("dia").unique()).reindex(
        ok.index.get_level_values("dia")).to_numpy()
    ok["dia_completo"] = (ok.llenas == ok.esperadas) & (ok.n == ok.esperadas)
    base = base.merge(ok[["dia_completo"]].reset_index(), on=["barra", "dia"], how="left")

    cols = (["barra", "fecha_hora", "inicio_local", "dia", "hora", "cmg_real"]
            + [f"pred_{m}" for m in MODELOS if f"pred_{m}" in base]
            + [c for m in MODELOS for c in (f"p10_{m}", f"p90_{m}") if c in base]
            + ["persistencia_24h", "persistencia_corte", "pcp_asof", "pcp_dia", "pcp_hora_dudosa",
               "pv_mw", "pv_relleno", "mediana_sistema", "congestion", "dia_completo"])
    base = base[cols]
    base.to_parquet(RUTA_SALIDA, index=False)

    # ------------------------------------------------------------ resumen
    print("\n5. Resumen")
    dias = base.groupby(["barra", base.dia.dt.year.rename("anio")]).agg(
        dias=("dia", "nunique"),
        dias_completos=("dia", lambda s: s[base.loc[s.index, "dia_completo"]].nunique()))
    print(dias.to_string())

    print("\n  Error absoluto medio contra el precio real (USD/MWh), todas las horas con dato:")
    filas = []
    for anio in (2024, 2025):
        x = base[base.dia.dt.year == anio]
        for c in [f"pred_{m}" for m in MODELOS] + ["persistencia_24h", "persistencia_corte", "pcp_asof", "pcp_dia"]:
            if c not in x:
                continue
            e = (x[c].clip(lower=0) - x.cmg_real).abs()
            filas.append({"año": anio, "serie": c, "horas": int(e.notna().sum()), "MAE": e.mean(),
                          "MAE_normal": e[~x.congestion].mean(), "MAE_congestion": e[x.congestion].mean()})
    print(pd.DataFrame(filas).round(2).to_string(index=False))

    print("\n  Cobertura de las bandas (fracción del real dentro de P10-P90; objetivo 0,80):")
    filas = []
    for anio in (2024, 2025):
        x = base[base.dia.dt.year == anio]
        for m in MODELOS:
            if f"p10_{m}" not in x:
                continue
            v = x[[f"p10_{m}", f"p90_{m}", "cmg_real"]].dropna()
            dentro = (v.cmg_real >= v[f"p10_{m}"]) & (v.cmg_real <= v[f"p90_{m}"])
            filas.append({"año": anio, "modelo": m, "horas": len(v), "cobertura": dentro.mean(),
                          "ancho_medio": (v[f"p90_{m}"] - v[f"p10_{m}"]).mean()})
    print(pd.DataFrame(filas).round(3).to_string(index=False))
    print(f"\n  Horas en congestión: {base.congestion.mean():.1%}")
    print(f"\nGuardado: {RUTA_SALIDA.name} ({len(base)} filas)")


if __name__ == "__main__":
    main()
