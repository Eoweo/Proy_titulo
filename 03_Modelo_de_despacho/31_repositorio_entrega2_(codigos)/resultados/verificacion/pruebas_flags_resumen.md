# Pruebas del sistema de flags

8 pruebas aprobadas, 0 fallas, en 7,72 segundos. Se usó el módulo original sin modificaciones.

- Ausencia de fuga en 2025-02-25 y 2026-06-15: se alteró el precio real de D y de las horas 12 a 23 de D-1; todas las señales conocidas al corte y las probabilidades de D permanecieron exactamente iguales.
- Tres curvas manuales de spread, incluido un pico anterior a la carga que no puede aprovecharse.
- Reproducción de todas las probabilidades guardadas con tolerancia absoluta 0,001 y coincidencia exacta de niveles y claves.
- Día sin PCP: nivel sin dato y probabilidad ausente para los dos nodos.
- Cortes congelados en los días evaluables de 2024: rojo 10 % y amarillo 15 %, tolerancia de un punto.

El registro JUnit está en pruebas_flags.xml. Hubo 10 advertencias de compatibilidad futura de pandas/NumPy, sin fallas. No se modificó flags_dias_criticos.py para silenciarlas.
