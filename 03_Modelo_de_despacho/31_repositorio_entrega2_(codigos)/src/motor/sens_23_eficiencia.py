"""Sensibilidad a la eficiencia del BESS (actividad 23 de la Gantt).

Pregunta: ¿cuánto pesan las pérdidas de carga y descarga en el valor de la batería, y
cambia el orden entre los métodos?

Escenarios:
    base  las eficiencias de ParametrosActivo (0,93 carga / 0,941 descarga)
    baja  0,90 / 0,911  (-3 puntos)
    alta  0,96 / 0,971  (+3 puntos)
La Gantt no fija los valores: los +-3 puntos son una propuesta nuestra. Se cambian en
EFICIENCIAS. Capacidad, potencia y cierre del 50 % no cambian.

Métodos en cada escenario: Base 1, Base 2, propuesta sin bandas, propuesta con bandas (si
backtesting_con_bandas.py ya se corrió) y techo. Cada escenario se mide contra su propio
techo. 'vs referencia' compara contra el mismo método con las eficiencias base.

Uso (desde la raíz del repositorio):
    python src/motor/sens_23_eficiencia.py                  2024
    python src/motor/sens_23_eficiencia.py --evaluar-2025   2024 y 2025

Salidas en resultados/2024_2025/sens_23_eficiencia/: diario.parquet y tabla.csv
"""
import argparse
import importlib.util
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(nb)

RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / "sens_23_eficiencia"
EFICIENCIAS = {"baja": (0.90, 0.911), "alta": (0.96, 0.971)}   # (carga, descarga); propuesta nuestra


def metodos(lam):
    m = {"base1": {"tipo": "base1"}, "base2": nb.caso_opt("pcp_asof"),
         "propuesta sin bandas": nb.caso_opt("pred_lightgbm"), "techo": nb.caso_opt("cmg_real")}
    if lam is not None:
        m["propuesta con bandas"] = nb.caso_opt("pred_lightgbm", banda="lightgbm", lam=lam)
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, df, datos, anios = nb.preparar(RUTA_INPUT, args.evaluar_2025)
    lam = nb.leer_lambda_con_bandas(CARPETA)
    esc = {"base": a}
    esc.update({k: nb.variante(a, eficiencia_carga=c, eficiencia_descarga=d) for k, (c, d) in EFICIENCIAS.items()})
    for k, e in esc.items():
        print(f"  {k}: carga {e.eficiencia_carga}, descarga {e.eficiencia_descarga}, "
              f"ida y vuelta {e.eficiencia_carga * e.eficiencia_descarga:.3f}")

    casos, filas = {}, []
    for k, e in esc.items():
        for m, caso in metodos(lam).items():
            casos[f"{m}__{k}"] = {**caso, "activo": e}
            filas.append({"caso": f"{m}__{k}", "escenario": k, "metodo": m, "techo": f"techo__{k}",
                          "referencia": f"{m}__base"})

    print(f"\nSimulando {len(casos)} casos en {anios}")
    diario = nb.correr(casos, datos, a)
    diario.to_parquet(CARPETA_RES / "diario.parquet", index=False)
    tabla = nb.resumen(diario, filas)
    tabla.insert(3, "ida y vuelta", tabla.escenario.map(
        {k: e.eficiencia_carga * e.eficiencia_descarga for k, e in esc.items()}).round(3))
    tabla = tabla.sort_values(["año", "método", "ida y vuelta"])
    tabla.to_csv(CARPETA_RES / "tabla.csv", index=False)
    nb.imprimir(tabla, "SENSIBILIDAD A LA EFICIENCIA (actividad 23)",
                "'% de su techo' = contra el techo del mismo escenario. 'vs referencia' = contra el mismo método con las eficiencias base.")
    print(f"Guardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
