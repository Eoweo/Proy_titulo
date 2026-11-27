"""Sensibilidad a la capacidad del BESS (actividad 22 de la Gantt), con la ventana de
valorización de 4, 6 y 8 horas que sugirió la contraparte.

Pregunta: con más horas de almacenamiento, ¿cuánto más se gana y qué método lo aprovecha?

Escenarios (misma potencia de 60 MW):
    4 h  el activo base de ParametrosActivo (240,72 MWh)
    6 h  360 MWh
    8 h  480 MWh
Cierre diario: por defecto se mantiene la regla del 50 % de la capacidad de cada escenario
(180 y 240 MWh en 6 y 8 h). Si para ustedes el cierre son 120,36 MWh fijos, cambiar
MANTENER_CIERRE_50 = False. Esta elección es nuestra; avisen cuál corresponde.

Métodos en cada escenario: Base 1, Base 2, propuesta sin bandas, propuesta con bandas (con
el lambda que eligió backtesting_con_bandas.py en 2024, si ya se corrió) y techo.
Cada escenario se mide contra SU PROPIO techo: una batería más grande tiene un techo más
alto, y compararla contra el de 4 h inflaría el porcentaje.
'vs referencia' compara contra el mismo método con 4 h: es el valor de agrandar la batería.

Uso (desde la raíz del repositorio):
    python src/motor/sens_22_capacidad.py                  2024
    python src/motor/sens_22_capacidad.py --evaluar-2025   2024 y 2025

Salidas en resultados/2024_2025/sens_22_capacidad/: diario.parquet y tabla.csv
"""
import argparse
import dataclasses
import importlib.util
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(nb)

RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / "sens_22_capacidad"
HORAS = [6, 8]                 # además del caso base de 4 h
MANTENER_CIERRE_50 = True      # False: cierre fijo en energia_final_min_mwh del activo base


def escenarios(a):
    out = {"4 h": a}
    for h in HORAS:
        e = nb.variante(a, energia_max_mwh=h * a.potencia_max_mw)   # cierre al 50 % de la nueva capacidad
        if not MANTENER_CIERRE_50:
            e = dataclasses.replace(e, energia_final_min_mwh=a.energia_final_min_mwh)
        out[f"{h} h"] = e
    return out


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
    esc = escenarios(a)
    for k, e in esc.items():
        print(f"  {k}: {e.energia_max_mwh:.2f} MWh, {e.potencia_max_mw} MW, cierre {e.energia_final_min_mwh:.2f} MWh")

    casos, filas = {}, []
    for k, e in esc.items():
        for m, caso in metodos(lam).items():
            casos[f"{m}__{k}"] = {**caso, "activo": e}
            filas.append({"caso": f"{m}__{k}", "escenario": k, "metodo": m, "techo": f"techo__{k}",
                          "referencia": f"{m}__4 h"})

    print(f"\nSimulando {len(casos)} casos en {anios}")
    diario = nb.correr(casos, datos, a)
    diario.to_parquet(CARPETA_RES / "diario.parquet", index=False)
    tabla = nb.resumen(diario, filas)
    tabla.insert(3, "MWh", tabla.escenario.map({k: e.energia_max_mwh for k, e in esc.items()}).round(1))
    tabla = tabla.sort_values(["año", "método", "MWh"])
    tabla.to_csv(CARPETA_RES / "tabla.csv", index=False)
    nb.imprimir(tabla, "SENSIBILIDAD A LA CAPACIDAD DEL BESS (actividad 22, ventana de 4, 6 y 8 h)",
                "'% de su techo' = contra el techo del mismo escenario. 'vs referencia' = contra el mismo método con 4 h.")
    print(f"Guardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
