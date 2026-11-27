"""Arma la serie de PCP para la Base 2, 2024-2025, Crucero 220 y Cardones 220.

Qué versión del programa se usa
-------------------------------
La decisión del día D se toma a las 12:00 del día D-1 (sección 7.2 de las bases).
A esa hora, el programa del propio día D todavía no existe: el Coordinador lo corre
en la tarde del día anterior (mediana 14:26 en los 370 días bajados). Lo vigente a
las 12:00 es el programa corrido el día D-2, cuyo "día siguiente" (horizonte 1) es D.

El diagnóstico (diagnostico_pcp.py) mostró que la columna `pcp` del consolidado es
justamente esa versión: difiere 0,25 USD/MWh en promedio del horizonte 1 del
programa del día anterior, y 9,5 USD/MWh del programa del propio día.

Por eso:
  pcp_asof   versión vigente a las 12:00 del día anterior (la de la Base 2)
             - jun-2024 a may-2025: columna pcp del consolidado
             - huecos: horizonte 1 del programa PLEXOS del día anterior (pcp_gap_crudo.csv)
  pcp_dia    programa del propio día D (horizonte 0), corrido la tarde anterior.
             Solo existe en los días bajados; sirve como sensibilidad.

Las horas: el consolidado etiqueta cada hora por su INICIO (el diagnóstico calzó
programa, consolidado y precio real sin desfase). PLEXOS también usa el inicio, en
hora de Chile. La serie queda con `fecha_hora` = inicio de la hora en UTC, igual
que el consolidado.

Estructura esperada (desde la raíz del repositorio):
    datos_origen/consolidado_nodo_hora.parquet
    datos_origen/pcp_gap/pcp_gap_crudo.csv   (de descargar_pcp_gap.py)
    src/motor/unir_pcp.py                    <- este archivo

Uso (desde la raíz del repositorio):
    python src/motor/unir_pcp.py

Salida: datos_origen/pcp_gap/pcp_crucero_cardones_2024_2025.csv con
    barra, fecha_hora (UTC, inicio de la hora), inicio_local, pcp_asof, fuente_asof,
    pcp_dia, inicio_corrida_dia, hora_dudosa
hora_dudosa = True en las horas de PLEXOS que caen en días de cambio de horario:
PLEXOS trae 24 horas también los días de 23 o 25, así que no tienen una conversión
única a UTC. Dejarlas fuera de la Base 2.
"""
from pathlib import Path

import pandas as pd

CARPETA = Path(__file__).resolve().parent
RUTA_CONSOLIDADO = CARPETA.parents[1] / "datos_origen" / "consolidado_nodo_hora.parquet"
RUTA_CRUDO = CARPETA.parents[1] / "datos_origen" / "pcp_gap" / "pcp_gap_crudo.csv"
RUTA_SALIDA = CARPETA.parents[1] / "datos_origen" / "pcp_gap" / "pcp_crucero_cardones_2024_2025.csv"

NOMBRES = {"Crucero220": "CRUCERO_______220", "Cardones220": "CARDONES______220"}
ZONA = "America/Santiago"
INICIO, FIN = "2024-01-01", "2026-01-01"  # en hora de Chile
TOLERANCIA_USD = 1.0  # diferencia media aceptada entre consolidado y PLEXOS en los días de control


def leer_consolidado():
    d = pd.read_parquet(RUTA_CONSOLIDADO, columns=["barra", "fecha_hora", "pcp"],
                        filters=[("barra", "in", list(NOMBRES.values()))])
    f = pd.to_datetime(d.fecha_hora)
    d["fecha_hora"] = f.dt.tz_localize("UTC") if f.dt.tz is None else f.dt.tz_convert("UTC")
    return d[d.pcp.notna()][["barra", "fecha_hora", "pcp"]]


def dias_con_cambio_de_horario(fechas_locales):
    dias = pd.DatetimeIndex(fechas_locales).normalize().unique()
    ini = dias.tz_localize(ZONA, nonexistent="shift_forward", ambiguous=True)
    fin = (dias + pd.Timedelta(days=1)).tz_localize(ZONA, nonexistent="shift_forward", ambiguous=True)
    horas = (fin.tz_convert("UTC") - ini.tz_convert("UTC")).total_seconds() / 3600
    return set(dias[horas != 24].date)


def leer_plexos(horizonte):
    """Toma un horizonte de todos los programas bajados, con hora de inicio en UTC."""
    c = pd.read_csv(RUTA_CRUDO, parse_dates=["fecha_hora_local", "inicio_corrida"])
    c = c[c.dia_horizonte == horizonte].copy()
    c["barra"] = c.barra.map(NOMBRES)
    c = c.drop_duplicates(["barra", "fecha_hora_local"])
    c["hora_dudosa"] = c.fecha_hora_local.dt.date.isin(dias_con_cambio_de_horario(c.fecha_hora_local))
    local = c.fecha_hora_local.dt.tz_localize(ZONA, nonexistent="NaT", ambiguous="NaT")
    c["fecha_hora"] = local.dt.tz_convert("UTC")
    return c[c.fecha_hora.notna()][["barra", "fecha_hora", "cmg_programado", "inicio_corrida", "hora_dudosa"]]


def control(cons, asof_plexos):
    """Compara consolidado y horizonte 1 de PLEXOS en los días que están en las dos fuentes."""
    m = cons.merge(asof_plexos, on=["barra", "fecha_hora"], how="inner")
    if m.empty:
        print("Sin días en común entre el consolidado y la versión de las 12:00 bajada; no hay control.")
        return
    m["dia"] = m.fecha_hora.dt.tz_convert(ZONA).dt.strftime("%Y-%m-%d")
    m["dif"] = (m.pcp - m.cmg_programado).abs()
    t = m.groupby(["dia", "barra"]).agg(horas=("dif", "size"), dif_media=("dif", "mean"), dif_max=("dif", "max"))
    print("Control: consolidado vs horizonte 1 del programa del día anterior (bajado)")
    print(t.round(3).to_string())
    if m.dif.mean() > TOLERANCIA_USD:
        raise SystemExit(f"\nLa diferencia media ({m.dif.mean():.2f}) supera {TOLERANCIA_USD} USD/MWh. "
                         "No se escribe la serie unida: revisar antes de seguir.")
    print(f"OK: diferencia media {m.dif.mean():.3f} USD/MWh, son la misma versión.\n")


def main():
    cons = leer_consolidado()
    asof_px = leer_plexos(horizonte=1)
    dia_px = leer_plexos(horizonte=0)
    control(cons, asof_px)

    # pcp_asof: consolidado donde existe, PLEXOS horizonte 1 en el resto
    a = cons.rename(columns={"pcp": "pcp_asof"}).assign(fuente_asof="consolidado", hora_dudosa=False)
    b = (asof_px.rename(columns={"cmg_programado": "pcp_asof"})
         .assign(fuente_asof="plexos_horizonte_1")[["barra", "fecha_hora", "pcp_asof", "fuente_asof", "hora_dudosa"]])
    b = b.merge(a[["barra", "fecha_hora"]], on=["barra", "fecha_hora"], how="left", indicator=True)
    b = b[b._merge == "left_only"].drop(columns="_merge")
    asof = pd.concat([a, b], ignore_index=True)

    # pcp_dia: programa del propio día, solo donde se bajó
    d = dia_px.rename(columns={"cmg_programado": "pcp_dia", "inicio_corrida": "inicio_corrida_dia",
                               "hora_dudosa": "dudosa_dia"})
    todo = asof.merge(d, on=["barra", "fecha_hora"], how="outer")
    todo["hora_dudosa"] = todo.hora_dudosa.fillna(False).astype(bool) | todo.dudosa_dia.fillna(False).astype(bool)
    todo["inicio_local"] = todo.fecha_hora.dt.tz_convert(ZONA)
    todo = todo[(todo.inicio_local >= pd.Timestamp(INICIO, tz=ZONA)) & (todo.inicio_local < pd.Timestamp(FIN, tz=ZONA))]
    todo = todo.sort_values(["barra", "fecha_hora"])[
        ["barra", "fecha_hora", "inicio_local", "pcp_asof", "fuente_asof", "pcp_dia", "inicio_corrida_dia", "hora_dudosa"]]
    todo.to_csv(RUTA_SALIDA, index=False)

    todo["mes"] = todo.inicio_local.dt.strftime("%Y-%m")
    todo["dia"] = todo.inicio_local.dt.date
    res = pd.DataFrame({
        "dias_asof": todo[todo.pcp_asof.notna()].groupby(["mes", "barra"]).dia.nunique(),
        "dias_pcp_dia": todo[todo.pcp_dia.notna()].groupby(["mes", "barra"]).dia.nunique(),
    }).fillna(0).astype(int).unstack("barra")
    fuente = todo[todo.pcp_asof.notna()].groupby("mes").fuente_asof.agg(lambda s: "+".join(sorted(s.unique())))
    print("Días con PCP por mes (hora de Chile):")
    print(res.assign(fuente_asof=fuente).to_string())
    print(f"\nHoras dudosas por cambio de horario: {int(todo.hora_dudosa.sum())}")
    print(f"Guardado: {RUTA_SALIDA.relative_to(CARPETA.parents[1])}")


if __name__ == "__main__":
    main()
