"""Backtesting del despacho solar + BESS, Crucero 220 y Cardones 220.
VERSIÓN SIN PENALIZACIÓN POR BANDAS: la propuesta es su optimizador con el pronóstico,
sin nada agregado. La versión con bandas está en backtesting_con_bandas.py.

Este archivo es además el MOTOR común: backtesting_con_bandas.py, los archivos de
sensibilidad (sens_*.py) y sens_costo_descarga.py importan de aquí el optimizador, la
liquidación y las reglas, para que todos simulen exactamente igual. Tienen que estar
todos en la misma carpeta.

Simula día por día. Para cada día D, a las 12:00 del día D-1, cada caso decide el
plan horario de carga y descarga del día civil D con su propia información, y ese
plan se liquida con el precio real. La energía con que termina un día es la inicial
del siguiente. Cada bloque continuo de días parte con la batería al 50 %.

Reglas del equipo y de las bases que se respetan sin cambios
------------------------------------------------------------
  - Activo: los parámetros de ParametrosActivo en despacho.py (sección 7.1).
  - Cierre diario: terminar cada día con al menos energia_final_min_mwh (el 50 % que
    definieron ustedes), como restricción dura, igual que en optimizar_dia. Si un día
    es imposible de cumplir, ese día la batería no opera y queda como cierre_imposible.
  - Base 1: carga de 10 a 16 h y descarga de 19 a 23 h (sección 8.2).
  - Decisión a las 12:00 del día anterior para el día civil siguiente (sección 7.2).
  - Sin compra a la red y sin carga y descarga en la misma hora (su modelo).
  - La función objetivo es la de optimizar_dia: ingreso por inyección menos la
    penalización mínima al recorte. No se agrega ningún otro término.
  - Costo de carga: la batería carga solo con sol, así que su costo es la energía que se
    deja de vender a esa hora. Como el ingreso se calcula sobre la inyección neta
    (sol - carga - recorte + descarga) y las eficiencias están en el balance, ese costo ya
    está incluido y no se resta aparte (criterio confirmado por Smart el 16-nov-2026).
    Un eventual cargo adicional por MWh cargado (p. ej. transmisión en sistemas dedicados)
    queda como parámetro, CARGO_ADICIONAL_CARGA_USD_MWH, que en el caso base vale 0.

Casos
-----
  base0                 no opera la batería: vende el sol directo
  base1                 regla fija de la sección 8.2
  costo_incurrido       carga de 10 a 16 h y descarga cuando el precio en línea de la hora
                        anterior, por la eficiencia de descarga, supera el costo medio de lo
                        almacenado. Regla en tiempo real (interpretación nuestra; revisar
                        contra la Tabla 15 del Hito 1).
  base2                 optimizador con el PCP vigente a las 12:00 del día anterior (pcp_asof)
  propuesta_sin_bandas  optimizador con el pronóstico del motor (LightGBM)
  techo                 optimizador con el precio real (previsión perfecta)
  persistencia_24h      optimizador con el precio de ayer, con información completa
  persistencia_corte    optimizador con el precio conocido a las 12:00 del día anterior

Aquí no se calibra nada. 2025 es la evaluación final y solo se corre con --evaluar-2025.

El optimizador es el mismo modelo de optimizar_dia, reescrito con scipy (HiGHS) para que
los otros archivos puedan agregar términos de decisión (lambda, costo por ciclo). Al
partir, si pulp está instalado, se compara contra optimizar_dia en algunos días: tienen
que dar el mismo ingreso.

Uso (desde la raíz del repositorio):
    python src/motor/backtesting_sin_bandas.py                  corre 2024
    python src/motor/backtesting_sin_bandas.py --evaluar-2025   corre 2024 y 2025

Salidas en resultados/2024_2025/sin_bandas/:
    backtesting_diario.parquet    una fila por caso, barra y día
    backtesting_horario.parquet   una fila por caso, barra y hora
    parametros_elegidos.json      cierre usado (lo leen las comparaciones)
"""
import argparse
import dataclasses
import importlib.util
import json
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

VERSION = "sin_bandas"
PROPUESTA = "propuesta_sin_bandas"
CARPETA = Path(__file__).resolve().parent
RUTA_INPUT = CARPETA.parents[1] / "datos" / "input_backtesting.parquet"
CARPETA_RES = CARPETA.parents[1] / "resultados" / "2024_2025" / VERSION

ENERGIA_INICIAL_FRACCION = 0.5        # energía al empezar cada bloque continuo de días
HORAS_CARGA_REGLA = range(10, 16)     # 10:00 a 16:00 (sección 8.2)
HORAS_DESCARGA_REGLA = range(19, 23)  # 19:00 a 23:00 (sección 8.2)
PENALIZACION_RECORTE = 1e-3           # mismo desempate que optimizar_dia
CARGO_ADICIONAL_CARGA_USD_MWH = 0.0   # cargo adicional por MWh cargado; caso base 0 (no cambia ningún resultado)

CASOS_PRINCIPALES = ["base0", "base1", "costo_incurrido", "base2", PROPUESTA, "techo",
                     "persistencia_24h", "persistencia_corte"]

# ---------------------------------------------------------------- activo

@dataclasses.dataclass(frozen=True)
class ActivoRespaldo:
    """Solo si no se puede importar despacho.py: los mismos valores de ParametrosActivo."""
    energia_max_mwh: float = 240.72
    potencia_max_mw: float = 60.0
    eficiencia_carga: float = 0.93
    eficiencia_descarga: float = 0.941
    energia_final_min_mwh: float = 120.36
    inyeccion_max_mw: float = 60.0


def cargar_modelo_usuario():
    """Busca despacho.py del equipo y trae ParametrosActivo y, si se puede, optimizar_dia."""
    candidatos = [p for p in CARPETA.rglob("despacho.py") if ".venv" not in p.parts]
    if not candidatos:
        print("  No se encontró despacho.py: se usan los mismos valores de ParametrosActivo (sección 7.1).")
        return ActivoRespaldo(), None
    ruta = candidatos[0]
    try:
        spec = importlib.util.spec_from_file_location("despacho_usuario", ruta)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        print(f"  Activo y optimizador de referencia: {ruta.relative_to(CARPETA.parents[1])}")
        return mod.ParametrosActivo(), mod.optimizar_dia
    except Exception as e:  # típicamente pulp no instalado
        print(f"  No se pudo importar {ruta.relative_to(CARPETA.parents[1])} ({e}); se usan los mismos valores de ParametrosActivo.")
        return ActivoRespaldo(), None


def cierre_mwh(a):
    """El cierre del equipo: energia_final_min_mwh. En los escenarios de capacidad se mantiene
    la misma fracción (50 %) de la nueva capacidad."""
    return a.energia_final_min_mwh


def variante(a, **cambios):
    """Copia del activo con otros valores. Si cambia la capacidad, el cierre sigue siendo el 50 %."""
    if "energia_max_mwh" in cambios:
        fraccion = a.energia_final_min_mwh / a.energia_max_mwh
        cambios["energia_final_min_mwh"] = fraccion * cambios["energia_max_mwh"]
    try:
        return dataclasses.replace(a, **cambios)
    except TypeError:
        return dataclasses.replace(ActivoRespaldo(**{f.name: getattr(a, f.name) for f in dataclasses.fields(ActivoRespaldo)}),
                                   **cambios)


# ---------------------------------------------------------------- optimizador

class CierreImposible(Exception):
    pass


@lru_cache(maxsize=16)
def _estructura(n, ef_c, ef_d, pmax):
    """Restricciones de un día de n horas. Variables: c(n) d(n) r(n) y(n) e(n) b(n)."""
    C, D, R, Y, E, B = (np.arange(n) + k * n for k in range(6))
    nv = 6 * n
    eq = lil_matrix((2 * n, nv))
    for h in range(n):
        eq[h, E[h]] = 1.0                    # balance de energía de la batería
        if h > 0:
            eq[h, E[h - 1]] = -1.0
        eq[h, C[h]] = -ef_c
        eq[h, D[h]] = 1.0 / ef_d
        eq[n + h, Y[h]] = 1.0                # inyección = sol - carga - recorte + descarga
        eq[n + h, C[h]] = 1.0
        eq[n + h, R[h]] = 1.0
        eq[n + h, D[h]] = -1.0
    ub = lil_matrix((3 * n, nv))
    for h in range(n):
        ub[h, C[h]] = 1.0                    # carga + recorte <= sol
        ub[h, R[h]] = 1.0
        ub[n + h, C[h]] = 1.0                # carga <= Pmax * modo_carga
        ub[n + h, B[h]] = -pmax
        ub[2 * n + h, D[h]] = 1.0            # descarga <= Pmax * (1 - modo_carga)
        ub[2 * n + h, B[h]] = pmax
    return eq.tocsr(), ub.tocsr(), (C, D, R, Y, E, B), nv


def optimizar(precio, solar, a, e0, pen_c=None, pen_d=None):
    """Plan óptimo del día con el cierre duro del equipo. Devuelve carga y descarga (MW).
    pen_c y pen_d son cobros por MW cargado y descargado que solo existen en la decisión
    (costo por ciclo y, en la versión con bandas, lambda * ancho)."""
    precio = np.asarray(precio, float)
    solar = np.asarray(solar, float)
    n = len(precio)
    eq, ub, (C, D, R, Y, E, B), nv = _estructura(n, a.eficiencia_carga, a.eficiencia_descarga, a.potencia_max_mw)
    costo = np.zeros(nv)
    costo[Y] = -precio
    costo[R] = PENALIZACION_RECORTE
    costo[C] += CARGO_ADICIONAL_CARGA_USD_MWH  # 0 en el caso base
    if pen_c is not None:
        costo[C] += np.nan_to_num(pen_c)
    if pen_d is not None:
        costo[D] += np.nan_to_num(pen_d)
    lo = np.zeros(nv)
    hi = np.full(nv, np.inf)
    hi[C] = a.potencia_max_mw
    hi[D] = a.potencia_max_mw
    hi[R] = solar
    hi[Y] = a.inyeccion_max_mw
    hi[E] = a.energia_max_mwh
    hi[B] = 1.0
    lo[E[n - 1]] = cierre_mwh(a) - 1e-6      # cierre diario, igual que en optimizar_dia (1e-6 de tolerancia numérica)
    b_eq = np.concatenate([[e0], np.zeros(n - 1), solar])
    b_ub = np.concatenate([solar, np.zeros(n), np.full(n, a.potencia_max_mw)])
    integ = np.zeros(nv)
    integ[B] = 1
    res = milp(costo, integrality=integ, bounds=Bounds(lo, hi),
               constraints=[LinearConstraint(eq, b_eq, b_eq), LinearConstraint(ub, -np.inf, b_ub)])
    if not res.success:
        raise CierreImposible(res.message)
    x = res.x
    limpiar = lambda v: np.where(np.abs(v) < 1e-6, 0.0, v)
    return limpiar(x[C]), limpiar(x[D])


def liquidar(plan_c, plan_d, solar, precio_real, e0, a):
    """Ejecuta el plan hora a hora respetando la física y lo paga con el precio real."""
    n = len(solar)
    c = np.zeros(n); d = np.zeros(n); y = np.zeros(n); r = np.zeros(n); e = np.zeros(n)
    energia = e0
    for h in range(n):
        ch = max(min(plan_c[h], solar[h], a.potencia_max_mw, (a.energia_max_mwh - energia) / a.eficiencia_carga), 0.0)
        dh = 0.0
        if ch <= 1e-9:
            libre = max(a.inyeccion_max_mw - solar[h], 0.0)
            dh = max(min(plan_d[h], a.potencia_max_mw, energia * a.eficiencia_descarga, libre), 0.0)
        bruto = solar[h] - ch + dh
        y[h] = min(bruto, a.inyeccion_max_mw)
        r[h] = bruto - y[h]
        energia = energia + a.eficiencia_carga * ch - dh / a.eficiencia_descarga
        c[h], d[h], e[h] = ch, dh, energia
    return {"carga_mw": c, "descarga_mw": d, "inyeccion_mw": y, "recorte_mw": r, "energia_mwh": e,
            "ingreso": float(np.sum(precio_real * y) - CARGO_ADICIONAL_CARGA_USD_MWH * np.sum(c))}


# ---------------------------------------------------------------- reglas

def plan_base1(horas, a):
    c = np.where(np.isin(horas, HORAS_CARGA_REGLA), a.potencia_max_mw, 0.0)
    d = np.where(np.isin(horas, HORAS_DESCARGA_REGLA), a.potencia_max_mw, 0.0)
    return c, d


def costo_incurrido_dia(horas, solar, real, estado, a):
    """Regla en tiempo real. estado = {'energia', 'costo_usd', 'precio_previo'} se arrastra entre días."""
    n = len(solar)
    c = np.zeros(n); d = np.zeros(n); y = np.zeros(n); r = np.zeros(n); e = np.zeros(n)
    energia, costo_usd, previo = estado["energia"], estado["costo_usd"], estado["precio_previo"]
    for h in range(n):
        ch = dh = 0.0
        if horas[h] in HORAS_CARGA_REGLA:
            ch = max(min(solar[h], a.potencia_max_mw, (a.energia_max_mwh - energia) / a.eficiencia_carga), 0.0)
            costo_usd += (real[h] + CARGO_ADICIONAL_CARGA_USD_MWH) * ch   # se deja de vender ese MWh a ese precio
        elif energia > 1e-6 and not np.isnan(previo):
            costo_por_mwh = costo_usd / energia              # USD por MWh almacenado
            if previo * a.eficiencia_descarga > costo_por_mwh:
                libre = max(a.inyeccion_max_mw - solar[h], 0.0)
                dh = max(min(a.potencia_max_mw, energia * a.eficiencia_descarga, libre), 0.0)
                costo_usd -= costo_por_mwh * dh / a.eficiencia_descarga
        bruto = solar[h] - ch + dh
        y[h] = min(bruto, a.inyeccion_max_mw)
        r[h] = bruto - y[h]
        energia = energia + a.eficiencia_carga * ch - dh / a.eficiencia_descarga
        c[h], d[h], e[h] = ch, dh, energia
        previo = real[h]
    estado.update(energia=energia, costo_usd=max(costo_usd, 0.0), precio_previo=previo)
    return {"carga_mw": c, "descarga_mw": d, "inyeccion_mw": y, "recorte_mw": r, "energia_mwh": e,
            "ingreso": float(np.sum(real * y) - CARGO_ADICIONAL_CARGA_USD_MWH * np.sum(c))}


# ---------------------------------------------------------------- casos

def caso_opt(precio, banda=None, lam=0.0, costo_ciclo=0.0, **extra):
    """Caso que decide con el optimizador. lam y costo_ciclo son términos que solo existen en
    la decisión; en los casos principales sin bandas valen 0 (su modelo tal cual)."""
    return {"tipo": "opt", "precio": precio, "banda": banda, "lambda": lam, "costo_ciclo": costo_ciclo, **extra}


def definir_casos():
    return {
        "base0": {"tipo": "base0"},
        "base1": {"tipo": "base1"},
        "costo_incurrido": {"tipo": "costo_incurrido"},
        "base2": caso_opt("pcp_asof"),
        PROPUESTA: caso_opt("pred_lightgbm"),
        "techo": caso_opt("cmg_real"),
        "persistencia_24h": caso_opt("persistencia_24h"),
        "persistencia_corte": caso_opt("persistencia_corte"),
    }


def dias_por_barra(df):
    out = {}
    for barra, g in df[df.dia_completo].groupby("barra"):
        dias = np.sort(g.dia.unique())
        salto = np.r_[True, np.diff(dias) != np.timedelta64(1, "D")]
        out[barra] = (dias, np.cumsum(salto), {dia: x for dia, x in g.groupby("dia")})
    return out


def precio_decision(x, caso):
    """Solo la columna de precio del caso; el precio real se usa solo en el techo."""
    col = caso["precio"]
    p = x[col].to_numpy(float)
    if caso.get("degradar"):
        real = x.cmg_real.to_numpy(float)
        p = real + (1 + caso["degradar"]) * (p - real)
    if col.startswith("pcp") and x.pcp_hora_dudosa.fillna(False).any():
        return None
    if np.isnan(p).any():
        return None
    return np.clip(p, 0, None)


def penalizacion_descarga(x, caso):
    """Costo por ciclo y, en la versión con bandas, lambda * ancho. Devuelve (pen_c, pen_d, con_banda)."""
    n = len(x)
    ancho = None
    if caso.get("banda") and caso.get("lambda", 0) > 0:
        ancho = (x[f"p90_{caso['banda']}"] - x[f"p10_{caso['banda']}"]).to_numpy(float)
        if caso.get("degradar"):
            ancho = ancho * (1 + caso["degradar"])
        if np.isnan(ancho).any():
            ancho = None
    pen = np.zeros(n) if ancho is None else caso["lambda"] * ancho
    return pen, pen + caso.get("costo_ciclo", 0.0), ancho is not None


def simular_caso(nombre, caso, datos, a_base, guardar_horas=True):
    a = caso.get("activo", a_base)
    diario, horario = [], []
    for barra, (dias, bloques, por_dia) in datos.items():
        energia, estado, bloque_prev = None, None, None
        for dia, bloque in zip(dias, bloques):
            x = por_dia[dia]
            if bloque != bloque_prev:
                energia = ENERGIA_INICIAL_FRACCION * a.energia_max_mwh
                estado = {"energia": energia, "costo_usd": 0.0, "precio_previo": np.nan}
                bloque_prev = bloque
            solar = x.pv_mw.to_numpy(float)
            real = x.cmg_real.to_numpy(float)
            horas = x.hora.to_numpy()
            e0 = energia
            valido, con_banda, imposible = True, False, False
            cero = np.zeros(len(x))
            tipo = caso["tipo"]
            if tipo == "base0":
                liq = liquidar(cero, cero, solar, real, e0, a)
            elif tipo == "base1":
                liq = liquidar(*plan_base1(horas, a), solar, real, e0, a)
            elif tipo == "costo_incurrido":
                estado["energia"] = e0
                liq = costo_incurrido_dia(horas, solar, real, estado, a)
            else:
                p = precio_decision(x, caso)
                if p is None:  # sin información para decidir: no opera
                    valido = False
                    liq = liquidar(cero, cero, solar, real, e0, a)
                else:
                    pen_c, pen_d, con_banda = penalizacion_descarga(x, caso)
                    try:
                        c, d = optimizar(p, solar, a, e0, pen_c, pen_d)
                        liq = liquidar(c, d, solar, real, e0, a)
                    except CierreImposible:
                        valido, imposible = False, True
                        liq = liquidar(cero, cero, solar, real, e0, a)
            energia = liq["energia_mwh"][-1]
            base0 = float(np.sum(real * np.minimum(solar, a.inyeccion_max_mw)))
            descarga = float(liq["descarga_mw"].sum())
            diario.append({"caso": nombre, "barra": barra, "dia": dia, "valido": valido, "con_banda": con_banda,
                           "cierre_imposible": imposible,
                           "ingreso": liq["ingreso"], "ingreso_base0": base0, "aporte": liq["ingreso"] - base0,
                           "mwh_cargados": float(liq["carga_mw"].sum()),
                           "mwh_almacenados": float(liq["carga_mw"].sum()) * a.eficiencia_carga,
                           "mwh_descargados": descarga,
                           "ciclos": descarga / a.eficiencia_descarga / a.energia_max_mwh,
                           "recorte_mwh": float(liq["recorte_mw"].sum()),
                           "energia_inicial": e0, "energia_final": energia})
            if guardar_horas:
                h = x[["barra", "fecha_hora", "dia", "hora", "cmg_real"]].copy()
                h["caso"] = nombre
                for k in ("carga_mw", "descarga_mw", "inyeccion_mw", "recorte_mw", "energia_mwh"):
                    h[k] = liq[k]
                horario.append(h)
    return pd.DataFrame(diario), (pd.concat(horario, ignore_index=True) if horario else None)


# ---------------------------------------------------------------- herramientas para los otros archivos

def cargar_entrada(ruta=None):
    df = pd.read_parquet(ruta or RUTA_INPUT)
    df["dia"] = pd.to_datetime(df.dia)
    return df.sort_values(["barra", "fecha_hora"])


def preparar(ruta_input, evaluar_2025):
    """Activo, entrada y días a simular. Devuelve (activo, entrada, datos, años)."""
    a, _ = cargar_modelo_usuario()
    df = cargar_entrada(ruta_input)
    anios = [2024, 2025] if evaluar_2025 else [2024]
    return a, df, dias_por_barra(df[df.dia.dt.year.isin(anios)]), anios


def leer_lambda_con_bandas(carpeta):
    """Lambda elegido en 2024 por backtesting_con_bandas.py, o None si todavía no se corre."""
    ruta = Path(carpeta).parents[1] / "resultados" / "2024_2025" / "con_bandas" / "parametros_elegidos.json"
    if not ruta.exists():
        print("  (no existe resultados/con_bandas/parametros_elegidos.json: se omite la propuesta con bandas)")
        return None
    lam = float(json.loads(ruta.read_text())["lambda"])
    print(f"  Propuesta con bandas con lambda = {lam} (elegido en 2024 por backtesting_con_bandas.py)")
    return lam


def correr(casos, datos, a):
    """Simula varios casos sin guardar horas. Cada caso puede traer su propio 'activo'."""
    diarios = []
    for nombre, caso in casos.items():
        t0 = time.time()
        d, _ = simular_caso(nombre, caso, datos, a, guardar_horas=False)
        diarios.append(d)
        print(f"  {nombre:<40} {time.time() - t0:5.0f} s")
    return pd.concat(diarios, ignore_index=True)


def resumen(diario, filas):
    """Tabla por año. filas: lista de dicts con caso, escenario, metodo, techo (caso contra el que se
    mide el % del techo) y referencia (caso contra el que se mide la diferencia).
    Cada fila se mide en los días en que el caso, su techo y su referencia operaron."""
    d = diario.copy()
    d["anio"] = pd.to_datetime(d.dia).dt.year
    idx = {c: g.set_index(["barra", "dia"]) for c, g in d.groupby("caso")}
    salida = []
    for f in filas:
        if f["caso"] not in idx:
            continue
        g, t, r = idx[f["caso"]], idx[f["techo"]], idx[f["referencia"]]
        ok = g.valido & t.valido.reindex(g.index, fill_value=False) & r.valido.reindex(g.index, fill_value=False)
        g = g[ok]
        for anio, ga in g.groupby("anio"):
            ap, tch, ref = ga.aporte.sum(), t.aporte.reindex(ga.index).sum(), r.aporte.reindex(ga.index).sum()
            salida.append({"año": anio, "escenario": f["escenario"], "método": f["metodo"], "días": len(ga),
                           "aporte [kUSD]": ap / 1e3,
                           "% de su techo": 100 * ap / tch if tch else np.nan,
                           "vs referencia [kUSD]": (ap - ref) / 1e3,
                           "vs referencia [%]": 100 * (ap - ref) / ref if ref else np.nan,
                           "ciclos": ga.ciclos.sum(),
                           "USD/MWh desc.": ap / max(ga.mwh_descargados.sum(), 1e-9),
                           "USD/MWh almac.": ap / max(ga.mwh_almacenados.sum(), 1e-9),
                           "% días sin operar": 100 * (ga.mwh_descargados < 1).mean()})
    return pd.DataFrame(salida)


def mae_por_anio(df, col, factor=1.0):
    """MAE del precio de decisión contra el real en los días completos, por año."""
    x = df[df.dia_completo]
    return (factor * (x[col] - x.cmg_real).abs()).groupby(x.dia.dt.year).mean().to_dict()


def imprimir(tabla, titulo, nota=""):
    print("\n" + "=" * 110)
    print(titulo)
    if nota:
        print(nota)
    print("=" * 110)
    for anio, g in tabla.groupby("año"):
        print(f"--- {anio} ---")
        print(g.drop(columns="año").round(2).to_string(index=False))
        print()


def cargar_modulo(nombre, carpeta):
    """Importa otro script de la misma carpeta (p. ej. backtesting_sin_bandas como motor)."""
    spec = importlib.util.spec_from_file_location(nombre, Path(carpeta) / f"{nombre}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def validar_contra_usuario(optimizar_usuario, a, datos):
    if optimizar_usuario is None:
        print("  (sin pulp: no se compara contra optimizar_dia)")
        return
    barra = next(iter(datos))
    dias, _, por_dia = datos[barra]
    difs = []
    for dia in dias[:: max(len(dias) // 6, 1)][:6]:
        x = por_dia[dia]
        p, s = np.clip(x.cmg_real.to_numpy(float), 0, None), x.pv_mw.to_numpy(float)
        e0 = ENERGIA_INICIAL_FRACCION * a.energia_max_mwh
        try:
            _, ing_u = optimizar_usuario(list(p), list(s), a, e0)
            c, d = optimizar(p, s, a, e0)
        except Exception:
            continue
        difs.append(abs(liquidar(c, d, s, p, e0, a)["ingreso"] - ing_u))
    if difs:
        estado = "OK" if max(difs) < 1.0 else "REVISAR"
        print(f"  Comparación con optimizar_dia en {len(difs)} días: diferencia máxima {max(difs):.3f} USD -> {estado}")


def avisar_si_cambio_cierre(p, a):
    """Si ParametrosActivo cambió después de calibrar, se avisa (no se cambia nada)."""
    if abs(p.get("cierre_mwh", cierre_mwh(a)) - cierre_mwh(a)) > 1e-6:
        print(f"  OJO: el json se calibró con cierre {p['cierre_mwh']} MWh y ParametrosActivo dice "
              f"{cierre_mwh(a)} MWh. Se usa el de ParametrosActivo; conviene recalibrar.")
    p["cierre_mwh"], p["cierre"] = cierre_mwh(a), cierre_mwh(a) / a.energia_max_mwh


# ---------------------------------------------------------------- reporte

def tabla_casos(g, casos):
    t = g[g.valido].groupby("caso").agg(dias=("dia", "nunique"), ingreso=("ingreso", "sum"), aporte=("aporte", "sum"),
                                        mwh_desc=("mwh_descargados", "sum"), mwh_alm=("mwh_almacenados", "sum"),
                                        ciclos=("ciclos", "sum"))
    techo_d = g[g.caso == "techo"].set_index(["barra", "dia"]).aporte
    t["pct_techo"] = [100 * t.loc[c, "aporte"] / techo_d.reindex(
        pd.MultiIndex.from_frame(g[(g.caso == c) & g.valido][["barra", "dia"]])).sum() for c in t.index]
    t = t.loc[[c for c in casos if c in t.index]]
    return pd.DataFrame({
        "días": t.dias,
        "ingreso [MUSD]": (t.ingreso / 1e6).round(3),
        "aporte batería [kUSD]": (t.aporte / 1e3).round(1),
        "% del techo": t.pct_techo.round(1),
        "MWh descargados": t.mwh_desc.round(0),
        "ciclos": t.ciclos.round(1),
        "USD/MWh desc.": (t.aporte / t.mwh_desc.replace(0, np.nan)).round(1),
        "USD/MWh almac.": (t.aporte / t.mwh_alm.replace(0, np.nan)).round(1),
    })


def reporte(diario, p, propuesta=PROPUESTA, version=VERSION):
    principales = [propuesta if c == PROPUESTA else c for c in CASOS_PRINCIPALES]
    print("\n" + "=" * 110)
    print(f"RESULTADOS DEL BACKTESTING · VERSIÓN {version.replace('_', ' ').upper()}")
    print(f"Cierre diario: {p['cierre_mwh']:.2f} MWh ({p['cierre']:.0%}, regla del equipo) · "
          + (f"lambda {p['lambda']}" if p.get("lambda") else "función objetivo de optimizar_dia, sin términos agregados"))
    print("=" * 110)
    diario = diario.copy()
    diario["anio"] = pd.to_datetime(diario.dia).dt.year
    princ = diario[diario.caso.isin(principales)]
    validos = princ.pivot_table(index=["barra", "dia"], columns="caso", values="valido", aggfunc="first")
    comunes = validos[validos.all(axis=1)].index
    d = princ.set_index(["barra", "dia"]).loc[lambda t: t.index.isin(comunes)].reset_index()
    print(f"Días comparables (todos los casos con información): {len(comunes)} barra-día de {validos.shape[0]}.\n")
    for anio, ga in d.groupby("anio"):
        for barra, gb in list(ga.groupby("barra")) + [("TOTAL", ga)]:
            print(f"--- {anio} | {barra} ---")
            print(tabla_casos(gb, principales).to_string())
            print()
    d["mes"] = pd.to_datetime(d.dia).dt.strftime("%Y-%m")
    m = d.groupby(["mes", "caso"]).aporte.sum().unstack()
    pct = (100 * m.div(m["techo"], axis=0)).round(1)
    print("--- % del techo por mes (los dos nodos) ---")
    print(pct[[c for c in ["base1", "costo_incurrido", "base2", propuesta, "persistencia_corte"] if c in pct]].to_string())
    imp = diario[diario.cierre_imposible].groupby("caso").size()
    if len(imp):
        print("\nDías en que el cierre al 50 % fue imposible de cumplir (la batería no operó; fuera de las comparaciones):")
        print(imp.to_string())
    sin_info = diario[~diario.valido & ~diario.cierre_imposible & diario.caso.isin(principales)].groupby("caso").size()
    if len(sin_info):
        print("\nDías sin información para decidir (la batería no operó):")
        print(sin_info.to_string())




# ---------------------------------------------------------------- principal

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--evaluar-2025", action="store_true")
    args = ap.parse_args()
    CARPETA_RES.mkdir(parents=True, exist_ok=True)

    print("Preparando")
    a, optimizar_usuario = cargar_modelo_usuario()
    print(f"  Activo: {a.energia_max_mwh} MWh, {a.potencia_max_mw} MW, eficiencias {a.eficiencia_carga} / "
          f"{a.eficiencia_descarga}, inyección máx. {a.inyeccion_max_mw} MW, cierre {a.energia_final_min_mwh} MWh")
    df = cargar_entrada(RUTA_INPUT)
    validar_contra_usuario(optimizar_usuario, a, dias_por_barra(df[df.dia.dt.year == 2024]))

    p = {"lambda": 0.0, "costo_ciclo": 0.0, "cierre": cierre_mwh(a) / a.energia_max_mwh, "cierre_mwh": cierre_mwh(a)}
    (CARPETA_RES / "parametros_elegidos.json").write_text(json.dumps(p, indent=2))

    anios = [2024, 2025] if args.evaluar_2025 else [2024]
    datos = dias_por_barra(df[df.dia.dt.year.isin(anios)])
    casos = definir_casos()
    print(f"\nSimulando {len(casos)} casos en {anios}")
    diarios, horarios = [], []
    for nombre, caso in casos.items():
        t0 = time.time()
        dd, hh = simular_caso(nombre, caso, datos, a)
        diarios.append(dd)
        horarios.append(hh)
        print(f"  {nombre:<24} {len(dd):>5} barra-día   {time.time() - t0:5.0f} s")
    diario = pd.concat(diarios, ignore_index=True)
    diario.to_parquet(CARPETA_RES / "backtesting_diario.parquet", index=False)
    pd.concat(horarios, ignore_index=True).to_parquet(CARPETA_RES / "backtesting_horario.parquet", index=False)
    reporte(diario, p)
    print(f"\nGuardado en {CARPETA_RES.relative_to(CARPETA.parents[1])}/")


if __name__ == "__main__":
    main()
