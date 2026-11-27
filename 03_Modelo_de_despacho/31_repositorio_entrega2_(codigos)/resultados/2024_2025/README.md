# Resultados del backtesting sin bandas · 2024 y 2025

Corrida del 13 de noviembre de 2026, hecha con los scripts de `pj_ttl_backtesting_analisis_sensibilidad` (hoy en `src/motor/`) sin modificaciones y con el `input_backtesting.parquet` que generó Matías. Esta es la evaluación con `--evaluar-2025`: corre 2024 y 2025 con los mismos parámetros que se usaron en 2024 (nada se ajustó mirando 2025). Las tablas traen los dos años, separados por la columna `año` o por el nombre del archivo (`_2024_`, `_2025_`). No se corrió `backtesting_con_bandas.py`, por decisión del equipo.

El análisis de 2024, con su interpretación para Smart Energetics, está en el documento «Backtesting sin bandas y sensibilidades 2024 — resultados e interpretación» (https://claude.ai/artifact/4xXndPe8KSELJSVgHTfj1j).

## Cómo usar esta carpeta

Está en `resultados/2024_2025/`. Los scripts de `src/motor/` la leen y escriben con esa ruta, así que no hay que cambiarle el nombre.

Para regenerarla desde cero, desde la raíz del repositorio:

```bash
python src/motor/backtesting_sin_bandas.py --evaluar-2025
python src/motor/comparacion_casos_base.py
python src/motor/comparacion_techo.py
python src/motor/sens_21_error_prediccion.py --evaluar-2025
python src/motor/sens_22_capacidad.py --evaluar-2025
python src/motor/sens_23_eficiencia.py --evaluar-2025
python src/motor/sens_modelos_pronostico.py --evaluar-2025
python src/motor/sens_costo_descarga.py --evaluar-2025
```

Todo junto demora unos 20 minutos. Requiere pandas, numpy, scipy, pyarrow y matplotlib.

## Supuestos de esta corrida

El activo es el de la sección 7.1 de las bases (240,72 MWh, 60 MW de carga y descarga, eficiencias de 93 % y 94,1 %, inyección máxima de 60 MW). Cada caso decide el día D a las 12:00 de D−1 y se liquida con el precio real. Los casos con optimizador terminan cada día con al menos 120,36 MWh (cierre del 50 %, regla del equipo que viene en el código); la Base 1 y el costo de carga incurrido no tienen ese cierre. No se encontró `despacho.py` en la carpeta, así que el script usó sus propios parámetros, que son los mismos de la sección 7.1.

Los casos que aparecen en las tablas son `base0` (sin batería), `base1` (carga de 10 a 16 h y descarga de 19 a 23 h), `costo_incurrido` (descarga cuando el precio supera el costo de lo almacenado), `base2` (optimizador con el PCP vigente a las 12:00), `propuesta_sin_bandas` (optimizador con el pronóstico LightGBM), `techo` (optimizador con el precio real) y dos persistencias de referencia.

Dos indicadores se repiten en todas las tablas. El **aporte** es el ingreso del caso menos el de la Base 0, o sea lo que agrega la batería. El **% del techo** es ese aporte dividido por el aporte del techo.

## Qué hay en cada carpeta

### `sin_bandas/` — backtesting principal

| Archivo | Contenido |
|---|---|
| `backtesting_diario.parquet` | Una fila por caso, nodo y día: ingreso, aporte, MWh cargados y descargados, ciclos, recorte, energía al inicio y al final del día, y si el día fue válido. |
| `backtesting_horario.parquet` | Una fila por caso, nodo y hora: precio real, carga, descarga, inyección, recorte y energía almacenada. Sirve para graficar el despacho de cualquier día. |
| `parametros_elegidos.json` | Parámetros con que se corrió (cierre de 120,36 MWh, sin λ ni costo por ciclo). Lo leen los scripts de comparación. |

### `comparacion_casos_base/` — escalera de valor (actividad 19)

| Archivo | Contenido |
|---|---|
| `escalera_2024_<nodo>.csv` y `escalera_2024_TOTAL.csv` | Aporte y % del techo de cada nivel, y cuánto agrega cada uno sobre el anterior. Es la tabla principal de resultados. |
| `pares_2024_<nodo>.csv` y `pares_2024_TOTAL.csv` | La propuesta frente a cada caso base: diferencia en kUSD, intervalo de confianza del 95 % y % de días que gana. |
| `aporte_mensual_kusd.csv` | Aporte de cada caso por mes, los dos nodos juntos. |
| `pct_techo_mensual.csv` | % del techo de cada caso por mes. |
| `escalera.png`, `pct_techo_mensual.png` | Figuras de las dos tablas anteriores, listas para la presentación. |

### `comparacion_techo/` — distancia al techo (actividad 20)

| Archivo | Contenido |
|---|---|
| `captura_techo.csv` | % del techo de cada caso, total y su distribución diaria (p10, mediana, p90 y % de días bajo 50 %). |
| `peores_dias_propuesta.csv` | Los 10 días en que la propuesta dejó más valor sin capturar. |
| `valor_perdido_por_hora.csv` y `.png` | Valor no capturado por hora del día, propuesta y Base 2. Muestra que la pérdida se concentra en la noche y la madrugada. |
| `captura_por_error.csv` y `.png` | Captura según el error del pronóstico de cada día, en quintiles. |
| `captura_congestion.csv` | Captura en días con y sin congestión. |

### Sensibilidades (actividades 21 a 23 y extras)

Cada carpeta trae `tabla.csv`, con una fila por escenario y método y los mismos indicadores, y `diario.parquet`, con el detalle por día. En la tabla, `vs referencia` compara contra el escenario base del mismo método.

| Carpeta | Pregunta que responde |
|---|---|
| `sens_21_error_prediccion/` | Cuánto valor se pierde si el error del pronóstico crece 10, 20 o 50 %. Incluye `captura_vs_error.png`. |
| `sens_22_capacidad/` | Qué pasa con baterías de 4, 6 y 8 horas (240,72, 360 y 480 MWh, siempre 60 MW). Cada escenario se mide contra su propio techo. |
| `sens_23_eficiencia/` | Efecto de eficiencias baja (0,820 ida y vuelta), base (0,875) y alta (0,932). |
| `sens_modelos_pronostico/` | Si cambia algo usar LightGBM, Ridge o HistGBM, y cuánto valdría el PCP del día si estuviera disponible antes del corte. |
| `sens_costo_descarga/` | Efecto de cobrar de 0 a 15 USD por MWh descargado en la decisión (no en la liquidación). |
| `sens_cierre_horizonte/` | Agregada el 16 de noviembre a pedido de Smart. Qué pasa si el cierre baja de 50 % a 0 % con 24 horas, y si se decide con un horizonte móvil de 48 horas con y sin cierre al final. Trae `tabla.csv`, `propuesta_vs_base2.csv` y `diario.csv` (en CSV, no en parquet). `vs base` compara contra el mismo método con 24 horas y cierre de 50 %. |

### `con_bandas/`

No viene en el repositorio. Se crearía al correr `src/motor/backtesting_con_bandas.py`, que no se usó en esta etapa. Si se corre más adelante, las sensibilidades agregan solas la propuesta con bandas.

## Advertencias

Sobre 2025, Smart aclaró el 16 de noviembre que sus predicciones se generaron con una metodología walk-forward: cada período se proyecta con información histórica anterior (por ejemplo, abril a junio de 2025 usa datos de 2020 a marzo de 2025). 2025 no quedó completamente fuera del entrenamiento, pero cada período evaluado sí queda fuera de su muestra, por lo que no hay problema de entrenamiento. Se mantiene que el pronóstico `pred_lightgbm` es una reconstrucción del motor que puede usar información posterior al corte, así que el resultado de la propuesta es una cota optimista. El costo de carga es la energía solar que se deja de vender y ya está en el ingreso, que se calcula sobre la inyección neta; el cargo adicional de carga del motor vale 0. Además, el cierre del 50 % solo se aplica a los casos con optimizador, por lo que la Base 1 y el costo incurrido le ganan al techo en algunos días. Ese efecto se compensa en el total del año, pero no día a día. El documento de resultados explica ambos puntos.
