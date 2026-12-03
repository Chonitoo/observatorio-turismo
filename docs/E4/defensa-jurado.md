# Defensa ante el jurado: preguntas de Ingeniería de Datos

Proyecto individual: el autor responde por el extractor, las reglas de limpieza, la puerta de calidad, el pronóstico
y el tablero. Cada respuesta indica dónde está la evidencia.

## La pregunta central

> **¿De dónde vienen los datos, qué fuentes especializadas integran y cómo garantizan su captura automática y su
> limpieza por capas Bronce → Plata → Oro?**

**Respuesta (≈ 1 minuto):**

1. **Origen.** Cinco fuentes oficiales y públicas:
   - SECTUR-DataTur, con dos productos: la base histórica 2016-2024 (CC BY 4.0) y el Monitoreo Hotelero mensual,
     de enero 2025 a septiembre 2026;
   - Banco de México, por API con token (tipo de cambio e inflación);
   - INEGI: el DENUE (los 295 lugares de hospedaje de Colima) y el Marco Geoestadístico.

   No hay scraping de sitios comerciales ni datos de personas.
2. **Captura automática.** GitHub Actions corre cada lunes y cada día 5. Antes de cada descarga, el extractor:
   - revisa `robots.txt`;
   - se identifica con un User-Agent honesto;
   - **no evade bloqueos**;
   - deduplica por SHA-256;
   - registra cada intento en una bitácora (URL, código HTTP, bytes, huella, fecha).
3. **Bronce.** El archivo crudo, intacto y con su huella. Nunca se modifica.
4. **Plata.** Datos limpios y validados. La **Puerta de Calidad** (Pandera) aplica reglas de negocio:
   - **R1–R6** (DataTur): ocupados ≤ disponibles, ocupación con llegadas, noches ≥ llegadas, densidad plausible, llave
     única, estadía plausible;
   - **G1–G2** (DENUE);
   - **M1–M2** (Monitoreo).

   Lo que falla va a **cuarentena con su motivo**, no se borra. Los faltantes se diagnostican: MCAR se rechazó con χ²,
   y sólo se interpolan huecos cortos, nunca meses de pandemia.
5. **Oro.** Tablas listas para el negocio: destino × mes, categoría, municipio y pronóstico. Cada cifra tiene
   **linaje** hasta su archivo y fila de origen: 35,767 registros, 0 sin linaje.

**Evidencia en vivo:** pestaña *Confiabilidad* del tablero, página de Actions,
`data/bronze/_bitacora_captura.csv`, `data/quarantine/` y `reports/E1/calidad.json`.

## Preguntas probables y respuesta corta

| Pregunta | Respuesta | Evidencia |
|---|---|---|
| ¿Por qué no pronostican con la base abierta hasta 2024? | Porque pronosticaría 2025, que ya pasó. Integré el Monitoreo Hotelero 2025-2026 y lo validé contra 2024: 94.7 % de los pares coinciden ±2 pts | `reports/E4/validacion_monitoreo.json` |
| ¿Qué tan preciso es el pronóstico? | Se valida con el último año real fuera de muestra. Error mediano de 3.4 pts, 21 % mejor que «el mismo mes del año pasado». Se publica el mejor de cuatro métodos por destino (en Manzanillo, Holt-Winters con ±3.9 pts) | `reports/E4/pronostico_metricas.json` |
| ¿Qué pasa si una API se cae el día del demo? | Nada en el tablero: lee archivos de Oro, no APIs. El pipeline usa la última captura válida y registra la falla | [`plan-b-demo.md`](plan-b-demo.md) |
| ¿Qué hicieron con el bloqueo 403 de DataTur? | Respetarlo. Se registra como `bloqueado`, no cambio IP ni User-Agent. La copia vigente es una descarga manual legítima, con SHA-256 | `docs/etica-datos.md` §3 |
| ¿Hay datos personales? | Sólo en el DENUE (nombre, teléfono, correo, domicilio). Se **excluyen** 15 columnas al leer Bronce; una prueba y el publicador bloquean cualquier fuga | [`ficha-tecnica-fuentes.md`](ficha-tecnica-fuentes.md) |
| ¿Qué optimizaron y cómo lo midieron? | Benchmark A/B de 7 corridas: −32.5 % de tiempo, −30 % de memoria, errores en Oro de 2 a 0. Actions pasó de 0/2 a 3/3 corridas verdes | [`optimizacion-medida.md`](optimizacion-medida.md) |
| ¿Cómo sé que un número del tablero es real? | Rastreándolo: *Confiabilidad → rastrear un dato* muestra el archivo, la fila y la fecha de ingesta | `src/pipeline/linaje.py` |
| ¿Por qué SARIMAX? | Captura la estacionalidad anual y, con una variable de intervención, aísla la caída de la pandemia. No se usa a ciegas: compite contra el ingenuo y el ensamble | `src/pronostico.py` |
| ¿Cuál es el modelo de negocio? | Suscripción para hoteles y asociaciones, más informes para la Secretaría de Turismo. Los precios son supuestos que hay que validar con clientes | reporte final |
| ¿Qué limitaciones tiene? | No incluye renta vacacional; los datos 2025-2026 son preliminares; SECTUR publica con unos dos meses de retraso | tablero → *Confiabilidad* |

## Recorrido del demo en vivo (≈ 3 min dentro del pitch de 7)

1. **Primera vista** (30 s): los cinco indicadores de Manzanillo, con datos hasta septiembre 2026.
2. **Resumen y decisión** (45 s): gráfica con el pronóstico y conclusión ejecutiva («año de crecimiento, pico en abril,
   septiembre el más bajo»).
3. **Plan de acción** (45 s): medidas con fecha («publicar tarifas de temporada alta antes del 21 de enero»).
4. **Mi hotel** (30 s): escribir 60 cuartos a $1,800 → ingreso esperado y camaristas.
5. **Confiabilidad** (30 s): rastrear un dato hasta su archivo y mostrar Actions en verde.
