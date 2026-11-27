"""Comparación contra el techo de previsión perfecta. Lee los resultados de
backtesting_sin_bandas.py y backtesting_con_bandas.py (resultados/sin_bandas y
resultados/con_bandas) y el input del backtesting. Funciona también con una sola versión.

Responde:
  1. Qué fracción del techo captura cada caso: total, por mes y día a día.
  2. En qué horas se pierde el valor que la propuesta y la Base 2 no capturan.
  3. Cómo cambia la captura con el error del pronóstico del día (por quintiles de error)
     y en días con o sin congestión.
  (La robustez al error del pronóstico, actividad 21, está en sens_21_error_prediccion.py.)

La captura es (aporte del caso) / (aporte del techo), con aporte = ingreso - Base 0.

Uso (desde la raíz del repositorio):
    python src/motor/comparacion_techo.py

Salidas en resultados/2024_2025/comparacion_techo/: tablas CSV y figuras PNG.
"""
from pathlib import Path

import numpy as np
import pandas as pd

CARPETA = Path(__file__).resolve().parent
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025"
SALIDA = CARPETA_RES / "comparacion_techo"
RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CASOS = ["base1", "costo_incurrido", "base2", "propuesta_sin_bandas", "propuesta_con_bandas", "persistencia_corte",
         "persistencia_24h"]
PROPUESTAS = ["propuesta_sin_bandas", "propuesta_con_bandas"]
PRECIO_DE = {"propuesta_sin_bandas": "pred_lightgbm", "propuesta_con_bandas": "pred_lightgbm", "base2": "pcp_asof",
             "persistencia_corte": "persistencia_corte", "persistencia_24h": "persistencia_24h"}
NOMBRE = {"base1": "Base 1", "costo_incurrido": "Costo incurrido", "base2": "Base 2 (PCP)",
          "propuesta_sin_bandas": "Propuesta sin bandas", "propuesta_con_bandas": "Propuesta con bandas",
          "persistencia_corte": "Persistencia (corte 12:00)",
          "persistencia_24h": "Persistencia 24 h", "techo": "Techo"}
COLOR = {"propuesta_sin_bandas": "#2a78d6", "propuesta_con_bandas": "#6250d6", "base2": "#eb6834"}
FONDO, TINTA, TINTA2, GRILLA = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e0"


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


def estilo(ax, titulo, ylabel):
    ax.set_facecolor(FONDO)
    ax.set_title(titulo, loc="left", color=TINTA, fontsize=11)
    ax.set_ylabel(ylabel, color=TINTA2)
    ax.grid(axis="y", color=GRILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TINTA2)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    diario = cargar("backtesting_diario.parquet")
    horario = cargar("backtesting_horario.parquet")
    entrada = pd.read_parquet(RUTA_INPUT)
    for t in (diario, horario, entrada):
        t["dia"] = pd.to_datetime(t.dia)

    casos = [c for c in CASOS if c in diario.caso.unique()]
    props = [c for c in PROPUESTAS if c in casos]
    sens = sorted([c for c in diario.caso.unique() if c.startswith("sens_")])
    principales = casos + ["techo"]
    v = diario[diario.caso.isin(principales)].pivot_table(index=["barra", "dia"], columns="caso", values="valido",
                                                         aggfunc="first")
    comunes = v[v.fillna(False).all(axis=1)].index
    d = diario.set_index(["barra", "dia"])
    d = d[d.index.isin(comunes)].reset_index()
    d.loc[~d.valido, "aporte"] = np.nan  # un caso de sensibilidad sin información ese día no cuenta
    d["anio"] = d.dia.dt.year

    print("=" * 100)
    print("COMPARACIÓN CONTRA EL TECHO DE PREVISIÓN PERFECTA")
    print("=" * 100)
    print(f"Días comparables: {len(comunes)} barra-día.\n")

    # 1. captura total y diaria
    piv = d.pivot_table(index=["barra", "dia", "anio"], columns="caso", values="aporte")
    filas = []
    for anio, g in piv.groupby(level="anio"):
        for c in casos + sens:
            gc = g[g[c].notna()]
            cap_dia = (gc[c] / gc["techo"]).where(gc["techo"] > 1)
            filas.append({"año": anio, "caso": NOMBRE.get(c, c), "días": len(gc),
                          "captura total %": 100 * gc[c].sum() / gc["techo"].sum(),
                          "valor no capturado [kUSD]": (gc["techo"].sum() - gc[c].sum()) / 1e3,
                          "captura diaria p10 %": 100 * cap_dia.quantile(0.10),
                          "mediana %": 100 * cap_dia.median(),
                          "p90 %": 100 * cap_dia.quantile(0.90),
                          "% días bajo 50 %": 100 * (cap_dia < 0.5).mean()})
    cap = pd.DataFrame(filas)
    print("1. Captura del techo")
    print(cap.round(1).to_string(index=False))
    cap.to_csv(SALIDA / "captura_techo.csv", index=False)

    ref = props[0]
    print(f"\n   Peores 10 días de la {NOMBRE[ref].lower()} (mayor valor no capturado):")
    p = piv.reset_index()
    p["valor_no_capturado"] = p.techo - p[ref]
    peores = p.nlargest(10, "valor_no_capturado")[["barra", "dia", "techo"] + props + ["base2", "valor_no_capturado"]]
    print(peores.round(0).to_string(index=False))
    peores.to_csv(SALIDA / "peores_dias_propuesta.csv", index=False)

    # 2. dónde se pierde el valor, por hora
    h = horario[horario.caso.isin(["techo", "base2"] + props)].copy()
    h = h.set_index(["barra", "dia"])
    h = h[h.index.isin(comunes)].reset_index()
    h["ingreso"] = h.cmg_real * h.inyeccion_mw
    por_hora = h.pivot_table(index="hora", columns="caso", values="ingreso", aggfunc="sum")
    perdida = pd.DataFrame({f"perdido {NOMBRE[c]} [kUSD]": (por_hora["techo"] - por_hora[c]) / 1e3
                            for c in props + ["base2"] if c in por_hora})
    print("\n2. Valor no capturado por hora del día (techo - caso), suma del período [kUSD]")
    print("   Negativo = en esa hora el caso vendió más que el techo (lo compensa en otra hora)")
    print(perdida.round(1).T.to_string())
    perdida.to_csv(SALIDA / "valor_perdido_por_hora.csv")

    # 3. captura según el error del pronóstico del día y la congestión
    e = entrada[entrada.dia_completo].copy()
    err = e.groupby(["barra", "dia"]).apply(lambda g: pd.Series({
        **{f"mae_{c}": (g[col].clip(lower=0) - g.cmg_real).abs().mean() for c, col in PRECIO_DE.items() if col in g},
        "horas_congestion": g.congestion.sum()}), include_groups=False)
    pe = piv.reset_index().merge(err.reset_index(), on=["barra", "dia"], how="left")
    print("\n3. Captura según el error del pronóstico del día (quintiles del MAE diario)")
    filas = []
    for c in props + ["base2", "persistencia_corte"]:
        if c not in pe or f"mae_{c}" not in pe:
            continue
        x = pe[pe.techo > 1].copy()
        x["quintil"] = pd.qcut(x[f"mae_{c}"], 5, labels=["Q1 (menor error)", "Q2", "Q3", "Q4", "Q5 (mayor error)"])
        for q, g in x.groupby("quintil", observed=True):
            filas.append({"caso": NOMBRE[c], "quintil de error": q, "MAE medio": g[f"mae_{c}"].mean(),
                          "días": len(g), "captura %": 100 * g[c].sum() / g.techo.sum()})
    porerr = pd.DataFrame(filas)
    print(porerr.round(1).to_string(index=False))
    porerr.to_csv(SALIDA / "captura_por_error.csv", index=False)

    print("\n   Captura en días con y sin congestión (al menos 4 horas con desacople > 5 USD/MWh)")
    pe["dia_congestionado"] = pe.horas_congestion >= 4
    filas = []
    for c in props + ["base2", "base1"]:
        if c not in pe:
            continue
        for flag, g in pe.groupby("dia_congestionado"):
            filas.append({"caso": NOMBRE[c], "días": "con congestión" if flag else "sin congestión",
                          "n": len(g), "captura %": 100 * g[c].sum() / g.techo.sum()})
    cong = pd.DataFrame(filas)
    print(cong.round(1).to_string(index=False))
    cong.to_csv(SALIDA / "captura_congestion.csv", index=False)

    print("\n4. La robustez al error del pronóstico está en sens_21_error_prediccion.py.")

    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(11, 4.5), facecolor=FONDO)
        x = np.arange(len(perdida.index))
        series = [c for c in props + ["base2"] if f"perdido {NOMBRE[c]} [kUSD]" in perdida]
        ancho = 0.8 / len(series)
        for i, c in enumerate(series):
            ax.bar(x + (i - (len(series) - 1) / 2) * ancho, perdida[f"perdido {NOMBRE[c]} [kUSD]"], width=ancho,
                   color=COLOR[c], label=NOMBRE[c], edgecolor=FONDO, linewidth=1)
        ax.axhline(0, color="#c9c8c2", linewidth=1)
        ax.set_xticks(x, perdida.index)
        ax.set_xlabel("Hora del día (Chile)", color=TINTA2)
        ax.legend(frameon=False, labelcolor=TINTA2)
        estilo(ax, "Valor no capturado frente al techo, por hora del día", "kUSD en el período")
        fig.tight_layout()
        fig.savefig(SALIDA / "valor_perdido_por_hora.png", dpi=150, facecolor=FONDO)
        plt.close(fig)

        fig, ax = plt.subplots(figsize=(8, 4.5), facecolor=FONDO)
        for c in props + ["base2"]:
            g = porerr[porerr.caso == NOMBRE[c]]
            if len(g):
                ax.plot(g["MAE medio"], g["captura %"], color=COLOR[c], linewidth=2, marker="o", markersize=6,
                        label=NOMBRE[c])
        ax.set_xlabel("Error absoluto medio del día [USD/MWh]", color=TINTA2)
        ax.legend(frameon=False, labelcolor=TINTA2)
        estilo(ax, "Captura del techo según el error del pronóstico del día (quintiles)", "% del techo")
        fig.tight_layout()
        fig.savefig(SALIDA / "captura_por_error.png", dpi=150, facecolor=FONDO)
        plt.close(fig)

        print(f"\nFiguras en {SALIDA.relative_to(CARPETA.parents[1])}/")
    except ImportError:
        print("\n(matplotlib no está instalado: no se generan las figuras)")
    print(f"Tablas en {SALIDA.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
