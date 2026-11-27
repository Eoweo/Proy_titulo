"""Diagnóstico rápido: ¿qué versión del programa guarda la columna `pcp` del consolidado?

Baja solo 9 programas diarios (del 26-sep al 4-oct de 2024, unos 230 MB que se
borran al terminar) y compara, para los días 27-sep al 4-oct, cuatro series:

    consolidado  la columna pcp del consolidado
    pcp_D        el programa del propio día D (horizonte 0), corrido la tarde del día anterior
    asof_12      el programa del día D-1, horizonte 1: lo vigente a las 12:00 del día anterior
    real         cmg_usd_mwh del consolidado

Cómo leer el resultado:
  - Si consolidado ≈ pcp_D  -> el consolidado guarda el programa del día anterior.
  - Si consolidado ≈ asof_12 -> guarda la versión vigente al corte de las 12:00.
  - Si no se parece a ninguno y está MÁS CERCA DEL REAL que pcp_D, probablemente
    incorpora correcciones posteriores (PID / reprogramaciones): información que no
    existía al decidir, así que no sirve para la Base 2.
  - La diferencia por hora del día ayuda: correcciones intradiarias deberían pesar
    más en las horas de la tarde y noche del día D.

Necesita descargar_pcp_gap.py, en esta misma carpeta, y datos_origen/consolidado_nodo_hora.parquet.
Uso (desde la raíz del repositorio):
    python src/motor/diagnostico_pcp.py
"""
import shutil
from pathlib import Path

import pandas as pd

from descargar_pcp_gap import bajar, extraer_dia, urls_del_dia

CARPETA = Path(__file__).resolve().parent
RUTA_CONSOLIDADO = CARPETA.parents[1] / "datos_origen" / "consolidado_nodo_hora.parquet"
TEMP = CARPETA.parents[1] / "datos_origen" / "pcp_diagnostico_tmp"
ZONA = "America/Santiago"
NOMBRES = {"Crucero220": "CRUCERO_______220", "Cardones220": "CARDONES______220"}
DIAS_OBJETIVO = pd.date_range("2024-09-27", "2024-10-04", freq="D")


def bajar_programas():
    TEMP.mkdir(exist_ok=True)
    partes = []
    for dia in pd.date_range(DIAS_OBJETIVO[0] - pd.Timedelta(days=1), DIAS_OBJETIVO[-1], freq="D"):
        nombre, urls = urls_del_dia(dia)
        destino = TEMP / nombre
        if not destino.exists() and not any(bajar(u, destino) for u in urls):
            print("  no se pudo bajar", nombre)
            continue
        partes.append(extraer_dia(destino))
        print("  ok", nombre)
    return pd.concat(partes, ignore_index=True)


def serie_plexos(prog, horizonte):
    """Toma el horizonte pedido de cada programa y lo deja con hora de inicio en UTC."""
    p = prog[prog.dia_horizonte == horizonte].copy()
    p["barra"] = p.barra.map(NOMBRES)
    local = pd.to_datetime(p.fecha_hora_local).dt.tz_localize(ZONA, nonexistent="NaT", ambiguous="NaT")
    p["inicio_utc"] = local.dt.tz_convert("UTC")
    p["dia"] = local.dt.strftime("%Y-%m-%d")
    return p[["barra", "inicio_utc", "dia", "cmg_programado"]]


def leer_consolidado():
    d = pd.read_parquet(RUTA_CONSOLIDADO, columns=["barra", "fecha_hora", "pcp", "cmg_usd_mwh"],
                        filters=[("barra", "in", list(NOMBRES.values()))])
    f = pd.to_datetime(d.fecha_hora)
    d["fecha_hora"] = f.dt.tz_localize("UTC") if f.dt.tz is None else f.dt.tz_convert("UTC")
    return d


def comparar(cons, pcp_d, asof):
    """Une todo con el desfase 0 que dio el día de control y calcula las diferencias."""
    base = pcp_d.rename(columns={"cmg_programado": "pcp_D"})
    base = base.merge(asof.rename(columns={"cmg_programado": "asof_12"})[["barra", "inicio_utc", "asof_12"]],
                      on=["barra", "inicio_utc"], how="left")
    c = cons.rename(columns={"fecha_hora": "inicio_utc", "pcp": "consolidado"})
    base = base.merge(c[["barra", "inicio_utc", "consolidado"]], on=["barra", "inicio_utc"], how="left")
    base = base[base.dia.isin(DIAS_OBJETIVO.strftime("%Y-%m-%d"))]

    # el precio real puede tener otra convención de etiqueta: se busca el desfase que mejor calza
    real = cons[["barra", "fecha_hora", "cmg_usd_mwh"]]
    mejor = None
    for k in (-1, 0, 1):
        r = real.assign(inicio_utc=real.fecha_hora - pd.Timedelta(hours=k))[["barra", "inicio_utc", "cmg_usd_mwh"]]
        m = base.merge(r, on=["barra", "inicio_utc"], how="left")
        err = (m.pcp_D - m.cmg_usd_mwh).abs().mean()
        if mejor is None or err < mejor[1]:
            mejor = (k, err, m)
    k_real, _, base = mejor
    return base.rename(columns={"cmg_usd_mwh": "real"}), k_real


def main():
    print("Bajando 9 programas diarios...")
    prog = bajar_programas()
    pcp_d = serie_plexos(prog, 0)
    asof = serie_plexos(prog, 1)
    cons = leer_consolidado()
    m, k_real = comparar(cons, pcp_d, asof)

    print(f"\nDías 2024-09-27 a 2024-10-04, Crucero y Cardones ({len(m)} horas).")
    print(f"El precio real calza mejor con un desfase de {k_real:+d} h en su etiqueta.\n")

    filas = []
    pares = [("consolidado", "pcp_D"), ("consolidado", "asof_12"), ("pcp_D", "asof_12"),
             ("consolidado", "real"), ("pcp_D", "real"), ("asof_12", "real")]
    for a, b in pares:
        x = m[[a, b]].dropna()
        filas.append({"comparación": f"{a} vs {b}", "horas": len(x),
                      "dif_media": (x[a] - x[b]).abs().mean(), "dif_max": (x[a] - x[b]).abs().max(),
                      "correlación": x[a].corr(x[b])})
    print(pd.DataFrame(filas).round(3).to_string(index=False))

    m["hora_local"] = m.inicio_utc.dt.tz_convert(ZONA).dt.hour
    m["|cons-pcp_D|"] = (m.consolidado - m.pcp_D).abs()
    m["|cons-asof|"] = (m.consolidado - m.asof_12).abs()
    print("\nDiferencia media por bloque horario (hora de Chile):")
    bloques = pd.cut(m.hora_local, [-1, 5, 11, 17, 23], labels=["00-05", "06-11", "12-17", "18-23"])
    print(m.groupby(bloques, observed=True)[["|cons-pcp_D|", "|cons-asof|"]].mean().round(2).to_string())

    m.drop(columns=["hora_local"]).to_csv(CARPETA.parents[1] / "datos_origen" / "pcp_gap" / "diagnostico_pcp.csv", index=False)
    shutil.rmtree(TEMP, ignore_errors=True)
    print("\nDetalle hora a hora en pcp_gap/diagnostico_pcp.csv")


if __name__ == "__main__":
    main()
