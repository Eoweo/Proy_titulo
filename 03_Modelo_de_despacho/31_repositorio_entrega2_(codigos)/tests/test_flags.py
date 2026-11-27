"""Pruebas de información al corte y reproducción del modelo congelado.

Ejecutar desde la raíz: python -m pytest tests/test_flags.py
El módulo y todos sus insumos se leen sin modificarse.
"""
from pathlib import Path
import importlib.util
import json
import sys

import numpy as np
import pandas as pd
import pytest

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("flags_bajo_prueba", BASE / "src/cierre/flags_dias_criticos.py")
flags = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = flags
spec.loader.exec_module(flags)


@pytest.fixture(scope="module")
def modelo():
    return json.loads((BASE / "resultados/flags/modelo_flags.json").read_text())


@pytest.fixture(scope="module")
def horario():
    return flags.cargar_horario()


@pytest.fixture(scope="module")
def senales(horario):
    return flags.calcular_senales(horario)


@pytest.mark.parametrize("dia", ["2025-02-25", "2026-06-15"])
def test_sin_fuga_de_informacion(horario, senales, modelo, dia):
    d = pd.Timestamp(dia)
    alterado = horario.copy(deep=True)
    posteriores = (alterado.dia == d) | ((alterado.dia == d - pd.Timedelta(days=1)) & (alterado.hora >= 12))
    assert posteriores.any()
    alterado.loc[posteriores, "cmg_real"] = 1_000_000.0 + np.arange(posteriores.sum())
    nuevo = flags.calcular_senales(alterado)
    original_d = senales[senales.dia == d].sort_values("barra").reset_index(drop=True)
    nuevo_d = nuevo[nuevo.dia == d].sort_values("barra").reset_index(drop=True)
    assert len(original_d) == len(flags.NODOS)
    # Solo la etiqueta ex post y sus componentes pueden cambiar. Se verifican todas
    # las demás columnas, no únicamente las variables seleccionadas por la regresión.
    ex_post = {"real_media", "real_max", "real_spread4", "precio_alto", "spread_extremo", "critico"}
    conocidas = [c for c in original_d.columns if c not in ex_post]
    pd.testing.assert_frame_equal(original_d[conocidas], nuevo_d[conocidas], check_exact=True)
    np.testing.assert_array_equal(flags.probabilidad(original_d, modelo), flags.probabilidad(nuevo_d, modelo))
    assert not original_d.real_media.equals(nuevo_d.real_media), "La perturbación debe afectar el resultado observado"


@pytest.mark.parametrize("curva,esperado", [
    ([25.0] * 24, 0.0),
    ([10.0] * 12 + [50.0] * 12, 40.0),
    ([100.0] * 4 + [0.0] * 20, 0.0),
], ids=["constante", "carga_antes_de_punta", "punta_antes_de_carga_no_aprovechable"])
def test_spread_cronologico_curvas_manuales(curva, esperado):
    assert flags.spread_cronologico(np.array(curva)) == pytest.approx(esperado, abs=1e-12)


def test_aplicar_reproduce_probabilidades_guardadas(modelo):
    s = pd.read_parquet(BASE / "resultados/flags/senales_diarias.parquet")
    a = flags.aplicar(s, modelo)
    guardadas = pd.read_csv(BASE / "resultados/flags/alertas_diarias.csv", parse_dates=["dia"])
    clave = ["barra", "dia"]
    assert not guardadas.duplicated(clave).any()
    assert not a.duplicated(clave).any()
    comparacion = a[clave + ["prob_critico", "nivel"]].merge(
        guardadas[clave + ["prob_critico", "nivel"]], on=clave, how="outer",
        suffixes=("_actual", "_guardada"), indicator=True, validate="one_to_one")
    assert (comparacion._merge == "both").all()
    np.testing.assert_allclose(comparacion.prob_critico_actual, comparacion.prob_critico_guardada,
                               rtol=0, atol=0.001, equal_nan=True)
    assert (comparacion.nivel_actual == comparacion.nivel_guardada).all()


def test_dia_sin_pcp_queda_sin_dato(horario, modelo):
    alterado = horario.copy(deep=True)
    d = pd.Timestamp("2025-06-18")
    alterado.loc[alterado.dia == d, "pcp_asof"] = np.nan
    a = flags.aplicar(flags.calcular_senales(alterado), modelo)
    dia = a[a.dia == d]
    assert len(dia) == len(flags.NODOS)
    assert dia.pcp_media.isna().all()
    assert dia.prob_critico.isna().all()
    assert (dia.nivel == "sin dato").all()


def test_cortes_congelados_dejan_10_rojo_y_15_amarillo(senales, modelo):
    a = flags.aplicar(senales, modelo)
    evaluables = a[(a.dia.dt.year == 2024) & a.evaluable & a.critico.notna()]
    assert len(evaluables) == modelo["dias_entrenamiento"]
    for nivel, porcentaje in [("rojo", 10.0), ("amarillo", 15.0)]:
        observado = 100.0 * (evaluables.nivel == nivel).mean()
        assert abs(observado - porcentaje) <= 1.0, f"{nivel}: {observado:.3f} %"
