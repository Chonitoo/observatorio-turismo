# Ficha técnica por fuente: justificación, estructura, transformaciones y limitaciones

Complementa el [datasheet del dataset](../E3/datasheet.md) (v1.1.0) y la [declaración de ética](../etica-datos.md).
El diccionario completo de cada columna publicada está en [`dataset/diccionario_datos.csv`](../../dataset/diccionario_datos.csv)
y en [`dataset/datapackage.json`](../../dataset/datapackage.json) (Frictionless, validado en cada corrida de Actions).

**Licencia del dataset publicado:** Creative Commons Atribución 4.0 Internacional (**CC BY 4.0**), visible en
[`dataset/LICENSE.md`](../../dataset/LICENSE.md), en el `datapackage.json` y en la tarjeta [`dataset/README.md`](../../dataset/README.md).

---

## Resumen

| # | Fuente | Para qué se usa | Cobertura | robots.txt | Términos | PII |
|---|---|---|---|---|---|---|
| 1 | SECTUR-DataTur, Base70centros | Serie histórica de ocupación por destino y categoría | ene-2016 → dic-2024 | 403 (bloqueo geográfico, no se evade) | CC BY 4.0 | No |
| 2 | SECTUR-DataTur, Monitoreo Hotelero | Meses recientes para pronosticar el año real siguiente | ene-2025 → último mes publicado (sep-2026) | 404 → permitido | Información pública; se cita, cifras preliminares | No |
| 3 | Banco de México, API SIE | Tipo de cambio FIX e inflación (INPC) | 2015 → mes actual | Ruta permitida | Uso del API con token; citar | No |
| 4 | INEGI, DENUE Colima | Oferta de hospedaje georreferenciada | edición vigente (11/2026) | Ruta permitida | Libre Uso INEGI | **Sí, potencial → excluida** |
| 5 | INEGI, Marco Geoestadístico | Polígonos y población de los 10 municipios | dic-2025 / Censo 2020 | 404 → permitido | Libre Uso INEGI | No |

---

## 1. SECTUR-DataTur · Base70centros (histórica)

- **Justificación técnica.** Es la única serie oficial, abierta y mensual de ocupación hotelera por destino y por
  categoría (1★–5★). Responde la pregunta del cliente («¿cuánto se va a llenar mi destino?») y permite el
  benchmark por categoría de «Mi hotel».
- **Estructura cruda.** CSV separado por tabuladores, 31,146 filas, 13 columnas: `anio, mes, tipo_centro,
  subtipo_centro, centro, categoria, cuartos_disponibles, cuartos_ocupados_(no_)residentes,
  llegada_turistas_(no_)residentes, turistas_noche_(no_)residentes`. Grano: destino × categoría × mes.
- **Transformaciones.** Normalización de tipos y nombres → Puerta de Calidad R1–R6 (ocupados ≤ disponibles,
  ocupación con llegadas, noches ≥ llegadas, densidad plausible, llave única, estadía plausible) con cuarentena y
  motivo → diagnóstico de faltantes (MCAR rechazado con χ²; interpolación sólo de huecos internos ≤ 3 meses y nunca
  en meses COVID) → atípicos por residuo (IQR + Z robusto, Isolation Forest) → agregación a destino × mes con
  indicadores (ocupación, estadía, densidad, % extranjeros) → integración con Banxico → linaje por registro.
- **Limitaciones reales.**
  - El servidor `repodatos.atdt.gob.mx` responde **HTTP 403** a clientes automatizados fuera de México, incluido
    GitHub Actions. El extractor registra `bloqueado` y **no evade** (no cambia User-Agent, IP ni reintenta). La
    copia vigente se descargó a mano desde un navegador en México y su SHA-256 está documentado.
  - El archivo abierto llega sólo a **diciembre de 2024**; por eso se integró la fuente 2.
  - Cubre hoteles registrados ante SECTUR, no renta vacacional.

## 2. SECTUR-DataTur · Monitoreo Hotelero mensual (nueva en E4)

- **Justificación técnica.** Sin esta fuente, el pronóstico cubría 2025, un año ya transcurrido. El Monitoreo trae los
  meses de 2025-2026 y permite pronosticar **octubre 2026 → septiembre 2027**.
- **Estructura cruda.** Un ZIP por mes (`AAAA-MES_MM_Publico.zip`, ~0.57 MB) con un Excel (hoja `ExcelMes`; enero
  2025 usa la primera hoja). Por destino trae cuartos disponibles, cuartos ocupados y ocupación de tres años en
  columnas. Los nombres vienen en mayúsculas («MANZANILLO, COL.») y se mapean al catálogo de destinos.
- **Transformaciones.** `src/extractores/monitoreo.py` descubre los meses publicados en la página de hotelería y
  baja sólo los nuevos (más los 3 últimos, por si SECTUR los revisa) → `src/pipeline/reciente.py` lee el Excel,
  normaliza nombres, valida con la puerta **M_entrada** (M1: ocupación 0–100; M2: cuartos disponibles > 0) y aparta
  las celdas vacías → se queda con la publicación más reciente de cada destino-mes → serie continua
  `serie_ocupacion_destino.csv` (2016 → último mes) con linaje hasta el archivo y la fila del Excel.
- **Validación cruzada.** Los archivos de 2025 traen también los meses de 2024: **753 pares** destino-mes coinciden con
  la base histórica (diferencia absoluta mediana **0.0 pts**, **94.7 %** dentro de ±2 pts, r = **0.994**;
  `reports/E4/validacion_monitoreo.json`).
- **Limitaciones reales.** Cifras **preliminares** que SECTUR puede revisar; se publican con unos **dos meses de
  retraso** (al 02/12/2026 el último mes es septiembre); 130 celdas vacías (destinos no reportados, por ejemplo
  Manzanillo en dic-2025, que el pronóstico interpola). El archivo no declara licencia: se trata como información
  pública gubernamental, se cita la fuente y se publica sólo el agregado por destino. No hay límite de peticiones
  publicado; el extractor hace una petición por mes nuevo, con pausa entre peticiones.

## 3. Banco de México · API SIE (FIX `SF43718`, INPC `SP1`)

- **Justificación técnica.** El tipo de cambio explica parte de la demanda extranjera y la inflación permite
  expresar tarifas en términos reales. El API es el canal oficial para consultas automatizadas.
- **Estructura cruda.** JSON `bmx.series[0].datos[] = {fecha: dd/mm/aaaa, dato: texto}`. El FIX es diario; el INPC
  mensual (142 observaciones desde ene-2015).
- **Transformaciones.** Conversión de fecha y número; descarte de «N/E»; FIX → promedio y cierre mensual con días
  cotizados; INPC → inflación anual. Unión por `periodo` con la ocupación.
- **Limitaciones reales.** Requiere **token personal**: vive sólo como *secret* cifrado de GitHub (`BANXICO_TOKEN`),
  nunca en el código, la bitácora ni el chat. Límites del API: **200 consultas cada 5 minutos y 10,000 al día**; el
  observatorio usa 2 por corrida. Son indicadores nacionales, no regionales.

## 4. INEGI · DENUE Colima (SCIAN 721)

- **Justificación técnica.** DataTur sólo ve hoteles registrados ante SECTUR. El DENUE muestra **toda** la oferta de
  hospedaje del estado (295 establecimientos), incluidos departamentos y cabañas, con ubicación.
- **Estructura cruda.** ZIP de descarga masiva (~3.8 MB) con un CSV de todas las unidades económicas de Colima.
- **Transformaciones.** Filtro a SCIAN 721 → **exclusión de 15 columnas de identificación** al leer Bronce → tipo de
  alojamiento y tamaño a partir del estrato de personal → unión espacial con municipios (GeoPandas) → agregados y
  densidades por población y superficie. Desde la edición 11/2026 los encabezados vienen en mayúsculas: se
  normalizan y hay una verificación explícita del esquema.
- **Limitaciones reales.** El estrato de personal es un rango (se usa el punto medio). El año de alta en el DENUE no
  es el año de apertura. Actualización semestral o anual. Sin límite de peticiones publicado; 1 descarga por
  corrida, deduplicada por SHA-256.

## 5. INEGI · Marco Geoestadístico (municipios de Colima)

- **Justificación técnica.** Polígonos oficiales y población del Censo 2020 para el mapa y las densidades.
- **Estructura cruda.** GeoJSON del servicio `wscatgeo` (10 municipios, ~0.5 MB).
- **Transformaciones.** Proyección a EPSG:6372 para áreas en km², simplificación para el mapa del tablero.
- **Limitaciones reales.** Actualización anual. La población es la del Censo 2020.

---

## Seguridad y privacidad (PII)

| Pregunta | Respuesta |
|---|---|
| ¿Hay campos PII en las fuentes? | **Sólo en el DENUE**: nombre del establecimiento y razón social (que en negocios pequeños puede ser el nombre de una persona física), teléfono, correo, sitio web y domicilio detallado. Las demás fuentes son agregados. |
| ¿Qué mecanismo se aplicó? | **Exclusión (minimización)**: `src/pipeline/geo.py` descarta las 15 columnas (`nom_estab, raz_social, telefono, correoelec, www, tipo_vial, nom_vial, numero_ext, numero_int, letra_ext, letra_int, edificio, edificio_e, nomb_asent, manzana`) al leer Bronce. No se enmascaran ni se seudonimizan: simplemente nunca llegan a Plata, Oro ni al dataset. |
| ¿Cómo se garantiza? | Dos controles automáticos: la prueba `tests/test_e2_linaje_geo.py::test_privacidad_sin_columnas_personales` y el control de privacidad de `src/publicar.py`, que **aborta la publicación** si alguna de esas columnas aparece en una tabla. |
| ¿Y el crudo? | Se conserva sin modificar en Bronce por trazabilidad. Ya es información pública del INEGI y no se redistribuye en ningún producto. |
| ¿Credenciales? | El token de Banxico es un *secret* de GitHub; `.gitignore` excluye `.env` y `*.token`. |
| ¿Datos del usuario del tablero? | «Mi hotel» calcula en memoria con lo que escribe el usuario; no se guarda nada. |
| ¿Entrevista de campo? | Sólo iniciales y puesto, con consentimiento informado; no forma parte del dataset. |
