# Entrega E4 · Observatorio de Ocupación Hotelera de Colima

Equipo: Maximiliano Encarnación Velázquez Rodríguez (individual, `@Chonitoo`) · Etiqueta: `e4` · Tablero:
`python -m streamlit run dashboard/app.py` (local; ver la guía de operación)

## Resumen en tres líneas

Observatorio que pronostica la ocupación hotelera de Manzanillo y otros 63 destinos para los próximos 12 meses y la
convierte en un plan de acción con fechas. Datos oficiales (SECTUR, Banxico, INEGI) capturados a diario, limpiados en
capas Bronce → Plata → Oro con puertas de calidad y 100 % rastreables. Para Manzanillo se espera 60.1 % de ocupación
(oct 2026 – sep 2027), con un modelo que se equivoca ±3.9 puntos en datos no vistos.

## Demo Day y reporte final (rúbrica común)

| Criterio | Evidencia | Nota |
|---|---|---|
| Pitch (7 min, tres preguntas del cliente) | Presentación en línea (enlace en el registro de entrega); guion por diapositiva en la guía del expositor | Responde de dónde salen los datos, cómo se sabe que es cierto y por qué confiar |
| Demo en vivo | `dashboard/app.py`; pipeline en vivo con `python -m src.pipeline.ejecutar`; [`docs/E4/plan-b-demo.md`](plan-b-demo.md) | El tablero no depende de APIs en vivo |
| Reporte de inteligencia (2 páginas) | [`docs/E4/reporte-inteligencia.pdf`](reporte-inteligencia.pdf) | Tres hallazgos con incertidumbre y recomendaciones |
| Reporte técnico y relatoría final | [`docs/reporte-final.pdf`](../reporte-final.pdf) · [`docs/relatoria-final.md`](../relatoria-final.md) | Guía de operación para un tercero |
| Preguntas cruzadas | [`docs/E4/defensa-jurado.md`](defensa-jurado.md) | Proyecto individual: el autor responde por las tres materias |
| Modelo de negocio | Sección 15 del reporte técnico | Cliente, precio (supuesto) y costo de operación |
| Bono Sello TDL | [`docs/calidad/sistema-calidad.md`](../calidad/sistema-calidad.md) §9 | Los seis criterios con evidencia (salvedad: sin auditoría externa) |
| Video de 2 minutos | Pendiente de grabar por el autor | — |

## Ingeniería de Datos

| Criterio | Evidencia | Nota |
|---|---|---|
| Captura multifuente diaria | [`.github/workflows/captura.yml`](../../.github/workflows/captura.yml), [`src/extractores/`](../../src/extractores) | Diaria ligera + completa lunes y día 5 |
| Almacén por capas con puertas de calidad | [`src/pipeline/`](../../src/pipeline), `data/bronze` · `silver` · `gold` · `quarantine` | Puertas R1–R6, G1–G2, M1–M2, O1 |
| Fuente especializada, ética y linaje | [`docs/etica-datos.md`](../etica-datos.md), [`docs/E4/ficha-tecnica-fuentes.md`](ficha-tecnica-fuentes.md), `data/gold/linaje_oro.csv` | 100 % trazable; 0 datos personales |
| Optimización medida | [`docs/E4/optimizacion-medida.md`](optimizacion-medida.md), [`laboratorio/02_experimento_factorial.ipynb`](../../laboratorio/02_experimento_factorial.ipynb) | −32.5 % de tiempo del pipeline; Parquet + zstd 80 % más rápido |
| Dataset publicado | [`dataset/`](../../dataset) (v1.1.0, CC BY 4.0), [`docs/E3/datasheet.md`](../E3/datasheet.md) | Frictionless 7/7 tablas válidas |

## Análisis Estadístico

| Criterio | Evidencia | Nota |
|---|---|---|
| Series de tiempo: descomposición, Dickey-Fuller, ACF/PACF, 4 modelos, selección por error, Ljung-Box | [`laboratorio/01_series_tiempo.ipynb`](../../laboratorio/01_series_tiempo.ipynb) | Holt-Winters gana (MAE 3.93, RMSE 4.90, MAPE 6.8 %) |
| Pronóstico publicado con intervalo y frase para el cliente | Tablero, pestaña Resumen y decisión; `src/pronostico.py` | 4 candidatos por destino; error mediano 3.41 pts |
| Experimento factorial 2³, dos factores con interacción, 2⁴ vs. 2⁴⁻¹, confirmación | [`laboratorio/02_experimento_factorial.ipynb`](../../laboratorio/02_experimento_factorial.ipynb) | Ruta ingeniería sobre el propio pipeline |
| Normalidad multivariada, PCA, MANOVA y mapa en el tablero | [`laboratorio/03_multivariado.ipynb`](../../laboratorio/03_multivariado.ipynb); tablero, pestaña Perfiles | Pillai 0.88, p < 0.001 (confirmado por permutación) |
| Supuestos (puerta 3) | Ljung-Box/ARCH en series; permutación en el experimento y el MANOVA | Se usan métodos robustos cuando un supuesto falla |

## Calidad en los Sistemas de Información

| Criterio | Evidencia | Nota |
|---|---|---|
| Fiabilidad y disponibilidad medidas | `reports/calidad/metricas_calidad.json` (`python -m src.fiabilidad`) | Disponibilidad 99.78 %, MTBF 518.5 h, MTTR 1.1 h |
| Seguridad | [`docs/calidad/sistema-calidad.md`](../calidad/sistema-calidad.md) §3 | pip-audit 0 vulnerabilidades; 0 secretos en 41 commits |
| Plan SQA, requerimientos, ISO 25010/25012, modelos de proceso, PSP, tendencias | [`docs/calidad/sistema-calidad.md`](../calidad/sistema-calidad.md) | Versión compacta |
| Pruebas e integración continua | [`tests/`](../../tests) (49 pruebas, cobertura 66 %), GitHub Actions | Las pruebas corren antes de cada captura |
| Registros PSP | [`calidad/`](../../calidad) | Tiempo y 25 defectos |

## Relatoría

[`docs/relatoria-final.md`](../relatoria-final.md) (E0 a E4, seis preguntas, una reflexión por materia y declaración
de uso de IA). Relatorías de etapa: [`E1`](../relatoria-E1.md), [`E2`](../relatoria-E2.md), [`E3`](../relatoria-E3.md).
