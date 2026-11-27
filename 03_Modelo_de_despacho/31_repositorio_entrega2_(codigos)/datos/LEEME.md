# Procedencia de los insumos derivados

Los archivos de esta carpeta son las copias de trabajo que necesita el cierre del Hito 2. No contienen entregas completas de Smart ni modelos joblib. La corrida BESS conserva la ventana del 1 de enero al 26 de agosto de 2026 en ambos nodos. Los perfiles extendidos experimentales quedaron fuera.

## Cuatro recortes regenerables con el paso 23

Con acceso autorizado a las fuentes, Smart puede colocar los archivos originales en las rutas externas que se muestran abajo y ejecutar `python src/cierre/paso_23_extraer_insumos.py` desde la raíz del repositorio. El script conserva su filtro por Crucero 220 y Cardones 220, sus columnas y su lógica. Solo se cambiaron las rutas de entrada y salida. Los nombres históricos de las entregas se conservan para que las fuentes puedan identificarse.

| Archivo derivado incluido | Entrega o fuente externa necesaria | Regeneración |
|---|---|---|
| `consolidado_2nodos.parquet` | `datos_origen/02_datos/entrega 25:09/consolidado_nodo_hora.parquet`, consolidado de Smart hasta 15-sep-2026 | Paso 23, función `consolidado`: dos nodos, columnas declaradas y fechas desde noviembre de 2023 |
| `historial_h1_2nodos.parquet` | `datos_origen/02_datos/entrega 25:09/historial_proyecciones_h1.parquet`, historial reconstruido del motor | Paso 23, función `simple`, filtro por los dos nodos |
| `proyeccion_servida_2nodos.parquet` | `datos_origen/02_datos/entrega 25:09/proyeccion_servida.parquet`, proyecciones publicadas | Paso 23, función `simple`, filtro por los dos nodos |
| `pcp_asof_2nodos.parquet` | `datos_origen/02_datos/datos adicionales 20:10/pcp_asof_historico.parquet`, programa del Coordinador con corte | Paso 23, función `simple`, barras PCP Crucero220 y Cardones220 |

## Insumos que el paso 23 original no genera

Los archivos siguientes se incluyen ya derivados. El paso 23 no tiene lógica para reconstruirlos. No se añadió esa lógica en la entrega, pues el encargo limita los cambios a rutas. Para rehacerlos desde origen se necesita el proyecto de preparación de datos y sus fuentes, o recuperar estas mismas copias del drive del equipo.

| Archivo incluido | Procedencia del proyecto y de los datos | Recuperación o regeneración previa |
|---|---|---|
| `input_backtesting.parquet` | Paquete del equipo del 15-nov-2026. El armado usa resultados de entrenamiento de Smart (entrega adicional 09), PCP del Coordinador y perfiles solares | Copia del paquete del equipo. `src/motor/armar_input.py` requiere `datos_origen/09_adicional_resultados_entrenamiento/09_adicional_resultados_entrenamiento/resultados_entrenamiento.parquet`, `datos_origen/pcp_gap/pcp_crucero_cardones_2024_2025.csv` y los perfiles solares entregados |
| `perfil_solar_crucero.parquet`, `perfil_solar_cardones.parquet` | `18_perfil_solar/`, derivados del recorte de radiación y los parámetros del activo; el script original usa `14_congestion_regional/recorte_56_nodos.parquet` y el catálogo de nodos de Smart de `datos adicionales 1:10` | Recuperar los perfiles de `18_perfil_solar/` del drive o regenerar en el proyecto original con `01_scripts/paso_15_perfil_solar.py`. No usar los perfiles extendidos experimentales |
| `criterios_criticos_paso10.json` | `13_dias_tipo_cmg/10_resultados.json`, umbrales de 2024 del paso 10 sobre precios históricos de Smart | Recuperar el JSON del paso 10; se incluye la copia congelada usada por flags |
| `metricas_diarias_2024_paso10.csv` | Métricas diarias de 2024 del paso 10, `13_dias_tipo_cmg/01_metricas_diarias.csv` | Recuperar el recorte de métricas del cierre o rehacer el paso 10 en el proyecto original |
| `06_renovable_esperada_diaria.csv` | `17_renovable_esperada/`, agregado diario de los insumos del SEN entregados por Smart | Recuperar el agregado o rehacer `01_scripts/paso_14_renovable_esperada.py` en el proyecto original |
| `pcp_sistema_horario.csv` | Archivo liviano del programa agregado del sistema, entrega `02_datos/datos adicionales 20:10/` | Recuperar ese archivo del drive o la copia usada por el cierre |

Los recortes de precios, PCP e historial pueden incluir fechas posteriores a agosto para la cobertura y los flags. Esa disponibilidad no cambia la ventana de la simulación BESS. `resultados/2026/input_2026.parquet` es una salida ya entregada del paso 24 y se vuelve a generar al ejecutar ese paso en una copia.
