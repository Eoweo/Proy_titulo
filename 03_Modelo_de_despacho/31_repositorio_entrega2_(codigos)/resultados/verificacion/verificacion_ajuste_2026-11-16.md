# Verificación del ajuste del 16 de noviembre de 2026

Comprobaciones hechas después de agregar el cargo adicional de carga (con valor cero) y la sensibilidad de cierre y horizonte. Lo que se cambió está en `AJUSTES_2026-11-16.md`.

## Entorno

Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1 y matplotlib 3.11.2. No son las versiones fijadas en `requirements.txt` (pandas 2.2.3, numpy 2.5.5, pyarrow 26.0.1), porque el entorno de trabajo no tenía acceso a la red para instalarlas. Tampoco había pyarrow: los parquet se leyeron con un lector mínimo propio, externo al repositorio. Por eso la primera comprobación fue reproducir los resultados entregados antes de correr nada nuevo.

## Comprobaciones

| Control | Resultado |
|---|---|
| Base 0, Base 1 y costo de carga incurrido con el motor modificado, contra `resultados/2024_2025/sin_bandas/backtesting_diario.parquet` | 4.266 filas de caso, nodo y día. Diferencia máxima 0,0 en ingreso, aporte, MWh cargados, MWh descargados y energía final |
| Línea base de la sensibilidad (techo, Base 2 y propuesta con 24 horas y cierre de 50 %), contra el mismo parquet | 4.266 filas. Diferencia máxima de aporte 0,00005 USD, que es el redondeo a cuatro decimales de `diario.csv`. Los días válidos coinciden |
| Totales de la línea base contra el informe | 14.372, 12.760 y 13.013 kUSD en 2024 y 15.137, 12.396 y 12.849 kUSD en 2025, en 698 y 722 días comparables |
| Segunda corrida completa de `sens_cierre_horizonte.py --evaluar-2025` en una copia del repositorio | `tabla.csv`, `propuesta_vs_base2.csv` y `diario.csv` salen idénticos a los entregados (diferencia máxima 0,0) y la figura es el mismo archivo. Tardó 8 minutos |
| Días con cierre imposible en la sensibilidad | Ninguno en los 30 casos |
| Cifras nuevas de los documentos contra las tablas | 220 comprobaciones en `validacion_ajuste_2026-11-16.csv`, todas coinciden. Cubre informe (Markdown, Word y PDF), recomendaciones, presentación, guiones y README |
| Documentos | Antes de editar, `construir_documentos.py` reprodujo los tres PDF entregados con el mismo texto. Después se regeneraron Word y PDF desde los Markdown |
| Presentación | 27 láminas renderizadas con LibreOffice. Se revisaron a la vista las láminas 6, 7, 17, 18 y R8; no se abrió en PowerPoint |

El efecto del horizonte coincide además con un cálculo anterior e independiente del proyecto. En `22_horizonte_despacho`, con otra versión del motor, el techo de 24 horas con cierre de 50 % capturó 94,5 % del techo de 48 horas en Crucero durante 2024, es decir, 48 horas valían 5,8 % más. Esta sensibilidad da 5,9 % en 2024 y 5,7 % en 2025 con los dos nodos.

## Lo que no se volvió a correr

No se ejecutaron los pasos de 2026, los flags ni sus pruebas, que no usan el código modificado salvo el motor, cuyo resultado con cargo cero es idéntico. No se regeneraron las validaciones del 15 de noviembre, los manifiestos ni las sumas de control. El intervalo de confianza de `propuesta_vs_base2.csv` es un remuestreo propio de este archivo: en la línea base da de 97 a 410 kUSD en 2024 y de 286 a 633 kUSD en 2025, contra 100 a 402 y 288 a 620 kUSD en las tablas de pares del equipo, que usan otra secuencia aleatoria sobre la misma diferencia.
