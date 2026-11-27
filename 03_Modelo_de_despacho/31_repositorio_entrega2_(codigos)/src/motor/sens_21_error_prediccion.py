"""Sensibilidad al error de predicción (actividad 21 de la Gantt, sección 8.3 de las bases).

Pregunta: si el pronóstico fuera peor, ¿cuánto valor perdería la propuesta?

Se agranda el error del pronóstico LightGBM en 10, 20 y 50 %, hora a hora:
    precio_decision = real + (1 + alfa) * (pronóstico - real)
Así el MAE crece exactamente en esa proporción, pero el error conserva su forma (no se
inventa ruido nuevo). En la propuesta con bandas, las bandas se agrandan en la misma
proporción. La liquidación es siempre con el precio real.

Se corren las dos propuestas (la con bandas con el lambda que eligió
backtesting_con_bandas.py en 2024, si ya se corrió), el techo y la Base 2 como referencia.
Todo con el motor de backtesting_sin_bandas.py: mismo optimizador, mismo cierre del 50 %.

Uso (desde la raíz del repositorio):
    python src/motor/sens_21_error_prediccion.py                  2024
    python src/motor/sens_21_error_prediccion.py --evaluar-2025   2024 y 2025

Salidas en resultados/2024_2025/sens_21_error_prediccion/: diario.parquet y tabla.csv
"""
import argparse
import importlib.util
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(nb)

RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / "sens_21_error_prediccion"
ALFAS = [0.0, 0.10, 0.20, 0.50]   # 0 = pronóstico tal cual


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, df, datos, anios = nb.preparar(RUTA_INPUT, args.evaluar_2025)
    lam = nb.leer_lambda_con_bandas(CARPETA)
    versiones = {"sin bandas": dict(banda=None, lam=0.0)}
    if lam is not None:
        versiones["con bandas"] = dict(banda="lightgbm", lam=lam)

    casos = {"techo": nb.caso_opt("cmg_real"), "base2": nb.caso_opt("pcp_asof")}
    filas = [{"caso": "base2", "escenario": "PCP (Base 2), referencia", "metodo": "base2",
              "techo": "techo", "referencia": "base2"}]
    for v, kw in versiones.items():
        ref = f"{v}__error_0"
        for alfa in ALFAS:
            nombre = f"{v}__error_{int(alfa * 100)}"
            casos[nombre] = nb.caso_opt("pred_lightgbm", degradar=alfa, **kw)
            filas.append({"caso": nombre, "escenario": "pronóstico tal cual" if alfa == 0 else f"error +{alfa:.0%}",
                          "metodo": f"propuesta {v}", "techo": "techo", "referencia": ref, "alfa": alfa})

    print(f"\nSimulando {len(casos)} casos en {anios}")
    diario = nb.correr(casos, datos, a)
    diario.to_parquet(CARPETA_RES / "diario.parquet", index=False)

    tabla = nb.resumen(diario, filas)
    alfa_de = {f["escenario"]: f.get("alfa") for f in filas}
    mae = nb.mae_por_anio(df, "pred_lightgbm")
    mae_pcp = nb.mae_por_anio(df, "pcp_asof")
    tabla.insert(3, "MAE [USD/MWh]", [mae_pcp.get(r["año"]) if r["método"] == "base2"
                                       else mae.get(r["año"]) * (1 + alfa_de[r["escenario"]])
                                       for _, r in tabla.iterrows()])
    tabla.to_csv(CARPETA_RES / "tabla.csv", index=False)
    nb.imprimir(tabla, "SENSIBILIDAD AL ERROR DE PREDICCIÓN (actividad 21)",
                "'vs referencia' = contra la misma propuesta con el pronóstico tal cual. "
                "Base 2 aparece como referencia de un pronóstico peor.")
    try:
        grafico(tabla, CARPETA_RES / "captura_vs_error.png")
    except ImportError:
        print("(matplotlib no está instalado: no se genera el gráfico)")
    print(f"Guardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


def grafico(tabla, ruta):
    import matplotlib.pyplot as plt
    fondo, tinta, tinta2 = "#fcfcfb", "#0b0b0b", "#52514e"
    color = {"propuesta sin bandas": "#2a78d6", "propuesta con bandas": "#6250d6"}
    estilo_anio = {2024: "-", 2025: "--"}
    fig, ax = plt.subplots(figsize=(8, 4.5), facecolor=fondo)
    ax.set_facecolor(fondo)
    t = tabla[tabla["método"] != "base2"]
    for (m, anio), g in t.groupby(["método", "año"]):
        g = g.sort_values("MAE [USD/MWh]")
        etiqueta = f"{m} {anio}"
        ax.plot(g["MAE [USD/MWh]"], g["% de su techo"], color=color.get(m, tinta2), linestyle=estilo_anio.get(anio, "-"),
                linewidth=2, marker="o", markersize=6, label=etiqueta)
    for _, r in tabla[tabla["método"] == "base2"].iterrows():
        ax.plot(r["MAE [USD/MWh]"], r["% de su techo"], marker="s", markersize=7, color="#eb6834", linestyle="none",
                label=f"Base 2 (PCP) {r['año']}")
    ax.set_xlabel("MAE del precio de decisión [USD/MWh]", color=tinta2)
    ax.set_ylabel("% del techo", color=tinta2)
    ax.set_title("Captura del techo al empeorar el pronóstico", loc="left", color=tinta, fontsize=11)
    ax.grid(axis="y", color="#e6e5e0", linewidth=0.8)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(colors=tinta2)
    ax.legend(frameon=False, labelcolor=tinta2, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150, facecolor=fondo)
    plt.close(fig)


if __name__ == "__main__":
    main()
