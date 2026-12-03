"""Informe de decisión a partir del pronóstico (lo usan el tablero y el reporte final).

Todas las conclusiones salen de reglas explícitas sobre los datos —no de texto fijo— para que cambien
solas cuando cambia el pronóstico. Las reglas están documentadas junto a cada sección.

    informe(destino, serie, pronostico, destino_mes, ranking) -> dict
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MESES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
           "noviembre", "diciembre"]
TRIM = {1: "T1 (ene-mar)", 2: "T2 (abr-jun)", 3: "T3 (jul-sep)", 4: "T4 (oct-dic)"}
PACIFICO_HURACANES = range(6, 12)   # temporada de huracanes del Pacífico mexicano: 15-may a 30-nov


def _ocup(d: pd.DataFrame) -> float:
    return float(100 * d.cuartos_ocupados.sum() / d.cuartos_disponibles.sum()) if len(d) else float("nan")


def _mes_txt(per: str) -> str:
    a, m = per.split("-")
    return f"{MESES_L[int(m) - 1]} {a}"


def _anticipar(per: str, semanas: int, hoy: pd.Timestamp | None = None) -> str:
    fecha = pd.Period(per, freq="M").to_timestamp() - pd.DateOffset(weeks=semanas)
    hoy = hoy or pd.Timestamp.today().normalize()
    if fecha < hoy:
        return "Inmediato"
    return f"{fecha.day} de {MESES_L[fecha.month - 1]} {fecha.year}"


def _pascua(anio: int) -> pd.Timestamp:
    """Domingo de Pascua (algoritmo gregoriano anónimo)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes = (h + l_ - 7 * m + 114) // 31
    dia = (h + l_ - 7 * m + 114) % 31 + 1
    return pd.Timestamp(anio, mes, dia)


def _lunes(anio: int, mes: int, n: int) -> int:
    """Día del n-ésimo lunes del mes (puentes oficiales de la Ley Federal del Trabajo)."""
    primero = pd.Timestamp(anio, mes, 1)
    return 1 + (7 - primero.weekday()) % 7 + 7 * (n - 1)


def fechas_pico(per: str) -> list[str]:
    """Fechas de alta demanda dentro de un mes. Los datos de SECTUR son mensuales, así que el promedio del mes
    diluye picos de una o dos semanas (Navidad, Semana Santa, puentes); este calendario los hace visibles."""
    anio, mes = map(int, per.split("-"))
    ab = MESES_L[mes - 1][:3]
    out = []
    if mes == 12:
        out.append("Navidad y Año Nuevo (20–31 dic)")
    if mes == 1:
        out.append("Año Nuevo y Reyes (1–6 ene)")
    pas = _pascua(anio)
    ini, fin = pas - pd.Timedelta(days=7), pas + pd.Timedelta(days=7)
    dias = [d for d in pd.date_range(ini, fin) if d.month == mes]
    if dias:
        out.append(f"Semana Santa y Pascua ({dias[0].day}–{dias[-1].day} {ab})")
    if mes == 7:
        out.append("Vacaciones de verano (desde mediados de julio)")
    if mes == 8:
        out.append("Vacaciones de verano (hasta fines de agosto)")
    puentes = {2: ("Puente de la Constitución", 1), 3: ("Puente del natalicio de Juárez", 3),
               11: ("Puente de la Revolución", 3)}
    if mes in puentes:
        nombre, n = puentes[mes]
        lun = pd.Timestamp(anio, mes, _lunes(anio, mes, n))
        sab = lun - pd.Timedelta(days=2)
        inicio = f"{sab.day} {MESES_L[sab.month - 1][:3]}" if sab.month != mes else f"{sab.day}"
        out.append(f"{nombre} ({inicio}–{lun.day} {ab})")
    if mes == 9:
        out.append("Fiestas patrias (15–16 sep)")
    return out


PICOS_FUERTES = ("Navidad", "Año Nuevo", "Semana Santa", "verano")


def _publicar(per: str, semanas: int) -> str:
    f = _anticipar(per, semanas)
    return "Publicar tarifas de inmediato." if f == "Inmediato" else f"Publicar tarifas a más tardar el {f}."


def proximas_fechas(hoy: pd.Timestamp | None = None, n: int = 6) -> pd.DataFrame:
    """Próximas fechas de alta demanda (festivos, puentes y vacaciones) con días restantes y qué preparar."""
    hoy = (hoy or pd.Timestamp.today()).normalize()
    fuerte = "Tarifa alta, estancia mínima y personal eventual completo"
    puente = "Promoción de fin de semana largo (Guadalajara y el Bajío); tarifa base"
    ev = []
    for a in (hoy.year, hoy.year + 1):
        pas = _pascua(a)
        ev += [(pd.Timestamp(a, 12, 20), pd.Timestamp(a + 1, 1, 6), "Navidad, Año Nuevo y Reyes", fuerte),
               (pas - pd.Timedelta(days=7), pas + pd.Timedelta(days=7), "Semana Santa y Pascua", fuerte),
               (pd.Timestamp(a, 7, 15), pd.Timestamp(a, 8, 25), "Vacaciones de verano", fuerte),
               (pd.Timestamp(a, 9, 15), pd.Timestamp(a, 9, 16), "Fiestas patrias", puente),
               (pd.Timestamp(a, 11, 1), pd.Timestamp(a, 11, 2), "Día de Muertos", puente),
               (pd.Timestamp(a, 5, 1), pd.Timestamp(a, 5, 1), "Día del Trabajo", puente)]
        for mes, k, nombre in ((2, 1, "Puente de la Constitución"), (3, 3, "Puente del natalicio de Juárez"),
                               (11, 3, "Puente de la Revolución")):
            lun = pd.Timestamp(a, mes, _lunes(a, mes, k))
            ev.append((lun - pd.Timedelta(days=2), lun, nombre, puente))
    fmt = lambda d: f"{d.day} {MESES_L[d.month - 1][:3]} {d.year}"  # noqa: E731
    filas = []
    for ini, fin, nombre, accion in sorted(ev):
        if fin < hoy:
            continue
        prep = ini - pd.Timedelta(weeks=6)
        filas.append({"Fecha": f"{fmt(ini)} – {fmt(fin)}" if fin != ini else fmt(ini), "Evento": nombre,
                      "Faltan": "En curso" if ini <= hoy else f"{(ini - hoy).days} días",
                      "Qué preparar": accion, "Preparar desde": "Ya" if prep <= hoy else fmt(prep)})
    return pd.DataFrame(filas[:n])


def tabla_md(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    filas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    filas += ["| " + " | ".join(str(v).replace("|", "/") for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(filas)


def informe(destino: str, serie: pd.DataFrame, pron: pd.DataFrame, destino_mes: pd.DataFrame,
            ranking: pd.DataFrame, es_playa: bool) -> dict:
    s = serie[serie.centro == destino].sort_values("periodo")
    p = pron[pron.centro == destino].sort_values("periodo").reset_index(drop=True)
    ultimo = s.periodo.max()
    u12 = s[s.periodo > str(pd.Period(ultimo, freq="M") - 12)]
    p12 = s[(s.periodo > str(pd.Period(ultimo, freq="M") - 24)) & (s.periodo <= str(pd.Period(ultimo, freq="M") - 12))]
    oc_u12, oc_p12, oc_f12 = _ocup(u12), _ocup(p12), float(p.pronostico_pct.mean())
    delta_f = oc_f12 - oc_u12
    tendencia = ("crecimiento" if delta_f >= 1.5 else "contracción" if delta_f <= -1.5 else "estabilidad")
    ancho = float((p.ls80 - p.li80).mean())
    riesgo = "alta" if ancho > 16 else "media" if ancho > 9 else "baja"
    mes_actual = str(pd.Timestamp.today().to_period("M"))

    # año anterior de cada mes pronosticado (para comparar)
    ref = s.set_index("periodo").ocupacion_pct
    p["anio_anterior"] = [ref.get(str(pd.Period(x, freq="M") - 12), np.nan) for x in p.periodo]
    p["vs_anio_anterior"] = p.pronostico_pct - p.anio_anterior
    orden = p.pronostico_pct.rank(method="first")
    p["temporada"] = pd.cut(orden, [0, 4, 8, 12], labels=["Baja", "Media", "Alta"]).astype(str)
    pico, valle = p.loc[p.pronostico_pct.idxmax()], p.loc[p.pronostico_pct.idxmin()]
    p["transcurrido"] = p.periodo < mes_actual
    futuros = p[~p.transcurrido]
    altos, bajos = futuros[futuros.temporada == "Alta"], futuros[futuros.temporada == "Baja"]
    if altos.empty:
        altos = p[p.temporada == "Alta"]
    if bajos.empty:
        bajos = p[p.temporada == "Baja"]

    # mezcla de mercado y estadía (último año con llegadas en la base: DataTur abiertos)
    dm = destino_mes[destino_mes.centro == destino]
    ult_anio = int(dm.anio.max())
    a = dm[dm.anio == ult_anio]
    ext = float(100 * a.llegadas_no_residentes.sum() / a.llegadas.sum())
    est = float(a.turistas_noche.sum() / a.llegadas.sum())
    pos = list(ranking.index).index(destino) + 1 if destino in ranking.index else None
    lider = next(i for i in ranking.index if i != destino)
    brecha = float(ranking.ocupacion[lider] - ranking.ocupacion.get(destino, np.nan))

    # ---------------- 1. conclusión ejecutiva
    conclusion = [
        f"Para los próximos 12 meses ({_mes_txt(p.periodo.iloc[0])} a {_mes_txt(p.periodo.iloc[-1])}) se espera una "
        f"ocupación promedio de **{oc_f12:.1f}%**, frente a **{oc_u12:.1f}%** de los últimos 12 meses con dato: "
        f"escenario de **{tendencia}** ({delta_f:+.1f} pts).",
        f"El punto más alto será **{_mes_txt(pico.periodo)}** (≈{pico.pronostico_pct:.0f}%) y el más bajo "
        f"**{_mes_txt(valle.periodo)}** (≈{valle.pronostico_pct:.0f}%): una diferencia de "
        f"{pico.pronostico_pct - valle.pronostico_pct:.0f} puntos que exige planear personal, tarifas y compras por temporada.",
        f"La incertidumbre del pronóstico es **{riesgo}** (rango probable promedio de ±{ancho / 2:.0f} pts)."
        + (f" {_mes_txt(p.periodo.iloc[0]).capitalize()}"
           + (f" a {_mes_txt(p[p.transcurrido].periodo.iloc[-1])}" if p.transcurrido.sum() > 1 else "")
           + " ya transcurrieron, pero SECTUR aún no publica su dato oficial: se muestran como estimación."
           if p.transcurrido.any() else ""),
    ]
    if pos:
        conclusion.append(f"En su grupo competitivo ocupa el lugar **{pos} de {len(ranking)}**, a {brecha:.0f} pts de "
                          f"{lider}; sólo {ext:.0f}% de sus turistas son extranjeros y la estadía es de {est:.1f} noches "
                          f"(datos {ult_anio}).")
    decision = ("Priorizar **maximizar tarifa en temporada alta** y **proteger la ocupación en temporada baja** con "
                "paquetes y mercados nuevos." if tendencia != "contracción" else
                "Escenario de contracción: priorizar **volumen** (convenios, grupos, mercados nuevos) y **control de "
                "costos**; evitar subir tarifas salvo en los meses pico.")

    # ---------------- 2. perspectiva trimestral
    p["trim"] = pd.PeriodIndex(p.periodo, freq="M").quarter
    p["anio"] = pd.PeriodIndex(p.periodo, freq="M").year
    trimestral = []
    for (anio, t), g in p.groupby(["anio", "trim"], sort=False):
        vs = float(g.vs_anio_anterior.mean())
        lectura = ("Fuerte" if g.pronostico_pct.mean() >= p.pronostico_pct.quantile(.66) else
                   "Débil" if g.pronostico_pct.mean() <= p.pronostico_pct.quantile(.33) else "Normal")
        trimestral.append({"Trimestre": f"{TRIM[t]} {anio}", "Ocupación esperada": f"{g.pronostico_pct.mean():.1f}%",
                           "Rango probable": f"{g.li80.mean():.0f}–{g.ls80.mean():.0f}%",
                           "vs. año anterior": f"{vs:+.1f} pts" if not np.isnan(vs) else "s/d",
                           "Frente al resto del año": lectura})

    # ---------------- 3. medidas por área (regla → medida → dato que la respalda)
    meses = lambda d: ", ".join(_mes_txt(x) for x in d.periodo)  # noqa: E731
    medidas = [
        {"area": "Tarifas (revenue)", "prioridad": "Alta",
         "medida": f"Subir tarifa base 8–15% y exigir estancia mínima de 2 noches en {meses(altos)}.",
         "cuando": _publicar(altos.periodo.iloc[0], 10),
         "dato": f"Son los 4 meses de mayor ocupación esperada (≥{altos.pronostico_pct.min():.0f}%)."},
        {"area": "Tarifas (revenue)", "prioridad": "Alta",
         "medida": f"Paquetes y tarifas promocionales (3×2 noches, tarifa entre semana) en {meses(bajos)}.",
         "cuando": f"Lanzar campaña 6 semanas antes: {_anticipar(bajos.periodo.iloc[0], 6)}.",
         "dato": f"Ocupación esperada de sólo {bajos.pronostico_pct.min():.0f}–{bajos.pronostico_pct.max():.0f}%."},
        {"area": "Personal", "prioridad": "Alta",
         "medida": f"Contratar personal eventual (camaristas, cocina, meseros) para {meses(altos)}.",
         "cuando": f"Reclutar 4–6 semanas antes; primer corte {_anticipar(altos.periodo.iloc[0], 6)}.",
         "dato": "El gerente entrevistado planea con 3–4 semanas: el pronóstico permite adelantar la contratación."},
        {"area": "Personal", "prioridad": "Media",
         "medida": f"Programar vacaciones del personal de base y capacitación en {meses(bajos.nsmallest(2, 'pronostico_pct'))}.",
         "cuando": "Calendarizar desde ahora.", "dato": "Son los dos meses de menor demanda esperada."},
        {"area": "Compras e inventario", "prioridad": "Media",
         "medida": f"Negociar volumen con proveedores para {meses(altos)} y reducir inventario perecedero en temporada baja.",
         "cuando": "Cerrar acuerdos un mes antes de cada temporada alta.",
         "dato": f"Diferencia de {pico.pronostico_pct - valle.pronostico_pct:.0f} pts entre el mes pico y el más bajo."},
        {"area": "Mantenimiento", "prioridad": "Media",
         "medida": f"Concentrar remodelaciones y mantenimiento mayor en {meses(bajos.nsmallest(2, 'pronostico_pct'))}.",
         "cuando": "Contratar obra con 2 meses de anticipación.",
         "dato": "Menor costo de oportunidad: cuartos fuera de servicio cuando la demanda es menor."},
    ]
    if ext < 15:
        medidas.append({"area": "Comercial y mercados", "prioridad": "Alta",
                        "medida": "Diversificar mercado: promoción con agencias y OTAs en EE. UU. y Canadá para invierno, "
                                  "aprovechando nuevas rutas aéreas.",
                        "cuando": "Campaña de otoño para la temporada de invierno.",
                        "dato": f"Sólo {ext:.0f}% de los turistas son extranjeros; los líderes del grupo superan 30-50%."})
    if est < 2.5:
        medidas.append({"area": "Comercial y mercados", "prioridad": "Alta",
                        "medida": "Alargar la estancia: paquetes de 3+ noches, tarifas domingo-jueves y alianzas con "
                                  "actividades locales.",
                        "cuando": "Permanente; reforzar en temporada baja.",
                        "dato": f"Estadía promedio de {est:.1f} noches: turismo de fin de semana."})
    # picos de una o dos semanas dentro de meses que no son temporada alta (el promedio mensual los esconde)
    picos_ocultos = [(x, f) for x, t, tr in zip(p.periodo, p.temporada, p.transcurrido) if not tr and t != "Alta"
                     for f in fechas_pico(x) if any(k in f for k in PICOS_FUERTES)]
    if picos_ocultos:
        medidas.append({"area": "Tarifas (revenue)", "prioridad": "Alta",
                        "medida": "Tarifa de temporada alta y estancia mínima en las fechas pico aunque el promedio del "
                                  "mes no sea alto: " + "; ".join(f for _, f in picos_ocultos) + ".",
                        "cuando": _publicar(picos_ocultos[0][0], 8),
                        "dato": "Los datos de SECTUR son mensuales: el promedio del mes diluye picos de una o dos semanas. "
                                "La entrevista de campo ubicó la segunda quincena de diciembre y Semana Santa entre los "
                                "techos de ocupación."})
    medidas.append({"area": "Comercial y mercados", "prioridad": "Media",
                    "medida": "Campañas dirigidas a Guadalajara y el Bajío (mercado carretero) para puentes y fines de "
                              "semana largos de temporada baja.",
                    "cuando": "Calendario de puentes oficiales del año.",
                    "dato": "La entrevista de campo identificó ese mercado como el principal."})

    # ---------------- 4. plan de acción mensual
    accion = {"Alta": "Tarifa alta, estancia mínima, personal eventual completo",
              "Media": "Tarifa base, promociones de fin de semana largo",
              "Baja": "Paquetes y descuentos, mantenimiento, vacaciones del personal"}
    lugar = (13 - p.pronostico_pct.rank(method="first")).astype(int)
    porque = {"Alta": "entre los 4 meses de mayor ocupación esperada",
              "Media": "ocupación intermedia del año",
              "Baja": "entre los 4 meses de menor ocupación esperada"}

    def _accion(per, temp, transcurrido):
        if transcurrido:
            return "Ya transcurrido · dato oficial pendiente"
        fuertes = [f for f in fechas_pico(per) if any(k in f for k in PICOS_FUERTES)]
        if fuertes and temp != "Alta":
            return f"Tarifa alta en {', '.join(fuertes)}; el resto del mes: {accion[temp].lower()}"
        return accion[temp]

    plan = pd.DataFrame({
        "Mes": [_mes_txt(x).capitalize() for x in p.periodo],
        "Ocupación esperada": [f"{v:.0f}%" for v in p.pronostico_pct],
        "Rango probable": [f"{a_:.0f}–{b_:.0f}%" for a_, b_ in zip(p.li80, p.ls80)],
        "vs. año anterior": [f"{v:+.1f}" if not np.isnan(v) else "s/d" for v in p.vs_anio_anterior],
        "Temporada": p.temporada,
        "Por qué": [f"Lugar {n} de 12: {porque[t]}" for n, t in zip(lugar, p.temporada)],
        "Fechas pico del mes": ["; ".join(fechas_pico(x)) or "—" for x in p.periodo],
        "Acción principal": [_accion(x, t, tr) for x, t, tr in zip(p.periodo, p.temporada, p.transcurrido)],
        "Decidir antes del": ["—" if t else _anticipar(x, 6) for t, x in zip(p.transcurrido, p.periodo)],
    })

    # ---------------- 5. riesgos
    riesgos = []
    caidas = p[p.vs_anio_anterior <= -3]
    if len(caidas):
        riesgos.append(f"Meses con caída esperada frente al año anterior: {meses(caidas)}. Revisar tarifas y "
                       "promoción con anticipación.")
    if es_playa:
        riesgos.append("Temporada de huracanes del Pacífico (mayo-noviembre): plan de contingencia, políticas de "
                       "cancelación flexibles y seguro.")
    riesgos.append(f"Dependencia del mercado nacional ({100 - ext:.0f}% de los turistas): sensible a la economía "
                   "nacional y al costo de las carreteras.")
    riesgos.append("Las cifras de 2025-2026 son preliminares de DataTur y pueden revisarse; el pronóstico se "
                   "recalcula cada semana con la versión más reciente.")
    if riesgo != "baja":
        riesgos.append(f"Incertidumbre {riesgo}: planear con el escenario pesimista para costos fijos y con el base "
                       "para ingresos.")

    # ---------------- 6. indicadores a vigilar (con disparadores)
    kpis = [
        {"Indicador": "Ocupación semanal del hotel vs. pronóstico",
         "Disparador": "2 semanas seguidas por debajo del límite inferior del rango → activar promociones y revisar tarifa"},
        {"Indicador": "Tarifa promedio (ADR) y RevPAR",
         "Disparador": "RevPAR por debajo del mismo mes del año anterior → revisar mezcla de canales"},
        {"Indicador": "Reservaciones a 30/60/90 días (pickup)",
         "Disparador": "Ritmo de reservas 10% abajo del año anterior a 60 días → campaña táctica"},
        {"Indicador": "Estadía promedio y % de extranjeros",
         "Disparador": "Sin mejora en 2 trimestres → reforzar paquetes de estancia larga y promoción internacional"},
    ]

    # ---------------- 7. escenarios
    escenarios = {"Pesimista": float(p.li80.mean()), "Base": oc_f12, "Optimista": float(p.ls80.mean())}

    return {"conclusion": conclusion, "decision": decision, "tendencia": tendencia, "riesgo": riesgo,
            "ocupacion_ultimos_12": oc_u12, "ocupacion_previos_12": oc_p12, "ocupacion_proximos_12": oc_f12,
            "meses_con_dato_u12": int(len(u12)), "ultimo_periodo": ultimo, "pico": pico.periodo, "valle": valle.periodo,
            "trimestral": pd.DataFrame(trimestral), "medidas": pd.DataFrame(medidas), "plan": plan,
            "riesgos": riesgos, "kpis": pd.DataFrame(kpis), "escenarios": escenarios, "pronostico": p,
            "proximas_fechas": proximas_fechas()}


def a_markdown(destino: str, inf: dict) -> str:
    """Versión descargable del informe (Markdown)."""
    m = [f"# Informe de decisión · {destino}", "", f"Datos hasta {_mes_txt(inf['ultimo_periodo'])}. "
         "Fuente: SECTUR-DataTur. Elaboración propia.", "", "## Conclusión ejecutiva", ""]
    m += [f"- {c}" for c in inf["conclusion"]] + ["", f"**Decisión recomendada:** {inf['decision']}", ""]
    m += ["## Perspectiva trimestral", "", tabla_md(inf["trimestral"]), ""]
    m += ["## Medidas recomendadas", "", tabla_md(inf["medidas"].rename(columns=str.capitalize)), ""]
    m += ["## Próximas fechas importantes", "", tabla_md(inf["proximas_fechas"]), ""]
    m += ["## Plan de acción mensual", "", tabla_md(inf["plan"]), ""]
    m += ["## Riesgos", ""] + [f"- {r}" for r in inf["riesgos"]] + [""]
    m += ["## Indicadores a vigilar", "", tabla_md(inf["kpis"]), ""]
    return "\n".join(m)
