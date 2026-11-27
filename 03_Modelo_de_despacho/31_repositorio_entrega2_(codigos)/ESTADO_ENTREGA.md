# Estado de entrega: diferencias de reproducción aceptadas

**Las diferencias de reproducción se aceptaron el 27 de noviembre y la parada quedó levantada.** La comprobación en un entorno limpio detectó diferencias entre los CSV regenerados y los recibidos. Se detuvo el cierre conforme al punto 3 del encargo. No se sustituyeron resultados ni se intentó ajustarlos.

## Aceptación de las diferencias de reproducción (27 de noviembre)

El equipo acepta expresamente las diferencias de reproducción descritas en la sección «Comprobación en una copia temporal» y con eso levanta la parada. Los resultados entregados no se sustituyen. La aceptación se apoya en cuatro hechos.

**Las diferencias vienen de un solo día de 2026.** Con las versiones de `requirements.txt`, el optimizador elige para ese día un plan de batería distinto. La misma diferencia de 0,1917 kUSD aparece en todas las tablas que suman ese día: escalera, mensual, comparaciones, alertas y consolidado. El porcentaje de días que gana la propuesta cambia en 0,2165 puntos, que es exactamente 1 de 462 días-nodo. Las demás diferencias son de redondeo (0,01 kUSD o 0,01 a 0,02 puntos) o del orden de 1e-14.

**Ninguna cifra informada cambia.** En `resultados/consolidado/tabla_principal_2024_2026.csv` ningún porcentaje del techo difiere y solo dos aportes se mueven 0,01 kUSD. La ventaja de la propuesta sobre la Base 2 en Cardones 2026 está guardada como 299,86 kUSD y se informa como 300 kUSD con o sin la diferencia. Su intervalo de confianza, de 184 a 459 kUSD, no cambia en la tabla consolidada.

**En otro entorno los resultados se reproducen exactos.** El 27 de noviembre se corrió el paso 24 en una copia del repositorio con Python 3.13.18, pandas 3.0.5, numpy 2.5.3 y scipy 1.18.1, leyendo los parquet sin pyarrow. Las 7.140 filas diarias de `resultados/2026/backtesting_diario.parquet` y todos los CSV de `resultados/2026/` salieron idénticos a los entregados.

**La causa no está confirmada.** La hipótesis es que ese día tiene dos planes casi igual de buenos y que una diferencia mínima de cálculo entre versiones de Python, pandas o numpy hace que el optimizador elija uno u otro. La versión de scipy, que trae el optimizador, es la misma en ambos entornos.

Queda como mejora ajustar `requirements.txt` a versiones que reproduzcan exactamente, probándolo en un equipo donde se puedan instalar. Con la aceptación se generaron `MANIFIESTO.json` y `CHECKSUMS.txt` con `src/cierre/generar_manifiesto.py`. Siguen pendientes el historial git y el commit, la fila 31 de `00_ORDEN_DE_TRABAJO.md` y el cierre de la actividad 26 en la carta Gantt, que se entrega aparte.

## Reorganización del 27 de noviembre

El repositorio quedó solo con el código, sus datos, sus resultados y sus figuras. Se retiraron `docs/` (informe final, documentación técnica y recomendaciones), `presentacion/` (presentación v02 y guiones), `gestion/` (carta Gantt), `AJUSTES_2026-11-16.md` y `CAMBIOS_DE_RUTA.md`; esos documentos se entregan aparte. Se actualizaron a la estructura del repositorio el README, este informe, `LICENCIA_Y_USO.md`, `resultados/2024_2025/README.md` y los encabezados de uso de los scripts. En los scripts solo cambiaron los docstrings: el árbol sintáctico de cada uno, sin docstrings, es idéntico al anterior. No cambió ningún dato ni resultado. Los registros de `resultados/verificacion/` conservan las rutas con que se hicieron. La reorganización por sí sola no levanta la parada; la levanta la aceptación de la sección anterior.

## Ajuste del 16 de noviembre

Después de esta comprobación se incorporaron las cuatro aclaraciones que Smart Energetics envió el 16 de noviembre. El detalle está en la sección 11 de la documentación técnica, que se entrega aparte, y sus comprobaciones en `resultados/verificacion/verificacion_ajuste_2026-11-16.md`. Se agregó la sensibilidad de cierre y horizonte, con su script, tablas y figura, y el cargo adicional de carga quedó en el motor como parámetro con valor cero. Se actualizaron el informe final, la documentación técnica, las recomendaciones, la presentación y los guiones. No cambió ninguna cifra entregada: con el motor modificado, la Base 1 y el costo de carga incurrido coinciden exactamente con el backtesting de 2024 y 2025, y los casos con optimizador coinciden día a día.

**Este ajuste no levantó la parada**, que se levantó el 27 de noviembre con la aceptación de las diferencias. Las diferencias de reproducción de 2026 que se describen abajo siguen sin resolver ni aceptar, y por lo tanto siguen pendientes la actividad 26, el commit, los manifiestos, las sumas de control y el ZIP de entrega. Las secciones siguientes describen la comprobación del 15 de noviembre tal como se hizo; solo se actualizaron el árbol de archivos del final y las referencias a archivos retirados el 27 de noviembre.

## Comprobación en una copia temporal

Se creó un entorno virtual vacío, sin paquetes del sistema ni PYTHONPATH heredado, y se instalaron las nueve dependencias directas fijadas en requirements.txt. Python 3.12.14. Se copió el repositorio a un directorio temporal fuera del proyecto y se eliminaron allí únicamente las salidas de 2026, flags, consolidado y figuras antes de reproducirlas. Los resultados entregados de 2024 y 2025 se usaron como entradas, sin recalcularlos. La ventana BESS siguió del 1 de enero al 26 de agosto de 2026 en ambos nodos.

| Comando en la copia | Segundos | Código |
|---|---:|---:|
| `python src/cierre/paso_24_backtesting_2026.py` | 74.18 | 0 |
| `python src/cierre/paso_24b_verificar_fisica_2026.py` | 0.44 | 0 |
| `python src/cierre/flags_dias_criticos.py entrenar` | 20.39 | 0 |
| `python src/cierre/paso_26_consolidar_y_figuras.py` | 16.83 | 0 |
| `python -m pytest tests -q -p no:cacheprovider` | 5.06 | 0 |

Las ocho pruebas de flags pasaron, con diez advertencias de obsolescencia de pandas/NumPy. El verificador físico informó cero fallas y balances impresos de 0,00e+00 en los diez casos, con 17.134 horas por caso. Las reglas Base 1 y costo incurrido conservan sus incumplimientos de cierre diario preexistentes, porque esos casos no imponen el cierre del 50 %. No se cambió esa lógica.

Se compararon los 17 CSV de 2026, flags y consolidado: **9 coinciden exactamente en sus valores y 8 presentan diferencias**. No se aplicó una tolerancia para convertirlas en coincidencias. Las columnas de texto, dimensiones y nombres de columnas coinciden. Las cifras se compararon después de leer ambos CSV con la misma biblioteca.

| CSV | Columna con mayor diferencia | Máximo absoluto | Estado |
|---|---|---:|---|
| `resultados/2026/cobertura_2026.csv` | dias | 0 | Coincide |
| `resultados/2026/control_insumo_2025.csv` | horas | 0 | Coincide |
| `resultados/2026/escalera_2026.csv` | aporte_kUSD | 0.191716431443 | **Difiere** |
| `resultados/2026/mae_fuentes_2026.csv` | horas | 0 | Coincide |
| `resultados/2026/mensual_2026.csv` | aporte_kUSD | 0.191716431443 | **Difiere** |
| `resultados/2026/pares_2026.csv` | ic95_inf_kUSD | 0.560998124548 | **Difiere** |
| `resultados/2026/puente_sep_dic_2025.csv` | ciclos | 1.42108547152e-14 | **Difiere** |
| `resultados/2026/puente_sep_dic_2025_pares.csv` | ic95_sup_kUSD | 4.26325641456e-14 | **Difiere** |
| `resultados/flags/alertas_diarias.csv` | prob_critico | 0 | Coincide |
| `resultados/flags/desempeno_por_anio.csv` | año | 0 | Coincide |
| `resultados/flags/desempeno_resumen.csv` | año | 0 | Coincide |
| `resultados/flags/poder_de_cada_senal.csv` | año | 0 | Coincide |
| `resultados/flags/valor_por_nivel.csv` | valor perdido frente al techo [kUSD] | 0.19 | **Difiere** |
| `resultados/consolidado/pct_techo_mensual_2024_2026.csv` | base1 | 0 | Coincide |
| `resultados/consolidado/propuesta_vs_base2_2024_2026.csv` | propuesta menos Base 2 [kUSD] | 0.19 | **Difiere** |
| `resultados/consolidado/sensibilidades_2024_2025.csv` | año | 0 | Coincide |
| `resultados/consolidado/tabla_principal_2024_2026.csv` | aporte [kUSD] | 0.0100000000002 | **Difiere** |

La mayor diferencia monetaria observada es **0,560998124548 kUSD** en el extremo inferior del intervalo de confianza de `pares_2026.csv`. El máximo cambio de aporte agregado o mensual es **0,191716431443 kUSD**. Dos de los ocho CSV distintos solo muestran diferencias del orden de 1e-14; los demás incluyen cambios monetarios o porcentuales. No se investigó ni corrigió la causa después de detectar las diferencias. El detalle por columna, incluyendo las que coinciden, está en `resultados/verificacion/comprobacion_entrega_csv.csv`.

## Lo que quedó sin hacer por la condición de parada

No se marcó la actividad 26 como Completado. La carta Gantt, que se entrega aparte, conserva la actividad 26 En curso y la 28 Completado. No se agregó todavía la fila 31 a `00_ORDEN_DE_TRABAJO.md`, no se inicializó git, no se creó el commit de entrega, no se generaron MANIFIESTO.json ni CHECKSUMS.txt para esta carpeta y no se creó `Entrega_Hito2_SmartEnergetics_2026-11-16.zip`. Estas acciones quedaban pendientes de resolver o aceptar expresamente las diferencias. Tras la aceptación del 27 de noviembre se generaron MANIFIESTO.json y CHECKSUMS.txt; las demás siguen pendientes.

La tarea adicional del ZIP del proyecto para el equipo es independiente: puede incluir esta carpeta preliminar, con el presente estado, sin alterar los resultados. Ese ZIP no representa una entrega validada a Smart.

## Qué se copió y qué quedó fuera

Se copiaron informe final, recomendaciones y documentación técnica en DOCX y PDF, sus fuentes Markdown, la presentación v02, el guion del orador v02, el guion lámina a lámina, la Gantt vigente, todos los scripts Python directos del paquete del equipo y modelo_BESS, los siete scripts del cierre solicitados, el verificador físico, las pruebas, todos los resultados del equipo y los de 2026, flags y consolidado, las verificaciones pedidas, las once figuras del cierre, cinco gráficos adicionales y once insumos derivados. El 27 de noviembre se retiraron del repositorio los documentos, la presentación, los guiones y la Gantt, que se entregan aparte.

Quedaron fuera las entregas crudas de Smart de 02_datos y 03_modelo, los ZIP de exportación y los joblib, por la regla de datos. También quedaron fuera los perfiles solares extendidos experimentales, porque la ventana de 2026 está fijada; los scripts auxiliares del cierre no pedidos, que dependen de la estructura histórica del proyecto; las versiones v01; PROMPTS_CODEX.md; las cachés, los metadatos de Finder y los logs de reproducción. Los logs de esta comprobación y sus resultados nuevos permanecen únicamente en la copia temporal.

El paso 23 original solo genera cuatro recortes. No puede regenerar por sí solo el insumo histórico del equipo, los perfiles solares ni los umbrales y resúmenes de etapas anteriores. Se documentó la procedencia y recuperación de cada archivo en `datos/LEEME.md`, sin añadir lógica. La carpeta modelo_BESS recibida tampoco contiene src/despacho.py, requerido por sus dos ejemplos; el motor principal conserva su respaldo original y no depende de esos ejemplos.

## Rutas y privacidad

Se ajustaron 69 líneas de rutas, incluyendo rutas por defecto y representaciones de rutas en mensajes. Cada línea, con su texto antes y después, quedó registrada en `CAMBIOS_DE_RUTA.md`, que se retiró del repositorio el 27 de noviembre. No se cambiaron parámetros físicos, fórmulas, ventanas, filtros, entrenamiento ni lógica de despacho. Las líneas del registro coinciden con las de destino. En el cambio de rutas no se añadieron ni quitaron líneas en los scripts; el ajuste del 16 de noviembre agregó líneas al motor y el registro se actualizó.

Se realizaron 12 limpiezas de rutas personales: una en el reporte histórico de reproducción y once partes de diapositivas con descripciones internas de imágenes. En el PowerPoint se comprobó que la única diferencia de XML fuera del contenedor eran atributos descr de imágenes; el texto visible, la geometría y todas las demás partes se conservaron. La presentación de las carpetas originales no se modificó. No se detectaron correos, nombres de usuario personales, tokens o credenciales en el contenido inspeccionado.

Los registros de verificación mantienen referencias a las carpetas originales del proyecto y estados anteriores. Los comandos actuales son los del README y de los encabezados de los scripts. El XLSM original no contenía vbaProject.bin aunque lo referenciaba; la carta Gantt, que se entrega aparte, conserva esa condición sin pérdida de componentes.

## Árbol preparado y tamaños

El árbol siguiente lista los archivos presentes, con tamaños exactos en bytes. Incluye este informe; su longitud se estabiliza al escribirlo. Incluye los archivos de control generados tras la aceptación. El historial git sigue ausente.

```text
31_repositorio_entrega/
.gitignore  (121 bytes)
CHECKSUMS.txt  (15,307 bytes)
ESTADO_ENTREGA.md  (19,415 bytes)
LICENCIA_Y_USO.md  (1,395 bytes)
MANIFIESTO.json  (32,872 bytes)
README.md  (10,609 bytes)
datos/
  06_renovable_esperada_diaria.csv  (48,283 bytes)
  LEEME.md  (4,372 bytes)
  consolidado_2nodos.parquet  (2,823,659 bytes)
  criterios_criticos_paso10.json  (2,866 bytes)
  historial_h1_2nodos.parquet  (321,275 bytes)
  input_backtesting.parquet  (3,853,552 bytes)
  metricas_diarias_2024_paso10.csv  (721,942 bytes)
  pcp_asof_2nodos.parquet  (1,062,164 bytes)
  pcp_sistema_horario.csv  (2,096,904 bytes)
  perfil_solar_cardones.parquet  (2,971,130 bytes)
  perfil_solar_crucero.parquet  (2,971,019 bytes)
  proyeccion_servida_2nodos.parquet  (106,485 bytes)
figuras/
  01_escalera_2024_2025_2026.png  (170,456 bytes)
  02_propuesta_vs_base2_ic95.png  (183,386 bytes)
  03_pct_techo_mensual_2024_2026.png  (273,472 bytes)
  04_acumulado_2026_cardones.png  (198,940 bytes)
  05_cobertura_datos_2026.png  (84,288 bytes)
  06a_dia_normal_crucero_2025-08-13.png  (156,772 bytes)
  06b_dia_critico_cardones_2025-02-25.png  (176,984 bytes)
  07_sensibilidades.png  (249,094 bytes)
  08_flags_calendario_2024_2026.png  (75,654 bytes)
  09_flags_desempeno.png  (199,850 bytes)
  10_flags_valor_perdido.png  (116,876 bytes)
  11_sens_cierre_horizonte.png  (211,704 bytes)
  equipo/
    aporte_economico_2024.png  (120,525 bytes)
    resultado_mensual_2025.png  (86,914 bytes)
    sensibilidad_capacidad_2024.png  (135,521 bytes)
    sensibilidad_error_2024_2025.png  (151,946 bytes)
    validacion_2025_captura_techo.png  (88,860 bytes)
requirements.txt  (141 bytes)
resultados/
  2024_2025/
    README.md  (7,422 bytes)
    comparacion_casos_base/
      aporte_mensual_kusd.csv  (2,921 bytes)
      escalera.png  (134,392 bytes)
      escalera_2024_CARDONES______220.csv  (580 bytes)
      escalera_2024_CRUCERO_______220.csv  (576 bytes)
      escalera_2024_TOTAL.csv  (584 bytes)
      escalera_2025_CARDONES______220.csv  (582 bytes)
      escalera_2025_CRUCERO_______220.csv  (583 bytes)
      escalera_2025_TOTAL.csv  (587 bytes)
      pares_2024_CARDONES______220.csv  (740 bytes)
      pares_2024_CRUCERO_______220.csv  (733 bytes)
      pares_2024_TOTAL.csv  (743 bytes)
      pares_2025_CARDONES______220.csv  (755 bytes)
      pares_2025_CRUCERO_______220.csv  (735 bytes)
      pares_2025_TOTAL.csv  (753 bytes)
      pct_techo_mensual.csv  (2,205 bytes)
      pct_techo_mensual.png  (195,284 bytes)
    comparacion_techo/
      captura_congestion.csv  (333 bytes)
      captura_por_error.csv  (1,085 bytes)
      captura_por_error.png  (84,250 bytes)
      captura_techo.csv  (1,727 bytes)
      peores_dias_propuesta.csv  (1,084 bytes)
      valor_perdido_por_hora.csv  (1,015 bytes)
      valor_perdido_por_hora.png  (55,977 bytes)
    resumen_resultados_2024_2025.csv  (692 bytes)
    sens_21_error_prediccion/
      captura_vs_error.png  (77,879 bytes)
      diario.parquet  (250,209 bytes)
      tabla.csv  (1,989 bytes)
    sens_22_capacidad/
      diario.parquet  (706,685 bytes)
      tabla.csv  (3,685 bytes)
    sens_23_eficiencia/
      diario.parquet  (648,280 bytes)
      tabla.csv  (3,741 bytes)
    sens_cierre_horizonte/
      diario.csv  (5,824,926 bytes)
      propuesta_vs_base2.csv  (3,054 bytes)
      tabla.csv  (10,722 bytes)
    sens_costo_descarga/
      diario.parquet  (289,960 bytes)
      tabla.csv  (4,114 bytes)
    sens_modelos_pronostico/
      diario.parquet  (282,432 bytes)
      tabla.csv  (1,971 bytes)
    sin_bandas/
      backtesting_diario.parquet  (361,700 bytes)
      backtesting_horario.parquet  (2,562,135 bytes)
      parametros_elegidos.json  (82 bytes)
  2026/
    backtesting_diario.parquet  (198,454 bytes)
    backtesting_horario.parquet  (1,440,287 bytes)
    cobertura_2026.csv  (1,486 bytes)
    control_insumo_2025.csv  (233 bytes)
    escalera_2026.csv  (4,171 bytes)
    input_2026.parquet  (1,105,595 bytes)
    mae_fuentes_2026.csv  (760 bytes)
    mensual_2026.csv  (9,823 bytes)
    pares_2026.csv  (1,180 bytes)
    puente_sep_dic_2025.csv  (1,577 bytes)
    puente_sep_dic_2025_pares.csv  (1,027 bytes)
    resumen_2026.json  (335 bytes)
    verificacion_fisica_2026.txt  (1,643 bytes)
  consolidado/
    pct_techo_mensual_2024_2026.csv  (1,198 bytes)
    propuesta_vs_base2_2024_2026.csv  (688 bytes)
    sensibilidades_2024_2025.csv  (7,293 bytes)
    tabla_principal_2024_2026.csv  (2,141 bytes)
  flags/
    alertas_diarias.csv  (372,802 bytes)
    desempeno_por_anio.csv  (1,351 bytes)
    desempeno_resumen.csv  (902 bytes)
    modelo_flags.json  (2,623 bytes)
    poder_de_cada_senal.csv  (1,764 bytes)
    senales_diarias.parquet  (491,851 bytes)
    valor_por_nivel.csv  (1,252 bytes)
  verificacion/
    comprobacion_entrega_csv.csv  (7,271 bytes)
    estado_presentacion_v02.md  (16,037 bytes)
    presentacion_v02_area_figuras.csv  (2,013 bytes)
    pruebas_flags_resumen.md  (921 bytes)
    reproduccion_2024_2025.md  (35,765 bytes)
    validacion_ajuste_2026-11-16.csv  (28,274 bytes)
    validacion_cifras_documentos.csv  (229,180 bytes)
    validacion_presentacion_v02_cifras.csv  (53,611 bytes)
    verificacion_ajuste_2026-11-16.md  (3,262 bytes)
    verificacion_fisica_2024_2025.txt  (3,449 bytes)
    verificacion_fisica_2026.txt  (1,643 bytes)
src/
  cierre/
    construir_documentos.py  (4,844 bytes)
    flags_dias_criticos.py  (21,716 bytes)
    generar_manifiesto.py  (2,507 bytes)
    paso_23_extraer_insumos.py  (3,773 bytes)
    paso_24_backtesting_2026.py  (16,951 bytes)
    paso_24b_verificar_fisica_2026.py  (2,445 bytes)
    paso_26_consolidar_y_figuras.py  (23,474 bytes)
  motor/
    armar_input.py  (14,160 bytes)
    backtesting_con_bandas.py  (14,290 bytes)
    backtesting_sin_bandas.py  (29,129 bytes)
    comparacion_casos_base.py  (11,232 bytes)
    comparacion_techo.py  (11,102 bytes)
    descargar_pcp_gap.py  (12,066 bytes)
    diagnostico_pcp.py  (5,990 bytes)
    modelo_BESS/
      ejemplo_semana.py  (5,329 bytes)
      ejemplo_un_dia.py  (3,728 bytes)
    sens_21_error_prediccion.py  (5,505 bytes)
    sens_22_capacidad.py  (4,214 bytes)
    sens_23_eficiencia.py  (3,731 bytes)
    sens_cierre_horizonte.py  (20,597 bytes)
    sens_costo_descarga.py  (3,785 bytes)
    sens_modelos_pronostico.py  (3,946 bytes)
    unir_pcp.py  (7,537 bytes)
  verificacion/
    verificar_fisica.py  (3,368 bytes)
tests/
  test_flags.py  (4,421 bytes)
```
