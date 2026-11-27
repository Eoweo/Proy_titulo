"""Sistema de flags de días críticos (paso 25).

Levanta una alerta para el día D con lo que se conoce al corte de las 12:00 del día D-1.
No toca el despacho: el optimizador decide igual que siempre y la alerta viaja al lado del
programa, como un aviso para quien lo revisa.

Qué es un día crítico
---------------------
La definición del paso 10 (carpeta 13), con sus umbrales de 2024 congelados por nodo:
precio alto (media diaria o máximo horario sobre el umbral) o spread extremo (spread
cronológico de 4 horas sobre el umbral). Son los días en que más vale la batería y en que
más se pierde si el pronóstico falla.

Señales, todas disponibles al corte
-----------------------------------
  Programa del Coordinador para D (PCP as-of, publicado la tarde de D-2)
      pcp_media, pcp_max, pcp_spread4 y su desvío respecto de los 30 días previos
  Precio real ya conocido
      día D-2 completo (media, máximo, spread) y madrugada y mañana de D-1 (00 a 11 h)
      cuánto se alejó el real del programa en D-2 y en la mañana de D-1
      si D-2 fue día crítico
  Estado lento del sistema (promedio de D-2)
      índice de estrés hídrico, energía embalsada y precio del diésel
  Programado para D
      demanda programada del nodo y desconexiones programadas del sistema
  Calendario
      fin de semana o feriado

El precio real que se usa es el definitivo. En operación llega con rezago, así que la
integración debe alimentar estas mismas señales con el CMg en línea.

Cómo se convierte en alerta
---------------------------
Una regresión logística entrenada solo con 2024 (los dos nodos juntos) entrega la
probabilidad de día crítico. Los cortes de nivel se fijan con 2024 y no se tocan:
rojo es el 10 % de días con mayor probabilidad de 2024 y amarillo el 15 % siguiente.
2025 y 2026 son prueba fuera de muestra. Cada alerta lista además las señales activas
(desvío de al menos 1 sigma en la dirección que encarece), para que se entienda por qué.

Uso (desde la raíz del repositorio):
    python src/cierre/flags_dias_criticos.py entrenar
    python src/cierre/flags_dias_criticos.py emitir --dia 2026-08-20

Salidas en resultados/flags/:
    modelo_flags.json            coeficientes, escalas y cortes congelados
    senales_diarias.parquet      señales por nodo y día, 2024 a 2026
    alertas_diarias.csv          probabilidad, nivel, señales activas y si el día fue crítico
    desempeno_por_anio.csv       cuántos días por nivel y cuántos resultaron críticos
    desempeno_resumen.csv        tasa base, precisión, cobertura, AUC y Brier por año
    valor_por_nivel.csv          valor perdido frente al techo según el nivel de alerta
    poder_de_cada_senal.csv      probabilidad de día crítico cuando cada señal está activa
"""
from pathlib import Path
import argparse
import json

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
BASE = AQUI.parent.parent
DATOS = BASE / "datos"
EQUIPO = BASE / "src" / "motor"
SAL = BASE / "resultados" / "flags"
ZONA = "America/Santiago"
NODOS = {"CRUCERO_______220": "Crucero 220", "CARDONES______220": "Cardones 220"}
BARRAS_PCP = {"Crucero220": "CRUCERO_______220", "Cardones220": "CARDONES______220"}
HORAS_BATERIA = 4
VENTANA, MIN_VENTANA, UMBRAL_SIGMA = 30, 15, 1.0
CUANTIL_ROJO, CUANTIL_AMARILLO = 0.90, 0.75

FERIADOS = set("""2024-01-01 2024-03-29 2024-03-30 2024-05-01 2024-05-21 2024-06-20 2024-06-29 2024-07-16
2024-08-15 2024-09-18 2024-09-19 2024-09-20 2024-10-12 2024-10-27 2024-10-31 2024-11-01 2024-12-08 2024-12-25
2025-01-01 2025-04-18 2025-04-19 2025-05-01 2025-05-21 2025-06-20 2025-06-29 2025-07-16 2025-08-15 2025-09-18
2025-09-19 2025-10-12 2025-10-31 2025-11-01 2025-11-16 2025-12-08 2025-12-14 2025-12-25
2026-01-01 2026-04-03 2026-04-04 2026-05-01 2026-05-21 2026-06-21 2026-06-29 2026-07-16 2026-08-15 2026-09-18
2026-09-19 2026-10-12 2026-10-31 2026-11-01 2026-12-08 2026-12-25""".split())

# señal -> (texto para la alerta, columna del desvío en sigmas)
SENALES = {
    "pcp_alto": ("Programa del Coordinador alto para mañana", "z_pcp_media"),
    "pcp_punta_alta": ("Punta alta en el programa de mañana", "z_pcp_max"),
    "pcp_spread_alto": ("Diferencial programado alto", "z_pcp_spread4"),
    "real_reciente_alto": ("Precio real de anteayer alto", "z_real_d2_media"),
    "manana_sobre_programa": ("La mañana de hoy va sobre el programa", "z_sorpresa_d1_am"),
    "programa_fallando": ("El programa viene fallando", "z_err_pcp_d2"),
    "demanda_prog_alta": ("Demanda programada alta", "z_dem_prog"),
    "desconexiones": ("Más desconexiones programadas", "z_ev_desconex"),
    "estres_hidrico": ("Estrés hídrico en alza", "z_hidro_estres"),
}
VARIABLES_MODELO = ["z_pcp_media", "z_pcp_max", "z_pcp_spread4", "z_real_d2_media", "z_real_d2_max",
                    "z_sorpresa_d1_am", "z_err_pcp_d2", "z_dem_prog", "z_ev_desconex", "z_hidro_estres",
                    "pcp_media", "pcp_max", "real_d1_am_media", "hidro_estres", "critico_d2", "dia_habil"]


# ------------------------------------------------------------------ utilidades

def spread_cronologico(v, h=HORAS_BATERIA):
    """Mejor ciclo de h horas de carga seguidas de h horas de descarga en el mismo día (paso 10)."""
    mejor = -np.inf
    for c in range(h, 24 - h + 1):
        val = np.sort(v[c:])[-h:].mean() - np.sort(v[:c])[:h].mean()
        mejor = max(mejor, val)
    return float(mejor)


def matriz_diaria(g, col):
    """Días por horas (0 a 23) en hora de Chile; las horas repetidas del cambio de hora se promedian."""
    p = g.groupby(["dia", "hora"])[col].mean().unstack("hora").reindex(columns=range(24))
    return p.interpolate(axis=1, limit=1, limit_direction="both")


def desvio(serie):
    """Desvío en sigmas respecto de los 30 días previos (sin incluir el propio día)."""
    previa = serie.shift(1)
    media = previa.rolling(VENTANA, min_periods=MIN_VENTANA).mean()
    sd = previa.rolling(VENTANA, min_periods=MIN_VENTANA).std()
    piso = 0.05 * media.abs()                       # como en el paso 13: evita exagerar series en escalones
    return (serie - media) / np.maximum(sd, np.maximum(piso, 1e-6))


def umbrales_2024():
    j = json.loads((DATOS / "criterios_criticos_paso10.json").read_text())["umbrales_criticos"]
    return {b: j[n] for b, n in NODOS.items()}


# ------------------------------------------------------------------ insumo horario

def cargar_horario():
    c = pd.read_parquet(DATOS / "consolidado_2nodos.parquet")
    c["fecha_hora"] = pd.to_datetime(c.fecha_hora, utc=True)
    pcp = pd.read_parquet(DATOS / "pcp_asof_2nodos.parquet")
    pcp["barra"] = pcp.barra_pcp.map(BARRAS_PCP)
    pcp["fecha_hora"] = pd.to_datetime(pcp.fecha_hora, utc=True)
    c = c.merge(pcp[["barra", "fecha_hora", "pcp_h1"]], on=["barra", "fecha_hora"], how="left")
    # el PCP as-of del equipo cubre también enero a mayo de 2024 (PLEXOS bajados); tiene prioridad en 2024-2025
    eq = pd.read_parquet(DATOS / "input_backtesting.parquet", columns=["barra", "fecha_hora", "pcp_asof"])
    c = c.merge(eq, on=["barra", "fecha_hora"], how="left")
    c["pcp_asof"] = c.pcp_asof.fillna(c.pcp_h1)
    local = c.fecha_hora.dt.tz_convert(ZONA)
    c["dia"] = pd.to_datetime(local.dt.strftime("%Y-%m-%d"))
    c["hora"] = local.dt.hour
    return c.rename(columns={"cmg_usd_mwh": "cmg_real"}).sort_values(["barra", "fecha_hora"])


# ------------------------------------------------------------------ señales

def calcular_senales(horario):
    """Una fila por nodo y día D con las señales conocidas a las 12:00 de D-1 y, si ya existe
    el precio real de D, la etiqueta de día crítico (solo para evaluar)."""
    umb = umbrales_2024()
    partes = []
    for barra, g in horario.groupby("barra"):
        real = matriz_diaria(g, "cmg_real")
        pcp = matriz_diaria(g, "pcp_asof")
        dias = pd.date_range(real.index.min(), real.index.max(), freq="D")
        real, pcp = real.reindex(dias), pcp.reindex(dias)
        t = pd.DataFrame(index=dias)
        t.index.name = "dia"
        completo = real.notna().all(axis=1)
        pcp_ok = pcp.notna().all(axis=1)

        # --- etiqueta (se conoce después): día crítico con los umbrales de 2024
        t["real_media"] = real.mean(axis=1).where(completo)
        t["real_max"] = real.max(axis=1).where(completo)
        t["real_spread4"] = [spread_cronologico(v) if ok else np.nan for v, ok in zip(real.to_numpy(), completo)]
        u = umb[barra]
        t["precio_alto"] = (t.real_media >= u["precio_alto_media"]) | (t.real_max >= u["precio_alto_pico"])
        t["spread_extremo"] = t.real_spread4 >= u["spread_extremo"]
        t["critico"] = (t.precio_alto | t.spread_extremo).where(completo)

        # --- programa del Coordinador para D
        pcp0 = pcp.clip(lower=0)
        t["pcp_media"] = pcp0.mean(axis=1).where(pcp_ok)
        t["pcp_max"] = pcp0.max(axis=1).where(pcp_ok)
        t["pcp_spread4"] = [spread_cronologico(v) if ok else np.nan for v, ok in zip(pcp0.to_numpy(), pcp_ok)]

        # --- precio real conocido al corte: D-2 completo y D-1 hasta las 11 h
        t["real_d2_media"] = t.real_media.shift(2)
        t["real_d2_max"] = t.real_max.shift(2)
        t["real_d2_spread4"] = t.real_spread4.shift(2)
        am = real.loc[:, range(0, 12)]
        t["real_d1_am_media"] = am.mean(axis=1).where(am.notna().all(axis=1)).shift(1)
        sorpresa_am = (real.loc[:, range(0, 12)] - pcp0.loc[:, range(0, 12)]).mean(axis=1)
        t["sorpresa_d1_am"] = sorpresa_am.shift(1)
        err = (real - pcp0)
        t["err_pcp_d2"] = err.abs().mean(axis=1).shift(2)
        t["sesgo_pcp_d2"] = err.mean(axis=1).shift(2)
        t["critico_d2"] = t.critico.shift(2).fillna(False).astype(float)

        # --- estado lento del sistema (promedio de D-2) y lo programado para D
        diario = g.groupby("dia").agg(hidro_estres=("hidro_indice_estres", "mean"),
                                      embalsada=("energia_embalsada_gwh", "mean"),
                                      diesel=("precio_diesel", "mean"),
                                      dem_prog=("dem_prog_nodo_mw", "mean"),
                                      ev_desconex=("ev_desconex_sistema", "mean")).reindex(dias)
        t["hidro_estres"] = diario.hidro_estres.shift(2)
        t["embalsada"] = diario.embalsada.shift(2)
        t["diesel"] = diario.diesel.shift(2)
        t["dem_prog"] = diario.dem_prog
        t["ev_desconex"] = diario.ev_desconex

        # --- desvíos respecto de los 30 días previos
        for col in ["pcp_media", "pcp_max", "pcp_spread4", "dem_prog", "ev_desconex"]:
            t[f"z_{col}"] = desvio(t[col])
        # las series que ya vienen rezagadas se comparan contra su propia historia rezagada
        for col in ["real_d2_media", "real_d2_max", "sorpresa_d1_am", "err_pcp_d2", "hidro_estres"]:
            t[f"z_{col}"] = desvio(t[col])

        t["dia_habil"] = (~((t.index.dayofweek >= 5) | t.index.strftime("%Y-%m-%d").isin(FERIADOS))).astype(float)
        t["barra"] = barra
        partes.append(t.reset_index())
    s = pd.concat(partes, ignore_index=True)
    for nombre, (_, z) in SENALES.items():
        s[nombre] = s[z] >= UMBRAL_SIGMA
    s["n_senales"] = s[list(SENALES)].sum(axis=1)
    return s


# ------------------------------------------------------------------ modelo congelado

def entrenar_modelo(s):
    from sklearn.linear_model import LogisticRegression
    x = s[(s.dia.dt.year == 2024) & s.critico.notna()].dropna(subset=["pcp_media", "real_d2_media"])
    media = x[VARIABLES_MODELO].mean()
    escala = x[VARIABLES_MODELO].std().replace(0, 1.0)
    X = ((x[VARIABLES_MODELO] - media) / escala).fillna(0.0).clip(-5, 5)
    y = x.critico.astype(int)
    lr = LogisticRegression(C=0.3, max_iter=2000).fit(X, y)
    modelo = {"variables": VARIABLES_MODELO, "media": media.to_dict(), "escala": escala.to_dict(),
              "coeficientes": dict(zip(VARIABLES_MODELO, lr.coef_[0].tolist())), "intercepto": float(lr.intercept_[0]),
              "entrenado_con": "2024, Crucero 220 y Cardones 220", "dias_entrenamiento": int(len(x)),
              "criticos_entrenamiento": int(y.sum()), "regularizacion_C": 0.3}
    p = probabilidad(x, modelo)
    modelo["corte_rojo"] = float(np.quantile(p, CUANTIL_ROJO))
    modelo["corte_amarillo"] = float(np.quantile(p, CUANTIL_AMARILLO))
    modelo["cuantiles"] = {"rojo": CUANTIL_ROJO, "amarillo": CUANTIL_AMARILLO}
    return modelo


def probabilidad(s, modelo):
    v = modelo["variables"]
    media, escala = pd.Series(modelo["media"]), pd.Series(modelo["escala"])
    X = ((s[v] - media[v]) / escala[v]).fillna(0.0).clip(-5, 5)      # señal sin dato = sin desvío
    z = modelo["intercepto"] + X.to_numpy() @ np.array([modelo["coeficientes"][k] for k in v])
    return 1.0 / (1.0 + np.exp(-z))


def aplicar(s, modelo):
    """Agrega probabilidad, nivel y texto de señales activas. No modifica ningún programa."""
    a = s.copy()
    a["evaluable"] = a.pcp_media.notna() & a.real_d2_media.notna()
    a["prob_critico"] = np.where(a.evaluable, probabilidad(a, modelo), np.nan)
    a["nivel"] = np.select([~a.evaluable, a.prob_critico >= modelo["corte_rojo"],
                            a.prob_critico >= modelo["corte_amarillo"]],
                           ["sin dato", "rojo", "amarillo"], default="verde")
    textos = {k: v[0] for k, v in SENALES.items()}
    a["senales_activas"] = a[list(SENALES)].apply(
        lambda r: "; ".join(textos[k] for k, on in r.items() if on) or "ninguna", axis=1)
    a["aviso"] = a.nivel.map({
        "rojo": "Revisar el programa antes de enviarlo: probabilidad alta de precio o diferencial extremo.",
        "amarillo": "Atención: señales de día exigente; contrastar la punta del pronóstico con el programa.",
        "verde": "Sin alerta.", "sin dato": "Faltan datos al corte para calcular la alerta."})
    return a


# ------------------------------------------------------------------ evaluación

def auc(y, p):
    y, p = np.asarray(y, int), np.asarray(p, float)
    if y.min() == y.max():
        return np.nan
    orden = pd.Series(p).rank().to_numpy()
    n1, n0 = y.sum(), (1 - y).sum()
    return float((orden[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def evaluar(a):
    e = a[a.evaluable & a.critico.notna()].copy()
    e["critico"] = e.critico.astype(int)
    e["anio"] = e.dia.dt.year
    e = e[e.anio >= 2024]
    por_nivel, resumen = [], []
    for (anio, ambito), g in list(e.groupby(["anio", "barra"])) + [((an, "dos nodos"), gg) for an, gg in e.groupby("anio")]:
        base = g.critico.mean()
        for nivel in ["verde", "amarillo", "rojo"]:
            x = g[g.nivel == nivel]
            por_nivel.append({"año": anio, "ámbito": NODOS.get(ambito, ambito), "nivel": nivel, "días": len(x),
                              "% de los días": 100 * len(x) / len(g), "críticos": int(x.critico.sum()),
                              "% críticos en el nivel": 100 * x.critico.mean() if len(x) else np.nan,
                              "% de los críticos del año": 100 * x.critico.sum() / max(g.critico.sum(), 1)})
        rojo, alerta = g[g.nivel == "rojo"], g[g.nivel.isin(["rojo", "amarillo"])]
        resumen.append({"año": anio, "ámbito": NODOS.get(ambito, ambito), "días": len(g), "críticos": int(g.critico.sum()),
                        "tasa base %": 100 * base,
                        "precisión rojo %": 100 * rojo.critico.mean() if len(rojo) else np.nan,
                        "veces la tasa base (rojo)": rojo.critico.mean() / base if len(rojo) and base else np.nan,
                        "cobertura rojo %": 100 * rojo.critico.sum() / max(g.critico.sum(), 1),
                        "cobertura rojo+amarillo %": 100 * alerta.critico.sum() / max(g.critico.sum(), 1),
                        "días en rojo %": 100 * len(rojo) / len(g), "AUC": auc(g.critico, g.prob_critico),
                        "Brier": float(((g.prob_critico - g.critico) ** 2).mean()),
                        "Brier de la tasa base": float(base * (1 - base))})
    senales = []
    for anio, g in e.groupby("anio"):
        for k, (texto, _) in SENALES.items():
            on = g[g[k]]
            senales.append({"año": anio, "señal": texto, "días activa": len(on),
                            "% críticos con señal": 100 * on.critico.mean() if len(on) else np.nan,
                            "% críticos sin señal": 100 * g[~g[k]].critico.mean(), "tasa base %": 100 * g.critico.mean()})
        on = g[g.critico_d2 > 0]
        senales.append({"año": anio, "señal": "Anteayer fue día crítico", "días activa": len(on),
                        "% críticos con señal": 100 * on.critico.mean() if len(on) else np.nan,
                        "% críticos sin señal": 100 * g[g.critico_d2 == 0].critico.mean(), "tasa base %": 100 * g.critico.mean()})
    return pd.DataFrame(por_nivel), pd.DataFrame(resumen), pd.DataFrame(senales)


def valor_por_nivel(a):
    """Cruza la alerta con el backtesting: cuánto valor se deja frente al techo según el nivel."""
    d1 = pd.read_parquet(BASE / "resultados" / "2024_2025" / "sin_bandas" / "backtesting_diario.parquet")
    d1 = d1[d1.caso.isin(["base2", "propuesta_sin_bandas", "techo"])].replace({"caso": {"propuesta_sin_bandas": "propuesta"}})
    ruta26 = BASE / "resultados" / "2026" / "backtesting_diario.parquet"
    partes = [d1]
    if ruta26.exists():
        d2 = pd.read_parquet(ruta26)
        d2 = d2[(pd.to_datetime(d2.dia).dt.year == 2026) & d2.caso.isin(["base2", "propuesta_motor_h1", "techo"])]
        partes.append(d2.replace({"caso": {"propuesta_motor_h1": "propuesta"}}))
    d = pd.concat(partes, ignore_index=True)
    d["dia"] = pd.to_datetime(d.dia)
    ap = d[d.valido].pivot_table(index=["barra", "dia"], columns="caso", values="aporte")
    x = a.merge(ap.reset_index(), on=["barra", "dia"], how="inner")
    x = x[x.evaluable]
    x["anio"] = x.dia.dt.year
    filas = []
    for caso in ["propuesta", "base2"]:
        y = x.dropna(subset=[caso, "techo"])
        y = y.assign(perdido=y.techo - y[caso])
        for anio, g in y.groupby("anio"):
            total = g.perdido.sum()
            for nivel in ["verde", "amarillo", "rojo"]:
                n = g[g.nivel == nivel]
                filas.append({"año": anio, "caso": caso, "nivel": nivel, "días-nodo": len(n),
                              "% de los días": 100 * len(n) / len(g),
                              "valor perdido frente al techo [kUSD]": n.perdido.sum() / 1e3,
                              "% del valor perdido del año": 100 * n.perdido.sum() / total if total else np.nan,
                              "valor perdido por día [kUSD]": n.perdido.mean() / 1e3 if len(n) else np.nan,
                              "% del techo capturado": 100 * n[caso].sum() / n.techo.sum() if len(n) and n.techo.sum() else np.nan,
                              "aporte del techo por día [kUSD]": n.techo.mean() / 1e3 if len(n) else np.nan})
    return pd.DataFrame(filas)


# ------------------------------------------------------------------ comandos

def cmd_entrenar(_):
    SAL.mkdir(parents=True, exist_ok=True)
    s = calcular_senales(cargar_horario())
    modelo = entrenar_modelo(s)
    (SAL / "modelo_flags.json").write_text(json.dumps(modelo, indent=2, ensure_ascii=False))
    a = aplicar(s, modelo)
    a = a[a.dia >= "2024-01-01"]
    a.to_parquet(SAL / "senales_diarias.parquet", index=False)
    cols = ["barra", "dia", "prob_critico", "nivel", "n_senales", "senales_activas", "aviso", "critico",
            "precio_alto", "spread_extremo", "real_media", "real_max", "real_spread4", "pcp_media", "pcp_max"]
    a[cols].to_csv(SAL / "alertas_diarias.csv", index=False, float_format="%.3f")
    por_nivel, resumen, senales = evaluar(a)
    por_nivel.round(2).to_csv(SAL / "desempeno_por_anio.csv", index=False)
    resumen.round(3).to_csv(SAL / "desempeno_resumen.csv", index=False)
    senales.round(2).to_csv(SAL / "poder_de_cada_senal.csv", index=False)
    valor = valor_por_nivel(a)
    valor.round(2).to_csv(SAL / "valor_por_nivel.csv", index=False)
    pd.set_option("display.width", 250)
    print(resumen.round(2).to_string(index=False))
    print(por_nivel[por_nivel["ámbito"] == "dos nodos"].round(1).to_string(index=False))
    print(valor.round(1).to_string(index=False))
    print(pd.Series(modelo["coeficientes"]).round(2).to_string())
    print("cortes:", round(modelo["corte_amarillo"], 3), round(modelo["corte_rojo"], 3))


def cmd_emitir(args):
    """Alerta del día pedido con el modelo congelado. Lee las señales ya calculadas o las recalcula."""
    modelo = json.loads((SAL / "modelo_flags.json").read_text())
    s = aplicar(calcular_senales(cargar_horario()), modelo)
    x = s[s.dia == pd.Timestamp(args.dia)]
    if x.empty:
        raise SystemExit(f"No hay señales para {args.dia}.")
    salida = [{"nodo": NODOS[r.barra], "dia": str(r.dia.date()), "nivel": r.nivel,
               "probabilidad_dia_critico": None if pd.isna(r.prob_critico) else round(float(r.prob_critico), 3),
               "senales_activas": r.senales_activas, "aviso": r.aviso} for r in x.itertuples()]
    print(json.dumps(salida, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="comando", required=True)
    sub.add_parser("entrenar").set_defaults(f=cmd_entrenar)
    e = sub.add_parser("emitir")
    e.add_argument("--dia", required=True, help="día objetivo D, AAAA-MM-DD")
    e.set_defaults(f=cmd_emitir)
    args = ap.parse_args()
    args.f(args)
