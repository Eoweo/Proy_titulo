"""Ejemplo: simula una semana inventada, día por día, y grafica el resultado.

Ejecutar desde la carpeta raíz del proyecto:
    py ejemplo_semana.py
"""

import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.despacho import ParametrosActivo
from src.simulador import simular_periodo

POTENCIA_SOLAR_DC_MW = 63.394  # potencia instalada de los paneles (Bases 7.1)

# Formas de precio por tipo de día (24 valores, USD/MWh). Son inventadas.
PRECIOS_NORMAL = [75, 72, 70, 70, 72, 78, 85, 60, 20, 0, 0, 0,
                  0, 0, 0, 0, 10, 40, 90, 110, 120, 115, 100, 85]
PRECIOS_ALTO = [120, 115, 110, 110, 115, 125, 140, 90, 30, 0, 0, 0,
                0, 0, 0, 0, 20, 80, 200, 270, 300, 280, 230, 180]
PRECIOS_PLANO = [45, 44, 43, 43, 44, 45, 46, 44, 42, 40, 40, 40,
                 40, 40, 40, 40, 41, 42, 44, 45, 46, 45, 44, 44]

# La semana: (tipo de precio, potencia solar máxima del día en MW).
SEMANA = [
    ("lunes: normal", PRECIOS_NORMAL, 63.394),
    ("martes: normal", PRECIOS_NORMAL, 63.394),
    ("miércoles: nublado", PRECIOS_NORMAL, 20.0),
    ("jueves: precio alto", PRECIOS_ALTO, 63.394),
    ("viernes: normal", PRECIOS_NORMAL, 63.394),
    ("sábado: precios planos", PRECIOS_PLANO, 63.394),
    ("domingo: normal", PRECIOS_NORMAL, 63.394),
]


def perfil_solar(potencia_pico_mw: float) -> list[float]:
    """Día con forma de campana entre las 6 y las 19 h."""
    salida_h, puesta_h = 6.0, 19.0
    return [
        potencia_pico_mw * math.sin(math.pi * (h - salida_h) / (puesta_h - salida_h))
        if salida_h < h < puesta_h else 0.0
        for h in range(24)
    ]


def construir_semana(fecha_inicio: str, semilla: int = 7) -> pd.DataFrame:
    """Arma la tabla de entrada: una fila por hora con fecha_hora, precio y sol.

    A cada precio se le suma un ruido pequeño (±5 USD) para que los días no
    sean idénticos. La semilla fija hace que el ruido sea siempre el mismo.
    """
    rng = np.random.default_rng(semilla)
    filas = []
    for dia, (_, precios, pico_solar_mw) in enumerate(SEMANA):
        solar = perfil_solar(pico_solar_mw)
        for h in range(24):
            precio = max(precios[h] + rng.uniform(-5, 5), 0.0) if precios[h] > 0 else 0.0
            filas.append({
                "fecha_hora": pd.Timestamp(fecha_inicio) + pd.Timedelta(days=dia, hours=h),
                "precio_usd_mwh": round(precio, 2),
                "solar_mw": solar[h],
            })
    return pd.DataFrame(filas)


def graficar(tabla, resumen, activo, ruta_salida):
    """Dibuja la semana completa: precio, potencias y energía guardada."""
    fig, (ax_precio, ax_potencia, ax_energia) = plt.subplots(
        3, 1, figsize=(14, 9), sharex=True
    )
    t = tabla["fecha_hora"]

    ax_precio.step(t, tabla["precio_usd_mwh"], where="mid", color="black")
    ax_precio.set_ylabel("Precio\n[USD/MWh]")
    total = resumen["ingreso_usd"].sum()
    ax_precio.set_title(f"Simulación de una semana · ingreso total: {total:,.0f} USD")

    ax_potencia.fill_between(t, tabla["solar_mw"], color="gold", alpha=0.4, label="Solar")
    ax_potencia.plot(t, tabla["inyeccion_mw"], color="black", linewidth=1, label="Inyección a la red")
    ax_potencia.plot(t, -tabla["descarga_mw"], color="tab:red", linewidth=1, label="Descarga (negativa)")
    ax_potencia.axhline(0, color="gray", linewidth=0.8)
    ax_potencia.set_ylabel("Potencia\n[MW]")
    ax_potencia.legend(loc="upper left", fontsize=8)

    ax_energia.plot(t, tabla["energia_mwh"], color="tab:blue")
    ax_energia.axhline(activo.energia_max_mwh, color="gray", linestyle="--", linewidth=0.8)
    ax_energia.axhline(activo.energia_final_min_mwh, color="gray", linestyle=":", linewidth=0.8)
    ax_energia.set_ylabel("Energía\nguardada [MWh]")

    # Separadores y nombres de cada día.
    for i, (nombre, _, _) in enumerate(SEMANA):
        inicio = t.iloc[0] + pd.Timedelta(days=i)
        for ax in (ax_precio, ax_potencia, ax_energia):
            ax.axvline(inicio, color="lightgray", linewidth=0.8)
        ax_precio.text(inicio + pd.Timedelta(hours=1), ax_precio.get_ylim()[1] * 0.9,
                       nombre.split(":")[1].strip(), fontsize=8, color="dimgray")

    fig.tight_layout()
    fig.savefig(ruta_salida, dpi=120)
    plt.show()


def main():
    activo = ParametrosActivo()
    datos = construir_semana("2024-10-07")  # un lunes cualquiera
    energia_inicial_mwh = 0.5 * activo.energia_max_mwh

    tabla_horaria, resumen_diario = simular_periodo(datos, activo, energia_inicial_mwh)

    pd.set_option("display.width", 160)
    print(resumen_diario.to_string(index=False))
    print(f"\nIngreso de la semana con batería: {resumen_diario['ingreso_usd'].sum():>10,.0f} USD")
    print(f"Ingreso de la semana sin batería: {resumen_diario['ingreso_sin_bateria_usd'].sum():>10,.0f} USD")
    print(f"Aporte de la batería:             {resumen_diario['aporte_bateria_usd'].sum():>10,.0f} USD")

    carpeta_resultados = Path(__file__).resolve().parents[3] / "resultados" / "ejemplos"
    carpeta_resultados.mkdir(exist_ok=True)
    tabla_horaria.to_csv(carpeta_resultados / "semana_horaria.csv", index=False)
    graficar(tabla_horaria, resumen_diario, activo, carpeta_resultados / "ejemplo_semana.png")


if __name__ == "__main__":
    main()
