"""Backtesting del despacho solar + BESS, Crucero 220 y Cardones 220.
VERSIÓN CON PENALIZACIÓN POR BANDAS: la propuesta decide con el pronóstico y cobra,
solo en la decisión, por operar en las horas más inciertas. Incluye el análisis de
sensibilidad de lambda. La versión sin bandas está en backtesting_sin_bandas.py.

Usa el motor de backtesting_sin_bandas.py (tiene que estar en la misma carpeta): mismo
optimizador, misma liquidación, mismas reglas, mismo cierre. Las dos versiones difieren
solo en la penalización por bandas.

Reglas del equipo y de las bases que se respetan sin cambios
------------------------------------------------------------
  - Activo y cierre diario del 50 % de ParametrosActivo, como restricción dura.
  - Base 1, decisión a las 12:00 del día anterior, sin compra a la red, sin carga y
    descarga en la misma hora.

Lo que agrega este script (propuesta nuestra, a validar)
--------------------------------------------------------
  Penalización por incertidumbre en la función objetivo de la propuesta:
        lambda * (P90 - P10) * (carga + descarga)
  con las bandas que armamos nosotros (errores de los 60 días previos, hasta D-2). Solo
  afecta la decisión; la liquidación es siempre con el precio real. En enero de 2024 no
  hay bandas (faltan 30 días de errores): esos días la propuesta decide igual que sin bandas.
  No hay costo por ciclo (eso queda para sens_costo_descarga.py).

Casos
-----
  base0, base1, costo_incurrido, base2, techo, persistencia_24h, persistencia_corte:
      iguales a la versión sin bandas
  propuesta_con_bandas: optimizador con el pronóstico LightGBM y la penalización

Calibración (SOLO con 2024): lambda se elige recorriendo GRILLA_SENS_LAMBDA en 2024 y
quedándose con el de mayor aporte. Queda en resultados/2024_2025/con_bandas/parametros_elegidos.json.

Sensibilidad de lambda (siempre)
--------------------------------
Por año, en los días con bandas: aporte, % del techo, diferencia contra lambda = 0 (la
versión sin bandas), ciclos, MWh descargados, USD por MWh, días sin operar, captura de
los peores días, y en qué días ayudan las bandas (anchas o angostas). En 2025 se
reporta, pero lambda no se vuelve a elegir.

2025 es la evaluación final: solo se corre con --evaluar-2025, con lambda congelado.

Uso (desde la raíz del repositorio):
    python src/motor/backtesting_con_bandas.py                  calibra lambda en 2024 y corre 2024
    python src/motor/backtesting_con_bandas.py --sin-calibrar   usa parametros_elegidos.json
    python src/motor/backtesting_con_bandas.py --evaluar-2025   corre 2024 y 2025 con lambda congelado

Salidas en resultados/2024_2025/con_bandas/:
    backtesting_diario.parquet, backtesting_horario.parquet
    calibracion_2024.csv              la grilla de lambda en 2024
    parametros_elegidos.json
    sensibilidad_lambda.csv, sensibilidad_lambda_por_ancho.csv, sensibilidad_lambda.png
"""
import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

CARPETA = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nb)

VERSION = "con_bandas"
PROPUESTA = "propuesta_con_bandas"
RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / VERSION

GRILLA_SENS_LAMBDA = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0]


# ---------------------------------------------------------------- casos

def caso_propuesta(lam):
    return nb.caso_opt("pred_lightgbm", banda="lightgbm", lam=lam)


def definir_casos(lam):
    casos = nb.definir_casos()
    return {(PROPUESTA if k == nb.PROPUESTA else k): (caso_propuesta(lam) if k == nb.PROPUESTA else v)
            for k, v in casos.items()}


# ---------------------------------------------------------------- calibración

def correr_grilla_lambda(datos, a):
    """Propuesta con bandas para cada lambda de la grilla. Devuelve {lambda: diario}."""
    salida, t0 = {}, time.time()
    for k, lam in enumerate(GRILLA_SENS_LAMBDA, 1):
        d, _ = nb.simular_caso(PROPUESTA, caso_propuesta(lam), datos, a, guardar_horas=False)
        salida[lam] = d
        print(f"   [{k}/{len(GRILLA_SENS_LAMBDA)}] lambda {lam:.2f}: aporte {d.aporte.sum() / 1e3:,.1f} kUSD"
              f"  ({time.time() - t0:,.0f} s)")
    return salida


def calibrar(datos_2024, a):
    print("  Lambda: grilla de sensibilidad en 2024")
    grilla = correr_grilla_lambda(datos_2024, a)
    tabla = pd.DataFrame([{"lambda": lam, "aporte": d.aporte.sum(), "ingreso": d.ingreso.sum(),
                           "ciclos": d.ciclos.sum(), "dias_cierre_imposible": int(d.cierre_imposible.sum())}
                          for lam, d in grilla.items()]).sort_values("aporte", ascending=False)
    lam = float(tabla.iloc[0]["lambda"])
    if lam == 0:
        print("  Ojo: en 2024 el mejor es lambda = 0, o sea, las bandas no agregan valor con este pronóstico.")
    p = {"lambda": lam, "costo_ciclo": 0.0, "cierre": nb.cierre_mwh(a) / a.energia_max_mwh, "cierre_mwh": nb.cierre_mwh(a)}
    return p, tabla, grilla


# ---------------------------------------------------------------- sensibilidad de lambda

def sensibilidad_lambda(grilla, techo, entrada, lam_elegido):
    """Tabla de sensibilidad de lambda por año, medida en los días con bandas."""
    dias_banda = grilla[max(grilla)].loc[lambda t: t.con_banda & t.valido, ["barra", "dia"]]
    # solo días en que todos los lambda operaron (el cierre imposible puede depender de lambda)
    for d in grilla.values():
        ok = d[d.valido].set_index(["barra", "dia"]).index
        dias_banda = dias_banda[pd.MultiIndex.from_frame(dias_banda).isin(ok)]
    clave = pd.MultiIndex.from_frame(dias_banda)
    tch = techo.set_index(["barra", "dia"]).aporte.reindex(clave)
    base = grilla[0.0].set_index(["barra", "dia"]).aporte.reindex(clave)
    ancho = (entrada.assign(ancho=entrada.p90_lightgbm - entrada.p10_lightgbm)
             .groupby(["barra", "dia"]).ancho.mean().reindex(clave))
    anchos_altos = ancho > ancho.median()
    anios = pd.DatetimeIndex(dias_banda.dia).year
    filas, filas_ancho = [], []
    for lam, d in sorted(grilla.items()):
        x = d.set_index(["barra", "dia"]).reindex(clave)
        for anio in sorted(set(anios)):
            m = np.asarray(anios == anio)
            ap, t, b = x.aporte[m], tch[m], base[m]
            cap = (ap / t).where(t > 1)
            filas.append({
                "año": anio, "lambda": lam, "elegido": "<-" if lam == lam_elegido else "",
                "días": int(m.sum()),
                "aporte [kUSD]": ap.sum() / 1e3,
                "% del techo": 100 * ap.sum() / t.sum(),
                "vs lambda 0 [kUSD]": (ap.sum() - b.sum()) / 1e3,
                "vs lambda 0 [%]": 100 * (ap.sum() - b.sum()) / b.sum(),
                "ciclos": x.ciclos[m].sum(),
                "MWh descargados": x.mwh_descargados[m].sum(),
                "USD/MWh desc.": ap.sum() / max(x.mwh_descargados[m].sum(), 1e-9),
                "USD/MWh almac.": ap.sum() / max(x.mwh_almacenados[m].sum(), 1e-9),
                "% días sin operar": 100 * (x.mwh_descargados[m] < 1).mean(),
                "captura p10 diaria %": 100 * cap.quantile(0.10),
                "captura p5 diaria %": 100 * cap.quantile(0.05),
            })
            for etiqueta, sel in (("bandas anchas", anchos_altos[m]), ("bandas angostas", ~anchos_altos[m])):
                filas_ancho.append({"año": anio, "lambda": lam, "días": etiqueta, "n": int(sel.sum()),
                                    "vs lambda 0 [kUSD]": (ap[sel].sum() - b[sel].sum()) / 1e3,
                                    "% del techo": 100 * ap[sel].sum() / t[sel].sum()})
    return pd.DataFrame(filas), pd.DataFrame(filas_ancho)


def grafico_sensibilidad(tabla, lam_elegido, ruta):
    import matplotlib.pyplot as plt
    fondo, tinta, tinta2, grilla_c = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e0"
    colores = {2024: "#2a78d6", 2025: "#eb6834"}
    fig, ejes = plt.subplots(1, 2, figsize=(13, 4.6), facecolor=fondo)
    for ax, col, titulo, ylab in ((ejes[0], "% del techo", "Valor capturado según lambda", "% del techo"),
                                  (ejes[1], "ciclos", "Uso de la batería según lambda", "Ciclos equivalentes")):
        ax.set_facecolor(fondo)
        for anio, g in tabla.groupby("año"):
            ax.plot(g["lambda"], g[col], color=colores.get(anio, tinta2), linewidth=2, marker="o", markersize=5,
                    label=str(anio))
            ax.annotate(str(anio), (g["lambda"].iloc[-1], g[col].iloc[-1]), xytext=(6, 0),
                        textcoords="offset points", fontsize=9, color=tinta2, va="center")
        ax.axvline(lam_elegido, color="#a8a7a1", linewidth=1, linestyle="--")
        ax.annotate(f"elegido en 2024: {lam_elegido:g}", (lam_elegido, ax.get_ylim()[1]), xytext=(4, -12),
                    textcoords="offset points", fontsize=8.5, color=tinta2)
        ax.set_title(titulo, loc="left", color=tinta, fontsize=11)
        ax.set_xlabel("lambda (fracción del ancho P90-P10 cobrada por MWh operado)", color=tinta2)
        ax.set_ylabel(ylab, color=tinta2)
        ax.grid(axis="y", color=grilla_c, linewidth=0.8)
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.tick_params(colors=tinta2)
        if tabla["año"].nunique() > 1:
            ax.legend(frameon=False, labelcolor=tinta2, fontsize=9)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150, facecolor=fondo)
    plt.close(fig)


def reporte_sensibilidad_lambda(tabla, por_ancho):
    print("\n" + "=" * 110)
    print("SENSIBILIDAD DE LAMBDA (propuesta con bandas; lambda = 0 es la versión sin bandas)")
    print("Medida en los días con bandas en que todos los lambda operaron. Lambda se eligió con 2024; en 2025 solo se reporta.")
    print("=" * 110)
    for anio, g in tabla.groupby("año"):
        print(f"--- {anio} ---")
        print(g.drop(columns="año").round(2).to_string(index=False))
        mejor = g.sort_values("aporte [kUSD]", ascending=False).iloc[0]
        print(f"Mejor lambda en {anio}: {mejor['lambda']:g} "
              f"({mejor['vs lambda 0 [kUSD]']:+,.1f} kUSD contra no usar bandas)\n")
    print("--- ¿En qué días ayudan las bandas? (diferencia contra lambda = 0, kUSD) ---")
    piv = por_ancho.pivot_table(index=["año", "lambda"], columns="días", values="vs lambda 0 [kUSD]")
    print(piv.round(1).to_string())


# ---------------------------------------------------------------- principal

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sin-calibrar", action="store_true")
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, optimizar_usuario = nb.cargar_modelo_usuario()
    print(f"  Activo: {a.energia_max_mwh} MWh, {a.potencia_max_mw} MW, eficiencias {a.eficiencia_carga} / "
          f"{a.eficiencia_descarga}, inyección máx. {a.inyeccion_max_mw} MW, cierre {a.energia_final_min_mwh} MWh")
    df = nb.cargar_entrada(RUTA_INPUT)
    d24 = nb.dias_por_barra(df[df.dia.dt.year == 2024])
    nb.validar_contra_usuario(optimizar_usuario, a, d24)

    ruta_param = CARPETA_RES / "parametros_elegidos.json"
    grilla = None
    if args.sin_calibrar or args.evaluar_2025:
        if not ruta_param.exists():
            sys.exit(f"No existe {ruta_param.relative_to(CARPETA.parents[1])}: corre primero sin --sin-calibrar.")
        p = json.loads(ruta_param.read_text())
        print(f"  Parámetros congelados: {p}")
        nb.avisar_si_cambio_cierre(p, a)
    else:
        print("\nCalibrando lambda con 2024 (propuesta con bandas, los dos nodos)")
        p, tabla, grilla = calibrar(d24, a)
        tabla.to_csv(CARPETA_RES / "calibracion_2024.csv", index=False)
        ruta_param.write_text(json.dumps({**p, "calibrado_con": "2024", "fecha": pd.Timestamp.now().isoformat()}, indent=2))
        print(f"  Elegido: lambda {p['lambda']}")

    anios = [2024, 2025] if args.evaluar_2025 else [2024]
    datos = nb.dias_por_barra(df[df.dia.dt.year.isin(anios)])
    casos = definir_casos(p["lambda"])
    print(f"\nSimulando {len(casos)} casos en {anios}")
    diarios, horarios = [], []
    for nombre, caso in casos.items():
        t0 = time.time()
        dd, hh = nb.simular_caso(nombre, caso, datos, a)
        diarios.append(dd)
        horarios.append(hh)
        print(f"  {nombre:<24} {len(dd):>5} barra-día   {time.time() - t0:5.0f} s")
    diario = pd.concat(diarios, ignore_index=True)
    diario.to_parquet(CARPETA_RES / "backtesting_diario.parquet", index=False)
    pd.concat(horarios, ignore_index=True).to_parquet(CARPETA_RES / "backtesting_horario.parquet", index=False)
    nb.reporte(diario, p, propuesta=PROPUESTA, version=VERSION)
    sin_banda = diario[(diario.caso == PROPUESTA) & diario.valido & ~diario.con_banda]
    if len(sin_banda):
        print(f"\nLa propuesta con bandas decidió sin penalización en {len(sin_banda)} barra-día por falta de "
              "historia de errores (enero de 2024): esos días decide igual que sin bandas.")

    if grilla is None or anios != [2024]:
        print(f"\nSensibilidad de lambda en {anios}")
        grilla = correr_grilla_lambda(datos, a)
    tabla_s, por_ancho = sensibilidad_lambda(grilla, diario[diario.caso == "techo"], df, p["lambda"])
    tabla_s.to_csv(CARPETA_RES / "sensibilidad_lambda.csv", index=False)
    por_ancho.to_csv(CARPETA_RES / "sensibilidad_lambda_por_ancho.csv", index=False)
    reporte_sensibilidad_lambda(tabla_s, por_ancho)
    try:
        grafico_sensibilidad(tabla_s, p["lambda"], CARPETA_RES / "sensibilidad_lambda.png")
    except ImportError:
        print("(matplotlib no está instalado: no se genera el gráfico de sensibilidad)")

    print(f"\nGuardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
