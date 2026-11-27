"""Ejemplo: optimiza un día de la planta solar con batería y grafica el resultado.

Ejecutar desde la carpeta raíz del proyecto:
    py ejemplo_un_dia.py
"""

import math
from pathlib import Path

import matplotlib.pyplot as plt

from src.despacho import ParametrosActivo, optimizar_dia

# Precios inventados con la forma típica de Crucero 220:
# madrugada cara, mediodía en cero por el sol y noche cara.
PRECIOS_USD_MWH = [
    75, 72, 70, 70, 72, 78,       # 00–05 h: madrugada
    85, 60, 20, 0, 0, 0,          # 06–11 h: sale el sol, el precio cae
    0, 0, 0, 0, 10, 40,           # 12–17 h: bloque solar
    90, 110, 120, 115, 100, 85,   # 18–23 h: punta de la noche
]

POTENCIA_SOLAR_DC_MW = 63.394  # potencia instalada de los paneles (Bases 7.1)


def perfil_solar_inventado(potencia_pico_mw: float) -> list[float]:
    """Genera un día despejado con forma de campana: cero de noche, máximo al mediodía.

    El sol sale a las 6 h y se pone a las 19 h. Es un perfil de prueba,
    no un dato real: el perfil de 8.760 horas vendrá en otro bloque.
    """
    salida_h, puesta_h = 6.0, 19.0
    perfil = []
    for h in range(24):
        if salida_h < h < puesta_h:
            fraccion_del_dia = (h - salida_h) / (puesta_h - salida_h)
            perfil.append(potencia_pico_mw * math.sin(math.pi * fraccion_del_dia))
        else:
            perfil.append(0.0)
    return perfil


def graficar(tabla, ingreso_usd, activo, ruta_salida):
    """Dibuja precio, potencias y energía del día en tres paneles."""
    fig, (ax_precio, ax_potencia, ax_energia) = plt.subplots(
        3, 1, figsize=(10, 9), sharex=True
    )
    horas = tabla["hora"]

    ax_precio.step(horas, tabla["precio_usd_mwh"], where="mid", color="black")
    ax_precio.set_ylabel("Precio\n[USD/MWh]")
    ax_precio.set_title(f"Despacho óptimo de un día · ingreso: {ingreso_usd:,.0f} USD")

    ax_potencia.fill_between(horas, tabla["solar_mw"], color="gold", alpha=0.4, label="Solar")
    ax_potencia.plot(horas, tabla["inyeccion_mw"], color="black", marker=".", label="Inyección a la red")
    ax_potencia.bar(horas, tabla["carga_mw"], color="tab:green", label="Carga batería")
    ax_potencia.bar(horas, -tabla["descarga_mw"], color="tab:red", label="Descarga batería")
    ax_potencia.bar(horas, tabla["recorte_mw"], bottom=tabla["inyeccion_mw"],
                    color="tab:gray", label="Recorte")
    ax_potencia.axhline(activo.inyeccion_max_mw, color="gray", linestyle="--", linewidth=0.8)
    ax_potencia.axhline(0, color="gray", linewidth=0.8)
    ax_potencia.set_ylabel("Potencia\n[MW]")
    ax_potencia.legend(loc="upper left", fontsize=8)

    ax_energia.plot(horas, tabla["energia_mwh"], marker="o", color="tab:blue")
    ax_energia.axhline(activo.energia_max_mwh, color="gray", linestyle="--", linewidth=0.8)
    ax_energia.set_ylabel("Energía\nguardada [MWh]")
    ax_energia.set_xlabel("Hora del día")
    ax_energia.set_xticks(range(0, 24, 2))

    fig.tight_layout()
    fig.savefig(ruta_salida, dpi=120)
    plt.show()


def main():
    activo = ParametrosActivo()
    solar_mw = perfil_solar_inventado(POTENCIA_SOLAR_DC_MW)
    energia_inicial_mwh = 0.5 * activo.energia_max_mwh
    tabla, ingreso_usd = optimizar_dia(PRECIOS_USD_MWH, solar_mw, activo, energia_inicial_mwh)

    print(tabla.to_string(index=False))
    print(f"\nIngreso del día: {ingreso_usd:,.0f} USD")
    print(f"Energía recortada: {tabla['recorte_mw'].sum():.1f} MWh")

    carpeta_resultados = Path(__file__).resolve().parents[3] / "resultados" / "ejemplos"
    carpeta_resultados.mkdir(exist_ok=True)
    graficar(tabla, ingreso_usd, activo, carpeta_resultados / "ejemplo_un_dia.png")


if __name__ == "__main__":
    main()
