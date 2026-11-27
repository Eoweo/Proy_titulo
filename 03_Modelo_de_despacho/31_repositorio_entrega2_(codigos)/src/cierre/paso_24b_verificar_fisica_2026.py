"""Paso 24b. Chequeo físico hora a hora del backtesting de 2026 (mismo criterio que
src/verificacion/verificar_fisica.py, del paquete del equipo).

Uso (desde la raíz del repositorio):  python src/cierre/paso_24b_verificar_fisica_2026.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[2]
R26 = BASE / "resultados" / "2026"
E, P, EC, ED, INY, TOL = 240.72, 60.0, 0.93, 0.941, 60.0, 1e-6

h = pd.read_parquet(R26 / "backtesting_horario.parquet")
i = pd.read_parquet(R26 / "input_2026.parquet", columns=["barra", "fecha_hora", "pv_mw"])
d = pd.read_parquet(R26 / "backtesting_diario.parquet")
h = h.merge(i, on=["barra", "fecha_hora"], how="left").sort_values(["caso", "barra", "fecha_hora"])
lineas = [f"Verificación física del backtesting 2025-09 a 2026-08 (paso 24): {h.caso.nunique()} casos, "
          f"{len(h) // h.caso.nunique()} horas por caso", ""]
for caso, g in h.groupby("caso"):
    e_ini = d[d.caso == caso].set_index(["barra", "dia"]).energia_inicial
    prev = g.groupby(["barra", "dia"]).energia_mwh.shift(1)
    primero = prev.isna()
    prev = prev.where(~primero, e_ini.reindex(pd.MultiIndex.from_frame(g[["barra", "dia"]])).to_numpy())
    balance = (g.energia_mwh - (prev + EC * g.carga_mw - g.descarga_mw / ED)).abs().max()
    iny = (g.inyeccion_mw - (g.pv_mw - g.carga_mw - g.recorte_mw + g.descarga_mw)).abs().max()
    fallas = {"carga y descarga simultáneas": int(((g.carga_mw > TOL) & (g.descarga_mw > TOL)).sum()),
              "potencia sobre 60 MW": int(((g.carga_mw > P + TOL) | (g.descarga_mw > P + TOL)).sum()),
              "carga mayor al sol": int((g.carga_mw > g.pv_mw + TOL).sum()),
              "inyección sobre 60 MW o negativa": int(((g.inyeccion_mw > INY + TOL) | (g.inyeccion_mw < -TOL)).sum()),
              "energía fuera de 0 a 240,72 MWh": int(((g.energia_mwh < -TOL) | (g.energia_mwh > E + TOL)).sum())}
    fin = d[(d.caso == caso) & d.valido]
    bajo = int((fin.energia_final < 0.5 * E - 1e-4).sum())
    lineas.append(f"{caso:<24} fallas {sum(fallas.values())}  balance de energía máx {balance:.2e} MWh  "
                  f"balance de inyección máx {iny:.2e} MW  días bajo el cierre del 50 %: {bajo} de {len(fin)}")
    for k, v in fallas.items():
        if v:
            lineas.append(f"    {k}: {v} horas")
(R26 / "verificacion_fisica_2026.txt").write_text("\n".join(lineas) + "\n")
print("\n".join(lineas))
