# Modelo de apoyo a la programación de BESS

**Diferencias de reproducción aceptadas el 27 de noviembre.** Un día de 2026 cambia en 0,19 kUSD al reproducir con las versiones fijadas, sin alterar ninguna cifra informada. El detalle está en ESTADO_ENTREGA.md.

Entrega del Hito 2 para Smart Energetics, preparada para el 16 de noviembre de 2026. El proyecto evalúa cuánto valor puede capturar una batería asociada a una planta solar cuando decide con un pronóstico de precio, en comparación con el programa público del Coordinador y con un techo de previsión perfecta. La línea principal decide 24 horas y exige a los casos optimizados un cierre diario de al menos 50 % de energía. Los resultados recibidos se conservan, sin recalcularlos en esta carpeta.

**Ajuste del 16 de noviembre.** Esta versión incorpora las cuatro aclaraciones que envió Smart Energetics ese día: entrenamiento walk-forward del pronóstico, cierre del 50 %, disponibilidad del programa del Coordinador y costo de carga. Ninguna cifra anterior cambió. Se agregó una sensibilidad de cierre y horizonte, y el cargo adicional de carga quedó como parámetro con valor cero. El detalle está en la sección 11 de la documentación técnica, que se entrega aparte.

La propuesta captura 90,55 % del techo en 2024 y 84,88 % en 2025, sumando dos nodos, y 84,26 % en Cardones durante 2026. Frente a la Base 2 agrega +253 kUSD en 2024 (IC 95 %: 100 a 402), +453 kUSD en 2025 (IC 95 %: 288 a 620) y +300 kUSD en Cardones en 2026 (IC 95 %: 184 a 459). Estas cifras se transcriben del LEEME vigente del cierre del Hito 2.

La Base 1 captura 82,63 %, 75,64 % y 67,90 % en esos mismos ámbitos. El costo de carga incurrido captura 87,57 %, 74,15 % y 72,74 %. La Base 2 captura 88,78 %, 81,89 % y 76,03 %. En los dos nodos de 2026, las referencias sin motor capturan 66,68 % con Base 1, 70,99 % con costo incurrido y 75,08 % con Base 2.

2024 y 2025 son los resultados del equipo, sin cambios. La ventana de la corrida de 2026 permanece del 1 de enero al 26 de agosto en ambos nodos. El pronóstico reconstruido del motor para el día siguiente tiene 225 días comparables en Cardones y una cobertura insuficiente en Crucero. No se extiende la corrida. El sistema de flags, entrenado con 2024, marca en rojo días que resultan críticos el 24 % de las veces en 2025 y el 32 % en 2026, contra una tasa base de 12 %. No modifica el despacho.

## Organización del repositorio

Este repositorio contiene solo el código, con los datos que necesita y los resultados y figuras que produce. El informe final, las recomendaciones de integración, la documentación técnica, la presentación, los guiones y la carta Gantt se entregan aparte y no forman parte del repositorio. Todas las rutas de este README son relativas a la raíz del repositorio.

`src/motor/` contiene los scripts del equipo y `modelo_BESS/`. `src/cierre/` contiene los pasos 23, 24, 24b y 26, el sistema de flags, el constructor de documentos y el generador de manifiesto. `src/verificacion/` contiene el control físico independiente. `tests/` contiene las ocho pruebas de flags. Los insumos derivados están en `datos/`, los resultados en `resultados/2024_2025/`, `resultados/2026/`, `resultados/flags/` y `resultados/consolidado/`, y las figuras en `figuras/`. La evidencia de verificación está en `resultados/verificacion/` y el estado de esta entrega en `ESTADO_ENTREGA.md`.

## Instalación

La comprobación de esta entrega usa Python 3.12.14. Desde la raíz del repositorio se crea un entorno vacío y se instalan las versiones fijadas. Las rutas se resuelven a partir de los propios scripts, sin rutas personales. En Windows se activa el entorno con `.venv\Scripts\activate`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Los resultados de la comprobación en un entorno limpio, con tiempos y diferencias máximas por CSV, constan en `ESTADO_ENTREGA.md`. Con estas versiones un día de 2026 cambia en 0,19 kUSD por una elección distinta del optimizador; el equipo aceptó esa diferencia, que no altera ninguna cifra informada. La instalación no incluye modelos joblib ni requiere credenciales de Smart para reproducir los resultados con los recortes entregados.

## Reproducción de 2026 y las alertas

Los comandos siguientes escriben resultados y figuras. Conviene ejecutarlos en una copia de trabajo para mantener intacta esta entrega y sus sumas. La comprobación solicitada se realizó de ese modo.

```bash
python src/cierre/paso_24_backtesting_2026.py
python src/cierre/paso_24b_verificar_fisica_2026.py
python src/cierre/flags_dias_criticos.py entrenar
python src/cierre/paso_26_consolidar_y_figuras.py
python -m pytest tests
```

Para emitir la alerta de una fecha incluida en los insumos se usa el modelo congelado. El comando lee los datos entregados, calcula las señales disponibles al corte y escribe la alerta en la salida estándar. No modifica el despacho ni entrena de nuevo.

```bash
python src/cierre/flags_dias_criticos.py emitir --dia 2026-06-15
```

Para una fecha nueva deben actualizarse primero los insumos horarios de programa del Coordinador y precio real conocido al corte. El modelo de `resultados/flags/modelo_flags.json` por sí solo no trae datos futuros.

## Reproducción de 2024 y 2025

Los resultados históricos completos ya están entregados. Para regenerarlos en una copia, desde la raíz de este repositorio, se ejecutan los ocho comandos originales del equipo con sus rutas nuevas. La comprobación histórica previa, que detectó un desempate del optimizador en un día de Base 2, se conserva en `resultados/verificacion/reproduccion_2024_2025.md`; no se sustituyeron los resultados entregados por aquella reproducción.

```bash
python src/motor/backtesting_sin_bandas.py --evaluar-2025
python src/motor/comparacion_casos_base.py
python src/motor/comparacion_techo.py
python src/motor/sens_21_error_prediccion.py --evaluar-2025
python src/motor/sens_22_capacidad.py --evaluar-2025
python src/motor/sens_23_eficiencia.py --evaluar-2025
python src/motor/sens_modelos_pronostico.py --evaluar-2025
python src/motor/sens_costo_descarga.py --evaluar-2025
python src/verificacion/verificar_fisica.py .
```

La sensibilidad de cierre y horizonte, agregada el 16 de noviembre a pedido de Smart, se corre aparte y tarda cerca de un cuarto de hora. No modifica los resultados anteriores: escribe solo en `resultados/2024_2025/sens_cierre_horizonte/` y en `figuras/11_sens_cierre_horizonte.png`. Lee además `datos/pcp_asof_2nodos.parquet` para el segundo día del programa del Coordinador.

```bash
python src/motor/sens_cierre_horizonte.py --evaluar-2025
```

La carpeta `modelo_BESS/` recibida contiene dos ejemplos y no incluye `src/despacho.py`, que esos ejemplos importan. El backtesting principal tiene el respaldo de parámetros original y resuelve con SciPy/HiGHS. Se conserva esta condición del paquete sin inventar un motor faltante ni cambiar su lógica. Los ejemplos no se presentan como ejecutables autónomos.

## Regeneración de insumos y documentos

Los recortes ya incluidos bastan para los pasos 24, 24b, flags y 26. El paso 23 es opcional y requiere que Smart disponga las fuentes externas indicadas en `datos/LEEME.md` bajo `datos_origen/02_datos/`. Las entregas crudas no forman parte del repositorio.

```bash
python src/cierre/paso_23_extraer_insumos.py
```

El paso 23 regenera cuatro recortes. No regenera el insumo histórico del equipo, los perfiles solares ni los umbrales y resúmenes de etapas anteriores; su procedencia y recuperación están documentadas en `datos/LEEME.md`. Los scripts auxiliares de armado y descarga del equipo se conservan en `src/motor/`, pero requieren las fuentes externas que se detallan allí. No son necesarios para repetir los resultados con los datos incluidos.

`construir_documentos.py` convierte a Word y PDF los Markdown de una carpeta `docs/` en la raíz. Esa carpeta no viene en el repositorio, porque los documentos se entregan aparte; para usar el script hay que colocarla ahí. Necesita, además de las bibliotecas Python, Pandoc y LibreOffice disponibles en PATH. `generar_manifiesto.py` escribe el inventario y las sumas de control del repositorio.

```bash
python src/cierre/construir_documentos.py
python src/cierre/generar_manifiesto.py
sha256sum -c CHECKSUMS.txt
```

## Advertencias de interpretación

El pronóstico de 2024 y 2025 es una reconstrucción de laboratorio y el de 2026 un historial reconstruido, de modo que los resultados de la propuesta son una cota superior hasta probar con emisiones archivadas antes del corte. Smart confirmó que la reconstrucción de 2024 y 2025 es walk-forward: cada período se proyecta con historia anterior y queda fuera de su muestra de entrenamiento, aunque 2025 no quedó completamente fuera del entrenamiento. Con 10 % más de error la propuesta queda bajo la Base 2. La radiación de Crucero está rellenada entre enero y mayo de 2026. El perfil solar termina el 27 de agosto de 2026 y por eso la corrida no llega al 15 de septiembre. En el costo de carga incurrido, el criterio de costo (la energía que se deja de vender) está confirmado por Smart y la regla de descarga es una interpretación del equipo. El costo de carga ya está incluido en el ingreso por inyección neta; el cargo adicional por MWh cargado vale cero. La disponibilidad del programa del Coordinador antes de las 12:00 del día anterior es un supuesto confirmado por Smart como caso general.

El cierre diario del 50 % es una regla del equipo y sigue siendo la línea base. La sensibilidad muestra que, con el pronóstico de laboratorio, un cierre de 20 % o menos o un horizonte móvil de 48 horas habría sumado entre 1,2 % y 3,5 % al aporte de la propuesta, que la ventaja sobre la Base 2 se acorta al bajar el cierre (de 253 a 167 kUSD en 2024 y de 453 a 151 kUSD en 2025, sin cierre) y que con 48 horas exigir el cierre al final cambia menos de 5 kUSD al año.

Los valores anteriores y estas advertencias se transcriben del LEEME del cierre. El resumen histórico del equipo conserva 13.014 kUSD por el doble redondeo descrito en aquel LEEME; el informe final y la presentación usan 13.013 kUSD. No se alteró ese CSV histórico.

## Equipo y uso

Grupo 05, IEE3112, Pontificia Universidad Católica de Chile (PUC): Pablo Pérez, Domingo Lecaros, Matías Zañartu, Carlos Moreno y Maximiliano Ormeño. Contraparte: Smart Energetics. La fecha de esta entrega es el 16 de noviembre de 2026. Las condiciones de procedencia y uso están en `LICENCIA_Y_USO.md`.
