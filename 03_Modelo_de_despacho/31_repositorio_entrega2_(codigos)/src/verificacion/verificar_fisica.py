"""Verificación física del backtesting sin bandas.

Uso (desde la raíz del repositorio):
    python src/verificacion/verificar_fisica.py [raíz_del_repositorio]

Lee resultados/2024_2025/sin_bandas/backtesting_horario.parquet y backtesting_diario.parquet,
y datos/input_backtesting.parquet (para el sol disponible), y revisa hora a hora, por caso:
  - carga y descarga simultáneas
  - potencias de carga, descarga e inyección sobre 60 MW, o inyección negativa (importación)
  - carga mayor al sol disponible
  - energía almacenada fuera de [0, 240,72] MWh
  - balance de energía: E(t) = E(t-1) + 0,93·carga − descarga/0,941
  - balance de inyección: inyección = sol − carga + descarga − recorte
  - cuántos días cierra cada caso bajo 120,36 MWh (cierre del 50 %; el optimizador tiene 1e-6 MWh de tolerancia numérica)
  - cuántos días el aporte del caso supera al del techo
"""
import sys
from pathlib import Path
import pandas as pd

ETA_C, ETA_D, EMAX, PMAX, CIERRE, TOL = 0.93, 0.941, 240.72, 60.0, 120.36, 1e-6

base = Path(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[2]))
h = pd.read_parquet(base / "resultados/2024_2025/sin_bandas/backtesting_horario.parquet")
d = pd.read_parquet(base / "resultados/2024_2025/sin_bandas/backtesting_diario.parquet")
inp = pd.read_parquet(base / "datos/input_backtesting.parquet")[["barra", "fecha_hora", "pv_mw"]]
h = h.merge(inp, on=["barra", "fecha_hora"], how="left")


def balance(x):
    x = x.sort_values("fecha_hora")
    misma = x["dia"].eq(x["dia"].shift(1))
    r = (x["energia_mwh"] - (x["energia_mwh"].shift(1) + ETA_C * x["carga_mw"] - x["descarga_mw"] / ETA_D)).abs()
    return r[misma].max()


g = h.groupby("caso")
tabla = pd.DataFrame({
    "horas": g.size(),
    "carga_y_descarga_simultaneas": g.apply(lambda x: ((x.carga_mw > TOL) & (x.descarga_mw > TOL)).sum()),
    "carga_sobre_60MW": g.apply(lambda x: (x.carga_mw > PMAX + TOL).sum()),
    "descarga_sobre_60MW": g.apply(lambda x: (x.descarga_mw > PMAX + TOL).sum()),
    "inyeccion_sobre_60MW": g.apply(lambda x: (x.inyeccion_mw > PMAX + TOL).sum()),
    "importacion_desde_red": g.apply(lambda x: (x.inyeccion_mw < -TOL).sum()),
    "carga_mayor_al_sol": g.apply(lambda x: (x.carga_mw > x.pv_mw + 1e-4).sum()),
    "energia_fuera_de_rango": g.apply(lambda x: ((x.energia_mwh < -TOL) | (x.energia_mwh > EMAX + TOL)).sum()),
})
tabla["max_error_balance_energia_MWh"] = h.groupby(["caso", "barra"]).apply(balance).groupby("caso").max()
h["res_iny"] = (h.inyeccion_mw - (h.pv_mw - h.carga_mw + h.descarga_mw - h.recorte_mw)).abs()
tabla["max_error_balance_inyeccion_MW"] = h.groupby("caso")["res_iny"].max()

v = d[d["valido"]]
t = v[v.caso == "techo"].set_index(["barra", "dia"])["aporte"]
dias = []
for c, x in v.groupby("caso"):
    a = x.set_index(["barra", "dia"])["aporte"]
    j = a.index.intersection(t.index)
    dias.append({"caso": c, "dias_validos": len(x),
                 "dias_cierre_bajo_50pct": int((x.energia_final < CIERRE - 1e-4).sum()),
                 "dias_aporte_sobre_techo": int((a[j] > t[j] + 1).sum())})
dias = pd.DataFrame(dias).set_index("caso")

pd.set_option("display.width", 200)
print("=== Chequeos físicos por caso (número de horas que fallan) ===")
print(tabla.to_string())
print("\n=== Cierre diario y comparación contra el techo ===")
print(dias.to_string())
