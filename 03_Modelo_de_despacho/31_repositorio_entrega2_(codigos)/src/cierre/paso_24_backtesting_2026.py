"""Paso 24. Aplica el modelo a 2026 con el mismo motor del equipo (24 h, cierre al 50 %).

No cambia nada del backtesting de 2024 y 2025: importa `backtesting_sin_bandas.py` del
paquete del equipo tal cual y solo le entrega un insumo nuevo, armado con las mismas
convenciones de `armar_input.py` pero desde las entregas de la contraparte que cubren 2026.

Insumo (datos/, generado por paso_23):
    consolidado_2nodos.parquet      precio real definitivo (hasta el 15-sep-2026)
    pcp_asof_2nodos.parquet         PCP as-of; pcp_h1 es el programa vigente a las 12:00 de D-1
    historial_h1_2nodos.parquet     motor de CMg reconstruido, h1 (sep-2025 a sep-2026)
    perfil_solar_<nodo>.parquet     potencia horaria de la planta (hasta el 27-ago-2026)

Ventana: del 1-ene-2026 al último día con precio real y sol (27-ago-2026). La propuesta usa
el pronóstico del motor (`cmg_servido`, h1) donde existe: Cardones casi completo y Crucero
solo agosto. Para enlazar con 2025 se corre además la misma propuesta de sep a dic de 2025,
donde conviven el pronóstico de laboratorio (`pred_lightgbm`) y el del motor.

Casos (los del equipo más dos fuentes de pronóstico):
    base0, base1, costo_incurrido, base2, techo, persistencia_24h, persistencia_corte
    propuesta_motor_h1        optimizador con cmg_servido del motor (lo que habría publicado)
    propuesta_motor_lgbm      optimizador con el componente LightGBM del motor

Salidas en resultados/2026/:
    input_2026.parquet, backtesting_diario.parquet, backtesting_horario.parquet,
    escalera_2026.csv, pares_2026.csv, mensual_2026.csv, puente_sep_dic_2025.csv,
    cobertura_2026.csv, control_insumo_2025.csv

Uso (desde la raíz del repositorio):  python src/cierre/paso_24_backtesting_2026.py
"""
from pathlib import Path
import importlib.util
import json
import sys

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent.parent
DATOS = BASE / "datos"
EQUIPO = BASE / "src" / "motor"
SAL = BASE / "resultados" / "2026"
ZONA = "America/Santiago"
BARRAS = {"CRUCERO_______220": "crucero", "CARDONES______220": "cardones"}
BARRAS_PCP = {"Crucero220": "CRUCERO_______220", "Cardones220": "CARDONES______220"}
INICIO, FIN = "2025-09-01", "2026-10-01"       # hora de Chile; 2025 solo para el puente
UMBRAL_CONGESTION = 5.0
SEMILLA, REPLICAS, BLOQUE_DIAS = 20261115, 2000, 7


def motor_equipo():
    """Carga backtesting_sin_bandas.py del paquete del equipo, sin modificarlo."""
    sys.path.insert(0, str(EQUIPO))
    spec = importlib.util.spec_from_file_location("backtesting_sin_bandas", EQUIPO / "backtesting_sin_bandas.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["backtesting_sin_bandas"] = mod
    spec.loader.exec_module(mod)
    return mod


def horas_esperadas(dias):
    ini = pd.DatetimeIndex(dias).tz_localize(ZONA, nonexistent="shift_forward", ambiguous=True)
    fin = (pd.DatetimeIndex(dias) + pd.Timedelta(days=1)).tz_localize(ZONA, nonexistent="shift_forward", ambiguous=True)
    return pd.Series(((fin.tz_convert("UTC") - ini.tz_convert("UTC")).total_seconds() / 3600).astype(int),
                     index=pd.DatetimeIndex(dias))


def persistencia_corte(base):
    real = base.set_index(["barra", "fecha_hora"]).cmg_real
    h24 = real.rename(lambda t: t + pd.Timedelta(hours=24), level=1)
    h48 = real.rename(lambda t: t + pd.Timedelta(hours=48), level=1)
    clave = pd.MultiIndex.from_frame(base[["barra", "fecha_hora"]])
    v24 = h24[~h24.index.duplicated()].reindex(clave).to_numpy()
    v48 = h48[~h48.index.duplicated()].reindex(clave).to_numpy()
    return v24, np.where(base.hora.to_numpy() < 12, v24, v48)


def armar_input():
    c = pd.read_parquet(DATOS / "consolidado_2nodos.parquet",
                        columns=["barra", "fecha_hora", "cmg_usd_mwh", "cmg_sistema_mediana"])
    c = c.rename(columns={"cmg_usd_mwh": "cmg_real", "cmg_sistema_mediana": "mediana_sistema"})
    c["fecha_hora"] = pd.to_datetime(c.fecha_hora, utc=True)
    c = c.sort_values(["barra", "fecha_hora"]).reset_index(drop=True)
    local = c.fecha_hora.dt.tz_convert(ZONA)
    c["inicio_local"] = local
    c["dia"] = pd.to_datetime(local.dt.strftime("%Y-%m-%d"))
    c["hora"] = local.dt.hour
    # las persistencias se calculan antes de recortar, para que el primer día tenga su pasado
    c["persistencia_24h"], c["persistencia_corte"] = persistencia_corte(c)
    base = c[(local >= pd.Timestamp(INICIO, tz=ZONA)) & (local < pd.Timestamp(FIN, tz=ZONA))].reset_index(drop=True)

    pcp = pd.read_parquet(DATOS / "pcp_asof_2nodos.parquet")
    pcp["barra"] = pcp.barra_pcp.map(BARRAS_PCP)
    pcp["fecha_hora"] = pd.to_datetime(pcp.fecha_hora, utc=True)
    pcp = pcp.rename(columns={"pcp_h1": "pcp_asof", "pcp_h2": "pcp_d2"})[["barra", "fecha_hora", "pcp_asof", "pcp_d2"]]
    base = base.merge(pcp, on=["barra", "fecha_hora"], how="left")
    base["pcp_dia"] = np.nan                    # el programa del propio día no viene en este paquete
    base["pcp_hora_dudosa"] = False

    h = pd.read_parquet(DATOS / "historial_h1_2nodos.parquet")
    h["fecha_hora"] = pd.to_datetime(h.fecha_hora, utc=True)
    h = h.rename(columns={"cmg_servido": "pred_motor_h1", "cmg_lgbm": "pred_motor_lgbm", "cmg_ridge": "pred_motor_ridge",
                          "p10": "p10_motor", "p90": "p90_motor", "p_cero": "p_cero_motor", "puerta_prob": "puerta_prob_motor"})
    cols_h = ["barra", "fecha_hora", "pred_motor_h1", "pred_motor_lgbm", "pred_motor_ridge", "p10_motor", "p90_motor",
              "p_cero_motor", "puerta_prob_motor"]
    base = base.merge(h[cols_h].drop_duplicates(["barra", "fecha_hora"]), on=["barra", "fecha_hora"], how="left")

    partes = []
    for barra, nodo in BARRAS.items():
        s = pd.read_parquet(DATOS / f"perfil_solar_{nodo}.parquet", columns=["inicio_utc", "pv_potencial_mw", "relleno"])
        s["fecha_hora"] = pd.to_datetime(s.inicio_utc, utc=True)      # el sol se une por el inicio de la hora
        partes.append(s.assign(barra=barra)[["barra", "fecha_hora", "pv_potencial_mw", "relleno"]])
    sol = pd.concat(partes).rename(columns={"pv_potencial_mw": "pv_mw", "relleno": "pv_relleno"})
    base = base.merge(sol, on=["barra", "fecha_hora"], how="left")

    # el pronóstico de laboratorio del equipo (2024-2025) se trae para el puente de sep a dic de 2025
    eq = pd.read_parquet(DATOS / "input_backtesting.parquet", columns=["barra", "fecha_hora", "pred_lightgbm", "cmg_real", "pv_mw", "pcp_asof"])
    eq = eq.rename(columns={"cmg_real": "cmg_real_eq", "pv_mw": "pv_mw_eq", "pcp_asof": "pcp_asof_eq"})
    base = base.merge(eq, on=["barra", "fecha_hora"], how="left")

    base["congestion"] = (base.cmg_real - base.mediana_sistema).abs() > UMBRAL_CONGESTION
    esenciales = ["cmg_real", "pv_mw"]
    ok = base.groupby(["barra", "dia"]).apply(
        lambda g: pd.Series({"n": len(g), "llenas": g[esenciales].notna().all(axis=1).sum()}), include_groups=False)
    ok["esperadas"] = horas_esperadas(ok.index.get_level_values("dia").unique()).reindex(
        ok.index.get_level_values("dia")).to_numpy()
    ok["dia_completo"] = (ok.llenas == ok.esperadas) & (ok.n == ok.esperadas)
    base = base.merge(ok[["dia_completo"]].reset_index(), on=["barra", "dia"], how="left")
    return base.sort_values(["barra", "fecha_hora"]).reset_index(drop=True)


def control_2025(base):
    """El insumo armado aquí tiene que coincidir con el del equipo en las horas que comparten (sep a dic 2025)."""
    x = base.dropna(subset=["cmg_real_eq"])
    filas = []
    for barra, g in x.groupby("barra"):
        filas.append({"barra": barra, "horas": len(g),
                      "dif_max_cmg_real": float((g.cmg_real - g.cmg_real_eq).abs().max()),
                      "dif_max_pv_mw": float((g.pv_mw - g.pv_mw_eq).abs().max()),
                      "dif_media_pcp_asof": float((g.pcp_asof - g.pcp_asof_eq).abs().mean()),
                      "horas_pcp_distinto_mas_de_1": int(((g.pcp_asof - g.pcp_asof_eq).abs() > 1).sum())})
    return pd.DataFrame(filas)


def bootstrap(dif_por_dia, rng):
    """IC 95 % de la suma de diferencias diarias con remuestreo por bloques de siete días."""
    v = np.asarray(dif_por_dia, float)
    n = len(v)
    if n < 2 * BLOQUE_DIAS:
        return np.nan, np.nan
    nb = int(np.ceil(n / BLOQUE_DIAS))
    ini = rng.integers(0, n - BLOQUE_DIAS + 1, size=(REPLICAS, nb))
    idx = (ini[:, :, None] + np.arange(BLOQUE_DIAS)[None, None, :]).reshape(REPLICAS, -1)[:, :n]
    tot = v[idx].sum(axis=1)
    return float(np.percentile(tot, 2.5)), float(np.percentile(tot, 97.5))


def escalera(diario, casos, etiqueta, barras=None):
    """Aporte y % del techo en los días en que operaron todos los casos pedidos (días comparables)."""
    d = diario[diario.caso.isin(casos)]
    if barras:
        d = d[d.barra.isin(barras)]
    val = d.pivot_table(index=["barra", "dia"], columns="caso", values="valido", aggfunc="first")
    comunes = val.dropna().all(axis=1)
    comunes = comunes[comunes].index
    d = d.set_index(["barra", "dia"]).loc[lambda t: t.index.isin(comunes)].reset_index()
    filas = []
    techo = d[d.caso == "techo"].aporte.sum()
    for caso in casos:
        g = d[d.caso == caso]
        filas.append({"ambito": etiqueta, "caso": caso, "dias_nodo": len(g), "aporte_kUSD": g.aporte.sum() / 1e3,
                      "pct_techo": 100 * g.aporte.sum() / techo if techo else np.nan,
                      "ciclos": g.ciclos.sum(), "mwh_descargados": g.mwh_descargados.sum(),
                      "usd_mwh_descargado": g.aporte.sum() / max(g.mwh_descargados.sum(), 1e-9),
                      "recorte_mwh": g.recorte_mwh.sum()})
    return pd.DataFrame(filas), d


def pares(d, a, b, etiqueta, rng):
    x = d[d.caso == a].set_index(["barra", "dia"]).aporte
    y = d[d.caso == b].set_index(["barra", "dia"]).aporte
    dif = (x - y).dropna()
    por_dia = dif.groupby(level="dia").sum().sort_index()
    lo, hi = bootstrap(por_dia.to_numpy(), rng)
    return {"ambito": etiqueta, "caso": a, "contra": b, "dias_nodo": len(dif), "diferencia_kUSD": dif.sum() / 1e3,
            "ic95_inf_kUSD": lo / 1e3, "ic95_sup_kUSD": hi / 1e3, "pct_dias_gana": 100 * (dif > 1e-6).mean(),
            "pct_dias_pierde": 100 * (dif < -1e-6).mean()}


def main():
    SAL.mkdir(parents=True, exist_ok=True)
    bt = motor_equipo()
    a, _ = bt.cargar_modelo_usuario()
    print(f"Activo: {a.energia_max_mwh} MWh, {a.potencia_max_mw} MW, cierre {bt.cierre_mwh(a):.2f} MWh")

    base = armar_input()
    control = control_2025(base)
    control.to_csv(SAL / "control_insumo_2025.csv", index=False)
    print("Control contra el insumo del equipo (sep a dic 2025):\n", control.round(4).to_string(index=False))
    base.drop(columns=["cmg_real_eq", "pv_mw_eq", "pcp_asof_eq"]).to_parquet(SAL / "input_2026.parquet", index=False)

    cob = base.assign(mes=base.dia.dt.strftime("%Y-%m")).groupby(["barra", "mes"]).apply(lambda g: pd.Series({
        "dias": g.dia.nunique(), "dias_completos": g.loc[g.dia_completo, "dia"].nunique(),
        "dias_con_pcp": int((g.groupby("dia").pcp_asof.apply(lambda s: s.notna().all())).sum()),
        "dias_con_motor_h1": int((g.groupby("dia").pred_motor_h1.apply(lambda s: s.notna().all())).sum()),
        "pct_sol_rellenado": 100 * g.pv_relleno.mean()}), include_groups=False).reset_index()
    cob.to_csv(SAL / "cobertura_2026.csv", index=False)

    casos = {
        "base0": {"tipo": "base0"}, "base1": {"tipo": "base1"}, "costo_incurrido": {"tipo": "costo_incurrido"},
        "base2": bt.caso_opt("pcp_asof"),
        "propuesta_motor_h1": bt.caso_opt("pred_motor_h1"),
        "propuesta_motor_lgbm": bt.caso_opt("pred_motor_lgbm"),
        "propuesta_lab_lightgbm": bt.caso_opt("pred_lightgbm"),      # solo existe en 2025: sirve para el puente
        "techo": bt.caso_opt("cmg_real"),
        "persistencia_24h": bt.caso_opt("persistencia_24h"),
        "persistencia_corte": bt.caso_opt("persistencia_corte"),
    }
    datos = bt.dias_por_barra(base)
    diarios, horarios = [], []
    for nombre, caso in casos.items():
        dd, hh = bt.simular_caso(nombre, caso, datos, a)
        diarios.append(dd)
        horarios.append(hh)
        print(f"  {nombre:<24} {len(dd):>5} barra-día, válidos {int(dd.valido.sum())}")
    diario = pd.concat(diarios, ignore_index=True)
    diario["anio"] = pd.to_datetime(diario.dia).dt.year
    diario.to_parquet(SAL / "backtesting_diario.parquet", index=False)
    horario = pd.concat(horarios, ignore_index=True)
    horario.to_parquet(SAL / "backtesting_horario.parquet", index=False)

    rng = np.random.default_rng(SEMILLA)
    d26 = diario[diario.anio == 2026]
    principales = ["base0", "base1", "costo_incurrido", "base2", "techo"]
    tablas, filas_pares = [], []
    # 1) los dos nodos, casos que no dependen del motor
    t, dd = escalera(d26, principales + ["persistencia_corte"], "2026 · dos nodos · sin motor")
    tablas.append(t)
    filas_pares.append(pares(dd, "base2", "base1", "2026 · dos nodos", rng))
    filas_pares.append(pares(dd, "base2", "costo_incurrido", "2026 · dos nodos", rng))
    for barra in BARRAS:
        t, dd = escalera(d26, principales + ["persistencia_corte"], f"2026 · {BARRAS[barra]} · sin motor", [barra])
        tablas.append(t)
    # 2) Cardones con el motor
    con_motor = principales[:-1] + ["propuesta_motor_h1", "propuesta_motor_lgbm", "techo"]
    for barra in BARRAS:
        t, dd = escalera(d26, con_motor, f"2026 · {BARRAS[barra]} · con motor h1", [barra])
        tablas.append(t)
        if len(dd):
            filas_pares.append(pares(dd, "propuesta_motor_h1", "base2", f"2026 · {BARRAS[barra]}", rng))
            filas_pares.append(pares(dd, "propuesta_motor_lgbm", "base2", f"2026 · {BARRAS[barra]}", rng))
            filas_pares.append(pares(dd, "propuesta_motor_h1", "base1", f"2026 · {BARRAS[barra]}", rng))
    pd.concat(tablas, ignore_index=True).to_csv(SAL / "escalera_2026.csv", index=False)
    pd.DataFrame(filas_pares).to_csv(SAL / "pares_2026.csv", index=False)

    # 3) puente sep a dic 2025: mismo período, pronóstico de laboratorio y del motor
    d25 = diario[diario.anio == 2025]
    puente, filas_p = [], []
    for barra in BARRAS:
        t, dd = escalera(d25, ["base0", "base1", "base2", "propuesta_lab_lightgbm", "propuesta_motor_h1", "techo"],
                         f"sep a dic 2025 · {BARRAS[barra]}", [barra])
        puente.append(t)
        filas_p.append(pares(dd, "propuesta_motor_h1", "base2", f"sep a dic 2025 · {BARRAS[barra]}", rng))
        filas_p.append(pares(dd, "propuesta_lab_lightgbm", "base2", f"sep a dic 2025 · {BARRAS[barra]}", rng))
        filas_p.append(pares(dd, "propuesta_motor_h1", "propuesta_lab_lightgbm", f"sep a dic 2025 · {BARRAS[barra]}", rng))
    pd.concat(puente, ignore_index=True).to_csv(SAL / "puente_sep_dic_2025.csv", index=False)
    pd.DataFrame(filas_p).to_csv(SAL / "puente_sep_dic_2025_pares.csv", index=False)

    # 4) mensual 2026 (cada caso en sus días válidos, junto al techo de esos mismos días)
    d26 = d26.assign(mes=pd.to_datetime(d26.dia).dt.strftime("%Y-%m"))
    tch = d26[d26.caso == "techo"].set_index(["barra", "dia"]).aporte
    filas = []
    for (caso, barra, mes), g in d26[d26.valido].groupby(["caso", "barra", "mes"]):
        tt = tch.reindex(pd.MultiIndex.from_frame(g[["barra", "dia"]])).sum()
        filas.append({"caso": caso, "barra": barra, "mes": mes, "dias": len(g), "aporte_kUSD": g.aporte.sum() / 1e3,
                      "pct_techo": 100 * g.aporte.sum() / tt if tt else np.nan})
    pd.DataFrame(filas).to_csv(SAL / "mensual_2026.csv", index=False)

    # 5) error de cada fuente de precio en 2026
    x = base[(base.dia.dt.year == 2026) & base.dia_completo]
    filas = []
    for barra, g in x.groupby("barra"):
        for col in ["pcp_asof", "pred_motor_h1", "pred_motor_lgbm", "persistencia_24h", "persistencia_corte"]:
            e = (g[col].clip(lower=0) - g.cmg_real).abs()
            filas.append({"barra": barra, "serie": col, "horas": int(e.notna().sum()), "MAE": e.mean()})
            if col != "pcp_asof":
                mm = g[col].notna() & g.pcp_asof.notna()
                filas[-1]["MAE_pcp_mismas_horas"] = (g.pcp_asof[mm].clip(lower=0) - g.cmg_real[mm]).abs().mean()
    pd.DataFrame(filas).to_csv(SAL / "mae_fuentes_2026.csv", index=False)

    resumen = {"ventana": [str(x.dia.min().date()), str(x.dia.max().date())],
               "dias_completos": {b: int(x[x.barra == b].dia.nunique()) for b in BARRAS},
               "bootstrap": {"replicas": REPLICAS, "bloque_dias": BLOQUE_DIAS, "semilla": SEMILLA},
               "cierre_mwh": bt.cierre_mwh(a), "motor": "equipo_2026-11-15/codigo_y_resultados/backtesting_sin_bandas.py"}
    (SAL / "resumen_2026.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False))
    print(json.dumps(resumen, ensure_ascii=False))


if __name__ == "__main__":
    main()
