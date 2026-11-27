"""Paso 26. Consolida los resultados de 2024, 2025 y 2026 y dibuja las figuras del informe
y de la presentación (actividad 24 de la Gantt).

Lee, sin recalcular nada:
    resultados/2024_2025/                               backtesting y sensibilidades del equipo (2024 y 2025)
    resultados/2026/                                    corrida de 2026 (paso 24)
    resultados/flags/                                   alertas de días críticos (paso 25)
Escribe:
    resultados/consolidado/*.csv     tablas únicas para el informe
    figuras/*.png                    figuras numeradas

Uso (desde la raíz del repositorio):  python src/cierre/paso_26_consolidar_y_figuras.py
"""
from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

BASE = Path(__file__).resolve().parents[2]
EQ = BASE / "datos"
RES = BASE / "resultados" / "2024_2025"
R26 = BASE / "resultados" / "2026"
FLG = BASE / "resultados" / "flags"
CON = BASE / "resultados" / "consolidado"
FIG = BASE / "figuras"

# colores del equipo (figuras del 15-nov): el color sigue al caso en todas las figuras
AZUL, NAR, GRIS, GRIS2, ORO, TEAL, TXT = "#157AA8", "#C77637", "#75849B", "#90A5B6", "#C79C36", "#1C8C74", "#1F2A37"
COLOR = {"base1": GRIS, "costo_incurrido": GRIS2, "base2": NAR, "propuesta": AZUL, "techo": ORO}
NOMBRE = {"base1": "Base 1 (horario fijo)", "costo_incurrido": "Costo de carga incurrido", "base2": "Base 2 (PCP)",
          "propuesta": "Propuesta", "techo": "Techo"}
NIVEL = {"verde": "#0CA30C", "amarillo": "#FAB219", "rojo": "#D03B3B"}
NODO = {"CRUCERO_______220": "Crucero 220", "CARDONES______220": "Cardones 220"}
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": "#C9D3DC",
                     "axes.spines.top": False, "axes.spines.right": False, "grid.color": "#E6ECF0",
                     "axes.axisbelow": True, "text.color": TXT, "axes.labelcolor": TXT,
                     "xtick.color": TXT, "ytick.color": TXT, "figure.dpi": 100, "savefig.dpi": 200,
                     "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left"})


def num(v, d=0):
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(FIG / nombre)
    plt.close(fig)
    print("  figura", nombre)


# ------------------------------------------------------------------ tablas

def tabla_principal():
    mapa = {"Base 1 (horario fijo)": "base1", "Costo de carga incurrido": "costo_incurrido", "Base 2 (PCP)": "base2",
            "Propuesta sin bandas": "propuesta", "Techo (previsión perfecta)": "techo"}
    dias = pd.read_csv(RES / "comparacion_casos_base" / "pares_2024_TOTAL.csv")
    filas = []
    for anio in (2024, 2025):
        for amb, arch in [("dos nodos", "TOTAL"), ("Crucero 220", "CRUCERO_______220"), ("Cardones 220", "CARDONES______220")]:
            e = pd.read_csv(RES / "comparacion_casos_base" / f"escalera_{anio}_{arch}.csv", index_col=0)
            p = pd.read_csv(RES / "comparacion_casos_base" / f"pares_{anio}_{arch}.csv")
            for etiqueta, caso in mapa.items():
                filas.append({"año": anio, "ámbito": amb, "caso": caso, "pronóstico": "LightGBM de laboratorio" if caso == "propuesta" else "",
                              "días-nodo": int(p["días"].iloc[0]), "aporte [kUSD]": e.loc[etiqueta, "aporte [kUSD]"],
                              "% del techo": e.loc[etiqueta, "% del techo"]})
    e26 = pd.read_csv(R26 / "escalera_2026.csv")
    for amb_src, amb, casos in [("2026 · dos nodos · sin motor", "dos nodos", ["base1", "costo_incurrido", "base2", "techo"]),
                                ("2026 · crucero · sin motor", "Crucero 220", ["base1", "costo_incurrido", "base2", "techo"]),
                                ("2026 · cardones · con motor h1", "Cardones 220", ["base1", "costo_incurrido", "base2", "propuesta_motor_h1", "techo"])]:
        g = e26[e26.ambito == amb_src].set_index("caso")
        for c in casos:
            filas.append({"año": 2026, "ámbito": amb, "caso": "propuesta" if c == "propuesta_motor_h1" else c,
                          "pronóstico": "motor h1 reconstruido" if c == "propuesta_motor_h1" else "",
                          "días-nodo": int(g.loc[c, "dias_nodo"]), "aporte [kUSD]": g.loc[c, "aporte_kUSD"],
                          "% del techo": g.loc[c, "pct_techo"]})
    t = pd.DataFrame(filas)
    t.round(2).to_csv(CON / "tabla_principal_2024_2026.csv", index=False)
    return t


def tabla_pares():
    filas = []
    for anio in (2024, 2025):
        for amb, arch in [("dos nodos", "TOTAL"), ("Crucero 220", "CRUCERO_______220"), ("Cardones 220", "CARDONES______220")]:
            p = pd.read_csv(RES / "comparacion_casos_base" / f"pares_{anio}_{arch}.csv")
            r = p[p["comparación"].str.endswith("Base 2 (PCP)")].iloc[0]
            filas.append({"año": anio, "ámbito": amb, "pronóstico": "LightGBM de laboratorio", "días-nodo": int(r["días"]),
                          "propuesta menos Base 2 [kUSD]": r["diferencia total [kUSD]"], "IC95 inf [kUSD]": r["IC95% inf [kUSD]"],
                          "IC95 sup [kUSD]": r["IC95% sup [kUSD]"], "% días que gana": r["% días que gana la primera"]})
    p26 = pd.read_csv(R26 / "pares_2026.csv")
    for amb_src, amb in [("2026 · cardones", "Cardones 220"), ("2026 · crucero", "Crucero 220 (solo agosto)")]:
        r = p26[(p26.ambito == amb_src) & (p26.caso == "propuesta_motor_h1") & (p26.contra == "base2")].iloc[0]
        filas.append({"año": 2026, "ámbito": amb, "pronóstico": "motor h1 reconstruido", "días-nodo": int(r.dias_nodo),
                      "propuesta menos Base 2 [kUSD]": r.diferencia_kUSD, "IC95 inf [kUSD]": r.ic95_inf_kUSD,
                      "IC95 sup [kUSD]": r.ic95_sup_kUSD, "% días que gana": r.pct_dias_gana})
    t = pd.DataFrame(filas)
    t.round(2).to_csv(CON / "propuesta_vs_base2_2024_2026.csv", index=False)
    return t


def tabla_sensibilidades():
    partes = []
    for carpeta, nombre in [("sens_21_error_prediccion", "error de predicción"), ("sens_22_capacidad", "capacidad"),
                            ("sens_23_eficiencia", "eficiencia"), ("sens_modelos_pronostico", "modelo de pronóstico"),
                            ("sens_costo_descarga", "costo por descarga")]:
        t = pd.read_csv(RES / carpeta / "tabla.csv")
        t.insert(0, "sensibilidad", nombre)
        partes.append(t[["sensibilidad", "año", "escenario", "método", "días", "aporte [kUSD]", "% de su techo",
                         "vs referencia [kUSD]", "vs referencia [%]", "ciclos"]])
    t = pd.concat(partes, ignore_index=True)
    t.round(2).to_csv(CON / "sensibilidades_2024_2025.csv", index=False)
    return t


def mensual():
    m = pd.read_csv(RES / "comparacion_casos_base" / "pct_techo_mensual.csv")
    m = m.rename(columns={"propuesta_sin_bandas": "propuesta"})[["mes", "base1", "base2", "propuesta"]].assign(ambito="dos nodos")
    m26 = pd.read_csv(R26 / "mensual_2026.csv")
    c = m26[(m26.barra == "CARDONES______220")].pivot_table(index="mes", columns="caso", values="pct_techo").reset_index()
    c = c.rename(columns={"propuesta_motor_h1": "propuesta"})[["mes", "base1", "base2", "propuesta"]].assign(ambito="Cardones 220")
    t = pd.concat([m, c], ignore_index=True)
    t.round(2).to_csv(CON / "pct_techo_mensual_2024_2026.csv", index=False)
    return t


# ------------------------------------------------------------------ figuras

def fig_escalera(t):
    paneles = [(2024, "dos nodos", "2024 · dos nodos"), (2025, "dos nodos", "2025 · dos nodos"),
               (2026, "Cardones 220", "2026 (ene a ago) · Cardones 220")]
    fig, ejes = plt.subplots(1, 3, figsize=(15, 4.6), sharex=True)
    for ax, (anio, amb, titulo) in zip(ejes, paneles):
        g = t[(t["año"] == anio) & (t["ámbito"] == amb) & (t.caso != "techo")].set_index("caso")
        orden = ["propuesta", "base2", "costo_incurrido", "base1"]
        y = np.arange(len(orden))
        ax.barh(y, [g.loc[c, "% del techo"] for c in orden], color=[COLOR[c] for c in orden], height=0.62)
        for i, c in enumerate(orden):
            ax.text(g.loc[c, "% del techo"] + 1, i, f"{num(g.loc[c, '% del techo'], 1)} %", va="center", fontweight="bold")
        ax.set_yticks(y, [NOMBRE[c] for c in orden] if ax is ejes[0] else [""] * 4)
        ax.invert_yaxis()
        ax.set_xlim(0, 112)
        ax.axvline(100, color=ORO, lw=2)
        ax.set_title(titulo)
        ax.set_xlabel("% del techo capturado")
        ax.grid(axis="x")
        techo = t[(t["año"] == anio) & (t["ámbito"] == amb) & (t.caso == "techo")]["aporte [kUSD]"].iloc[0]
        ax.text(102, 1.5, f"Techo: {num(techo)} kUSD", rotation=90, va="center", ha="left", fontsize=10, color="#52606D")
    guardar(fig, "01_escalera_2024_2025_2026.png")


def fig_pares(p):
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    g = p.iloc[::-1].reset_index(drop=True)
    for i, r in g.iterrows():
        color = AZUL if r["IC95 inf [kUSD]"] > 0 else GRIS
        ax.plot([r["IC95 inf [kUSD]"], r["IC95 sup [kUSD]"]], [i, i], color=color, lw=2, solid_capstyle="round")
        ax.plot(r["propuesta menos Base 2 [kUSD]"], i, "o", color=color, ms=9, mec="white", mew=1.5)
        ax.text(r["IC95 sup [kUSD]"] + 12, i, f"+{num(r['propuesta menos Base 2 [kUSD]'])} kUSD" if r["propuesta menos Base 2 [kUSD]"] > 0
                else f"{num(r['propuesta menos Base 2 [kUSD]'])} kUSD", va="center", fontsize=11)
    ax.set_yticks(range(len(g)), [f"{r['año']} · {r['ámbito']}" for _, r in g.iterrows()])
    ax.axvline(0, color=TXT, lw=1)
    ax.set_xlabel("Propuesta menos Base 2 [kUSD], con intervalo de confianza del 95 %")
    ax.set_title("La propuesta supera a la Base 2 en los tres años")
    ax.grid(axis="x")
    ax.legend(handles=[Patch(color=AZUL, label="Intervalo sobre cero"), Patch(color=GRIS, label="Intervalo que incluye cero")],
              frameon=False, loc="lower right")
    ax.set_xlim(left=min(-60, g["IC95 inf [kUSD]"].min() - 30), right=g["IC95 sup [kUSD]"].max() + 150)
    guardar(fig, "02_propuesta_vs_base2_ic95.png")


def fig_mensual(m):
    fig, ejes = plt.subplots(1, 2, figsize=(15, 4.6), sharey=True, gridspec_kw={"width_ratios": [24, 8]})
    for ax, amb, titulo in [(ejes[0], "dos nodos", "2024 y 2025 · dos nodos"), (ejes[1], "Cardones 220", "2026 · Cardones 220")]:
        g = m[m.ambito == amb].reset_index(drop=True)
        x = np.arange(len(g))
        for c in ["base1", "base2", "propuesta"]:
            ax.plot(x, g[c], color=COLOR[c], lw=2, marker="o", ms=4, label=NOMBRE[c])
        ax.set_xticks(x, [MESES[int(s[5:]) - 1] + ("\n" + s[:4] if s[5:] == "01" else "") for s in g.mes], fontsize=10)
        ax.set_title(titulo)
        ax.grid(axis="y")
    ejes[0].set_ylabel("% del techo capturado")
    ejes[0].legend(frameon=False, ncol=3, loc="lower left")
    guardar(fig, "03_pct_techo_mensual_2024_2026.png")


def fig_acumulado_2026():
    d = pd.read_parquet(R26 / "backtesting_diario.parquet")
    d = d[(d.anio == 2026) & (d.barra == "CARDONES______220")]
    val = d[d.caso.isin(["base1", "base2", "propuesta_motor_h1", "techo"])].pivot_table(index="dia", columns="caso", values="valido", aggfunc="first")
    dias = val[val.all(axis=1)].index
    ap = d[d.dia.isin(dias)].pivot_table(index="dia", columns="caso", values="aporte").sort_index().cumsum() / 1e3
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    for col, c in [("techo", "techo"), ("propuesta_motor_h1", "propuesta"), ("base2", "base2"), ("base1", "base1")]:
        ax.plot(pd.to_datetime(ap.index), ap[col], color=COLOR[c], lw=2)
        ax.text(pd.to_datetime(ap.index[-1]) + pd.Timedelta(days=3), ap[col].iloc[-1], f"{NOMBRE[c].split(' (')[0]}  {num(ap[col].iloc[-1])}",
                va="center", fontsize=11)
    ax.set_xlim(pd.to_datetime(ap.index[0]), pd.to_datetime(ap.index[-1]) + pd.Timedelta(days=55))
    ax.set_ylabel("Aporte acumulado de la batería [kUSD]")
    ax.set_title(f"Cardones 220, 2026: aporte acumulado en {len(dias)} días comparables")
    ax.grid(axis="y")
    guardar(fig, "04_acumulado_2026_cardones.png")


def fig_dia(barra, dia, nombre, titulo, fuente="equipo"):
    """Un día de operación: arriba precios (real, pronóstico, PCP), abajo carga, descarga y energía."""
    if fuente == "equipo":
        inp = pd.read_parquet(EQ / "input_backtesting.parquet")
        h = pd.read_parquet(RES / "sin_bandas" / "backtesting_horario.parquet")
        caso, col = "propuesta_sin_bandas", "pred_lightgbm"
    else:
        inp = pd.read_parquet(R26 / "input_2026.parquet")
        h = pd.read_parquet(R26 / "backtesting_horario.parquet")
        caso, col = "propuesta_motor_h1", "pred_motor_h1"
    x = inp[(inp.barra == barra) & (inp.dia == dia)].sort_values("fecha_hora")
    p = h[(h.barra == barra) & (h.dia == dia) & (h.caso == caso)].sort_values("fecha_hora")
    t = h[(h.barra == barra) & (h.dia == dia) & (h.caso == "techo")].sort_values("fecha_hora")
    hh = x.hora.to_numpy()
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(10.5, 8.2), sharex=True, gridspec_kw={"height_ratios": [3, 2.2, 1.8]})
    a1.step(hh, x.cmg_real, where="mid", color=TXT, lw=2, label="CMg real")
    a1.step(hh, x[col].clip(lower=0), where="mid", color=AZUL, lw=2,
            label="Pronóstico LightGBM" if fuente == "equipo" else "Pronóstico del motor (h1)")
    a1.step(hh, x.pcp_asof.clip(lower=0), where="mid", color=NAR, lw=2, label="PCP as-of")
    a1.set_ylabel("USD/MWh")
    a1.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0))
    a1.set_title(titulo, pad=30)
    a1.grid(axis="y")
    a2.bar(hh, x.pv_mw, color="#E9D8A6", width=0.9, label="Sol disponible")
    a2.bar(hh, -p.carga_mw.to_numpy(), color=GRIS2, width=0.62, label="Carga")
    a2.bar(hh, p.descarga_mw.to_numpy(), color=AZUL, width=0.62, label="Descarga")
    a2.axhline(0, color=TXT, lw=0.8)
    a2.set_ylabel("MW")
    a2.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0))
    a2.grid(axis="y")
    a3.plot(hh, p.energia_mwh.to_numpy(), color=AZUL, lw=2, label="Energía almacenada, propuesta")
    a3.plot(hh, t.energia_mwh.to_numpy(), color=ORO, lw=2, label="Energía almacenada, techo")
    a3.axhline(120.36, color="#9AA5B1", lw=1, ls="--")
    a3.text(0, 127, "cierre 50 %", fontsize=9, color="#52606D")
    a3.set_ylabel("MWh")
    a3.set_xlabel("Hora del día")
    a3.set_xticks(range(0, 24, 2))
    a3.set_ylim(0, 270)
    a3.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0))
    a3.grid(axis="y")
    guardar(fig, nombre)


def fig_sensibilidades(s):
    fig, ejes = plt.subplots(1, 3, figsize=(15, 4.6))
    # error
    ax = ejes[0]
    e = s[s.sensibilidad == "error de predicción"]
    for anio, color, ls in [(2024, AZUL, "-"), (2025, AZUL, "--")]:
        g = e[(e["año"] == anio) & (e["método"] == "propuesta sin bandas")]
        ax.plot([0, 10, 20, 50], g["% de su techo"], color=color, lw=2, ls=ls, marker="o", label=f"Propuesta {anio}")
        b2 = e[(e["año"] == anio) & (e["método"] == "base2")]["% de su techo"].iloc[0]
        ax.axhline(b2, color=NAR, lw=1.5, ls=ls)
        ax.text(50, b2 + 0.4, f"Base 2 {anio}: {num(b2, 1)} %", ha="right", fontsize=10)
    ax.set_xticks([0, 10, 20, 50], ["tal cual", "+10 %", "+20 %", "+50 %"])
    ax.set_xlabel("Error del pronóstico")
    ax.set_ylabel("% del techo capturado")
    ax.set_title("Error de predicción")
    ax.legend(frameon=False, loc="lower left")
    ax.grid(axis="y")
    # capacidad
    ax = ejes[1]
    c = s[(s.sensibilidad == "capacidad") & (s["año"] == 2025)]
    x = np.arange(3)
    for k, (met, caso) in enumerate([("base1", "base1"), ("base2", "base2"), ("propuesta sin bandas", "propuesta")]):
        g = c[c["método"] == met]
        ax.bar(x + (k - 1) * 0.27, g["% de su techo"], width=0.25, color=COLOR[caso], label=NOMBRE[caso])
        for xi, v in zip(x + (k - 1) * 0.27, g["% de su techo"]):
            ax.text(xi, v + 1, num(v, 0), ha="center", fontsize=10)
    ax.set_xticks(x, ["4 h\n240,72 MWh", "6 h\n360 MWh", "8 h\n480 MWh"])
    ax.set_ylim(0, 108)
    ax.set_title("Capacidad (2025, % de su propio techo)")
    ax.legend(frameon=False, loc="lower left", fontsize=10)
    ax.grid(axis="y")
    # eficiencia
    ax = ejes[2]
    f = s[(s.sensibilidad == "eficiencia") & (s["método"] == "propuesta sin bandas")]
    x = np.arange(3)
    for k, (anio, color) in enumerate([(2024, AZUL), (2025, TEAL)]):
        g = f[f["año"] == anio]
        ax.bar(x + (k - 0.5) * 0.36, g["aporte [kUSD]"] / 1e3, width=0.34, color=color, label=str(anio))
        for xi, v in zip(x + (k - 0.5) * 0.36, g["aporte [kUSD]"] / 1e3):
            ax.text(xi, v + 0.15, num(v, 1), ha="center", fontsize=10)
    ax.set_xticks(x, ["baja\n0,820", "base\n0,875", "alta\n0,932"])
    ax.set_xlabel("Eficiencia de ida y vuelta")
    ax.set_ylabel("Aporte de la propuesta [MUSD]")
    ax.set_title("Eficiencia")
    ax.legend(frameon=False, loc="lower right")
    ax.grid(axis="y")
    guardar(fig, "07_sensibilidades.png")


def fig_flags_calendario():
    a = pd.read_parquet(FLG / "senales_diarias.parquet")
    a = a[(a.dia >= "2024-01-01") & (a.dia <= "2026-09-15")]
    fig, ejes = plt.subplots(2, 1, figsize=(15, 4.4), sharex=True)
    for ax, (barra, nodo) in zip(ejes, NODO.items()):
        g = a[a.barra == barra]
        for nivel, color in NIVEL.items():
            x = g[g.nivel == nivel]
            ax.bar(x.dia, 1, width=1.0, color=color, align="edge", label=f"Alerta {nivel}" if ax is ejes[0] else None)
        cr = g[g.critico == True]
        ax.scatter(cr.dia + pd.Timedelta(hours=12), np.full(len(cr), 1.18), marker="v", s=22, color=TXT,
                   label="Día que resultó crítico" if ax is ejes[0] else None)
        ax.set_ylim(0, 1.4)
        ax.set_yticks([])
        ax.set_title(nodo, fontsize=12)
        for sp in ("left",):
            ax.spines[sp].set_visible(False)
    ejes[0].legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.62))
    ejes[1].set_xlim(pd.Timestamp("2024-01-01"), pd.Timestamp("2026-09-16"))
    guardar(fig, "08_flags_calendario_2024_2026.png")


def fig_flags_desempeno():
    d = pd.read_csv(FLG / "desempeno_por_anio.csv")
    r = pd.read_csv(FLG / "desempeno_resumen.csv")
    d, r = d[d["ámbito"] == "dos nodos"], r[r["ámbito"] == "dos nodos"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.6))
    x = np.arange(3)
    for k, nivel in enumerate(["verde", "amarillo", "rojo"]):
        g = d[d.nivel == nivel]
        a1.bar(x + (k - 1) * 0.27, g["% críticos en el nivel"], width=0.25, color=NIVEL[nivel], label=f"Alerta {nivel}")
        for xi, v, n in zip(x + (k - 1) * 0.27, g["% críticos en el nivel"], g["días"]):
            a1.text(xi, v + 0.8, f"{num(v, 0)} %", ha="center", fontsize=10, fontweight="bold")
            a1.text(xi, -3.4, f"{n} d", ha="center", fontsize=9, color="#52606D")
    for xi, v in zip(x, r["tasa base %"]):
        a1.plot([xi - 0.42, xi + 0.42], [v, v], color=TXT, lw=1.5, ls="--")
    a1.plot([], [], color=TXT, lw=1.5, ls="--", label="Tasa base del año")
    a1.set_xticks(x, ["2024\n(entrenamiento)", "2025\n(prueba)", "2026\n(prueba, ene a 15-sep)"])
    a1.tick_params(axis="x", pad=14)
    a1.set_ylabel("% de días que resultaron críticos")
    a1.set_title("Qué tan seguido acierta cada nivel")
    a1.legend(frameon=False, loc="upper right", fontsize=10)
    a1.grid(axis="y")
    a1.set_ylim(-5, 56)
    fondo = np.zeros(3)
    for nivel in ["rojo", "amarillo", "verde"]:
        g = d[d.nivel == nivel]["% de los críticos del año"].to_numpy()
        a2.bar(x, g, bottom=fondo, color=NIVEL[nivel], width=0.55, edgecolor="white", linewidth=2, label=f"Alerta {nivel}")
        for xi, v, b in zip(x, g, fondo):
            if v > 6:
                a2.text(xi, b + v / 2, f"{num(v, 0)} %", ha="center", va="center", fontsize=11, fontweight="bold",
                        color="white" if nivel != "amarillo" else TXT)
        fondo += g
    a2.set_xticks(x, ["2024", "2025", "2026"])
    a2.set_ylabel("% de los días críticos del año")
    a2.set_title("En qué nivel estaban los días críticos")
    a2.legend(frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=10)
    guardar(fig, "09_flags_desempeno.png")


def fig_flags_valor():
    v = pd.read_csv(FLG / "valor_por_nivel.csv")
    fig, ejes = plt.subplots(1, 2, figsize=(14, 4.4), sharey=True)
    for ax, caso, titulo in [(ejes[0], "propuesta", "Propuesta"), (ejes[1], "base2", "Base 2 (PCP)")]:
        g = v[v.caso == caso]
        x = np.arange(3)
        for k, nivel in enumerate(["verde", "amarillo", "rojo"]):
            y = g[g.nivel == nivel]["valor perdido por día [kUSD]"].to_numpy()
            ax.bar(x + (k - 1) * 0.27, y, width=0.25, color=NIVEL[nivel], label=f"Alerta {nivel}")
            for xi, yi in zip(x + (k - 1) * 0.27, y):
                ax.text(xi, yi + 0.12, num(yi, 1), ha="center", fontsize=10)
        ax.set_xticks(x, ["2024", "2025", "2026"])
        ax.set_title(f"{titulo}: valor que se deja frente al techo, por día y nodo")
        ax.grid(axis="y")
    ejes[0].set_ylabel("kUSD por día-nodo")
    ejes[0].legend(frameon=False, loc="upper left", fontsize=10)
    guardar(fig, "10_flags_valor_perdido.png")


def fig_cobertura_2026():
    c = pd.read_csv(R26 / "cobertura_2026.csv")
    c = c[c.mes.between("2026-01", "2026-09")]
    fig, ejes = plt.subplots(1, 2, figsize=(14, 3.9), sharey=True)
    for ax, (barra, nodo) in zip(ejes, NODO.items()):
        g = c[c.barra == barra].reset_index(drop=True)
        x = np.arange(len(g))
        ax.bar(x - 0.27, g.dias_completos, width=0.25, color=TXT, label="Días con precio real y sol")
        ax.bar(x, g.dias_con_pcp, width=0.25, color=NAR, label="Días con PCP")
        ax.bar(x + 0.27, g.dias_con_motor_h1, width=0.25, color=AZUL, label="Días con pronóstico del motor")
        ax.set_xticks(x, [MESES[int(m[5:]) - 1] for m in g.mes])
        ax.set_title(nodo)
        ax.grid(axis="y")
    ejes[0].set_ylabel("Días del mes")
    ejes[0].legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(1.0, 1.32))
    guardar(fig, "05_cobertura_datos_2026.png")


def main():
    CON.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    t, p, s, m = tabla_principal(), tabla_pares(), tabla_sensibilidades(), mensual()
    fig_escalera(t)
    fig_pares(p)
    fig_mensual(m)
    fig_acumulado_2026()
    fig_cobertura_2026()
    fig_dia("CRUCERO_______220", pd.Timestamp("2025-08-13"), "06a_dia_normal_crucero_2025-08-13.png",
            "Un día normal: Crucero 220, 13 de agosto de 2025")
    fig_dia("CARDONES______220", pd.Timestamp("2025-02-25"), "06b_dia_critico_cardones_2025-02-25.png",
            "Un día crítico: Cardones 220, 25 de febrero de 2025")
    fig_sensibilidades(s)
    fig_flags_calendario()
    fig_flags_desempeno()
    fig_flags_valor()
    pd.set_option("display.width", 200)
    print(t[t["ámbito"].isin(["dos nodos", "Cardones 220"])].round(1).to_string(index=False))
    print(p.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
