"""Sensibilidad al costo por descarga (costo por ciclo), lógica de no operación (actividades 8 y 17 de la Gantt).

NO es parte de los casos principales: los backtesting usan la función objetivo de
optimizar_dia tal cual. Este archivo solo mide qué pasaría si se agregara el término.

La idea: con un pronóstico imperfecto, el optimizador hace ciclos que parecen ganar muy
poco (por ejemplo cargar a 40 y descargar a 47: 47 x 0,875 = 41,1, gana 1,1 USD/MWh), y
el error del pronóstico se come esa ganancia. El costo por ciclo es un cobro ficticio por
cada MWh descargado, que existe solo en la decisión (no se cobra en la liquidación):
obliga a que cada ciclo tenga un margen esperado mínimo. Con costo 0 es su modelo tal cual.

Se recorre GRILLA en la propuesta sin bandas, en la con bandas (si
backtesting_con_bandas.py ya se corrió, con su lambda) y en la Base 2. Se reporta por año:
aporte, % del techo, diferencia contra costo 0, ciclos, USD por MWh y días sin operar.
Si se quisiera adoptar, el valor se elegiría solo con 2024 y se evaluaría en 2025.

Uso (desde la raíz del repositorio):
    python src/motor/sens_costo_descarga.py                  2024
    python src/motor/sens_costo_descarga.py --evaluar-2025   2024 y 2025

Salidas en resultados/2024_2025/sens_costo_descarga/: diario.parquet y tabla.csv
"""
import argparse
import importlib.util
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(nb)

RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / "sens_costo_descarga"
GRILLA = [0.0, 1.0, 2.0, 5.0, 10.0, 15.0]   # USD por MWh descargado


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, df, datos, anios = nb.preparar(RUTA_INPUT, args.evaluar_2025)
    lam = nb.leer_lambda_con_bandas(CARPETA)
    metodos = {"propuesta sin bandas": dict(precio="pred_lightgbm"), "base2": dict(precio="pcp_asof")}
    if lam is not None:
        metodos["propuesta con bandas"] = dict(precio="pred_lightgbm", banda="lightgbm", lam=lam)

    casos, filas = {"techo": nb.caso_opt("cmg_real")}, []
    for m, kw in metodos.items():
        for cc in GRILLA:
            nombre = f"{m}__{cc:g}"
            casos[nombre] = nb.caso_opt(costo_ciclo=cc, **kw)
            filas.append({"caso": nombre, "escenario": f"{cc:g} USD/MWh", "metodo": m, "techo": "techo",
                          "referencia": f"{m}__0", "cc": cc})

    print(f"\nSimulando {len(casos)} casos en {anios}")
    diario = nb.correr(casos, datos, a)
    diario.to_parquet(CARPETA_RES / "diario.parquet", index=False)
    tabla = nb.resumen(diario, filas)
    tabla = tabla.sort_values(["año", "método"], kind="stable")
    tabla.to_csv(CARPETA_RES / "tabla.csv", index=False)
    nb.imprimir(tabla, "SENSIBILIDAD AL COSTO POR DESCARGA (análisis posterior, no aplicado en los casos principales)",
                "'vs referencia' = contra el mismo método con costo 0 (su modelo tal cual).")
    t24 = tabla[tabla["año"] == 2024]
    for m, g in t24.groupby("método"):
        mejor = g.sort_values("aporte [kUSD]", ascending=False).iloc[0]
        print(f"  {m}: mejor costo en 2024 = {mejor.escenario} ({mejor['vs referencia [kUSD]']:+,.1f} kUSD contra costo 0)")
    print(f"\nGuardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
