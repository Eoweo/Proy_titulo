# Modelo de apoyo a la programación de carga y descarga de BESS en activos solares

**IEE3112, Grupo 05, Pontificia Universidad Católica de Chile · Contraparte: Smart Energetics · Noviembre de 2026**

## Qué es esta entrega

Es un modelo que decide el día anterior cómo cargar y descargar una batería asociada a una planta solar. Usa como entrada la proyección de costo marginal del motor de Smart Energetics y entrega, para cada hora del día siguiente, cuánto cargar desde el sol, cuánto descargar, cuánto inyectar y cuánto recortar.

Incluye además la evaluación histórica del modelo en 2024, 2025 y enero a agosto de 2026, comparado con reglas simples y con el programa del Coordinador, y un sistema de alertas que avisa cuándo el día siguiente puede ser crítico.

Activo evaluado (sección 7.1 de las bases de diseño): planta solar de 63,394 MWp y 60 MW; batería de 240,72 MWh y 60 MW (4 horas), con eficiencias de 93 % en la carga y 94,1 % en la descarga; límite de 60 MW en el punto de conexión; nodos Crucero 220 y Cardones 220; solo arbitraje de energía.

## Los resultados en una tabla

| Indicador | 2024 (dos nodos) | 2025 (dos nodos) | 2026, enero a agosto (Cardones) |
| --- | --- | --- | --- |
| Propuesta: % del techo capturado | 90,55 % | 84,88 % | 84,26 % |
| Base 2 (mismo optimizador con el programa del Coordinador) | 88,78 % | 81,89 % | 76,03 % |
| Ventaja de la propuesta sobre la Base 2 | +253 kUSD (IC 95 %: 100 a 402) | +453 kUSD (IC 95 %: 288 a 620) | +300 kUSD (IC 95 %: 184 a 459) |

Hay que leerlos con tres cuidados. Son una cota superior, porque el pronóstico de 2024 y 2025 es una reconstrucción de laboratorio. Con 10 % más de error en el pronóstico, la ventaja sobre la Base 2 desaparece. Por eso se recomienda operar primero en sombra, con las emisiones del motor archivadas antes del corte.

## Qué hay en esta entrega

| Carpeta | Contenido | Para quién |
| --- | --- | --- |
| [`01_Documentos_finales`](01_Documentos_finales/) | Informe final, presentación final, recomendaciones de integración y documentación técnica | Todos |
| [`02_Documentos_complementarios`](02_Documentos_complementarios/) | Registro de supuestos, matriz de cumplimiento y cumplimiento del protocolo de evaluación | Quien revise el encargo |
| [`03_Modelo_de_despacho`](03_Modelo_de_despacho/) | Código del motor, insumos, resultados, figuras y pruebas. Tiene su propio README | Equipo técnico |
| [`04_Anexos_tecnicos`](04_Anexos_tecnicos/) | Código del Hito 1 que generó insumos del modelo y variante del motor con horizonte de 48 horas | Equipo técnico |

## Por dónde empezar

- Para entender qué se hizo y qué se concluye (15 minutos): la presentación final y el resumen ejecutivo del informe final, ambos en [`01_Documentos_finales`](01_Documentos_finales/).

- Para revisar que el encargo esté cubierto: la matriz de cumplimiento y el registro de supuestos, en [`02_Documentos_complementarios`](02_Documentos_complementarios/).

- Para usar o revisar los resultados: [`03_Modelo_de_despacho/resultados/consolidado`](03_Modelo_de_despacho/resultados/consolidado/), que reúne en cuatro tablas el aporte y el % del techo por caso, la ventaja sobre la Base 2, la captura mensual y las sensibilidades.

- Para correr o integrar el código: el README de [`03_Modelo_de_despacho`](03_Modelo_de_despacho/), la documentación técnica y las recomendaciones de integración.

## Qué no incluye

- Los datos completos ni los modelos de Smart Energetics. Son de la empresa y no se redistribuyen; solo se incluyen los recortes de los dos nodos que el modelo necesita.

- Pagos por potencia, servicios complementarios, degradación de la batería ni dimensionamiento de la inversión. Quedaron fuera del alcance desde el inicio.

- Una puesta en producción. El modelo está validado por simulación histórica (TRL 4). Los pasos para integrarlo están en las recomendaciones de integración.

- Los documentos del Hito 1 (informe, caso de estudio, despacho del Coordinador y guía del motor predictor), que Smart Energetics recibió el 23 de octubre de 2026.

## Glosario mínimo

| Término | Significado |
| --- | --- |
| CMg | Costo marginal de la energía en un nodo y una hora (USD/MWh). |
| PCP | Programa de Corto Plazo del Coordinador: su programación pública del día siguiente, que incluye un precio. |
| Corte de las 12:00 | Todo lo del día D se decide a las 12:00 del día anterior, solo con la información conocida a esa hora. |
| Base 0 | Planta sin batería, que vende el sol directo. Es la referencia cero del aporte. |
| Base 1 | Regla fija: carga de 10 a 16 h y descarga de 19 a 23 h. |
| Costo de carga incurrido | Regla que descarga cuando el precio supera el costo de lo almacenado. |
| Base 2 | El mismo optimizador de la propuesta, pero decidiendo con el PCP del Coordinador. |
| Propuesta | El optimizador decidiendo con el pronóstico del motor de CMg de Smart. |
| Techo | El optimizador con el precio real (previsión perfecta). Es el máximo alcanzable. |
| Aporte | Ingreso de un caso menos el de la Base 0. |
| % del techo | Aporte de un caso dividido por el aporte del techo. Permite comparar años y nodos. |
| Cierre del 50 % | Cada día termina con al menos 120,36 MWh almacenados. Es una regla del equipo. |
| Día crítico | Día de precio alto o de diferencial extremo, aproximadamente uno de cada diez. |
| Alertas (flags) | Nivel verde, amarillo o rojo del día siguiente. Solo avisan; no cambian el despacho. |

## Equipo

Grupo 05, IEE3112, Pontificia Universidad Católica de Chile: Pablo Pérez, Domingo Lecaros, Matías Zañartu, Carlos Moreno y Maximiliano Ormeño.

Para verificar que los archivos llegaron completos, use el archivo [`CHECKSUMS.txt`](CHECKSUMS.txt) que está en la raíz de la entrega.
