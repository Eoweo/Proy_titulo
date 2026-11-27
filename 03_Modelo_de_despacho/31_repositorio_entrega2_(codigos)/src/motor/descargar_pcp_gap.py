"""Descarga y extrae el PCP (costo marginal programado del Programa Diario del
Coordinador) para todos los días que faltan en el consolidado, en Crucero 220
y Cardones 220.

Tramos que baja por defecto (día programado, hora de Chile):
    2024-01-01 a 2024-05-31   (152 días, antes de que el consolidado tenga PCP)
    2025-05-28 a 2025-12-31   (218 días, después de que el consolidado deja de tenerlo)
    2024-10-01                (1 día de control, para comparar con la columna pcp del consolidado)
    2023-12-31 y 2025-05-27   (programas del día anterior a cada tramo, para la versión de las 12:00)
Con --ene-may-2025 agrega 2025-01-01 a 2025-05-27 (147 días).
Con --todo-2024-2025 baja los dos años completos (731 días), para usar una sola
fuente de PCP en toda la Base 2. Los días ya bajados no se repiten.

Cómo funciona, para cada día:
  1. Baja PLEXOSAAAAMMDD.zip desde
     https://www.coordinador.cl/wp-content/uploads/AAAA/MM/PLEXOSAAAAMMDD.zip
     (AAAA/MM es el mes en que se subió el archivo, el día anterior al programado;
     prueba ese mes y, si no está, el mes del día).
  2. Abre RESAAAAMMDD.zip -> "Model ... Solution.zip" -> XML + t_data_0.BIN y saca el
     precio de las barras (no necesita PLEXOS ni Access).
  3. Agrega las filas a pcp_gap_crudo.csv y borra el zip (salvo --conservar-zip).
Si se corta, se vuelve a correr y sigue donde quedó.

Al final escribe:
  pcp_gap_crudo.csv     todo el horizonte de cada programa (día D y días siguientes)
  pcp_gap_dia_D.csv     solo las horas del día programado, una fila por barra y hora
  pcp_gap_resumen.csv   días obtenidos por mes y barra, y hora de la corrida
  faltantes.csv         días que no se pudieron bajar o leer (si hay)

Notas para usar el resultado:
  - fecha_hora_local está en hora de Chile, y cada valor es la hora que empieza ahí
    (00:00 = de 00:00 a 01:00). Hay que pasarla a UTC para cruzarla con el consolidado.
  - El programa trae precios levemente negativos en algunas horas de sol; se dejan
    tal cual y se cortan en 0 en el backtesting.
  - inicio_corrida es la hora (Chile) en que partió la corrida de PLEXOS, sacada del log.

Uso (Python 3.10+ con pandas, numpy y certifi), desde la raíz del repositorio;
por defecto escribe en datos_origen/pcp_gap/:
    py src/motor/descargar_pcp_gap.py
    py src/motor/descargar_pcp_gap.py --ene-may-2025
    py src/motor/descargar_pcp_gap.py --todo-2024-2025
    py src/motor/descargar_pcp_gap.py --carpeta D:/pcp --conservar-zip
"""
import argparse
import io
import re
import ssl
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

BARRAS = ["Crucero220", "Cardones220"]
TRAMOS = [("2024-01-01", "2024-05-31"), ("2025-05-28", "2025-12-31"), ("2024-10-01", "2024-10-01"),
          # programas del día anterior al inicio de cada tramo: su horizonte 1 es la
          # versión vigente a las 12:00 para el primer día del tramo
          ("2023-12-31", "2023-12-31"), ("2025-05-27", "2025-05-27")]
TRAMO_ENE_MAY_2025 = ("2025-01-01", "2025-05-27")
BASE = "https://www.coordinador.cl/wp-content/uploads"
NS = "{http://tempuri.org/SolutionDataset.xsd}"
TABLAS = {"t_class", "t_collection", "t_property", "t_membership", "t_object",
          "t_key", "t_key_index", "t_period_0"}


# ---------------------------------------------------------------- descarga

def _contexto_ssl():
    """Usa los certificados de certifi si está instalado (soluciona
    CERTIFICATE_VERIFY_FAILED en el Python de python.org para Mac)."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


CONTEXTO_SSL = _contexto_ssl()


def urls_del_dia(dia):
    nombre = f"PLEXOS{dia:%Y%m%d}.zip"
    anterior = dia - pd.Timedelta(days=1)
    meses = [anterior, dia] if anterior.month != dia.month else [dia]
    return nombre, [f"{BASE}/{m:%Y/%m}/{nombre}" for m in meses]


def bajar(url, destino, reintentos=3):
    """Devuelve True si bajó, False si no existe (404). Reintenta cortes de red."""
    parcial = destino.with_name(destino.name + ".parcial")
    for intento in range(1, reintentos + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=180, context=CONTEXTO_SSL) as r, open(parcial, "wb") as f:
                while bloque := r.read(1 << 20):
                    f.write(bloque)
            parcial.replace(destino)
            return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            print(f"    intento {intento}: HTTP {e.code}")
        except Exception as e:
            print(f"    intento {intento}: {e}")
        time.sleep(10 * intento)
    return False


# ---------------------------------------------------------------- extracción

def _tablas(xml_bytes):
    filas = {t: [] for t in TABLAS}
    for _, el in ET.iterparse(io.BytesIO(xml_bytes)):
        tag = el.tag.replace(NS, "")
        if tag in TABLAS:
            filas[tag].append({c.tag.replace(NS, ""): c.text for c in el})
            el.clear()
    return {k: pd.DataFrame(v) for k, v in filas.items()}


def _hora_corrida(log):
    m = re.search(r"Started Model .* at (\d{2}/\d{2}/\d{4}) (\d{1,2}:\d{2}:\d{2}) ([ap])\. ?m\.", log)
    if not m:
        return pd.NaT
    t = pd.to_datetime(f"{m.group(1)} {m.group(2)}", format="%d/%m/%Y %H:%M:%S")
    if m.group(3) == "p" and t.hour < 12:
        t += pd.Timedelta(hours=12)
    if m.group(3) == "a" and t.hour == 12:
        t -= pd.Timedelta(hours=12)
    return t


def _abrir_solucion(ruta_zip):
    """Busca la solución PLEXOS aunque venga en PLEXOS*.zip o directo en RES*.zip."""
    def buscar(z):
        nombres = z.namelist()
        sol = next((n for n in nombres if n.endswith("Solution.zip")), None)
        if sol:
            return zipfile.ZipFile(io.BytesIO(z.read(sol)))
        res = next((n for n in nombres if Path(n).name.upper().startswith("RES") and n.endswith(".zip")), None)
        if res:
            return buscar(zipfile.ZipFile(io.BytesIO(z.read(res))))
        raise ValueError("no se encontró RES*.zip ni Solution.zip dentro del archivo")
    return buscar(zipfile.ZipFile(ruta_zip))


def extraer_dia(ruta_zip, barras=BARRAS):
    with _abrir_solucion(ruta_zip) as z:
        nombres = z.namelist()
        xml = z.read(next(n for n in nombres if n.endswith(".xml") and "Solution" in n))
        datos = np.frombuffer(z.read("t_data_0.BIN"), dtype="<f8")
        nlog = next((n for n in nombres if n.endswith("Log.txt")), None)
        log = z.read(nlog).decode("latin-1") if nlog else ""

    t = _tablas(xml)
    clase = t["t_class"].set_index("name")["class_id"]
    col = t["t_collection"]
    id_col = col[(col.parent_class_id == clase["System"]) & (col.child_class_id == clase["Node"])].collection_id.iloc[0]
    prop = t["t_property"]
    id_precio = prop[(prop.collection_id == id_col) & (prop.name == "Price")].property_id.iloc[0]

    objetos = t["t_object"].set_index("object_id")["name"]
    mem = t["t_membership"]
    mem = mem[mem.collection_id == id_col].copy()
    mem["barra"] = mem.child_object_id.map(objetos)
    mem = mem[mem.barra.isin(barras)]
    if mem.empty:
        raise ValueError(f"no aparecen las barras {barras} en el programa")

    claves = t["t_key"]
    claves = claves[(claves.property_id == id_precio) & claves.membership_id.isin(mem.membership_id)
                    & (claves.period_type_id == "0") & (claves.phase_id == "3")]
    indice = t["t_key_index"].set_index("key_id")
    per = t["t_period_0"].assign(interval_id=lambda d: d.interval_id.astype(int)).sort_values("interval_id")
    fechas = pd.to_datetime(per["datetime"], format="%d/%m/%Y %H:%M:%S").to_numpy()
    barra_de = mem.set_index("membership_id")["barra"]

    filas = []
    for _, k in claves.iterrows():
        i = indice.loc[k.key_id]
        pos, n, off = int(i.position) // 8, int(i.length), int(i.period_offset)
        for j, v in enumerate(datos[pos:pos + n]):
            filas.append((barra_de[k.membership_id], fechas[off + j], float(v)))

    out = pd.DataFrame(filas, columns=["barra", "fecha_hora_local", "cmg_programado"])
    dia = pd.Timestamp(out.fecha_hora_local.min()).normalize()
    out["dia_programa"] = dia.date()
    out["dia_horizonte"] = (out.fecha_hora_local.dt.normalize() - dia).dt.days
    out["inicio_corrida"] = _hora_corrida(log)
    out["archivo"] = Path(ruta_zip).name
    return out


# ---------------------------------------------------------------- principal

def dias_a_procesar(con_ene_may_2025, todo=False):
    if todo:
        return pd.date_range("2024-01-01", "2025-12-31", freq="D")
    tramos = TRAMOS + ([TRAMO_ENE_MAY_2025] if con_ene_may_2025 else [])
    dias = pd.DatetimeIndex([])
    for a, b in tramos:
        dias = dias.union(pd.date_range(a, b, freq="D"))
    return dias


def resumir(carpeta, crudo):
    d = pd.read_csv(crudo, parse_dates=["fecha_hora_local", "inicio_corrida"])
    d = d.drop_duplicates(["barra", "fecha_hora_local", "archivo"])
    dia_d = d[d.dia_horizonte == 0].drop(columns="dia_horizonte").sort_values(["barra", "fecha_hora_local"])
    dia_d.to_csv(carpeta / "pcp_gap_dia_D.csv", index=False)

    dia_d["mes"] = dia_d.fecha_hora_local.dt.to_period("M").astype(str)
    resumen = dia_d.groupby(["barra", "mes"]).agg(
        dias=("dia_programa", "nunique"), horas=("cmg_programado", "size"),
        cmg_medio=("cmg_programado", "mean"),
        corrida_mas_temprana=("inicio_corrida", lambda s: s.dt.time.min()),
        corrida_mas_tardia=("inicio_corrida", lambda s: s.dt.time.max()),
    ).round(2)
    resumen.to_csv(carpeta / "pcp_gap_resumen.csv")
    print("\nDías obtenidos por mes:")
    print(resumen[["dias", "horas", "cmg_medio"]].to_string())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--carpeta", default="datos_origen/pcp_gap", help="carpeta de trabajo (por defecto ./pcp_gap)")
    p.add_argument("--ene-may-2025", action="store_true", help="agrega 2025-01-01 a 2025-05-27")
    p.add_argument("--todo-2024-2025", action="store_true", help="baja los dos años completos")
    p.add_argument("--conservar-zip", action="store_true", help="no borrar los zip después de extraer")
    a = p.parse_args()

    carpeta = Path(a.carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    crudo = carpeta / "pcp_gap_crudo.csv"
    hechos = set(pd.read_csv(crudo, usecols=["archivo"]).archivo) if crudo.exists() else set()

    dias = dias_a_procesar(a.ene_may_2025, a.todo_2024_2025)
    print(f"{len(dias)} dias a procesar, {len(hechos)} ya listos de una corrida anterior")
    faltantes = []
    for n, dia in enumerate(dias, 1):
        nombre, urls = urls_del_dia(dia)
        if nombre in hechos:
            continue
        destino = carpeta / nombre
        if not destino.exists() and not any(bajar(u, destino) for u in urls):
            print(f"[{n}/{len(dias)}] NO ENCONTRADO {nombre}")
            faltantes.append((nombre, "no se pudo bajar"))
            continue
        try:
            df = extraer_dia(destino)
            df.to_csv(crudo, mode="a", index=False, header=not crudo.exists())
            print(f"[{n}/{len(dias)}] ok {nombre}")
            if not a.conservar_zip:
                destino.unlink()
        except Exception as e:
            print(f"[{n}/{len(dias)}] ERROR al leer {nombre}: {e}")
            faltantes.append((nombre, f"error al leer: {e}"))

    if faltantes:
        pd.DataFrame(faltantes, columns=["archivo", "motivo"]).to_csv(carpeta / "faltantes.csv", index=False)
        print(f"\n{len(faltantes)} dias con problemas, ver {carpeta / 'faltantes.csv'}")
    if crudo.exists():
        resumir(carpeta, crudo)
    print("\nListo.")


if __name__ == "__main__":
    main()
