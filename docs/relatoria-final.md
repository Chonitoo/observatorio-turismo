# Relatoría final · Observatorio de Ocupación Hotelera de Colima

Equipo: Maximiliano Encarnación Velázquez Rodríguez (proyecto individual) · Periodo: 10 de noviembre al 4 de
diciembre de 2026 · Repositorio: https://github.com/Chonitoo/observatorio-turismo

## 1. Qué nos propusimos

Construir un observatorio que le diga a un hotel de Manzanillo **cuánto se va a llenar su destino en los próximos 12
meses, con su rango probable, y qué hacer al respecto**, con datos oficiales que se capturen, limpien y validen solos,
y que cualquier cifra se pueda rastrear hasta su archivo de origen. Metas medibles: captura automática diaria con
disponibilidad ≥ 95 %, 100 % de trazabilidad en la capa Oro, pronóstico elegido por su error en datos no vistos y
mejor que la referencia ingenua, y dataset publicado con licencia abierta.

## 2. Qué hicimos (cronología)

Responsable de todas las actividades: el autor. Las horas salen de `calidad/tiempo-maximiliano.csv`.

| Etapa | Fechas | Qué se hizo | Horas |
|---|---|---|---:|
| E0 · Arranque | 10/11 | Sector y región; revisión de robots.txt y términos; extractor ético; captura automática con GitHub Actions; entrevista telefónica de 22 min con un gerente de operaciones de un hotel 4★ de Manzanillo; propuesta y tres preguntas analíticas | 1.7 |
| E1 · Datos de confianza | 11/11 – 14/11 | Pipeline Bronce → Plata → Oro; puerta de calidad con Pandera y cuarentena con motivo; diagnóstico de faltantes (MCAR rechazado) e imputación sólo de huecos cortos; atípicos por consenso IQR / Z robusto; normalización, discretización, reducción e integración con Banxico | 2.8 |
| E2 · Fuente especializada | 15/11 – 23/11 | DENUE y Marco Geoestadístico del INEGI con GeoPandas; exclusión de 15 columnas personales; linaje Oro → Bronce; declaración de ética | 2.3 |
| E3 · Optimización y dataset | 24/11 – 30/11 | Benchmark A/B (−32.5 % de tiempo, −30 % de memoria, errores en Oro de 2 a 0); dataset CC BY 4.0 con datasheet; primer tablero | 3.5 |
| E4 · Cierre | 01/12 – 04/12 | Serie 2025-2026 (Monitoreo Hotelero) validada contra 2024; pronóstico de los próximos 12 meses; tablero ejecutivo con plan de acción; laboratorio estadístico (4 modelos de series, experimento factorial, PCA y MANOVA); sistema de calidad (fiabilidad, seguridad, cobertura 66 %, ISO 25010/25012); Demo Day, reporte técnico y reporte de inteligencia | 2.5 |
| **Total** | | | **12.8** |

## 3. Qué decidimos y por qué

1. **Respetar el bloqueo 403 de DataTur en lugar de evadirlo.** El servidor de datos abiertos bloquea clientes
   automatizados fuera de México. Alternativas descartadas: cambiar User-Agent o usar un proxy. Se registra como
   `bloqueado`, se usa una copia manual legítima con su huella SHA-256 y, para los meses recientes, una fuente oficial
   que sí permite la descarga automática.
2. **Integrar el Monitoreo Hotelero 2025-2026.** La base abierta terminaba en 2024 y el pronóstico cubría un año que
   ya había pasado. Alternativa descartada: pronosticar desde 2024 y explicarlo. Se integró la fuente mensual y se
   validó contra 2024 (94.7 % de pares dentro de ±2 puntos).
3. **Elegir el modelo por su error y no por sofisticación.** Se compararon suavizamiento simple, Holt, Holt-Winters,
   SARIMA/SARIMAX, ingenuo estacional y un ensamble en los 12 meses que el modelo no vio. Holt-Winters con el régimen
   pospandemia ganó en Manzanillo (MAE 3.93 contra 5.31 de la referencia) y se publica en el tablero; SARIMAX gana en
   otros destinos.
4. **Exclusión en vez de seudonimización para los datos personales del DENUE.** El análisis no necesita nombres ni
   teléfonos: no conservarlos es la protección más fuerte.

## 4. Qué salió mal y cómo lo corregimos

| Defecto (registro) | Qué pasó | Corrección |
|---|---|---|
| #2 | DataTur responde 403 a clientes automatizados | Estado `bloqueado` sin evasión y semilla manual documentada |
| `pyarrow` sin declarar | La corrida #6 de Actions falló | Dependencias declaradas con versión fija; prueba en entorno limpio |
| Cambio de esquema del DENUE 11/2026 | La corrida #7 falló por encabezados en mayúsculas | Normalización de encabezados y verificación explícita del esquema |
| Pronóstico desactualizado | El pronóstico cubría 2025 | Serie 2025-2026 integrada y validada |
| Total de registros duplicado | El tablero sumaba dos veces el Monitoreo (42,643 en vez de 38,612) | Corregido en tablero, pitch y guía |
| Dependencias vulnerables | `pip-audit` encontró fallas en `requests` y `pytest` | Actualizadas a versiones corregidas; 0 vulnerabilidades |

## 5. Qué aprendimos

### Ingeniería de Datos
Antes de rellenar faltantes hay que entender por qué faltan: el diagnóstico estadístico decidió qué huecos se
imputaban y cuáles no. Una puerta de calidad que aparta lo que falla, con su motivo, vale más que una que lo borra. Y
la automatización se rompe por detalles pequeños (una dependencia sin declarar, un cambio de mayúsculas en una
fuente), por eso las pruebas y las verificaciones de esquema son parte del sistema, no un extra. Ejemplo: la corrida #7
se detuvo antes de contaminar Plata cuando el DENUE cambió su formato.

### Análisis Estadístico
Un modelo más sofisticado no es necesariamente mejor: en Manzanillo, Holt-Winters superó a SARIMA porque el SARIMA
sobrerreaccionó en septiembre. También aprendí que los supuestos importan: cuando los residuos del experimento o los
datos del MANOVA no cumplieron normalidad, se confirmaron las conclusiones con pruebas de permutación. El experimento
factorial mostró que el efecto de comprimir depende del formato (interacción), algo que un análisis factor por factor
no habría visto.

### Calidad en los Sistemas de Información
Medir en lugar de suponer: la disponibilidad real fue 99.78 %, pero la tasa de éxito por corrida (80 %) no alcanzó la
meta por un solo incidente, y eso sólo se ve con las bitácoras. El registro de defectos mostró que la mayoría se
inyectó al codificar y se detectó en pruebas, y que los más caros vinieron de interfaces con fuentes externas.

## 6. Evidencias

- Etiquetas de cada entrega: [`e0`](https://github.com/Chonitoo/observatorio-turismo/tree/e0),
  [`e1`](https://github.com/Chonitoo/observatorio-turismo/tree/e1),
  [`e2`](https://github.com/Chonitoo/observatorio-turismo/tree/e2),
  [`e3`](https://github.com/Chonitoo/observatorio-turismo/tree/e3),
  [`e4`](https://github.com/Chonitoo/observatorio-turismo/tree/e4).
- Commits clave: [`fde23fe`](https://github.com/Chonitoo/observatorio-turismo/commit/fde23fe) (pipeline y puerta de
  calidad), [`40fd9b4`](https://github.com/Chonitoo/observatorio-turismo/commit/40fd9b4) (fuente geoespacial y linaje),
  [`1599b96`](https://github.com/Chonitoo/observatorio-turismo/commit/1599b96) (optimización),
  [`29f70b5`](https://github.com/Chonitoo/observatorio-turismo/commit/29f70b5) (serie 2025-2026),
  [`32ba9d5`](https://github.com/Chonitoo/observatorio-turismo/commit/32ba9d5) y
  [`5da5fb7`](https://github.com/Chonitoo/observatorio-turismo/commit/5da5fb7) (laboratorio estadístico),
  [`e25f6b1`](https://github.com/Chonitoo/observatorio-turismo/commit/e25f6b1) (sistema de calidad).
- Cuadernos: `docs/E1/limpieza.ipynb`, `docs/E2/geoespacial_linaje.ipynb`, `laboratorio/01_series_tiempo.ipynb`,
  `laboratorio/02_experimento_factorial.ipynb`, `laboratorio/03_multivariado.ipynb`.
- Relatorías de etapa: `docs/relatoria-E1.md`, `docs/relatoria-E2.md`, `docs/relatoria-E3.md`.
- Corridas automáticas: https://github.com/Chonitoo/observatorio-turismo/actions

## Uso de IA generativa

Se usó **Claude (Anthropic)** como asistente de programación y redacción durante todo el proyecto: para escribir y
depurar código (extractores, pipeline, pruebas, tablero y laboratorio estadístico), proponer la estructura de los
documentos y revisar el repositorio como auditor en la pre-auditoría. Las decisiones del proyecto (sector, cliente,
fuentes, qué publicar), la entrevista de campo, la ejecución y verificación de los resultados y los aprendizajes de
cada etapa son del autor, que puede explicar cada parte en la defensa.
