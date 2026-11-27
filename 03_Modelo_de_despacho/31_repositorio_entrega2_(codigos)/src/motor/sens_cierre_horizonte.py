"""Sensibilidad al cierre diario y al horizonte de decisión (consulta de Smart Energetics, 16-nov-2026).

NO cambia los casos principales: la línea base sigue siendo decidir 24 horas con cierre
diario de al menos 50 % (regla del equipo). Este archivo solo mide qué pasa si esa
restricción se relaja, que es lo que pidió revisar la contraparte.

Preguntas
---------
  1. Con horizonte de 24 horas, ¿cuánto cambia el aporte si el cierre baja de 50 % a 40,
     30, 20, 10 y 0 %?
  2. Si se optimizan 48 horas (día D y D+1), se ejecuta solo el día D y se vuelve a
     optimizar al día siguiente, ¿cuánto vale? Se corre sin cierre y con el cierre de 50 %
     aplicado al final de las 48 horas, para comparar con y sin restricción. Se agrega
     la variante que el equipo evaluó antes: 48 horas sin cierre con el segundo día
     descontado a 0,95.

Qué precio se usa para el segundo día (D+1) en las variantes de 48 horas
------------------------------------------------------------------------
  techo                    precio real de D+1 (previsión perfecta).
  base2                    programa del Coordinador vigente a las 12:00 de D-1, que también
                           cubre D+1 (columna pcp_h2 de datos/pcp_asof_2nodos.parquet).
                           Solo existe desde junio de 2024: antes de esa fecha la Base 2
                           de 48 horas no opera y queda fuera de la comparación.
  propuesta (lab D+1)      pronóstico de laboratorio de D+1. Es un pronóstico de día
                           siguiente, mejor que el de dos días que existiría al corte, y usa
                           información posterior a las 12:00 de D-1: es una cota optimista.
  propuesta (repite D)     el mismo perfil pronosticado para D, repetido en D+1. Usa solo
                           lo disponible al corte: es la lectura conservadora.

Comparación pareja entre variantes
----------------------------------
Cada bloque continuo de días parte con la batería al 50 %, igual que en el motor. Para que
ninguna variante gane solo por vaciar una batería que partió cargada, el último día de cada
bloque todas terminan con al menos esa misma energía inicial (50 %). En la línea base esto
no cambia nada, porque ya cierra todos los días al 50 %: sus resultados son exactamente los
del backtesting principal. El último día de cada bloque no tiene día siguiente y se decide
con sus propias horas. Con --evaluar-2025 los dos años forman bloques continuos; por eso
conviene leer 2024 y 2025 de una misma corrida.

El sol se supone conocido en los dos días, igual que en el resto del backtesting. La
liquidación del día D es la del motor (liquidar), con el precio real.

Cada fila de la tabla se mide en los días comparables de la línea base (los mismos del
informe: todos los casos con información) en que además operó el caso. '% del techo base'
es contra el techo de la línea base (24 h, cierre 50 %), que es el 100 % del informe;
'% de su techo' es contra el techo de la misma variante. 'vs base' compara contra el mismo
método en la línea base, en los mismos días.

Uso (desde la raíz del repositorio):
    python src/motor/sens_cierre_horizonte.py                  2024
    python src/motor/sens_cierre_horizonte.py --evaluar-2025   2024 y 2025

Salidas en resultados/2024_2025/sens_cierre_horizonte/:
    tabla.csv                 una fila por año, variante y método
    propuesta_vs_base2.csv    ventaja de la propuesta sobre la Base 2 en cada variante, con IC 95 %
    diario.csv                detalle por caso, nodo y día
y la figura figuras/11_sens_cierre_horizonte.png
"""
import argparse
import dataclasses
import importlib.util
import time
from pathlib import Path

import numpy as np
import pandas as pd

CARPETA = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("backtesting_sin_bandas", CARPETA / "backtesting_sin_bandas.py")
nb = importlib.util.module_from_spec(_s)
_s.loader.exec_module(nb)

RAIZ = CARPETA.parents[1]
RUTA_INPUT = RAIZ / "datos" / "input_backtesting.parquet"
RUTA_PCP = RAIZ / "datos" / "pcp_asof_2nodos.parquet"
CARPETA_RES = RAIZ / "resultados" / "2024_2025" / "sens_cierre_horizonte"
RUTA_FIGURA = RAIZ / "figuras" / "11_sens_cierre_horizonte.png"

CIERRE_BASE = 0.5
GRILLA_CIERRE_24H = [0.5, 0.4, 0.3, 0.2, 0.1, 0.0]            # fracción de la capacidad al final del día
VARIANTES_48H = [                                             # (cierre al final de las 48 h, descuento de D+1)
    (0.0, 1.0),
    (0.5, 1.0),
    (0.0, 0.95),
]
N_BOOTSTRAP = 2000
BARRAS_PCP = {"CRUCERO220": "CRUCERO_______220", "CARDONES220": "CARDONES______220"}
BASE = "24 h, cierre 50 % (base)"


def nombre_variante(horizonte, cierre, descuento=1.0):
    if horizonte == 24:
        return BASE if abs(cierre - CIERRE_BASE) < 1e-9 else f"24 h, cierre {cierre:.0%}".replace("%", " %")
    txt = "sin cierre" if cierre == 0 else f"cierre {cierre:.0%} al final".replace("%", " %")
    if descuento != 1.0:
        txt += f", descuento {descuento:.2f}".replace(".", ",")
    return f"48 h, {txt}"


def con_cierre(a, fraccion):
    """Copia del activo con otro cierre mínimo (fracción de la capacidad)."""
    return nb.variante(a, energia_final_min_mwh=fraccion * a.energia_max_mwh)


def agregar_pcp_dia2(df):
    """Agrega pcp_dia2: para cada hora, lo que decía dos días antes el programa del Coordinador,
    que es el programa vigente a las 12:00 de la víspera del día anterior."""
    pcp = pd.read_parquet(RUTA_PCP, columns=["barra_norm", "fecha_hora", "pcp_h2"])
    pcp["barra"] = pcp.barra_norm.map(BARRAS_PCP)
    pcp = pcp.dropna(subset=["barra"]).rename(columns={"pcp_h2": "pcp_dia2"})
    f = pd.to_datetime(pcp.fecha_hora)
    pcp["fecha_hora"] = (f.dt.tz_localize("UTC") if f.dt.tz is None else f.dt.tz_convert("UTC")).dt.as_unit("ns")
    df = df.copy()
    df["fecha_hora"] = pd.to_datetime(df.fecha_hora).dt.as_unit("ns")
    n = len(df)
    df = df.merge(pcp[["barra", "fecha_hora", "pcp_dia2"]], on=["barra", "fecha_hora"], how="left", validate="m:1")
    assert len(df) == n
    return df.sort_values(["barra", "fecha_hora"])


def precio_dia2(x, x2, caso, p1):
    """Precio de decisión para D+1 según la fuente del caso. None si no hay información."""
    fuente = caso["dia2"]
    if fuente == "repite":
        perfil = pd.Series(p1, index=x.hora.to_numpy()).groupby(level=0).mean()
        p2 = perfil.reindex(x2.hora.to_numpy()).interpolate(limit_direction="both").to_numpy(float)
    else:
        p2 = x2[fuente].to_numpy(float)
    if np.isnan(p2).any():
        return None
    return np.clip(p2, 0, None)


def simular(nombre, caso, datos, a_base):
    """Simula un caso con horizonte de 24 o de 48 horas. En 48 horas decide D y D+1, ejecuta
    solo D y vuelve a decidir al día siguiente. Devuelve las mismas columnas diarias que
    simular_caso del motor."""
    a = caso.get("activo", a_base)          # trae el cierre que se exige al final del horizonte
    a_fin = con_cierre(a, max(nb.ENERGIA_INICIAL_FRACCION, a.energia_final_min_mwh / a.energia_max_mwh))
    descuento = caso.get("descuento", 1.0)
    diario = []
    for barra, (dias, bloques, por_dia) in datos.items():
        energia, bloque_prev = None, None
        for i, (dia, bloque) in enumerate(zip(dias, bloques)):
            x = por_dia[dia]
            if bloque != bloque_prev:
                energia = nb.ENERGIA_INICIAL_FRACCION * a.energia_max_mwh
                bloque_prev = bloque
            ultimo = i + 1 == len(dias) or bloques[i + 1] != bloque
            x2 = por_dia[dias[i + 1]] if caso["horizonte"] == 48 and not ultimo else None
            solar = x.pv_mw.to_numpy(float)
            real = x.cmg_real.to_numpy(float)
            n = len(x)
            e0 = energia
            cero = np.zeros(n)
            valido, imposible = True, False
            p1 = nb.precio_decision(x, caso)
            p2 = precio_dia2(x, x2, caso, p1) if (p1 is not None and x2 is not None) else None
            if p1 is None or (x2 is not None and p2 is None):
                valido = False                  # sin información para decidir: no opera
                liq = nb.liquidar(cero, cero, solar, real, e0, a)
            else:
                if x2 is None:                  # 24 horas, o último día del bloque
                    p, s = p1, solar
                else:
                    p = np.concatenate([p1, descuento * p2])
                    s = np.concatenate([solar, x2.pv_mw.to_numpy(float)])
                try:
                    c, d = nb.optimizar(p, s, a_fin if ultimo else a, e0)
                    liq = nb.liquidar(c[:n], d[:n], solar, real, e0, a)
                except nb.CierreImposible:
                    valido, imposible = False, True
                    liq = nb.liquidar(cero, cero, solar, real, e0, a)
            energia = liq["energia_mwh"][-1]
            base0 = float(np.sum(real * np.minimum(solar, a.inyeccion_max_mw)))
            descarga = float(liq["descarga_mw"].sum())
            diario.append({"caso": nombre, "barra": barra, "dia": dia, "valido": valido, "con_banda": False,
                           "cierre_imposible": imposible,
                           "ingreso": liq["ingreso"], "ingreso_base0": base0, "aporte": liq["ingreso"] - base0,
                           "mwh_cargados": float(liq["carga_mw"].sum()),
                           "mwh_almacenados": float(liq["carga_mw"].sum()) * a.eficiencia_carga,
                           "mwh_descargados": descarga,
                           "ciclos": descarga / a.eficiencia_descarga / a.energia_max_mwh,
                           "recorte_mwh": float(liq["recorte_mw"].sum()),
                           "energia_inicial": e0, "energia_final": energia})
    return pd.DataFrame(diario)


def definir(a):
    """Casos a simular y filas de la tabla. Devuelve (casos, filas)."""
    casos, filas = {}, []

    def agregar(variante, metodo, etiqueta, caso, horizonte, cierre, descuento):
        nombre = f"{etiqueta}__{variante}"
        casos[nombre] = {**caso, "activo": con_cierre(a, cierre), "horizonte": horizonte, "descuento": descuento}
        ref = "propuesta" if metodo.startswith("propuesta") else metodo
        filas.append({"caso": nombre, "escenario": variante, "metodo": metodo, "techo": f"techo__{variante}",
                      "referencia": f"{ref}__{BASE}", "horizonte": horizonte, "cierre": cierre, "descuento": descuento})

    for cierre in GRILLA_CIERRE_24H:
        v = nombre_variante(24, cierre)
        agregar(v, "techo", "techo", nb.caso_opt("cmg_real"), 24, cierre, 1.0)
        agregar(v, "base2", "base2", nb.caso_opt("pcp_asof"), 24, cierre, 1.0)
        agregar(v, "propuesta", "propuesta", nb.caso_opt("pred_lightgbm"), 24, cierre, 1.0)
    for cierre, descuento in VARIANTES_48H:
        v = nombre_variante(48, cierre, descuento)
        agregar(v, "techo", "techo", nb.caso_opt("cmg_real", dia2="cmg_real"), 48, cierre, descuento)
        agregar(v, "base2", "base2", nb.caso_opt("pcp_asof", dia2="pcp_dia2"), 48, cierre, descuento)
        agregar(v, "propuesta (lab D+1)", "propuesta_lab", nb.caso_opt("pred_lightgbm", dia2="pred_lightgbm"),
                48, cierre, descuento)
        agregar(v, "propuesta (repite D)", "propuesta_repite", nb.caso_opt("pred_lightgbm", dia2="repite"),
                48, cierre, descuento)
    return casos, filas


def correr(casos, datos, a):
    diarios = []
    for nombre, caso in casos.items():
        t0 = time.time()
        d = simular(nombre, caso, datos, a)
        diarios.append(d)
        print(f"  {nombre:<62} {time.time() - t0:5.0f} s")
    return pd.concat(diarios, ignore_index=True)


def _indices(diario):
    d = diario.copy()
    d["anio"] = pd.to_datetime(d.dia).dt.year
    idx = {c: g.set_index(["barra", "dia"]) for c, g in d.groupby("caso")}
    base = [idx[f"{m}__{BASE}"] for m in ("techo", "base2", "propuesta")]
    comunes = base[0].valido & base[1].valido & base[2].valido     # los días comparables del informe
    return idx, comunes


def resumir(diario, filas, a):
    """Una fila por año, variante y método, medida en los días comparables de la línea base
    (los mismos del informe) en que además operaron el caso y el techo de su variante."""
    idx, comunes = _indices(diario)
    techo_base, salida = idx[f"techo__{BASE}"], []
    for f in filas:
        g, t, r = idx[f["caso"]], idx[f["techo"]], idx[f["referencia"]]
        ok = g.valido & t.valido.reindex(g.index, fill_value=False) & comunes.reindex(g.index, fill_value=False)
        g = g[ok]
        for anio, ga in g.groupby("anio"):
            ap, tch = ga.aporte.sum(), t.aporte.reindex(ga.index).sum()
            ref, tb = r.aporte.reindex(ga.index).sum(), techo_base.aporte.reindex(ga.index).sum()
            salida.append({"año": anio, "escenario": f["escenario"], "método": f["metodo"],
                           "horizonte [h]": f["horizonte"], "cierre [%]": 100 * f["cierre"],
                           "descuento D+1": f["descuento"], "días": len(ga),
                           "aporte [kUSD]": ap / 1e3,
                           "vs base [kUSD]": (ap - ref) / 1e3,
                           "vs base [%]": 100 * (ap - ref) / ref if ref else np.nan,
                           "% del techo base": 100 * ap / tb if tb else np.nan,
                           "% de su techo": 100 * ap / tch if tch else np.nan,
                           "ciclos": ga.ciclos.sum(),
                           "energía media al cierre [% cap.]": 100 * ga.energia_final.mean() / a.energia_max_mwh})
    return pd.DataFrame(salida)


def propuesta_vs_base2(diario, filas):
    """Ventaja de la propuesta sobre la Base 2 dentro de cada variante, en los días comparables
    en que ambas operaron. El intervalo es un remuestreo de días propio de este archivo."""
    idx, comunes = _indices(diario)
    rng = np.random.default_rng(12)
    salida = []
    for f in filas:
        if not f["metodo"].startswith("propuesta"):
            continue
        p, b = idx[f["caso"]], idx[f"base2__{f['escenario']}"]
        ok = p.valido & b.valido.reindex(p.index, fill_value=False) & comunes.reindex(p.index, fill_value=False)
        for anio, pa in p[ok].groupby("anio"):
            dif = (pa.aporte - b.aporte.reindex(pa.index)).to_numpy()
            boot = dif[rng.integers(0, len(dif), size=(N_BOOTSTRAP, len(dif)))].sum(axis=1)
            salida.append({"año": anio, "escenario": f["escenario"], "método": f["metodo"], "días": len(dif),
                           "propuesta menos Base 2 [kUSD]": dif.sum() / 1e3,
                           "IC95% inf [kUSD]": np.percentile(boot, 2.5) / 1e3,
                           "IC95% sup [kUSD]": np.percentile(boot, 97.5) / 1e3,
                           "% días que gana la propuesta": 100 * (dif > 0).mean()})
    return pd.DataFrame(salida).sort_values(["año", "escenario"], kind="stable")


def figura(tabla, anios):
    """Cambio del aporte frente a la línea base: cierre con 24 horas (un panel por año) y
    horizonte móvil de 48 horas sin cierre."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    azul, azul2, nar, oro, gris, txt = "#157AA8", "#8FC1DA", "#C77637", "#C79C36", "#75849B", "#1F2A37"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": "#C9D3DC",
                         "axes.spines.top": False, "axes.spines.right": False, "grid.color": "#E6ECF0",
                         "axes.axisbelow": True, "text.color": txt, "axes.labelcolor": txt,
                         "xtick.color": txt, "ytick.color": txt, "figure.dpi": 100, "savefig.dpi": 200,
                         "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left"})

    def num(v):
        return f"{v:+,.0f}".replace(",", ".")

    series = [("techo", "Techo", oro, "s"), ("base2", "Base 2 (PCP)", nar, "o"), ("propuesta", "Propuesta", azul, "D")]
    n = len(anios)
    fig, ejes = plt.subplots(1, n + 1, figsize=(13.2, 4.9), sharey=True,
                             gridspec_kw={"width_ratios": [1.0] * n + [1.15]})
    for ax, anio in zip(ejes[:n], anios):
        t = tabla[(tabla["año"] == anio) & (tabla["horizonte [h]"] == 24)]
        for metodo, nombre, color, marca in series:
            g = t[t["método"] == metodo].sort_values("cierre [%]", ascending=False)
            ax.plot(g["cierre [%]"], g["vs base [kUSD]"], color=color, marker=marca, lw=2, ms=6, label=nombre)
            ultimo = g.iloc[-1]
            ax.annotate(num(ultimo["vs base [kUSD]"]), (ultimo["cierre [%]"], ultimo["vs base [kUSD]"]),
                        xytext=(7, 0), textcoords="offset points", va="center", fontsize=10.5)
        ax.axhline(0, color=gris, lw=1)
        ax.set_xlim(53, -9)
        ax.set_xticks([100 * c for c in GRILLA_CIERRE_24H])
        ax.set_xlabel("Cierre diario mínimo [% de la capacidad]")
        ax.set_title(f"24 horas, {anio}")
        ax.grid(axis="y")
    ejes[0].set_ylabel("Cambio del aporte frente a la base [kUSD]")

    ax = ejes[n]
    variante = nombre_variante(48, 0.0, 1.0)
    barras = [("techo", "Techo", oro, None), ("base2", "Base 2 (PCP)", nar, None),
              ("propuesta (lab D+1)", "Propuesta, día 2 con pronóstico de laboratorio", azul, None),
              ("propuesta (repite D)", "Propuesta, día 2 repite el perfil del día 1", azul2, "///")]
    ancho = 0.19
    t = tabla[tabla.escenario == variante]
    for k, (metodo, nombre, color, trama) in enumerate(barras):
        y = [t[(t["método"] == metodo) & (t["año"] == anio)]["vs base [kUSD]"].sum() for anio in anios]
        x = np.arange(n) + (k - 1.5) * (ancho + 0.02)
        ax.bar(x, y, ancho, color=color, hatch=trama, edgecolor="white", linewidth=0.8, label=nombre)
        for xi, yi in zip(x, y):
            ax.annotate(num(yi), (xi, yi), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9.5)
    ax.axhline(0, color=gris, lw=1)
    ax.set_xticks(np.arange(n))
    dias_b2 = {anio: int(t[(t["método"] == "base2") & (t["año"] == anio)]["días"].sum()) for anio in anios}
    dias_pr = {anio: int(t[(t["método"] == "techo") & (t["año"] == anio)]["días"].sum()) for anio in anios}
    ax.set_xticklabels([f"{anio}" + ("\n(Base 2: jun a dic)" if dias_b2[anio] < dias_pr[anio] else "") for anio in anios])
    ax.set_title("48 horas móviles, sin cierre")
    ax.grid(axis="y")
    manijas, rotulos = ax.get_legend_handles_labels()
    fig.legend(manijas, rotulos, loc="lower center", ncol=4, frameon=False, fontsize=10.5, handlelength=1.6,
               columnspacing=1.6)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    RUTA_FIGURA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(RUTA_FIGURA)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, df, _, anios = nb.preparar(RUTA_INPUT, args.evaluar_2025)
    df = agregar_pcp_dia2(df)
    datos = nb.dias_por_barra(df[df.dia.dt.year.isin(anios)])
    casos, filas = definir(a)

    print(f"\nSimulando {len(casos)} casos en {anios}")
    diario = correr(casos, datos, a)
    columnas = ["caso", "barra", "dia", "valido", "cierre_imposible", "ingreso", "ingreso_base0", "aporte",
                "mwh_descargados", "ciclos", "energia_inicial", "energia_final"]
    diario[columnas].to_csv(CARPETA_RES / "diario.csv", index=False, float_format="%.4f")

    tabla = resumir(diario, filas, a)
    tabla.to_csv(CARPETA_RES / "tabla.csv", index=False)
    pares = propuesta_vs_base2(diario, filas)
    pares.to_csv(CARPETA_RES / "propuesta_vs_base2.csv", index=False)
    figura(tabla, anios)

    nb.imprimir(tabla, "SENSIBILIDAD AL CIERRE DIARIO Y AL HORIZONTE (no aplicada en los casos principales)",
                "'vs base' = contra el mismo método en la línea base (24 h, cierre 50 %), en los mismos días.")
    print("--- Propuesta menos Base 2 en cada variante ---")
    print(pares.round(1).to_string(index=False))
    imp = diario[diario.cierre_imposible].groupby("caso").size()
    if len(imp):
        print("\nDías en que el cierre fue imposible de cumplir (la batería no operó):")
        print(imp.to_string())
    print(f"\nGuardado en {CARPETA_RES.relative_to(RAIZ)}/ y {RUTA_FIGURA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
