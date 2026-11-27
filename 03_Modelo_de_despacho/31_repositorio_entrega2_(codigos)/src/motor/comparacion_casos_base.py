"""Comparación multinivel de los casos: Base 0, Base 1, costo de carga incurrido,
Base 2, propuesta (en sus dos versiones, sin y con penalización por bandas) y techo.
Lee los resultados de backtesting_sin_bandas.py y backtesting_con_bandas.py
(resultados/sin_bandas y resultados/con_bandas). Funciona también con una sola versión.

Qué responde cada nivel (sección 8.2 de las bases):
    Base 0 -> Base 1             cuánto vale tener batería, operada con un horario fijo
    Base 1 -> costo incurrido    cuánto cambia una regla operativa simple en tiempo real
    -> Base 2                    cuánto vale decidir con información (el PCP del Coordinador)
    Base 2 -> propuesta sin bandas   cuánto vale el motor propio frente al programa gratis
                                     del Coordinador: la comparación que más importa
    sin bandas -> con bandas         cuánto vale usar la incertidumbre del pronóstico
    propuesta -> techo               cuánto queda por capturar con previsión perfecta

Todo se mide en los mismos días: los días en que todos los casos tuvieron información
para decidir. El aporte de la batería es el ingreso del caso menos el de la Base 0
en el mismo día.

Uso (desde la raíz del repositorio):
    python src/motor/comparacion_casos_base.py

Salidas en resultados/2024_2025/comparacion_casos_base/: tablas CSV y dos figuras PNG.
"""
from pathlib import Path

import numpy as np
import pandas as pd

CARPETA = Path(__file__).resolve().parent
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025"
SALIDA = CARPETA_RES / "comparacion_casos_base"
SEIS_CASOS = ["base0", "base1", "costo_incurrido", "base2", "propuesta_sin_bandas", "propuesta_con_bandas", "techo"]
PROPUESTAS = ["propuesta_sin_bandas", "propuesta_con_bandas"]
NOMBRE = {"base0": "Base 0 (sin batería)", "base1": "Base 1 (horario fijo)",
          "costo_incurrido": "Costo de carga incurrido", "base2": "Base 2 (PCP)",
          "propuesta_sin_bandas": "Propuesta sin bandas", "propuesta_con_bandas": "Propuesta con bandas",
          "techo": "Techo (previsión perfecta)"}
COLOR = {"propuesta_sin_bandas": "#2a78d6", "propuesta_con_bandas": "#6250d6", "base2": "#eb6834", "base1": "#1baf7a", "costo_incurrido": "#eda100",
         "techo": "#52514e", "base0": "#a8a7a1"}
N_BOOTSTRAP = 2000


def cargar(nombre_archivo):
    """Junta los resultados de las dos versiones. Los casos base, el techo y las persistencias
    se toman de la versión sin bandas; de la con bandas, solo sus propios casos.
    Si solo existe una versión, se usa esa completa."""
    import json
    rutas = {v: CARPETA_RES / v / nombre_archivo for v in ("sin_bandas", "con_bandas")}
    presentes = {v: r for v, r in rutas.items() if r.exists()}
    if not presentes:
        raise SystemExit("No hay resultados: corre backtesting_sin_bandas.py y/o backtesting_con_bandas.py.")
    partes = []
    for v, r in presentes.items():
        t = pd.read_parquet(r)
        if v == "con_bandas" and "sin_bandas" in presentes:
            t = t[t.caso.str.contains("con_bandas")]
        partes.append(t)
    if len(presentes) == 2 and nombre_archivo.endswith("diario.parquet"):
        p = {v: json.loads((CARPETA_RES / v / "parametros_elegidos.json").read_text())
             for v in presentes if (CARPETA_RES / v / "parametros_elegidos.json").exists()}
        if len(p) == 2 and any(p["sin_bandas"].get(k) != p["con_bandas"].get(k) for k in ("cierre_mwh", "costo_ciclo")):
            print("OJO: las dos versiones usan distinto cierre o costo por ciclo; no difieren solo en las bandas.")
    return pd.concat(partes, ignore_index=True)


def dias_comunes(diario):
    v = diario[diario.caso.isin(SEIS_CASOS)].pivot_table(index=["barra", "dia"], columns="caso",
                                                         values="valido", aggfunc="first")
    comunes = v[v.fillna(False).all(axis=1)].index
    d = diario[diario.caso.isin(SEIS_CASOS)].set_index(["barra", "dia"])
    return d[d.index.isin(comunes)].reset_index(), len(comunes), len(v)


def escalera(g):
    t = g.groupby("caso").aporte.sum().reindex([c for c in SEIS_CASOS if c in set(g.caso)])
    techo = t["techo"]
    out = pd.DataFrame({
        "aporte [kUSD]": t / 1e3,
        "% del techo": 100 * t / techo,
        "incremento vs nivel anterior [kUSD]": t.diff() / 1e3,
        "incremento [pp del techo]": (100 * t / techo).diff(),
    })
    out.index = [NOMBRE[c] for c in out.index]
    return out


def pares(g, rng):
    """Cada versión de la propuesta contra cada caso: diferencia total, días ganados e IC 95 % (bootstrap de días)."""
    piv = g.pivot_table(index=["barra", "dia"], columns="caso", values="aporte")
    filas = []
    comparaciones = [(prop, otro) for prop in PROPUESTAS for otro in ["base0", "base1", "costo_incurrido", "base2"]]
    comparaciones.append(("propuesta_con_bandas", "propuesta_sin_bandas"))
    for prop, otro in comparaciones:
        if prop not in piv or otro not in piv:
            continue
        dif = (piv[prop] - piv[otro]).to_numpy()
        idx = rng.integers(0, len(dif), size=(N_BOOTSTRAP, len(dif)))
        boot = dif[idx].sum(axis=1)
        filas.append({"comparación": f"{NOMBRE[prop]} vs {NOMBRE[otro]}", "días": len(dif),
                      "diferencia total [kUSD]": dif.sum() / 1e3,
                      "IC95% inf [kUSD]": np.percentile(boot, 2.5) / 1e3,
                      "IC95% sup [kUSD]": np.percentile(boot, 97.5) / 1e3,
                      "diferencia media por día [USD]": dif.mean(),
                      "% días que gana la primera": 100 * (dif > 0).mean(),
                      "% días empate (<1 USD)": 100 * (np.abs(dif) < 1).mean()})
    return pd.DataFrame(filas)


def grafico_escalera(tablas, ruta):
    import matplotlib.pyplot as plt
    fig, ejes = plt.subplots(1, len(tablas), figsize=(8 * len(tablas), 4.8), squeeze=False, facecolor="#fcfcfb")
    for ax, (titulo, t) in zip(ejes[0], tablas.items()):
        casos = [c for c in SEIS_CASOS if c != "base0" and NOMBRE[c] in t.index]
        valores = [t.loc[NOMBRE[c], "aporte [kUSD]"] for c in casos]
        pct = [t.loc[NOMBRE[c], "% del techo"] for c in casos]
        ax.set_facecolor("#fcfcfb")
        barras = ax.bar(range(len(casos)), valores, width=0.62, color=[COLOR[c] for c in casos],
                        edgecolor="#fcfcfb", linewidth=2)
        for b, v, p in zip(barras, valores, pct):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{v:,.0f}\n{p:.0f} %",
                    ha="center", va="bottom", fontsize=9, color="#0b0b0b")
        ax.set_xticks(range(len(casos)), [NOMBRE[c].replace(" (", "\n(") for c in casos], fontsize=8.5, color="#52514e")
        ax.set_ylabel("Aporte de la batería sobre la Base 0 [kUSD]", color="#52514e")
        ax.set_title(titulo, loc="left", color="#0b0b0b", fontsize=11)
        ax.grid(axis="y", color="#e6e5e0", linewidth=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color("#c9c8c2")
        ax.spines["bottom"].set_color("#c9c8c2")
        ax.tick_params(colors="#52514e")
        ax.margins(y=0.15)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def grafico_mensual(pct, ruta):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 4.8), facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    x = np.arange(len(pct.index))
    for c in ["propuesta_con_bandas", "propuesta_sin_bandas", "base2", "base1", "costo_incurrido"]:
        if c not in pct:
            continue
        ax.plot(x, pct[c], color=COLOR[c], linewidth=2, marker="o", markersize=4, label=NOMBRE[c])
        ultimo = pct[c].dropna()
        if len(ultimo):
            ax.annotate(NOMBRE[c], (x[pct.index.get_loc(ultimo.index[-1])], ultimo.iloc[-1]),
                        xytext=(6, 0), textcoords="offset points", fontsize=8.5, color="#52514e", va="center")
    ax.set_xticks(x, pct.index, rotation=45, ha="right", fontsize=8.5, color="#52514e")
    ax.set_ylabel("% del techo", color="#52514e")
    ax.set_title("Valor capturado por mes, como % del techo con previsión perfecta", loc="left", color="#0b0b0b")
    ax.grid(axis="y", color="#e6e5e0", linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left", labelcolor="#52514e")
    ax.set_xlim(-0.5, len(x) + 2.5)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    diario = cargar("backtesting_diario.parquet")
    diario["dia"] = pd.to_datetime(diario.dia)
    d, n_comunes, n_total = dias_comunes(diario)
    d["anio"] = d.dia.dt.year
    rng = np.random.default_rng(12)

    print("=" * 100)
    print("COMPARACIÓN MULTINIVEL CON LOS CASOS BASE")
    print("=" * 100)
    print(f"Días comparables: {n_comunes} barra-día de {n_total} (todos los casos con información ese día).\n")

    tablas_graf = {}
    for anio, ga in d.groupby("anio"):
        for barra, g in list(ga.groupby("barra")) + [("TOTAL", ga)]:
            print(f"--- {anio} | {barra} | {g.dia.nunique()} días ---")
            t = escalera(g)
            print("Escalera de valor:")
            print(t.round(1).to_string())
            t.to_csv(SALIDA / f"escalera_{anio}_{barra}.csv")
            p = pares(g, rng)
            print("\nComparaciones de a pares (IC 95 % por remuestreo de días):")
            print(p.round(1).to_string(index=False))
            p.to_csv(SALIDA / f"pares_{anio}_{barra}.csv", index=False)
            print()
            if barra == "TOTAL":
                tablas_graf[f"{anio}, Crucero + Cardones"] = t

    d["mes"] = d.dia.dt.strftime("%Y-%m")
    m = d.groupby(["mes", "caso"]).aporte.sum().unstack().reindex(columns=[c for c in SEIS_CASOS if c in set(d.caso)])
    pct = 100 * m.div(m["techo"], axis=0)
    print("--- Aporte mensual de la batería [kUSD], los dos nodos ---")
    tabla_mes = (m / 1e3).drop(columns="base0")
    for prop in PROPUESTAS:
        if prop in tabla_mes:
            tabla_mes[f"{prop.replace('propuesta_', '')} - base2"] = tabla_mes[prop] - tabla_mes["base2"]
    if all(c in tabla_mes for c in PROPUESTAS):
        tabla_mes["con - sin bandas"] = tabla_mes["propuesta_con_bandas"] - tabla_mes["propuesta_sin_bandas"]
    print(tabla_mes.round(1).to_string())
    print("\n--- % del techo por mes ---")
    print(pct.drop(columns=["base0", "techo"]).round(1).to_string())
    tabla_mes.to_csv(SALIDA / "aporte_mensual_kusd.csv")
    pct.to_csv(SALIDA / "pct_techo_mensual.csv")

    try:
        grafico_escalera(tablas_graf, SALIDA / "escalera.png")
        grafico_mensual(pct, SALIDA / "pct_techo_mensual.png")
        print(f"\nFiguras: {SALIDA.relative_to(CARPETA.parents[1])}/escalera.png y pct_techo_mensual.png")
    except ImportError:
        print("\n(matplotlib no está instalado: no se generan las figuras)")
    print(f"Tablas en {SALIDA.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
