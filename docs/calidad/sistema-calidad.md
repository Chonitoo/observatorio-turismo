# Sistema de calidad del observatorio

Resumen del aseguramiento de calidad del Observatorio de Ocupación Hotelera de Colima. Todas las cifras son
medidas: salen de `reports/calidad/metricas_calidad.json` (`python -m src.fiabilidad --actualizar`), de
`pytest --cov`, de `pip-audit` y de los registros PSP en `calidad/`. Proyecto individual: el autor cumple todos los
roles, por lo que la revisión independiente se apoya en controles automáticos (pruebas, puertas e integración
continua) y en un asistente de IA como revisor.

## 1. Plan SQA (estructura IEEE 730, versión compacta)

| Sección | Cómo se cumple en el observatorio |
|---|---|
| Propósito y alcance | Asegurar que cada cifra publicada (tablero, dataset, reporte) sea correcta, actual y rastreable. Alcance: extractores, pipeline Bronce → Plata → Oro, pronóstico, laboratorio estadístico, tablero y dataset |
| Roles | Autor único: desarrollo, revisión y publicación. Revisión independiente sustituida por pruebas automáticas, puertas de calidad, GitHub Actions y revisión asistida por IA (declarada) |
| Estándares y métricas | PEP 8; Pandera para esquemas; Frictionless para el dataset; ISO/IEC 25010 y 25012 (secciones 4 y 5); PSP para tiempo y defectos |
| Revisiones y auditorías | Revisión de cada cambio antes del commit; pre-auditoría de los 4 puntos críticos (`docs/E4/checkin-consolidacion.pdf`) |
| Pruebas | 49 pruebas (unitarias, del laboratorio y de integración de punta a punta), cobertura 66 % |
| Reporte de problemas y acciones correctivas | Registro de defectos `calidad/defectos-maximiliano.csv` (25 defectos con fase de inyección, de remoción y tiempo de corrección); cuarentena de datos con motivo |
| Herramientas | pytest, pytest-cov, pandera, frictionless, pip-audit, búsqueda de secretos en el historial, GitHub Actions |
| Control de versiones | Git y GitHub; una etiqueta por entrega (`e0` … `e4`); commits automáticos de datos firmados como `captura-bot` |
| Riesgos | Cambio de formato de una fuente (verificación de esquema), bloqueo de acceso (registro sin evasión), datos preliminares (validación cruzada), dependencia vulnerable (pip-audit) |

## 2. Requerimientos verificables

| ID | Requerimiento | Cómo se comprueba |
|---|---|---|
| RQ1 | La captura corre sola al menos una vez al día | Workflow con cron diario; historial de Actions |
| RQ2 | Ningún registro inválido llega a Plata u Oro | Puertas Pandera; `tests/test_integracion.py` verifica entrada = válidos + cuarentena |
| RQ3 | Cada cifra de Oro se rastrea hasta su archivo y fila | `linaje.verificar()` = íntegro; trazabilidad 100 % |
| RQ4 | El pronóstico se elige por error en datos no vistos | `tests/test_pronostico.py::test_metodo_elegido_por_validacion` |
| RQ5 | Ningún dato personal se publica | `tests/test_e2_linaje_geo.py::test_privacidad_sin_columnas_personales` y control del publicador |
| RQ6 | El dataset publicado es válido y tiene licencia abierta | Frictionless en cada corrida; `dataset/LICENSE.md` (CC BY 4.0) |
| RQ7 | No hay secretos en el repositorio | Búsqueda en todo el historial (sección 3) |

## 3. Fiabilidad, disponibilidad y seguridad (medidas)

| Métrica | Valor | Objetivo E0 |
|---|---:|---:|
| Periodo observado | 10/11/2026 → 02/12/2026 (519.7 h) | — |
| Corridas de Actions | 10 (8 exitosas, 80 %) | ≥ 95 % ⚠️ |
| Incidentes | 1 (27/11: corridas #6 y #7; `pyarrow` sin declarar y cambio de esquema del DENUE) | — |
| MTTR | 1.12 h | — |
| MTBF | 518.5 h | — |
| **Disponibilidad A = MTBF / (MTBF + MTTR)** | **99.78 %** | ≥ 95 % ✅ |
| Corridas programadas exitosas | 3 de 3 (100 %) | — |
| Éxito de captura por fuente | Monitoreo 100 %, DENUE 100 %, Marco Geoestadístico 100 %, Banxico 90 % (1 error), DataTur histórico: bloqueo 403 registrado sin evasión | — |
| Vulnerabilidades en dependencias (pip-audit) | 0 (se actualizaron `requests` 2.32.3 → 2.33.0 y `pytest` 8.3.3 → 9.0.3) | 0 ✅ |
| Secretos en el historial (41 commits) | 0 | 0 ✅ |
| Cobertura de pruebas | 66 % | ≥ 60 % ✅ |

La tasa de éxito por corrida (80 %) no alcanza la meta por un solo incidente; la disponibilidad, que pondera la
duración de la falla, sí la supera. Acción tomada: probar dependencias en un entorno limpio y verificar el esquema
de cada fuente antes de procesarla. Desde el 02/12/2026 la captura es diaria (antes, lunes y día 5), lo que
aumentará el número de corridas observadas.

## 4. Evaluación del producto (ISO/IEC 25010)

| Característica | Métrica | Medición | Calificación |
|---|---|---|---|
| Adecuación funcional | Requerimientos RQ1–RQ7 cumplidos | 7 de 7 | Alta |
| Eficiencia de desempeño | Tiempo del pipeline; experimento factorial | 9.6 s (−32.5 % vs. E2); Parquet + zstd es 80 % más rápido al guardar Oro | Alta |
| Compatibilidad | Formatos abiertos e intercambiables | CSV, Parquet, GeoJSON, Frictionless Data Package | Alta |
| Capacidad de interacción | Tareas clave en la primera vista del tablero | 5 indicadores y decisión sin navegar; guía de uso | Media-alta |
| Fiabilidad | Disponibilidad medida | 99.78 % | Alta |
| Seguridad | Secretos y vulnerabilidades | 0 y 0; token sólo como secret | Alta |
| Mantenibilidad | Cobertura de pruebas; módulos por responsabilidad | 66 %; un módulo por fuente y por etapa | Media-alta |
| Portabilidad | Reproducción desde cero | `requirements.txt` con versiones fijas; corre en Windows y en Ubuntu (Actions) | Alta |

## 5. Evaluación de los datos (ISO/IEC 25012) sobre la capa Oro

| Característica | Métrica | Valor |
|---|---|---:|
| Completitud | % de valores presentes en las columnas clave de `destino_mes` | 100 % |
| Exactitud | Pares 2024 que coinciden con la fuente histórica dentro de ±2 pts | 94.7 % (r = 0.994) |
| Consistencia | Registros que cumplen ocupados ≤ disponibles, noches ≥ llegadas y 0–100 % | 100 % |
| Unicidad | Llave destino-mes sin duplicados | 100 % |
| Actualidad | Rezago del último dato oficial | 3 meses (septiembre 2026; SECTUR publica con retraso) |
| Credibilidad | Origen de los datos | Fuentes oficiales con validación cruzada publicada |
| Trazabilidad | Registros de Oro con linaje | 100 % |
| Accesibilidad / conformidad | Dataset abierto y validado | CC BY 4.0, Frictionless 7/7 tablas válidas |

## 6. Antecedentes normativos

ISO/IEC 9126 (2001) definió seis características de calidad del software. Fue sustituida por la familia
**ISO/IEC 25000 (SQuaRE)**: **25010** amplía el modelo de producto a ocho características (agrega seguridad y
compatibilidad) y **25012** introduce un modelo específico para la calidad de los datos. **ISO 9001** es distinta:
certifica el sistema de gestión de la calidad de una organización con enfoque a procesos y mejora continua (ciclo
PDCA), no la calidad de un producto. En el observatorio, 25010 y 25012 evalúan el producto y los datos; el enfoque a
procesos de 9001 se refleja en el ciclo captura → validación → publicación con acciones correctivas registradas.

## 7. Proceso frente a modelos (autoevaluación)

| Modelo | Qué evalúa | Nivel alcanzado | Brecha |
|---|---|---|---|
| PSP | Disciplina personal | Registro de tiempo y defectos completo | No se registraron estimaciones previas de tiempo, así que no se puede medir su exactitud |
| MoProSoft (NMX-I-059) | Procesos de una organización de software | Operación (desarrollo y mantenimiento) gestionada con prácticas definidas | Gestión de negocio y de recursos no aplica a un proyecto individual |
| CMMI | Madurez de procesos | Prácticas de nivel 2 (gestionado): control de versiones, requerimientos, medición | Nivel 3 exige procesos organizacionales estandarizados |
| SPICE (ISO/IEC 33000) | Capacidad de procesos | Capacidad 2 en desarrollo y pruebas | Igual que CMMI |
| ISO 9001 | Sistema de gestión | Elementos de control de documentos y acción correctiva | Sin auditoría de certificación |

**Retrospectiva PSP.** 25 defectos registrados del 10 al 27 de noviembre, 172 minutos de corrección. El 52 % se
inyectó al codificar y el 28 % en el diseño; el 64 % se detectó en pruebas y el 28 % en revisión, ninguno llegó al
cliente. El tiempo se concentró en código (265 de 615 min de E0 a E3; E4 suma 150 min más, para un total de 765) y documentación (155 min). La lección principal: los
defectos más caros vinieron de interfaces con fuentes externas (bloqueos, formatos y esquemas cambiantes), lo que
justificó las verificaciones de esquema y las pruebas de integración.

## 8. Tendencia aplicada: observabilidad de datos (DataOps)

La observabilidad de datos vigila la salud de los datos como se vigila un servicio: frescura, volumen, esquema,
distribución y linaje. El observatorio ya implementa sus cinco pilares: **frescura** (rezago del último mes),
**volumen** (registros por puerta), **esquema** (verificación explícita que detuvo la corrida #7), **distribución**
(detección de atípicos) y **linaje** (100 % rastreable). El siguiente paso sería alertas automáticas cuando una
métrica se salga de su rango.

## 9. Criterios del Sello TDL

| Criterio | Umbral | Valor | Estado |
|---|---|---:|---|
| Disponibilidad medida de la captura | 95 % en los últimos 14 días | 99.67 % (18/11 al 02/12: un incidente de 67 min en 336 h) | ✅ |
| Completitud de la capa Oro (ISO/IEC 25012) | 95 % | 100 % | ✅ |
| Cobertura de pruebas automáticas | 60 % | 66 % | ✅ |
| Secretos expuestos | 0 | 0 | ✅ |
| Hallazgos críticos de auditoría abiertos | 0 | 0 (no hubo auditoría externa por ser proyecto individual; los hallazgos de la autoauditoría están cerrados) | ✅ con salvedad |
| Reproducibilidad | Un tercero clona y obtiene lo mismo | Guía de operación, versiones fijas y salidas deterministas; Actions lo reproduce en Ubuntu | ✅ |
