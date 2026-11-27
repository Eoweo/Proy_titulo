# Reproducción de 2024 y 2025

Python 3.12.14 ([entorno Python local]).
Plataforma: macOS-26.7.2-arm64-arm-64bit.
Copia temporal fuera del proyecto: `[copia temporal de reproducción]`.

El paquete del equipo se copió íntegro y se eliminó resultados únicamente en esa copia. Se ejecutaron los ocho comandos solicitados sin editar el código ni recalibrar parámetros. PYTHONDONTWRITEBYTECODE=1 evita crear cachés en el paquete original.

## Versiones

- numpy: 2.5.5
- pandas: 2.2.3
- scipy: 1.18.1
- pyarrow: 26.0.1
- matplotlib: 3.11.2

## Tiempos

| Comando | Segundos | Código de salida |
|---|---:|---:|
| `backtesting_sin_bandas.py --evaluar-2025` | 104.66 | 0 |
| `comparacion_casos_base.py` | 14.45 | 0 |
| `comparacion_techo.py` | 2.29 | 0 |
| `sens_21_error_prediccion.py --evaluar-2025` | 84.51 | 0 |
| `sens_22_capacidad.py --evaluar-2025` | 125.67 | 0 |
| `sens_23_eficiencia.py --evaluar-2025` | 126.01 | 0 |
| `sens_modelos_pronostico.py --evaluar-2025` | 88.51 | 0 |
| `sens_costo_descarga.py --evaluar-2025` | 191.85 | 0 |
| `verificacion/verificar_fisica.py COPIA` | 0.78 | 0 |

## Comparación

237 columnas numéricas comparadas; 45 diferencias sobre su umbral. Las claves y textos coinciden en valor; la resolución de dia cambia de microsegundos a nanosegundos sin cambiar ninguna fecha. No falta ningún CSV o parquet del paquete original.

La reproducción es físicamente válida, pero no es idéntica dentro de la tolerancia monetaria pedida. El único cambio de aporte diario del backtesting principal es Base 2, Cardones, 2024-02-22: 21.412,406617 USD entregados frente a 21.323,018962 USD regenerados, una disminución de 89,387654 USD (0,089387654 kUSD). La propuesta no cambia su aporte. La diferencia se propaga a tablas, comparaciones y sensibilidades que reutilizan la Base 2. El máximo cambio de extremo bootstrap es 0,265928 kUSD.

Las horas de carga e inyección también pueden cambiar entre soluciones de igual objetivo previsto. El 22 de febrero se redistribuyen 33,73119 MW entre las 12 y las 13 horas locales; ambos PCP son negativos y el motor los lleva a cero, aunque los precios reales son 2,65 y 0 USD/MWh. Esto explica la diferencia de liquidación sin una falla física. Los demás cambios horarios ocurren con precio real cero y no alteran el aporte. Es compatible con un desempate diferente del optimizador HiGHS; no se conoce el entorno original completo para atribuirlo a una versión específica.

El mayor cambio horario absoluto es 43,39929 MW de carga/inyección y 40,36134 MWh de energía. El cambio de porcentaje del techo en los agregados es menor que 0,01 puntos.

Los umbrales son 0,01 kUSD para importes, 10 USD para las columnas monetarias en USD y 0,01 puntos para porcentajes. El resto de las columnas usa una tolerancia auxiliar de 1e-6, con unidad explícita. Los máximos son por columna y sobre todas las filas, incluyendo el control de nulos e infinitos.

| Archivo | Columna | Máximo absoluto | Umbral | Unidad | Estado |
|---|---|---:|---:|---|---|
| comparacion_casos_base/aporte_mensual_kusd.csv | base1 | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/aporte_mensual_kusd.csv | costo_incurrido | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/aporte_mensual_kusd.csv | base2 | 0.0893876543545957 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/aporte_mensual_kusd.csv | propuesta_sin_bandas | 4.547473508864641e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/aporte_mensual_kusd.csv | techo | 3.979039320256561e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/aporte_mensual_kusd.csv | sin_bandas - base2 | 0.0893876543545957 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/escalera_2024_CARDONES______220.csv | aporte [kUSD] | 0.0893876543550504 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/escalera_2024_CARDONES______220.csv | % del techo | 0.0012939059709538 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2024_CARDONES______220.csv | incremento vs nivel anterior [kUSD] | 0.0893876543547946 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/escalera_2024_CARDONES______220.csv | incremento [pp del techo] | 0.0012939059709538 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2024_CRUCERO_______220.csv | aporte [kUSD] | 9.094947017729282e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2024_CRUCERO_______220.csv | % del techo | 1.4210854715202004e-14 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2024_CRUCERO_______220.csv | incremento vs nivel anterior [kUSD] | 9.094947017729282e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2024_CRUCERO_______220.csv | incremento [pp del techo] | 1.4210854715202004e-14 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2024_TOTAL.csv | aporte [kUSD] | 0.0893876543523219 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/escalera_2024_TOTAL.csv | % del techo | 0.000621954497987 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2024_TOTAL.csv | incremento vs nivel anterior [kUSD] | 0.0893876543547946 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/escalera_2024_TOTAL.csv | incremento [pp del techo] | 0.0006219544980015 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2025_CARDONES______220.csv | aporte [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2025_CARDONES______220.csv | % del techo | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2025_CARDONES______220.csv | incremento vs nivel anterior [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2025_CARDONES______220.csv | incremento [pp del techo] | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2025_CRUCERO_______220.csv | aporte [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2025_CRUCERO_______220.csv | % del techo | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2025_CRUCERO_______220.csv | incremento vs nivel anterior [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2025_CRUCERO_______220.csv | incremento [pp del techo] | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2025_TOTAL.csv | aporte [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2025_TOTAL.csv | % del techo | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/escalera_2025_TOTAL.csv | incremento vs nivel anterior [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/escalera_2025_TOTAL.csv | incremento [pp del techo] | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | diferencia total [kUSD] | 0.0893876543548799 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | IC95% inf [kUSD] | 0.0022346913588897 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | IC95% sup [kUSD] | 0.0893876543548799 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | diferencia media por día [USD] | 0.2561250841114315 | 10.0 | USD (0,01 kUSD) | OK |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | % días que gana la primera | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2024_CARDONES______220.csv | % días empate (<1 USD) | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | diferencia total [kUSD] | 2.842170943040401e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | IC95% inf [kUSD] | 2.779998453661392e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | IC95% sup [kUSD] | 5.968558980384843e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | diferencia media por día [USD] | 8.526512829121202e-13 | 10.0 | USD (0,01 kUSD) | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | % días que gana la primera | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2024_CRUCERO_______220.csv | % días empate (<1 USD) | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2024_TOTAL.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_casos_base/pares_2024_TOTAL.csv | diferencia total [kUSD] | 0.0893876543551925 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/pares_2024_TOTAL.csv | IC95% inf [kUSD] | 0.2659282717060733 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/pares_2024_TOTAL.csv | IC95% sup [kUSD] | 0.0893876543548231 | 0.01 | kUSD | DIFERENCIA |
| comparacion_casos_base/pares_2024_TOTAL.csv | diferencia media por día [USD] | 0.1280625420561705 | 10.0 | USD (0,01 kUSD) | OK |
| comparacion_casos_base/pares_2024_TOTAL.csv | % días que gana la primera | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2024_TOTAL.csv | % días empate (<1 USD) | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | diferencia total [kUSD] | 5.684341886080803e-14 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | IC95% inf [kUSD] | 2.986499936241671e-14 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | IC95% sup [kUSD] | 5.684341886080803e-14 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | diferencia media por día [USD] | 1.1368683772161605e-13 | 10.0 | USD (0,01 kUSD) | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | % días que gana la primera | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2025_CARDONES______220.csv | % días empate (<1 USD) | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | diferencia total [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | IC95% inf [kUSD] | 1.4210854715202004e-14 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | IC95% sup [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | diferencia media por día [USD] | 1.1368683772161605e-13 | 10.0 | USD (0,01 kUSD) | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | % días que gana la primera | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2025_CRUCERO_______220.csv | % días empate (<1 USD) | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | diferencia total [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | IC95% inf [kUSD] | 0.0 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | IC95% sup [kUSD] | 4.547473508864641e-13 | 0.01 | kUSD | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | diferencia media por día [USD] | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | % días que gana la primera | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pares_2025_TOTAL.csv | % días empate (<1 USD) | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pct_techo_mensual.csv | base0 | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pct_techo_mensual.csv | base1 | 8.526512829121202e-14 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pct_techo_mensual.csv | costo_incurrido | 7.105427357601003e-14 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pct_techo_mensual.csv | base2 | 0.0063521773413128 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pct_techo_mensual.csv | propuesta_sin_bandas | 7.105427357601003e-14 | 0.01 | puntos porcentuales | OK |
| comparacion_casos_base/pct_techo_mensual.csv | techo | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_congestion.csv | n | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/captura_congestion.csv | captura % | 0.0005050295639534 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_por_error.csv | MAE medio | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/captura_por_error.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/captura_por_error.csv | captura % | 0.0017023077455888 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_techo.csv | año | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/captura_techo.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/captura_techo.csv | captura total % | 0.0006312023120784 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_techo.csv | valor no capturado [kUSD] | 0.0893876543545957 | 0.01 | kUSD | DIFERENCIA |
| comparacion_techo/captura_techo.csv | captura diaria p10 % | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_techo.csv | mediana % | 2.8421709430404014e-14 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_techo.csv | p90 % | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/captura_techo.csv | % días bajo 50 % | 0.0 | 0.01 | puntos porcentuales | OK |
| comparacion_techo/peores_dias_propuesta.csv | techo | 2.182787284255028e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/peores_dias_propuesta.csv | propuesta_sin_bandas | 1.4551915228366852e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/peores_dias_propuesta.csv | base2 | 7.275957614183426e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/peores_dias_propuesta.csv | valor_no_capturado | 1.4551915228366852e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/valor_perdido_por_hora.csv | hora | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| comparacion_techo/valor_perdido_por_hora.csv | perdido Propuesta sin bandas [kUSD] | 4.831690603168681e-13 | 0.01 | kUSD | OK |
| comparacion_techo/valor_perdido_por_hora.csv | perdido Base 2 (PCP) [kUSD] | 0.0893876543548373 | 0.01 | kUSD | DIFERENCIA |
| sens_21_error_prediccion/diario.parquet | valido | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | con_banda | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | cierre_imposible | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | ingreso | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_21_error_prediccion/diario.parquet | ingreso_base0 | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| sens_21_error_prediccion/diario.parquet | aporte | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_21_error_prediccion/diario.parquet | mwh_cargados | 7.560174708487466e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | mwh_almacenados | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | mwh_descargados | 6.622258297284134e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | ciclos | 2.9198865547641623e-14 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | recorte_mwh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | energia_inicial | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/diario.parquet | energia_final | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/tabla.csv | año | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/tabla.csv | MAE [USD/MWh] | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/tabla.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/tabla.csv | aporte [kUSD] | 0.0893876543523219 | 0.01 | kUSD | DIFERENCIA |
| sens_21_error_prediccion/tabla.csv | % de su techo | 0.0006219544980012 | 0.01 | puntos porcentuales | OK |
| sens_21_error_prediccion/tabla.csv | vs referencia [kUSD] | 1.8189894035458565e-12 | 0.01 | kUSD | OK |
| sens_21_error_prediccion/tabla.csv | vs referencia [%] | 1.4210854715202004e-14 | 0.01 | puntos porcentuales | OK |
| sens_21_error_prediccion/tabla.csv | ciclos | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_21_error_prediccion/tabla.csv | USD/MWh desc. | 0.0005722012873405 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_21_error_prediccion/tabla.csv | USD/MWh almac. | 0.0005384414114075 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_21_error_prediccion/tabla.csv | % días sin operar | 0.0 | 0.01 | puntos porcentuales | OK |
| sens_22_capacidad/diario.parquet | valido | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | con_banda | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | cierre_imposible | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | ingreso | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_22_capacidad/diario.parquet | ingreso_base0 | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| sens_22_capacidad/diario.parquet | aporte | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_22_capacidad/diario.parquet | mwh_cargados | 7.560174708487466e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | mwh_almacenados | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | mwh_descargados | 6.622258297284134e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | ciclos | 2.9198865547641623e-14 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | recorte_mwh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | energia_inicial | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/diario.parquet | energia_final | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/tabla.csv | año | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/tabla.csv | MWh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/tabla.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/tabla.csv | aporte [kUSD] | 0.0893876543523219 | 0.01 | kUSD | DIFERENCIA |
| sens_22_capacidad/tabla.csv | % de su techo | 0.0006219544980012 | 0.01 | puntos porcentuales | OK |
| sens_22_capacidad/tabla.csv | vs referencia [kUSD] | 0.0893876543550504 | 0.01 | kUSD | DIFERENCIA |
| sens_22_capacidad/tabla.csv | vs referencia [%] | 0.0010819393866086 | 0.01 | puntos porcentuales | OK |
| sens_22_capacidad/tabla.csv | ciclos | 1.1368683772161605e-13 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_22_capacidad/tabla.csv | USD/MWh desc. | 0.0005722012873405 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_22_capacidad/tabla.csv | USD/MWh almac. | 0.0005384414114075 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_22_capacidad/tabla.csv | % días sin operar | 0.0 | 0.01 | puntos porcentuales | OK |
| sens_23_eficiencia/diario.parquet | valido | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | con_banda | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | cierre_imposible | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | ingreso | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_23_eficiencia/diario.parquet | ingreso_base0 | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| sens_23_eficiencia/diario.parquet | aporte | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_23_eficiencia/diario.parquet | mwh_cargados | 7.560174708487466e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | mwh_almacenados | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | mwh_descargados | 6.622258297284134e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | ciclos | 2.9198865547641623e-14 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | recorte_mwh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | energia_inicial | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/diario.parquet | energia_final | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/tabla.csv | año | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/tabla.csv | ida y vuelta | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/tabla.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/tabla.csv | aporte [kUSD] | 0.0893876543523219 | 0.01 | kUSD | DIFERENCIA |
| sens_23_eficiencia/tabla.csv | % de su techo | 0.0006219544980012 | 0.01 | puntos porcentuales | OK |
| sens_23_eficiencia/tabla.csv | vs referencia [kUSD] | 0.0893876543548231 | 0.01 | kUSD | DIFERENCIA |
| sens_23_eficiencia/tabla.csv | vs referencia [%] | 0.0007265801775591 | 0.01 | puntos porcentuales | OK |
| sens_23_eficiencia/tabla.csv | ciclos | 1.1368683772161605e-13 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_23_eficiencia/tabla.csv | USD/MWh desc. | 0.0005722012873405 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_23_eficiencia/tabla.csv | USD/MWh almac. | 0.0005384414114075 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_23_eficiencia/tabla.csv | % días sin operar | 0.0 | 0.01 | puntos porcentuales | OK |
| sens_costo_descarga/diario.parquet | valido | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | con_banda | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | cierre_imposible | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | ingreso | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_costo_descarga/diario.parquet | ingreso_base0 | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| sens_costo_descarga/diario.parquet | aporte | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_costo_descarga/diario.parquet | mwh_cargados | 7.560174708487466e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | mwh_almacenados | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | mwh_descargados | 6.622258297284134e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | ciclos | 2.9198865547641623e-14 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | recorte_mwh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | energia_inicial | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/diario.parquet | energia_final | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/tabla.csv | año | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/tabla.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/tabla.csv | aporte [kUSD] | 0.0893876543559599 | 0.01 | kUSD | DIFERENCIA |
| sens_costo_descarga/tabla.csv | % de su techo | 0.0006219544980012 | 0.01 | puntos porcentuales | OK |
| sens_costo_descarga/tabla.csv | vs referencia [kUSD] | 3.725464381432175e-12 | 0.01 | kUSD | OK |
| sens_costo_descarga/tabla.csv | vs referencia [%] | 8.450825432104736e-06 | 0.01 | puntos porcentuales | OK |
| sens_costo_descarga/tabla.csv | ciclos | 1.1368683772161605e-13 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_costo_descarga/tabla.csv | USD/MWh desc. | 0.0005844918542834 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_costo_descarga/tabla.csv | USD/MWh almac. | 0.0005500068348993 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_costo_descarga/tabla.csv | % días sin operar | 0.0 | 0.01 | puntos porcentuales | OK |
| sens_modelos_pronostico/diario.parquet | valido | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | con_banda | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | cierre_imposible | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | ingreso | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_modelos_pronostico/diario.parquet | ingreso_base0 | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| sens_modelos_pronostico/diario.parquet | aporte | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sens_modelos_pronostico/diario.parquet | mwh_cargados | 7.560174708487466e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | mwh_almacenados | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | mwh_descargados | 6.622258297284134e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | ciclos | 2.9198865547641623e-14 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | recorte_mwh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | energia_inicial | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/diario.parquet | energia_final | 7.048583938740194e-12 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/tabla.csv | año | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/tabla.csv | MAE [USD/MWh] | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/tabla.csv | días | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/tabla.csv | aporte [kUSD] | 0.0893876543541409 | 0.01 | kUSD | DIFERENCIA |
| sens_modelos_pronostico/tabla.csv | % de su techo | 0.0012649033164393 | 0.01 | puntos porcentuales | OK |
| sens_modelos_pronostico/tabla.csv | vs referencia [kUSD] | 1.865174681370263e-12 | 0.01 | kUSD | OK |
| sens_modelos_pronostico/tabla.csv | vs referencia [%] | 4.388831492363465e-05 | 0.01 | puntos porcentuales | OK |
| sens_modelos_pronostico/tabla.csv | ciclos | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sens_modelos_pronostico/tabla.csv | USD/MWh desc. | 0.0013258359541765 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_modelos_pronostico/tabla.csv | USD/MWh almac. | 0.0012476116329764 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sens_modelos_pronostico/tabla.csv | % días sin operar | 0.0 | 0.01 | puntos porcentuales | OK |
| sin_bandas/backtesting_diario.parquet | valido | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | con_banda | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | cierre_imposible | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | ingreso | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sin_bandas/backtesting_diario.parquet | ingreso_base0 | 0.0 | 10.0 | USD (0,01 kUSD) | OK |
| sin_bandas/backtesting_diario.parquet | aporte | 89.38765435483947 | 10.0 | USD (0,01 kUSD) | DIFERENCIA |
| sin_bandas/backtesting_diario.parquet | mwh_cargados | 3.2798652682686225e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | mwh_almacenados | 3.04964942188235e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | mwh_descargados | 2.8705926524708048e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | ciclos | 1.2667644710973036e-13 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | recorte_mwh | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | energia_inicial | 3.0524915928253904e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_diario.parquet | energia_final | 3.0524915928253904e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_horario.parquet | hora | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_horario.parquet | cmg_real | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_horario.parquet | carga_mw | 43.39929032258065 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sin_bandas/backtesting_horario.parquet | descarga_mw | 2.872013737942325e-11 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_horario.parquet | inyeccion_mw | 43.39929032258065 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |
| sin_bandas/backtesting_horario.parquet | recorte_mw | 0.0 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | OK |
| sin_bandas/backtesting_horario.parquet | energia_mwh | 40.361340000000006 | 1e-06 | unidad nativa, tolerancia numérica auxiliar | DIFERENCIA |

## Verificación física

Los ocho comandos y el verificador finalizaron con código 0. En los ocho casos hay 34.124 horas por caso, cero fallas físicas y balances exactos en la precisión impresa. Los casos optimizados cumplen el cierre del 50 %. Base 1 y costo incurrido no imponen ese cierre, igual que en el paquete entregado.

```text
=== Chequeos físicos por caso (número de horas que fallan) ===
                      horas  carga_y_descarga_simultaneas  carga_sobre_60MW  descarga_sobre_60MW  inyeccion_sobre_60MW  importacion_desde_red  carga_mayor_al_sol  energia_fuera_de_rango  max_error_balance_energia_MWh  max_error_balance_inyeccion_MW
caso                                                                                                                                                                                                                                                    
base0                 34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
base1                 34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
base2                 34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
costo_incurrido       34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
persistencia_24h      34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
persistencia_corte    34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
propuesta_sin_bandas  34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0
techo                 34124                             0                 0                    0                     0                      0                   0                       0                            0.0                             0.0

=== Cierre diario y comparación contra el techo ===
                      dias_validos  dias_cierre_bajo_50pct  dias_aporte_sobre_techo
caso                                                                               
base0                         1422                       0                        0
base1                         1422                    1422                      109
base2                         1420                       0                        0
costo_incurrido               1422                    1382                      194
persistencia_24h              1422                       0                        0
persistencia_corte            1406                       0                        0
propuesta_sin_bandas          1422                       0                        0
techo                         1422                       0                        0
```

La tabla completa reutilizable está en reproduccion_2024_2025_diferencias.csv. Los nueve registros de ejecución están en reproduccion_logs/.
