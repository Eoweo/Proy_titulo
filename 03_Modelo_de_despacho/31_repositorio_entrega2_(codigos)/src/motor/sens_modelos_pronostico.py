"""Sensibilidad al enfoque de proyección (objetivo 2 de las bases).

Pregunta: ¿el resultado depende de usar LightGBM, o cualquier pronóstico razonable sirve?
¿Y cuánto cambia la Base 2 si se usara el PCP del propio día?

Precios de decisión que se comparan (todos con el mismo optimizador y cierre del 50 %):
    LightGBM, Ridge, HistGradientBoosting   las predicciones precalculadas del zip
    PCP vigente a las 12:00 (pcp_asof)      la Base 2 de las bases (sección 8.1)
    PCP del propio día (pcp_dia)            solo referencia: se publica después de las
                                            12:00 del día anterior, así que no estaba
                                            disponible para decidir
Las propuestas se corren sin bandas y, si backtesting_con_bandas.py ya se corrió, con
bandas: cada modelo con sus propias bandas y el lambda que se eligió para LightGBM (no se
recalibra por modelo).

'vs referencia': los modelos contra LightGBM de la misma versión; el PCP del día contra
la Base 2. El MAE es del precio de decisión contra el real, en los días completos.

Uso (desde la raíz del repositorio):
    python src/motor/sens_modelos_pronostico.py                  2024
    python src/motor/sens_modelos_pronostico.py --evaluar-2025   2024 y 2025

Salidas en resultados/2024_2025/sens_modelos_pronostico/: diario.parquet y tabla.csv
"""
import argparse
import importlib.util
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(nb)

RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / "sens_modelos_pronostico"
MODELOS = ["lightgbm", "ridge", "hist_gbm"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, df, datos, anios = nb.preparar(RUTA_INPUT, args.evaluar_2025)
    lam = nb.leer_lambda_con_bandas(CARPETA)

    casos = {"techo": nb.caso_opt("cmg_real"), "pcp_asof": nb.caso_opt("pcp_asof"), "pcp_dia": nb.caso_opt("pcp_dia")}
    filas = [{"caso": "pcp_asof", "escenario": "PCP a las 12:00 (Base 2)", "metodo": "base2", "techo": "techo",
              "referencia": "pcp_asof", "col": "pcp_asof"},
             {"caso": "pcp_dia", "escenario": "PCP del día (sale después del corte)", "metodo": "base2", "techo": "techo",
              "referencia": "pcp_asof", "col": "pcp_dia"}]
    versiones = {"sin bandas": None}
    if lam is not None:
        versiones["con bandas"] = lam
    for v, l in versiones.items():
        for m in MODELOS:
            nombre = f"{m}__{v}"
            casos[nombre] = nb.caso_opt(f"pred_{m}", banda=m if l else None, lam=l or 0.0)
            filas.append({"caso": nombre, "escenario": m, "metodo": f"propuesta {v}", "techo": "techo",
                          "referencia": f"lightgbm__{v}", "col": f"pred_{m}"})

    print(f"\nSimulando {len(casos)} casos en {anios}")
    diario = nb.correr(casos, datos, a)
    diario.to_parquet(CARPETA_RES / "diario.parquet", index=False)
    tabla = nb.resumen(diario, filas)
    mae = {f["escenario"]: nb.mae_por_anio(df, f["col"]) for f in filas}
    tabla.insert(3, "MAE [USD/MWh]", [mae[r["escenario"]].get(r["año"]) for _, r in tabla.iterrows()])
    tabla.to_csv(CARPETA_RES / "tabla.csv", index=False)
    nb.imprimir(tabla, "SENSIBILIDAD AL ENFOQUE DE PROYECCIÓN (objetivo 2)",
                "Ojo: el PCP tiene días sin dato; cada fila se mide en sus propios días (columna días).")
    print(f"Guardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
