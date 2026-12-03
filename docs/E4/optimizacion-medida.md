# Optimización medida: antes vs. después

Todas las cifras salen de mediciones reproducibles del repositorio (benchmark, reportes del pipeline, historial de
GitHub Actions y bitácora de captura). Ninguna es estimada a mano.

## 1. Rendimiento del pipeline (E3)

Benchmark A/B con `src/benchmark.py`: 7 repeticiones por versión, cada una en un proceso nuevo y de forma
intercalada. Antes = commit [`d8ba5e4`](https://github.com/Chonitoo/observatorio-turismo/commit/d8ba5e4); después =
commit [`230bea0`](https://github.com/Chonitoo/observatorio-turismo/commit/230bea0). Detalle:
[`reports/E3/comparativa.md`](../../reports/E3/comparativa.md).

| Dimensión | Métrica | Antes | Después | Cambio |
|---|---|---:|---:|---:|
| Tiempo | Ejecución total del pipeline (mediana, s) | 14.24 | 9.61 | **−32.5 %** |
| Tiempo | Etapa de escritura (s, instrumentado) | 9.25 | 0.15 | **−98.4 %** |
| Tiempo | Lectura de Bronce (s, instrumentado) | 6.08 | 1.78 | **−70.8 %** |
| Recursos | Memoria pico del proceso (MB) | 352.4 | 313.3 | −11.1 % |
| Recursos | Memoria pico de Python (MB) | 244.6 | 171.1 | −30.0 % |
| Errores | Registros inválidos generados por el propio pipeline | 1 | 0 | **−100 %** |
| Errores | Errores que llegaban hasta la capa Oro | 2 | 0 | **−100 %** |
| Calidad | Archivos que cambiaban sin datos nuevos (no determinismo) | 2 | 0 | **−100 %** |

## 2. Confiabilidad de la automatización (GitHub Actions)

Historial público: https://github.com/Chonitoo/observatorio-turismo/actions

| Métrica | Antes (corridas #6–#7, 27/11) | Después (corridas #8–#10, 27/11 → 02/12) | Corrección aplicada |
|---|---:|---:|---|
| Corridas exitosas | 0 de 2 | **3 de 3** | #6 falló por `pyarrow` ausente en `requirements.txt`; #7, porque el DENUE 11/2026 cambió sus encabezados a mayúsculas. Se fijaron dependencias, se normalizaron encabezados y se agregó una verificación explícita de esquema |
| Dependencias faltantes detectadas antes de Actions | — | `openpyxl` (detectado en la prueba local del 02/12 y agregado antes de la corrida #10) | Prueba de humo del tablero en 5 destinos antes de cada envío |

## 3. Calidad y vigencia de los datos (E4)

| Métrica | Antes (commit [`c484f3b`](https://github.com/Chonitoo/observatorio-turismo/commit/c484f3b)) | Después (commit [`29f70b5`](https://github.com/Chonitoo/observatorio-turismo/commit/29f70b5) y siguientes) | Fuente de la medición |
|---|---:|---:|---|
| Último mes con dato oficial | dic-2024 | **sep-2026** (+21 meses) | `serie_ocupacion_destino.csv` |
| Meses del pronóstico que aún no ocurren (al 02/12/2026) | 0 de 12 (pronosticaba 2025) | **10 de 12** (oct-2026 a sep-2027; oct y nov ya pasaron pero aún no tienen dato oficial) | `pronostico_destino_mes.csv` |
| Registros con linaje hasta su archivo y fila | 34,471 | **35,767** (100 % de los ids de Oro) | `reports/E2/linaje.json` |
| Concordancia de la fuente nueva con la histórica (2024) | — | **94.7 %** de 753 pares dentro de ±2 pts; r = 0.994 | `reports/E4/validacion_monitoreo.json` |
| Celdas vacías apartadas con motivo (no imputadas en silencio) | — | 130 de 4,032 | puerta `M_entrada` |

## 4. Precisión del pronóstico

Se compara el método publicado contra la referencia «mismo mes del año anterior» **en la misma ventana de
validación** (último año real, fuera de muestra), mediana de los 64 destinos. Las dos filas usan ventanas distintas
(2024 y oct-2025 a sep-2026), así que se comparan dentro de cada fila y no entre filas.

| Versión | Candidatos | Error mediano de la referencia (pts) | Error mediano del método publicado (pts) | Mejora |
|---|---|---:|---:|---:|
| Antes (`c484f3b`, valida 2024) | SARIMAX o ingenuo | 3.91 | 3.51 | −10.2 % |
| Después (valida oct-2025 a sep-2026) | SARIMAX, ingenuo, ensamble o **Holt-Winters** | 4.33 | **3.41** | **−21.2 %** |

Con cuatro candidatos, el ensamble fue el mejor en 20 destinos, SARIMAX en 19, Holt-Winters en 15 y el ingenuo en 10
(`reports/E4/pronostico_metricas.json`). En Manzanillo, Holt-Winters bajó el error de validación de 5.31 (ingenuo) y
4.76 (ensamble) a 3.93 pts; el análisis completo está en `laboratorio/01_series_tiempo.ipynb`.

## Cómo reproducir

```bash
python -m src.benchmark          # sección 1 (compara dos commits)
python -m src.pipeline.ejecutar  # reportes de calidad, faltantes y linaje
python -m src.pronostico         # sección 4
```
