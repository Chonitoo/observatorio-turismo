# Guía del sistema · Observatorio Hotelero de Colima

**Para quién:** gerentes y dueños de hoteles, asociaciones hoteleras y la Secretaría de Turismo del Estado.

**Qué te da:**
- **Qué se espera** en tu destino durante los próximos 12 meses, mes por mes, con su rango probable.
- **Qué hacer al respecto:** una conclusión ejecutiva, la decisión recomendada y un plan de acción con fechas.
- **Cuánto puede vender tu hotel** y **cuánto personal necesita**.
- **Cómo va el destino contra la competencia**, y un explorador para comparar destinos en segundos.

Todo con datos oficiales de SECTUR-DataTur, Banxico e INEGI. Se actualiza solo cada semana.

---

## 1. Elegir el destino

Arriba a la izquierda hay **dos controles**:

1. **Grupo de destinos.** Por defecto aparece **Colima**, que muestra sólo los destinos del estado: Manzanillo y la
   ciudad de Colima. Los otros grupos (**Pacífico**, **Golfo y Caribe**, **Ciudades**) reúnen los destinos con los
   que se compara la competencia nacional.
2. **Destino.** Lista sólo los destinos del grupo elegido.

Al cambiar el destino, todo el tablero se recalcula. El botón **Descargar informe de decisión**, a la derecha,
baja el informe completo del destino: conclusión, medidas, plan mensual, riesgos e indicadores.

## 2. La primera vista: cinco indicadores

| Indicador | Qué significa |
|---|---|
| **Ocupación últimos 12 meses** | Qué parte de los cuartos se vendió en el último año con dato, y si subió o bajó frente a los 12 meses previos |
| **Último mes** | El dato oficial más reciente (hoy, septiembre 2026) contra el mismo mes del año anterior |
| **Pronóstico del próximo mes** | Cuánto se espera llenar el mes que viene, con su rango probable |
| **Promedio próximos 12 meses** | El indicador principal: cómo se espera el próximo año, con sus escenarios pesimista y optimista |
| **Posición en el año** | Lugar del destino en su grupo, con la ocupación acumulada del año en curso |

Las etiquetas del encabezado resumen la tendencia (crecimiento, estable o contracción), el mes más fuerte, el más
débil y qué tan incierto es el pronóstico.

## 3. Qué hace cada pestaña

| Pestaña | Para qué sirve |
|---|---|
| **Resumen y decisión** | La gráfica de los últimos 3 años más los próximos 12 meses, con banda de rango probable y una marca de «hoy». A la derecha están la **conclusión ejecutiva**, la **decisión recomendada** y los tres **escenarios**. Abajo, la **perspectiva trimestral**: trimestres fuertes, normales y débiles frente al año anterior |
| **Plan de acción** | **Medidas recomendadas** por área (tarifas, personal, compras, mantenimiento, comercial), con prioridad, fecha límite y el dato que respalda cada una. Se puede filtrar por área. Además: **plan mensual** de los 12 meses con la temporada y la acción principal, gráfica de temporadas, **riesgos** e **indicadores a vigilar**, con el disparador que indica cuándo reaccionar |
| **Mi hotel** | Eliges la categoría (1★–5★) y escribes tus cuartos, tu tarifa y cuántos cuartos limpia una camarista. Ves el ingreso esperado de los próximos 12 meses con su rango, el mes de mayor ingreso y las **camaristas necesarias** cada mes. Si conoces la ocupación real de tu hotel, actívala y el cálculo se ajusta |
| **Mi hotel → Simulador** | Pruebas una estrategia («subo 10 % en alta, bajo 15 % en baja, las promociones dan +5 puntos») y la comparas contra el escenario base. La proyección se descarga en CSV |
| **Explorador** | Investigaciones rápidas: eliges hasta 8 destinos, un indicador (ocupación, cuartos, llegadas, estadía, % de extranjeros), el periodo y la agregación (**mensual**, **anual** o **acumulado del año** para comparar periodos equivalentes). La gráfica y la tabla se actualizan al instante y se descargan |
| **Competencia** | Ranking del grupo con la ocupación acumulada del año en curso, la distancia con el líder y la lectura de qué hacen distinto los líderes |
| **Mapa** | Los 295 lugares de hospedaje del estado según el DENUE, incluidas casas y departamentos, con filtro por tipo |
| **Confiabilidad** | Fuentes, registros revisados, coincidencia de los datos recientes con la base histórica, y rastreo de cualquier cifra hasta su archivo y fila de origen |

## 4. Ejemplo de 1 minuto (Manzanillo, hotel 4★ de 60 cuartos a $1,800 la noche)

1. **Primera vista:** entre octubre de 2025 y septiembre de 2026 se ocupó el **57.4 %** de los cuartos. Septiembre
   2026 cerró en **47.5 %**, 2.4 puntos arriba de septiembre 2025. Para los próximos 12 meses se espera un promedio
   de **60.1 %** (escenarios 55–65 %): un año de **crecimiento**. Manzanillo es **6.º de 14** destinos de playa del Pacífico
   en 2026; el líder es Puerto Vallarta.
2. **Resumen y decisión:** el pico será **abril 2027** (≈ 67 %) y el mes más bajo **septiembre 2027** (≈ 49 %). La
   decisión recomendada es maximizar la tarifa en temporada alta y proteger la ocupación en baja.
3. **Plan de acción:** publicar las tarifas de temporada alta a más tardar el 21 de enero de 2027, reclutar personal
   eventual desde el 18 de febrero de 2027 y diversificar el mercado: sólo 4 % de los turistas son extranjeros.
4. **Mi hotel:** los 4★ de Manzanillo ocupan en promedio **82 %**. Ingreso esperado de los próximos 12 meses:
   **≈ $37.0 millones** (rango $33.9–38.9 M), con 4 o 5 camaristas por turno y el mayor ingreso en mayo de 2027.
5. **Simulador:** con +10 % de tarifa en alta, −15 % en baja y +5 puntos por promociones, el ingreso sube a
   **≈ $37.1 millones** (+0.2 %).

> Las cifras cambian cada vez que SECTUR publica un mes nuevo: el sistema rehace el pronóstico y el plan solo.

## 5. Cómo abrirlo

```bash
.venv\Scripts\python -m streamlit run dashboard/app.py
```

Se abre en el navegador en `http://localhost:8501`.

## 6. Notas importantes

- **Datos.** La ocupación corresponde a **hoteles registrados ante SECTUR (DataTur)**; no incluye renta vacacional
  tipo Airbnb. Combina la base histórica 2016-2024 (datos abiertos) con el **Monitoreo Hotelero** mensual de
  2025-2026. Las dos fuentes coinciden en 2024: 94.7 % de los pares destino-mes difieren menos de 2 puntos.
- **Meses ya transcurridos sin dato.** SECTUR publica con unos dos meses de retraso. Los meses que ya pasaron pero
  aún no tienen dato oficial (hoy, octubre y noviembre de 2026) se muestran como estimación, rayados en la gráfica.
- **Cómo se calcula el pronóstico.** Se prueban cuatro métodos y se publica el que se equivocó menos al pronosticar el
  último año real:
  - SARIMAX, un modelo de series de tiempo con estacionalidad y efecto pandemia;
  - Holt-Winters, un suavizamiento con estacionalidad ajustado desde 2022 (el que gana en Manzanillo);
  - «el mismo mes del año anterior»;
  - el promedio de SARIMAX y el anterior (ensamble).
- **Las medidas** salen de reglas explícitas sobre el pronóstico y los datos del destino; cada una muestra el dato
  que la respalda. Son una guía para decidir, no una orden.
- **«Mi hotel» y el simulador son estimaciones para planear.** El sistema no asume cómo reaccionan los clientes a un
  cambio de precio: tú defines esos supuestos. Los datos que escribes no se guardan.
- **Fotos:** Wikimedia Commons (Ale Ramos M, CC BY-SA 4.0; Wilfredo R. Rodríguez H., CC0; Dhatier, CC BY-SA 4.0;
  Irene Soria Guzmán, CC BY 2.0).
- **Fuentes:** SECTUR-DataTur (CC BY 4.0), Banco de México e INEGI. Elaboración propia.
