"""Paso 23. Recorta de las entregas de la contraparte lo que necesitan la corrida de 2026
y el sistema de flags: Crucero 220 y Cardones 220, desde noviembre de 2023.

Lee (sin modificar):
    datos_origen/02_datos/entrega 25:09/consolidado_nodo_hora.parquet        (83 columnas, hasta 15-sep-2026)
    datos_origen/02_datos/entrega 25:09/historial_proyecciones_h1.parquet    (motor reconstruido, sep-2025 a sep-2026)
    datos_origen/02_datos/entrega 25:09/proyeccion_servida.parquet           (lo publicado, jul a sep 2026)
    datos_origen/02_datos/datos adicionales 20:10/pcp_asof_historico.parquet (PCP as-of, jun-2024 a oct-2026)
Escribe en datos/.

Uso (desde la raíz del repositorio):  python src/cierre/paso_23_extraer_insumos.py
"""
from pathlib import Path
import pyarrow.parquet as pq
import pyarrow.dataset as ds
import pyarrow.compute as pc
import pyarrow as pa
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
SAL = RAIZ / "datos"
BARRAS = ["CRUCERO_______220", "CARDONES______220"]
COLS = ["barra", "fecha_hora", "cmg_usd_mwh", "cmg_sistema_mediana", "spread_vs_sistema", "demanda_zona_mw",
        "gen_solar_mw", "gen_eolica_mw", "gen_hidro_pasada_mw", "gen_hidro_embalse_mw", "energia_embalsada_gwh",
        "precio_diesel", "ghi_wm2", "viento_ms", "indisp_mw_sistema", "indisp_mw_nodo", "n_mantenim", "pcp",
        "dem_prog_nodo_mw", "ev_desconex_nodo", "ev_interv_nodo", "ev_mant_nodo", "ev_desconex_sistema",
        "proy_cmg_h1", "proy_p10_h1", "proy_p90_h1", "proy_pcp_asof_h1", "proy_regimen",
        "hidro_indice_estres", "hidro_escenario"]


def consolidado():
    ruta = RAIZ / "datos_origen" / "02_datos" / "entrega 25:09" / "consolidado_nodo_hora.parquet"
    pf = pq.ParquetFile(ruta)
    partes = []
    for i in range(pf.num_row_groups):
        t = pf.read_row_group(i, columns=COLS)
        b = t["barra"].cast(pa.string())
        t = t.filter(pc.is_in(b, value_set=pa.array(BARRAS)))
        if t.num_rows:
            t = t.set_column(t.schema.get_field_index("barra"), "barra", t["barra"].cast(pa.string()))
            partes.append(t)
    d = pa.concat_tables(partes).to_pandas()
    d["fecha_hora"] = pd.to_datetime(d["fecha_hora"], utc=True)
    d = d[d.fecha_hora >= "2023-11-01"].sort_values(["barra", "fecha_hora"]).reset_index(drop=True)
    d.to_parquet(SAL / "consolidado_2nodos.parquet", index=False)
    print("consolidado:", d.shape, d.fecha_hora.min(), d.fecha_hora.max())


def simple(origen, destino, col_barra="barra", valores=BARRAS):
    pf = pq.ParquetFile(origen)
    print(destino, "esquema:", [f"{f.name}:{f.type}" for f in pf.schema_arrow][:30])
    partes = []
    for i in range(pf.num_row_groups):
        t = pf.read_row_group(i)
        b = t[col_barra].cast(pa.string())
        t = t.filter(pc.is_in(b, value_set=pa.array(valores)))
        if t.num_rows:
            partes.append(t.set_column(t.schema.get_field_index(col_barra), col_barra, t[col_barra].cast(pa.string())))
    d = pa.concat_tables(partes).to_pandas() if partes else pd.DataFrame()
    d.to_parquet(SAL / destino, index=False)
    print(destino, d.shape)
    return d


if __name__ == "__main__":
    SAL.mkdir(parents=True, exist_ok=True)
    simple(RAIZ / "datos_origen" / "02_datos" / "entrega 25:09" / "historial_proyecciones_h1.parquet", "historial_h1_2nodos.parquet")
    simple(RAIZ / "datos_origen" / "02_datos" / "entrega 25:09" / "proyeccion_servida.parquet", "proyeccion_servida_2nodos.parquet")
    # en el paquete del PCP la barra se llama como en el programa del Coordinador
    simple(RAIZ / "datos_origen" / "02_datos" / "datos adicionales 20:10" / "pcp_asof_historico.parquet", "pcp_asof_2nodos.parquet",
           col_barra="barra_pcp", valores=["Crucero220", "Cardones220"])
    consolidado()
