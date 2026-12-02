# Plan B técnico para el Demo Day

**Principio de diseño:** el tablero **no consulta ninguna API en vivo**. Lee sólo archivos de la capa Oro que ya
están en el repositorio. Si una fuente falla, el sistema sigue mostrando el último dato válido y la falla queda
registrada en la bitácora. El demo no depende de SECTUR, Banxico ni INEGI en ese momento.

## Escenarios y respuesta

| # | Qué falla | Qué pasa en el sistema | Qué hago en el demo |
|---|---|---|---|
| 1 | **Banxico**: límite de peticiones (200 cada 5 min / 10,000 al día), token vencido o API caída | `descargar_crudo` registra `error` o `bloqueado` en `_bitacora_captura.csv`; el pipeline usa la **última captura válida** de Bronce (`bronce.captura_vigente`) | Mostrar la bitácora: la falla queda documentada y el tablero no cambia. Si hay que renovar el token, se actualiza el *secret* `BANXICO_TOKEN` en GitHub, nunca en el código |
| 2 | **DataTur Base70centros**: HTTP 403 a clientes automatizados fuera de México | Se registra `bloqueado` y **no se evade**; se usa la copia manual con SHA-256 documentado | Explicarlo como decisión ética: respetar el bloqueo antes que evadirlo |
| 3 | **DataTur Monitoreo**: la página de hotelería no responde o cambia de formato | El extractor no puede listar meses nuevos; los ya capturados siguen en Bronce y la serie no se pierde | Mostrar la serie hasta el último mes capturado (sep-2026) |
| 4 | **INEGI** cambia el esquema (como pasó con el DENUE 11/2026) | La verificación explícita de esquema detiene la corrida antes de contaminar Plata u Oro; Actions marca la corrida en rojo | Mostrar la corrida #7 (roja) y la #8 (verde) como evidencia de que la puerta de calidad funciona |
| 5 | **GitHub Actions** no disponible | Nada se rompe: los datos del último commit siguen publicados | Correr el pipeline en local (comandos abajo) |
| 6 | **Sin internet en el salón** | El tablero funciona en `localhost`. Sin red, sólo se pierden la tipografía web (cae a una fuente del sistema) y el fondo del **mapa** (los puntos se siguen viendo) | Compartir internet desde el celular, o saltar la pestaña Mapa |
| 7 | **Falla la laptop o Streamlit no arranca** | — | Video de respaldo de 2 minutos con el recorrido del demo y capturas en el pitch. Plan C: abrir el repositorio en GitHub y mostrar `reports/` y Actions |

## Comandos de respaldo (local)

```bash
# 1) Tablero: no necesita APIs
.venv\Scripts\python -m streamlit run dashboard/app.py

# 2) Pipeline completo sin descargar nada (usa Bronce ya capturado)
.venv\Scripts\python -m src.pipeline.ejecutar
.venv\Scripts\python -m src.pronostico
.venv\Scripts\python -m src.publicar

# 3) Pruebas (38) como evidencia de que todo pasa
.venv\Scripts\python -m pytest -q
```

## Lista de verificación (la mañana del demo)

- [ ] `git pull` y última corrida de Actions en verde.
- [ ] Tablero abierto **antes** de pasar al frente, con Manzanillo seleccionado (la primera carga tarda unos
      segundos; después responde al instante por la caché).
- [ ] Segunda pestaña del navegador con la página de Actions y una tercera con `reports/E4/`.
- [ ] Video de respaldo y capturas en el escritorio.
- [ ] Celular listo para compartir internet.
- [ ] Laptop conectada a la corriente; notificaciones apagadas.
