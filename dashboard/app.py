"""Observatorio Hotelero de Colima — tablero ejecutivo de planeación.

Primera vista: indicadores clave del destino (últimos 12 meses, último mes, próximo mes y próximos 12 meses).
Pestañas: Resumen y decisión · Plan de acción · Mi hotel · Explorador · Competencia · Mapa · Confiabilidad.

Uso (desde la raíz del repositorio):
    .venv\\Scripts\\python -m streamlit run dashboard/app.py
"""
from __future__ import annotations

import calendar
import json
import math
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(Path(__file__).parent))
import hero  # noqa: E402
from src import decision  # noqa: E402
from src.pipeline import linaje  # noqa: E402

ORO, PLATA, REP = RAIZ / "data" / "gold", RAIZ / "data" / "silver", RAIZ / "reports"

# Paleta sobria: azul noche, petróleo y acentos funcionales (verde = mejora, coral = alerta)
NOCHE, MAR, TEAL, CIELO = "#0C161B", "#15344C", "#0E7C86", "#5F95AF"
SOL, CORAL, VERDE, GRIS, TINTA, TEXTO2, BORDE = "#C98A12", "#D0492A", "#2E8B5E", "#C5CED8", "#13232F", "#5B6B7C", "#E2E8EE"
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
MESES_L = decision.MESES_L
COLOR_TEMP = {"Alta": TEAL, "Media": SOL, "Baja": CORAL}
COLOR_TIPO = {"Hotel": TEAL, "Motel": CORAL, "Departamento o casa amueblada": "#7A5CC7",
              "Cabañas y villas": VERDE, "Pensión o casa de huéspedes": SOL, "Campamento o albergue": CIELO}

st.set_page_config(page_title="Observatorio Hotelero · Colima", page_icon=":material/hotel:", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown {{ font-family: 'Inter', sans-serif; }}
.stApp {{ background: #F4F6F8; }}
.block-container {{ padding-top: .8rem; padding-bottom: 3rem; max-width: 1360px; }}
[data-testid="stSidebar"], [data-testid="collapsedControl"] {{ display: none; }}
header[data-testid="stHeader"] {{ background: transparent; height: 0; }}
h1, h2, h3, h4 {{ color: {TINTA}; letter-spacing: -0.02em; }}
iframe {{ border-radius: 18px; }}
@keyframes aparece {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}

.kpi {{ background: white; border: 1px solid {BORDE}; border-radius: 12px; padding: 14px 16px; height: 100%;
       animation: aparece .5s ease both; }}
.kpi .et {{ font-size: .72rem; font-weight: 700; color: {TEXTO2}; text-transform: uppercase; letter-spacing: .06em; }}
.kpi .v {{ font-size: 1.75rem; font-weight: 800; color: {TINTA}; letter-spacing: -.03em; line-height: 1.2; margin-top: 4px; }}
.kpi .d {{ font-size: .8rem; font-weight: 600; margin-top: 2px; }}
.kpi .n {{ font-size: .74rem; color: #8392A1; margin-top: 2px; }}
.up {{ color: {VERDE}; }} .down {{ color: {CORAL}; }} .neutral {{ color: {TEXTO2}; }}
.kpi.principal {{ background: {NOCHE}; border-color: {NOCHE}; }}
.kpi.principal .et {{ color: #9FB8C4; }} .kpi.principal .v {{ color: white; }} .kpi.principal .n {{ color: #9FB8C4; }}
.kpi.principal .up {{ color: #7FD9A8; }} .kpi.principal .down {{ color: #FF9C84; }}

.sec {{ font-size: .72rem; font-weight: 800; color: {TEAL}; text-transform: uppercase; letter-spacing: .1em; margin-top: 6px; }}
.tit {{ font-size: 1.35rem; font-weight: 800; color: {TINTA}; letter-spacing: -.02em; margin: 0 0 2px 0; }}
.sub {{ color: {TEXTO2}; font-size: .9rem; margin-bottom: 10px; }}
.etq {{ display: inline-block; border-radius: 6px; padding: 2px 9px; font-size: .74rem; font-weight: 700; margin-right: 6px; }}
.decision {{ background: #EAF4F4; border-left: 4px solid {TEAL}; border-radius: 8px; padding: 12px 16px; color: #1F3A46;
            font-size: .95rem; margin-top: 6px; }}
.esc {{ display: flex; gap: 8px; margin-top: 8px; }}
.esc div {{ flex: 1; border: 1px solid {BORDE}; border-radius: 8px; padding: 8px 10px; background: white; }}
.esc span {{ display: block; font-size: .7rem; color: {TEXTO2}; text-transform: uppercase; letter-spacing: .05em; font-weight: 700; }}
.esc b {{ font-size: 1.15rem; color: {TINTA}; }}
.pie {{ color: #7A8796; font-size: .74rem; margin-top: 28px; border-top: 1px solid {BORDE}; padding-top: 12px; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: white; }}
.tabla {{ width: 100%; border-collapse: collapse; background: white; border: 1px solid {BORDE}; border-radius: 10px;
         overflow: hidden; font-size: .86rem; margin-bottom: 8px; }}
.tabla th {{ background: #F1F4F7; color: {TEXTO2}; text-align: left; font-weight: 700; font-size: .74rem;
            text-transform: uppercase; letter-spacing: .04em; padding: 9px 12px; border-bottom: 1px solid {BORDE}; }}
.tabla td {{ padding: 9px 12px; border-bottom: 1px solid #EEF1F4; color: {TINTA}; vertical-align: top; line-height: 1.4; }}
.tabla tr:last-child td {{ border-bottom: none; }} .tabla tr:hover td {{ background: #F8FAFB; }}
.tabla td.tenue {{ color: #8392A1; font-style: italic; }}

[data-testid="stTabs"] [role="tablist"] {{ gap: 2px; border-bottom: 1px solid {BORDE}; margin: 10px 0 14px 0; }}
[data-testid="stTab"] {{ padding: 10px 14px !important; height: auto !important; border-radius: 8px 8px 0 0; }}
[data-testid="stTab"] p {{ font-size: .9rem !important; font-weight: 600; color: #4A5C6E; }}
[data-testid="stTab"]:not([aria-selected="true"]):hover {{ background: #E9EEF2; }}
[data-testid="stTab"][aria-selected="true"] p {{ color: {TINTA} !important; }}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {{ background-color: {TEAL}; height: 3px; }}
[data-testid="stTabs"] [data-baseweb="tab-border"] {{ display: none; }}
</style>""", unsafe_allow_html=True)


# ============================================================================= datos
@st.cache_data
def cargar():
    leer = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    o = pd.read_csv(ORO / "destino_mes.csv", low_memory=False)
    s = pd.read_csv(ORO / "serie_ocupacion_destino.csv")
    s["fecha"] = pd.to_datetime(s["periodo"])
    return {
        "oro": o, "serie": s,
        "cat": pd.read_csv(ORO / "hotel_categoria_mes.csv", low_memory=False),
        "pron": pd.read_csv(ORO / "pronostico_destino_mes.csv"),
        "met": leer(REP / "E4" / "pronostico_metricas.json"),
        "val": leer(REP / "E4" / "validacion_monitoreo.json"),
        "mun": pd.read_csv(ORO / "municipio_hospedaje.csv", dtype={"cvegeo": str}),
        "est": pd.read_csv(ORO / "establecimientos_hospedaje.csv"),
        "perfiles": pd.read_csv(ORO / "perfiles_destino.csv"),
        "mv": leer(REP / "estadistica" / "multivariado.json"),
        "calidad": leer(REP / "E1" / "calidad.json"), "faltantes": leer(REP / "E1" / "faltantes.json"),
        "linaje": leer(REP / "E2" / "linaje.json"), "geo": leer(REP / "E2" / "geoespacial.json"),
    }


@st.cache_data
def geo_municipios():
    g = gpd.read_file(PLATA / "municipios_colima.geojson")[["cvegeo", "nomgeo", "geometry"]]
    g["geometry"] = g.geometry.simplify(0.0008)
    return json.loads(g.to_json())


@st.cache_data
def tabla_linaje():
    return pd.read_csv(linaje.ARCHIVO_LINAJE, dtype=str)


@st.cache_data
def informe_destino(destino: str, _serie, _pron, _oro, _ranking, es_playa: bool, clave: str) -> dict:
    return decision.informe(destino, _serie, _pron, _oro, _ranking, es_playa)


D = cargar()
oro, serie, pron_all = D["oro"], D["serie"], D["pron"]
ULTIMO = serie.periodo.max()
U_ANIO, U_MES = int(ULTIMO[:4]), int(ULTIMO[5:])
MES_ACTUAL = str(pd.Timestamp.today().to_period("M"))


def mes_txt(per: str, corto=False) -> str:
    a, m = per.split("-")
    return f"{MESES[int(m) - 1] if corto else MESES_L[int(m) - 1]} {a}"


def ocup(d) -> float:
    d = d.dropna(subset=["cuartos_ocupados", "cuartos_disponibles"])
    return float(100 * d.cuartos_ocupados.sum() / d.cuartos_disponibles.sum()) if len(d) else float("nan")


def dias(per: str) -> int:
    a, m = map(int, per.split("-"))
    return calendar.monthrange(a, m)[1]


def kpi(col, etiqueta, valor, delta="", tono="neutral", nota="", principal=False, retraso=0.0):
    col.markdown(f"<div class='kpi {'principal' if principal else ''}' style='animation-delay:{retraso}s'>"
                 f"<div class='et'>{etiqueta}</div><div class='v'>{valor}</div>"
                 f"<div class='d {tono}'>{delta}</div><div class='n'>{nota}</div></div>", unsafe_allow_html=True)


def flecha(v: float, sufijo=" pts") -> tuple[str, str]:
    if pd.isna(v):
        return "sin comparativo", "neutral"
    return f"{'▲' if v >= 0 else '▼'} {abs(v):.1f}{sufijo}", ("up" if v >= 0 else "down")


def titulo(eti, tit, sub=""):
    st.markdown(f"<div class='sec'>{eti}</div><div class='tit'>{tit}</div><div class='sub'>{sub}</div>",
                unsafe_allow_html=True)


def estilo(fig, alto=380, leyenda=True):
    fig.update_layout(height=alto, margin=dict(t=30, b=10, l=10, r=10), plot_bgcolor="white", paper_bgcolor="white",
                      font=dict(family="Inter, sans-serif", color=TINTA, size=12.5), showlegend=leyenda,
                      legend=dict(orientation="h", y=1.1, x=0, title=None),
                      hoverlabel=dict(font_family="Inter, sans-serif"), hovermode="x unified")
    fig.update_xaxes(showgrid=False, linecolor="#D9E0E8")
    fig.update_yaxes(gridcolor="#EEF1F5", zeroline=False)
    return fig


def tabla_html(df: pd.DataFrame, colores: dict | None = None, anchos: dict | None = None) -> None:
    """Tabla con texto ajustado (no se corta) para lectura tipo informe. colores: {columna: {valor: color}}."""
    colores, anchos = colores or {}, anchos or {}
    cab = "".join(f"<th style='width:{anchos.get(c, 'auto')}'>{c}</th>" for c in df.columns)
    filas = []
    for r in df.itertuples(index=False):
        celdas = []
        for c, v in zip(df.columns, r):
            v = "" if pd.isna(v) else str(v)
            col = colores.get(c, {}).get(v)
            estilo_c = f" style='color:{col};font-weight:700'" if col else ""
            clase = " class='tenue'" if v.startswith("Ya transcurrido") else ""
            celdas.append(f"<td{estilo_c}{clase}>{v}</td>")
        filas.append("<tr>" + "".join(celdas) + "</tr>")
    st.markdown(f"<table class='tabla'><thead><tr>{cab}</tr></thead><tbody>{''.join(filas)}</tbody></table>",
                unsafe_allow_html=True)


def csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


CFG = {"displayModeBar": False}

# ============================================================================= barra superior
info = oro.drop_duplicates("centro").set_index("centro")[["tipo_centro", "litoral"]]
destinos = sorted(set(pron_all.centro) & set(info.index))
# Selector en dos pasos: primero el grupo (Colima al frente, luego la competencia nacional), después el destino
GRUPOS = {
    "Colima": [x for x in ["Manzanillo", "Colima"] if x in destinos],
    "Pacífico": sorted(x for x in destinos if info.loc[x, "tipo_centro"] == "Centros de Playa"
                                  and info.loc[x, "litoral"] == "Pacífico" and x not in ("Manzanillo",)),
    "Golfo y Caribe": sorted(x for x in destinos if info.loc[x, "tipo_centro"] == "Centros de Playa"
                                        and info.loc[x, "litoral"] != "Pacífico"),
    "Ciudades": sorted(x for x in destinos if info.loc[x, "tipo_centro"] == "Ciudades" and x != "Colima"),
}
b0, b1, b2, b3 = st.columns([2.2, 1.3, 1.7, 1.3], vertical_alignment="bottom")
grupo_sel = b0.segmented_control("Grupo de destinos", list(GRUPOS), default="Colima", key="grupo_sel",
                                 help="Colima primero; los demás grupos sirven para comparar con la competencia.")
opciones = GRUPOS[grupo_sel or "Colima"]
destino = b1.selectbox("Destino", opciones, index=0, key=f"destino_{grupo_sel}",
                       help="Todo el tablero se recalcula para el destino elegido.")
es_playa = info.loc[destino, "tipo_centro"] == "Centros de Playa"
if es_playa:
    grupo = info[(info.tipo_centro == "Centros de Playa") & (info.litoral == info.loc[destino, "litoral"])].index
    grupo_txt = f"destinos de playa del {info.loc[destino, 'litoral']}"
else:
    grupo = info[info.tipo_centro == "Ciudades"].index
    grupo_txt = "ciudades monitoreadas"

# ranking del año en curso (enero → último mes publicado) a partir de la serie oficial reciente
ytd = serie[(serie.anio == U_ANIO) & (serie.centro.isin(grupo))]
ranking = (ytd.groupby("centro")[["cuartos_ocupados", "cuartos_disponibles"]].apply(ocup).rename("ocupacion")
           .dropna().sort_values(ascending=False).to_frame())
if destino not in ranking.index:   # destino sin datos recientes: se usa el promedio pospandemia
    pos_base = oro[(oro.centro.isin(grupo)) & (oro.periodo_covid == "Pospandemia")]
    ranking = (pos_base.groupby("centro")[["cuartos_ocupados", "cuartos_disponibles"]].apply(ocup)
               .rename("ocupacion").sort_values(ascending=False).to_frame())
inf = informe_destino(destino, serie, pron_all, oro, ranking, es_playa, f"{destino}|{ULTIMO}|{MES_ACTUAL}")
p = inf["pronostico"]
s_dest = serie[serie.centro == destino].sort_values("periodo")

b2.markdown(f"<div style='color:{TEXTO2};font-size:.85rem;padding-bottom:10px'>Datos oficiales SECTUR-DataTur hasta "
            f"<b>{mes_txt(ULTIMO)}</b> · pronóstico {mes_txt(p.periodo.iloc[0])} – {mes_txt(p.periodo.iloc[-1])} · "
            f"se actualiza cada semana</div>", unsafe_allow_html=True)
b3.download_button("Descargar informe de decisión", decision.a_markdown(destino, inf).encode("utf-8"),
                   file_name=f"informe_{destino.lower().replace(' ', '_')}.md", mime="text/markdown",
                   icon=":material/download:", width="stretch")

# ============================================================================= encabezado compacto
etq_tend = {"crecimiento": "Tendencia: crecimiento", "estabilidad": "Tendencia: estable",
            "contracción": "Tendencia: contracción"}[inf["tendencia"]]
st.iframe(hero.banner(destino, "Tablero de planeación hotelera: qué se espera los próximos 12 meses y qué hacer al "
                      "respecto. Fuentes oficiales: SECTUR, Banxico e INEGI.",
                      [etq_tend, f"Temporada alta: {mes_txt(inf['pico'])}", f"Mes más bajo: {mes_txt(inf['valle'])}",
                       f"Incertidumbre {inf['riesgo']}"]), height=200)   # HTML propio y fijo (no viene del usuario)

# ============================================================================= indicadores clave
ult = s_dest[s_dest.periodo == s_dest.dropna(subset=["ocupacion_pct"]).periodo.max()].iloc[0]
ant = s_dest[s_dest.periodo == str(pd.Period(ult.periodo, freq="M") - 12)]
ant_v = float(ant.ocupacion_pct.iloc[0]) if len(ant) and pd.notna(ant.ocupacion_pct.iloc[0]) else float("nan")
futuros = p[~p.transcurrido]
prox = (futuros if len(futuros) else p).iloc[0]
pos = list(ranking.index).index(destino) + 1 if destino in ranking.index else None

k = st.columns(5)
d_, t_ = flecha(inf["ocupacion_ultimos_12"] - inf["ocupacion_previos_12"])
kpi(k[0], "Ocupación últimos 12 meses", f"{inf['ocupacion_ultimos_12']:.1f}%", f"{d_} vs 12 meses previos", t_,
    f"{mes_txt(str(pd.Period(ULTIMO, freq='M') - 11), True)} – {mes_txt(ULTIMO, True)}")
d_, t_ = flecha(ult.ocupacion_pct - ant_v)
kpi(k[1], f"Último mes · {mes_txt(ult.periodo)}", f"{ult.ocupacion_pct:.1f}%", f"{d_} vs mismo mes año anterior", t_,
    "dato oficial preliminar", retraso=.05)
kpi(k[2], f"Pronóstico · {mes_txt(prox.periodo)}", f"{prox.pronostico_pct:.1f}%",
    f"rango probable {prox.li80:.0f}–{prox.ls80:.0f}%", "neutral",
    f"año anterior: {prox.anio_anterior:.1f}%" if pd.notna(prox.anio_anterior) else "", retraso=.1)
d_, t_ = flecha(inf["ocupacion_proximos_12"] - inf["ocupacion_ultimos_12"])
kpi(k[3], "Promedio próximos 12 meses", f"{inf['ocupacion_proximos_12']:.1f}%", f"{d_} vs últimos 12", t_,
    f"escenarios {inf['escenarios']['Pesimista']:.0f}% – {inf['escenarios']['Optimista']:.0f}%", principal=True,
    retraso=.15)
kpi(k[4], f"Posición {U_ANIO} (ene–{MESES[U_MES - 1].lower()})", f"{pos}.º de {len(ranking)}" if pos else "s/d",
    f"líder: {ranking.index[0] if ranking.index[0] != destino else ranking.index[1]}", "neutral", grupo_txt,
    retraso=.2)

tabs = st.tabs([":material/insights: Resumen y decisión", ":material/checklist: Plan de acción",
                ":material/hotel: Mi hotel", ":material/query_stats: Explorador",
                ":material/leaderboard: Competencia", ":material/scatter_plot: Perfiles", ":material/map: Mapa",
                ":material/verified: Confiabilidad"])

# ============================================================================= RESUMEN Y DECISIÓN
with tabs[0]:
    cI, cD = st.columns([1.55, 1], gap="medium")
    with cI:
        titulo("Pronóstico", f"Ocupación de {destino}: últimos 3 años y próximos 12 meses",
               "Línea sólida: dato oficial. Línea punteada: pronóstico. Banda: rango probable (80 %) y posible (95 %).")
        hist = s_dest[s_dest.periodo > str(pd.Period(ULTIMO, freq="M") - 36)]
        fut = p.assign(fecha=pd.to_datetime(p.periodo))
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=list(fut.fecha) + list(fut.fecha[::-1]), y=list(fut.ls95) + list(fut.li95[::-1]),
                                 fill="toself", fillcolor="rgba(95,149,175,.13)", line=dict(width=0),
                                 name="Rango posible (95 %)", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=list(fut.fecha) + list(fut.fecha[::-1]), y=list(fut.ls80) + list(fut.li80[::-1]),
                                 fill="toself", fillcolor="rgba(14,124,134,.20)", line=dict(width=0),
                                 name="Rango probable (80 %)", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=hist.fecha, y=hist.ocupacion_pct, name="Dato oficial", mode="lines+markers",
                                 line=dict(color=NOCHE, width=2.2), marker=dict(size=4),
                                 hovertemplate="%{y:.1f}%"))
        fig.add_trace(go.Scatter(x=fut.fecha, y=fut.pronostico_pct, name="Pronóstico", mode="lines+markers",
                                 line=dict(color=TEAL, width=3, dash="dot"), marker=dict(size=6),
                                 hovertemplate="%{y:.1f}%"))
        corte = (fut.fecha.iloc[0] - pd.DateOffset(days=15)).strftime("%Y-%m-%d")
        fig.add_shape(type="line", x0=corte, x1=corte, y0=0, y1=1, yref="paper", line=dict(dash="dash", color="#9AA9B8"))
        hoy = pd.Timestamp.today().normalize().strftime("%Y-%m-%d")
        fig.add_shape(type="line", x0=hoy, x1=hoy, y0=0, y1=1, yref="paper", line=dict(color=SOL, width=1))
        fig.add_annotation(x=hoy, y=1, yref="paper", text="hoy", showarrow=False, font=dict(color=SOL, size=11),
                           xanchor="left", yanchor="top")
        fig.update_yaxes(title="% de cuartos ocupados", ticksuffix="%", range=[0, 100])
        estilo(fig, 440).update_layout(legend=dict(orientation="h", y=-0.12, x=0), margin=dict(b=40))
        st.plotly_chart(fig, width="stretch", config=CFG)
        met_d = D["met"]["por_destino"].get(destino, {})
        st.caption(f"Método publicado: {met_d.get('metodo_publicado', 's/d')}. Elegido entre cuatro candidatos por su "
                   f"error al pronosticar el último año real: ±{met_d.get('mae_publicado', float('nan')):.1f} puntos en "
                   f"promedio. Entrenado con {met_d.get('meses_entrenamiento', 0)} meses (2016 → {mes_txt(ULTIMO)}).")
    with cD:
        with st.container(border=True):
            color_t = {"crecimiento": VERDE, "estabilidad": TEAL, "contracción": CORAL}[inf["tendencia"]]
            color_r = {"baja": VERDE, "media": SOL, "alta": CORAL}[inf["riesgo"]]
            st.markdown(f"<div class='sec' style='margin-top:0'>Conclusión ejecutiva</div>"
                        f"<span class='etq' style='background:{color_t}1A;color:{color_t}'>{etq_tend}</span>"
                        f"<span class='etq' style='background:{color_r}1A;color:{color_r}'>Incertidumbre "
                        f"{inf['riesgo']}</span>", unsafe_allow_html=True)
            st.markdown("\n".join(f"- {c}" for c in inf["conclusion"]))
            st.markdown("<div class='sec'>Decisión recomendada</div>", unsafe_allow_html=True)
            st.markdown(inf["decision"])
            esc = inf["escenarios"]
            st.markdown("<div class='esc'>" + "".join(f"<div><span>{n}</span><b>{v:.1f}%</b></div>"
                                                      for n, v in esc.items()) + "</div>", unsafe_allow_html=True)
            st.caption("Escenarios: ocupación promedio de los próximos 12 meses con el límite inferior, central y "
                       "superior del rango probable.")

    titulo("Perspectiva trimestral", "¿Qué trimestres serán fuertes y cuáles débiles?",
           "Comparado contra el mismo trimestre del año anterior.")
    tri = inf["trimestral"]
    tabla_html(tri, {"Frente al resto del año": {"Fuerte": VERDE, "Débil": CORAL, "Normal": TEXTO2}})
    st.caption("«Frente al resto del año» compara cada trimestre con los otros tres del pronóstico (tercio más alto = "
               "Fuerte, tercio más bajo = Débil). «vs. año anterior» lo compara con el mismo trimestre del año pasado: "
               "un trimestre puede crecer contra el año anterior y aun así ser el más flojo del año.")

# ============================================================================= PLAN DE ACCIÓN
with tabs[1]:
    titulo("Próximas fechas importantes", "Festivos, puentes y vacaciones que vienen",
           "Fechas de alta demanda en México con los días que faltan y cuándo empezar a prepararse (6 semanas antes).")
    tabla_html(decision.proximas_fechas(), anchos={"Fecha": "22%", "Evento": "20%", "Faltan": "10%"})
    st.write("")
    titulo("Medidas recomendadas", f"Qué hacer, cuándo y por qué en {destino}",
           "Cada medida se deriva del pronóstico y de los datos del destino; la columna «Dato que la respalda» "
           "explica la razón.")
    med = inf["medidas"].rename(columns={"area": "Área", "prioridad": "Prioridad", "medida": "Medida",
                                         "cuando": "Cuándo", "dato": "Dato que la respalda"})
    areas = st.pills("Filtrar por área", sorted(med["Área"].unique()), selection_mode="multi",
                     default=sorted(med["Área"].unique()))
    med_f = med[med["Área"].isin(areas or med["Área"].unique())]
    med_f = med_f.assign(_o=med_f["Prioridad"].map({"Alta": 0, "Media": 1, "Baja": 2})).sort_values(
        ["_o", "Área"], kind="stable").drop(columns="_o")
    tabla_html(med_f, {"Prioridad": {"Alta": CORAL, "Media": SOL}},
               {"Área": "13%", "Prioridad": "8%", "Medida": "35%", "Cuándo": "20%"})

    titulo("Plan mensual", "Calendario de los próximos 12 meses",
           "La temporada es relativa al destino: sus 4 meses más fuertes (alta), los intermedios y los 4 más "
           "débiles (baja).")
    st.markdown("<div class='decision'><b>Cómo se asigna la temporada.</b> Se ordenan los 12 meses pronosticados de "
                "mayor a menor ocupación: los 4 primeros son <b>Alta</b>, los 4 últimos <b>Baja</b> y los demás "
                "<b>Media</b>. Es una comparación dentro del propio año del destino, no contra otros destinos. Como "
                "SECTUR publica datos por mes completo, el promedio esconde picos de una o dos semanas (Navidad, "
                "Semana Santa, puentes): por eso la columna <b>Fechas pico del mes</b> los marca, y la acción pide "
                "tarifa alta en esas fechas aunque el mes sea Media o Baja.</div>", unsafe_allow_html=True)
    st.write("")
    tabla_html(inf["plan"], {"Temporada": COLOR_TEMP}, {"Acción principal": "24%", "Por qué": "15%",
                                                        "Fechas pico del mes": "15%"})
    cT, cR = st.columns([1.2, 1], gap="medium")
    with cT:
        titulo("Temporadas", "Ocupación esperada por mes", "Barras: pronóstico · línea fina: rango probable.")
        fig = go.Figure(go.Bar(x=[mes_txt(x, True) for x in p.periodo], y=p.pronostico_pct,
                               marker_color=[COLOR_TEMP[t] for t in p.temporada],
                               marker_pattern_shape=["/" if t else "" for t in p.transcurrido],
                               error_y=dict(type="data", symmetric=False, array=p.ls80 - p.pronostico_pct,
                                            arrayminus=p.pronostico_pct - p.li80, color="#9AA9B8", thickness=1),
                               text=[f"{v:.0f}%" for v in p.pronostico_pct], textposition="outside",
                               hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
        fig.update_yaxes(ticksuffix="%", range=[0, 105])
        st.plotly_chart(estilo(fig, 420, leyenda=False), width="stretch", config=CFG)
        if p.transcurrido.any():
            st.caption("Barras rayadas: meses ya transcurridos cuyo dato oficial aún no se publica.")

    with cR:
        titulo("Riesgos", "Qué puede salir distinto a lo esperado")
        with st.container(border=True):
            st.markdown("\n".join(f"- {r}" for r in inf["riesgos"]))
    titulo("Seguimiento", "Indicadores a vigilar y cuándo reaccionar")
    tabla_html(inf["kpis"], anchos={"Indicador": "38%"})

# ============================================================================= MI HOTEL + SIMULADOR
with tabs[2]:
    titulo("Mi hotel", "Ingreso y personal esperados para tu hotel en los próximos 12 meses",
           "Escribe los datos básicos de tu hotel. No se guardan: sólo se usan para calcular en esta pantalla.")
    cats_dest = D["cat"][(D["cat"].centro == destino) & (D["cat"].periodo_covid == "Pospandemia")]
    categorias = [c for c in ["1 estrella", "2 estrellas", "3 estrellas", "4 estrellas", "5 estrellas", "Sin categoría"]
                  if c in set(cats_dest.categoria)] or ["Sin categoría"]
    f1, f2, f3, f4 = st.columns(4)
    categoria = f1.selectbox("Categoría de tu hotel", categorias,
                             index=categorias.index("4 estrellas") if "4 estrellas" in categorias else 0)
    cuartos = f2.number_input("Número de cuartos", 5, 2000, 60, step=5)
    tarifa = f3.number_input("Tarifa promedio por noche (MXN)", 200, 50000, 1800, step=100)
    ratio = f4.number_input("Cuartos que limpia una camarista por turno", 8, 25, 14,
                            help="Referencia común en hotelería: entre 12 y 16 cuartos por turno.")
    usar_propia = st.toggle("Conozco la ocupación promedio de mi hotel (ajusta el cálculo a tu hotel)")
    propia = st.slider("Ocupación promedio de tu hotel en el último año (%)", 5, 100, 55) if usar_propia else None

    d_pos = oro[(oro.centro == destino) & (oro.periodo_covid == "Pospandemia")]
    oc_dest = d_pos.groupby("mes")[["cuartos_ocupados", "cuartos_disponibles"]].apply(ocup)
    oc_cat = (cats_dest[cats_dest.categoria == categoria].groupby("mes")
              .apply(lambda x: (x.ocupacion_pct * x.cuartos_disponibles).sum() / x.cuartos_disponibles.sum(),
                     include_groups=False))
    factor = (oc_cat / oc_dest).reindex(range(1, 13)).fillna(1.0)
    prom_cat = float(oc_cat.mean()) if len(oc_cat) else inf["ocupacion_ultimos_12"]
    ajuste = (propia / prom_cat) if propia else 1.0
    yo = p[["periodo", "mes", "pronostico_pct", "li80", "ls80", "temporada"]].copy()
    for c_ in ["pronostico_pct", "li80", "ls80"]:
        yo[c_] = (yo[c_] * factor.reindex(yo.mes.astype(int)).to_numpy() * ajuste).clip(0, 100)
    yo["dias"] = [dias(x) for x in yo.periodo]
    yo["ocupados_noche"] = cuartos * yo.pronostico_pct / 100
    yo["ingreso"] = yo.ocupados_noche * yo.dias * tarifa
    yo["camaristas"] = [math.ceil(x / ratio) for x in yo.ocupados_noche]
    ingreso_anual = yo.ingreso.sum()
    pesimista = (cuartos * yo.li80 / 100 * yo.dias * tarifa).sum()
    optimista = (cuartos * yo.ls80 / 100 * yo.dias * tarifa).sum()
    etq_m = [mes_txt(x, True) for x in yo.periodo]

    c = st.columns(4)
    diff_cat = (propia - prom_cat) if propia else (prom_cat - inf["ocupacion_ultimos_12"])
    kpi(c[0], f"Ocupación típica {categoria}", f"{prom_cat:.0f}%",
        f"tu hotel: {propia}% ({diff_cat:+.0f} pts)" if propia else f"{diff_cat:+.0f} pts vs el destino",
        "up" if diff_cat >= 0 else "down", "promedio 2022 en adelante")
    kpi(c[1], "Ingreso esperado 12 meses", f"${ingreso_anual / 1e6:,.1f} M",
        f"rango ${pesimista / 1e6:,.1f} – {optimista / 1e6:,.1f} M", "neutral", "escenario pesimista – optimista",
        principal=True)
    kpi(c[2], "Mes de mayor ingreso", etq_m[int(yo.ingreso.to_numpy().argmax())], f"${yo.ingreso.max() / 1e3:,.0f} mil")
    kpi(c[3], "Camaristas necesarias", f"{yo.camaristas.min()} – {yo.camaristas.max()}",
        f"pico en {etq_m[int(yo.camaristas.to_numpy().argmax())]}")
    st.write("")
    cg1, cg2 = st.columns([1.6, 1])
    with cg1:
        fig = go.Figure()
        fig.add_bar(x=etq_m, y=yo.ingreso / 1e3, name="Ingreso esperado (miles MXN)",
                    marker_color=[COLOR_TEMP[t] for t in yo.temporada], opacity=.9,
                    hovertemplate="$%{y:,.0f} mil")
        fig.add_trace(go.Scatter(x=etq_m, y=yo.pronostico_pct, name="Ocupación esperada %", yaxis="y2",
                                 mode="lines+markers", line=dict(color=NOCHE, width=2.2), hovertemplate="%{y:.0f}%"))
        fig.update_layout(yaxis=dict(title="miles de MXN"), yaxis2=dict(title="% ocupación", overlaying="y",
                          side="right", range=[0, 100], dtick=20, ticksuffix="%", showgrid=False))
        st.plotly_chart(estilo(fig, 370), width="stretch", config=CFG)
    with cg2:
        st.dataframe(pd.DataFrame({"Mes": etq_m, "Ocupación": [f"{v:.0f}%" for v in yo.pronostico_pct],
                                   "Cuartos/noche": [f"{v:.0f}" for v in yo.ocupados_noche],
                                   "Camaristas": yo.camaristas.values,
                                   "Ingreso": [f"${v:,.0f}" for v in yo.ingreso]}),
                     hide_index=True, width="stretch", height=370)

    titulo("Simulador", "¿Qué pasa si cambio mi estrategia?",
           "Tú defines los supuestos: el sistema no asume cómo reaccionan los clientes a un cambio de precio.")
    s1, s2, s3 = st.columns(3)
    t_alta = s1.slider("Cambio de tarifa en temporada alta (%)", -20, 40, 10, 5)
    t_baja = s2.slider("Cambio de tarifa en temporada baja (%)", -40, 20, -15, 5)
    extra = s3.slider("Puntos extra de ocupación en temporada baja (promociones)", 0, 20, 5)
    sim = yo.copy()
    sim["tarifa"] = tarifa * sim.temporada.map({"Alta": 1 + t_alta / 100, "Baja": 1 + t_baja / 100, "Media": 1.0})
    sim["ocup"] = (sim.pronostico_pct + sim.temporada.map({"Baja": extra}).fillna(0)).clip(0, 100)
    sim["ingreso_sim"] = cuartos * sim.ocup / 100 * sim.dias * sim.tarifa
    delta = sim.ingreso_sim.sum() - ingreso_anual
    c = st.columns([1, 2.2])
    kpi(c[0], "Ingreso 12 meses con tu estrategia", f"${sim.ingreso_sim.sum() / 1e6:,.2f} M",
        f"{'▲' if delta >= 0 else '▼'} ${abs(delta) / 1e3:,.0f} mil ({delta / ingreso_anual:+.1%})",
        "up" if delta >= 0 else "down", "contra el escenario base", principal=True)
    with c[1]:
        fig = go.Figure()
        fig.add_bar(x=etq_m, y=yo.ingreso / 1e3, name="Base", marker_color=GRIS)
        fig.add_bar(x=etq_m, y=sim.ingreso_sim / 1e3, name="Con tu estrategia", marker_color=TEAL)
        fig.update_layout(barmode="group", yaxis_title="miles de MXN")
        st.plotly_chart(estilo(fig, 280), width="stretch", config=CFG)
    st.download_button("Descargar mi proyección (CSV)",
                       csv(sim[["periodo", "temporada", "ocup", "tarifa", "camaristas", "ingreso_sim"]]
                           .rename(columns={"ocup": "ocupacion_pct", "ingreso_sim": "ingreso_mxn"}).round(1)),
                       file_name="mi_hotel_proyeccion.csv", mime="text/csv", icon=":material/download:")
    st.caption("Cálculo: ocupación pronosticada del destino × diferencia típica de tu categoría (2022 en adelante) × "
               "tu ajuste opcional; ingreso = cuartos × ocupación × días × tarifa; camaristas = cuartos ocupados por "
               "noche ÷ cuartos por camarista. Es una estimación para planear, no una garantía.")

# ============================================================================= EXPLORADOR
with tabs[3]:
    titulo("Explorador", "Compara destinos y periodos en segundos",
           "Elige destinos, indicador y periodo; la tabla y la gráfica se actualizan y puedes descargarlas.")
    METRICAS = {
        "Ocupación (%)": ("serie", "ocupacion_pct"),
        "Cuartos disponibles": ("serie", "cuartos_disponibles"),
        "Cuartos ocupados": ("serie", "cuartos_ocupados"),
        "Llegadas de turistas (hasta 2024)": ("oro", "llegadas"),
        "Noches por turista (hasta 2024)": ("oro", "estadia"),
        "% turistas extranjeros (hasta 2024)": ("oro", "extranjeros"),
    }
    e1, e2, e3 = st.columns([2.2, 1.2, 1.6])
    sel = e1.multiselect("Destinos", destinos,
                         default=[destino] + [x for x in ranking.index if x != destino][:3], max_selections=8)
    metrica = e2.selectbox("Indicador", list(METRICAS))
    vista = e3.segmented_control("Agregación", ["Mensual", "Anual", "Acumulado del año"], default="Anual")
    fuente, colm = METRICAS[metrica]
    base = (serie if fuente == "serie" else oro).copy()
    base = base[base.centro.isin(sel or [destino])]
    anios = sorted(base.anio.unique())
    r1, r2 = st.select_slider("Periodo", options=anios, value=(max(anios[0], anios[-1] - 5), anios[-1]))
    base = base[(base.anio >= r1) & (base.anio <= r2)]
    if vista == "Acumulado del año":
        tope = int(base[base.anio == base.anio.max()].mes.max())
        base = base[base.mes <= tope]
        st.caption(f"Acumulado enero–{MESES_L[tope - 1]} de cada año, para comparar periodos equivalentes.")
    elif vista == "Anual" and fuente == "serie" and r2 == U_ANIO and U_MES < 12:
        st.caption(f"{U_ANIO} sólo incluye enero–{MESES_L[U_MES - 1]}. Para compararlo con años anteriores usa "
                   "«Acumulado del año».")

    def agrega(g: pd.DataFrame) -> float:
        if colm == "ocupacion_pct":
            return ocup(g)
        if colm == "estadia":
            return float(g.turistas_noche.sum() / g.llegadas.sum())
        if colm == "extranjeros":
            return float(100 * g.llegadas_no_residentes.sum() / g.llegadas.sum())
        return float(g[colm].sum())

    if vista == "Mensual":
        base = base.assign(periodo_x=pd.to_datetime(base.periodo))
        t = base.groupby(["centro", "periodo_x"]).apply(agrega, include_groups=False).rename("valor").reset_index()
        x, etq_x = "periodo_x", "Mes"
    else:
        t = base.groupby(["centro", "anio"]).apply(agrega, include_groups=False).rename("valor").reset_index()
        x, etq_x = "anio", "Año"
    fig = px.line(t, x=x, y="valor", color="centro", markers=True,
                  color_discrete_sequence=[TEAL, NOCHE, CORAL, SOL, CIELO, VERDE, "#7A5CC7", "#8A6D3B"])
    fig.update_traces(hovertemplate="%{y:,.1f}")
    fig.update_layout(xaxis_title=None, yaxis_title=metrica)
    if vista != "Mensual":
        fig.update_xaxes(dtick=1)
    st.plotly_chart(estilo(fig, 400), width="stretch", config=CFG)
    piv = t.pivot(index=x, columns="centro", values="valor").round(2)
    piv.index = piv.index.strftime("%Y-%m") if vista == "Mensual" else piv.index
    piv = piv.reset_index().rename(columns={x: etq_x})
    st.dataframe(piv, hide_index=True, width="stretch", height=min(38 * (len(piv) + 1), 420))
    st.download_button("Descargar tabla (CSV)", csv(piv), file_name="explorador_observatorio.csv", mime="text/csv",
                       icon=":material/download:")

# ============================================================================= COMPETENCIA
with tabs[4]:
    titulo("Competencia", f"{destino} frente a los {grupo_txt}",
           f"Ocupación acumulada enero–{MESES_L[U_MES - 1]} {U_ANIO} (dato oficial reciente). Estadía y % de "
           "extranjeros: último año completo con llegadas (2024).")
    res = ranking.sort_values("ocupacion")
    mezcla = oro[(oro.centro.isin(res.index)) & (oro.anio == oro.anio.max())].groupby("centro").apply(
        lambda g: pd.Series({"estadia": g.turistas_noche.sum() / g.llegadas.sum(),
                             "extranjeros": 100 * g.llegadas_no_residentes.sum() / g.llegadas.sum()}),
        include_groups=False)
    res = res.join(mezcla)
    lider = res.index[-1]
    c = st.columns(4)
    kpi(c[0], "Lugar en ocupación", f"{pos}.º de {len(res)}" if pos else "s/d", principal=True)
    kpi(c[1], f"Distancia con {lider}" if lider != destino else "Posición",
        f"{res.ocupacion[lider] - res.ocupacion.get(destino, float('nan')):.1f} pts" if lider != destino else "Líder")
    kpi(c[2], "Noches por turista", f"{res.estadia.get(destino, float('nan')):.1f}",
        nota=f"máximo del grupo: {res.estadia.max():.1f}")
    kpi(c[3], "% turistas extranjeros", f"{res.extranjeros.get(destino, float('nan')):.0f}%",
        nota=f"máximo del grupo: {res.extranjeros.max():.0f}%")
    st.write("")
    fig = go.Figure(go.Bar(y=res.index, x=res.ocupacion, orientation="h",
                           marker_color=[TEAL if i == destino else GRIS for i in res.index],
                           text=[f"{v:.1f}%" for v in res.ocupacion], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.update_xaxes(ticksuffix="%", range=[0, res.ocupacion.max() + 12])
    fig.update_layout(hovermode="closest")
    st.plotly_chart(estilo(fig, 26 * len(res) + 80, leyenda=False), width="stretch", config=CFG)
    lid3 = res.tail(3)
    st.markdown(f"<div class='decision'><b>Lectura:</b> los tres líderes ({', '.join(lid3.index[::-1])}) reciben en "
                f"promedio <b>{lid3.extranjeros.mean():.0f}% de turistas extranjeros</b> y retienen "
                f"<b>{lid3.estadia.mean():.1f} noches</b>; {destino}: {res.extranjeros.get(destino, float('nan')):.0f}% "
                f"y {res.estadia.get(destino, float('nan')):.1f}. Turismo internacional y estancias largas son la "
                f"palanca principal para cerrar la brecha.</div>", unsafe_allow_html=True)

# ============================================================================= PERFILES (PCA)
with tabs[5]:
    mv = D["mv"]
    perf = D["perfiles"]
    nombres, var = mv["pca"]["nombres"], mv["pca"]["varianza_explicada"]
    titulo("Perfiles", "¿A qué destinos se parece cada uno?",
           "Mapa de los 64 destinos con siete variables a la vez (2022 en adelante), resumidas en dos índices con "
           "componentes principales. Destinos cercanos en el mapa se comportan parecido.")
    sel_p = perf[perf.centro == destino]
    a_ = perf.set_index("centro")[["CP1", "CP2", "CP3"]]
    gem = (np.sqrt(((a_ - a_.loc[destino]) ** 2).sum(1)).drop(destino).sort_values().head(3)
           if destino in a_.index else pd.Series(dtype=float))
    c = st.columns(3)
    if len(sel_p):
        kpi(c[0], nombres["CP1"], f"{sel_p.CP1.iloc[0]:+.2f}", nota="0 = promedio de los 64 destinos", principal=True)
        kpi(c[1], nombres["CP2"], f"{sel_p.CP2.iloc[0]:+.2f}", nota="0 = promedio de los 64 destinos")
        kpi(c[2], "Destinos gemelos", ", ".join(gem.index[:2]), nota=f"y {gem.index[2]}" if len(gem) > 2 else "")
    st.write("")
    colg = {"Playa Pacífico": TEAL, "Playa Golfo-Caribe": SOL, "Ciudades": GRIS}
    fig = go.Figure()
    for g, d in perf.groupby("grupo"):
        fig.add_trace(go.Scatter(x=d.CP1, y=d.CP2, mode="markers", name=g, text=d.centro,
                                 marker=dict(size=10, color=colg.get(g, GRIS), line=dict(width=1, color="white")),
                                 hovertemplate="%{text}<br>CP1 %{x:.2f} · CP2 %{y:.2f}<extra></extra>"))
    if len(sel_p):
        fig.add_trace(go.Scatter(x=sel_p.CP1, y=sel_p.CP2, mode="markers+text", text=[destino], name=destino,
                                 textposition="top center", marker=dict(size=18, color=CORAL, symbol="star",
                                                                        line=dict(width=1, color="white"))))
    fig.add_hline(y=0, line_color="#D8DFE3")
    fig.add_vline(x=0, line_color="#D8DFE3")
    fig.update_layout(hovermode="closest", xaxis_title=f"{nombres['CP1']} ({100 * var[0]:.0f} %)",
                      yaxis_title=f"{nombres['CP2']} ({100 * var[1]:.0f} %)")
    st.plotly_chart(estilo(fig, 520), width="stretch", config=CFG)
    m_ = mv["manova"]["Pillai's trace"]
    st.markdown(f"<div class='decision'><b>Cómo leerlo:</b> a la derecha están los destinos grandes, internacionales y "
                f"de estancias largas (Los Cabos, Nuevo Nayarit, Cancún); arriba, los que se recuperaron con más fuerza "
                f"después de la pandemia con turismo familiar. Para crecer, un destino se mueve hacia la derecha: más "
                f"turistas extranjeros y más noches por visita. Los tres grupos (playas del Pacífico, del Golfo y Caribe, "
                f"y ciudades) tienen perfiles distintos con significancia estadística (MANOVA, traza de Pillai "
                f"{m_['valor']:.2f}, p < 0.001).</div>", unsafe_allow_html=True)
    st.caption("Análisis completo: laboratorio/03_multivariado.ipynb. Variables: ocupación, noches por turista, "
               "% de extranjeros, turistas por cuarto, amplitud estacional, tamaño y recuperación pos/pre.")

# ============================================================================= MAPA
with tabs[6]:
    mun, est = D["mun"], D["est"]
    top = mun.sort_values("establecimientos").iloc[-1]
    titulo("Mapa", "Oferta de hospedaje en el estado de Colima",
           f"{len(est)} establecimientos registrados en el DENUE del INEGI ({D['geo'].get('edicion_denue', '')}), "
           "incluidos departamentos y cabañas que no aparecen en las estadísticas de ocupación.")
    c = st.columns(4)
    kpi(c[0], "Establecimientos de hospedaje", f"{len(est)}", principal=True)
    kpi(c[1], f"Concentración en {top.nomgeo}", f"{top.pct_oferta_estatal:.0f}%")
    kpi(c[2], "Departamentos, casas y cabañas",
        f"{est.tipo_alojamiento.isin(['Departamento o casa amueblada', 'Cabañas y villas']).sum()}")
    kpi(c[3], "Negocios de menos de 10 personas", f"{100 * (est.tamano == 'Micro').mean():.0f}%")
    st.write("")
    tipos = st.multiselect("Mostrar", list(COLOR_TIPO), default=list(COLOR_TIPO))
    fig = px.choropleth_map(mun, geojson=geo_municipios(), locations="cvegeo", featureidkey="properties.cvegeo",
                            color="establecimientos", color_continuous_scale=["#F5F7FA", "#9FB3C8"], opacity=.55,
                            hover_name="nomgeo", hover_data={"cvegeo": False, "establecimientos": True},
                            map_style="carto-positron", center={"lat": 19.05, "lon": -104.0}, zoom=8.75)
    for tipo, sub in est[est.tipo_alojamiento.isin(tipos)].groupby("tipo_alojamiento"):
        fig.add_trace(go.Scattermap(lat=sub.latitud, lon=sub.longitud, mode="markers", name=tipo,
                                    marker=dict(size=sub.tamano.map({"Micro": 8, "Pequeño": 12, "Mediano": 17,
                                                                     "Grande": 23}).to_numpy(),
                                                color=COLOR_TIPO[tipo], opacity=.9),
                                    text=sub.tipo_alojamiento + " · " + sub.per_ocu + " · " + sub.municipio_espacial,
                                    hovertemplate="%{text}<extra></extra>"))
    fig.update_layout(height=540, margin=dict(l=0, r=0, t=0, b=0), coloraxis_showscale=False,
                      legend=dict(orientation="h", y=-0.03))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": True})
    st.caption("Tamaño del punto = personas que trabajan ahí. Fuente: INEGI, DENUE; elaboración propia.")

# ============================================================================= CONFIABILIDAD
with tabs[7]:
    cal, lin, fal, val = D["calidad"], D["linaje"], D["faltantes"], D["val"]
    v24 = val["validacion_2024"]
    total = sum(x["registros_entrada"] for x in cal["puertas"] if "entrada" in x["etapa"])
    titulo("Confiabilidad", "¿Puedo confiar en estos números?",
           "Datos oficiales, revisados automáticamente y rastreables hasta su archivo original.")
    c = st.columns(4)
    kpi(c[0], "Fuentes oficiales", "3", nota="SECTUR · Banxico · INEGI", principal=True)
    kpi(c[1], "Registros revisados", f"{total:,}", nota="puertas de calidad automáticas")
    kpi(c[2], "Coincidencia 2024", f"{v24['pct_pares_dentro_de_2pts']:.1f}%",
        nota=f"datos recientes vs base histórica (±2 pts) · r = {v24['correlacion']:.3f}")
    kpi(c[3], "Rastreables a su origen",
        f"{100 * (lin['ids_oro'] - lin['registros_oro_sin_linaje']) / lin['ids_oro']:.0f}%",
        nota="cada cifra apunta a su archivo y fila")
    st.write("")
    with st.container(border=True):
        st.markdown(f"""
**Cómo se construye.** Cada semana el sistema descarga los datos nuevos de SECTUR-DataTur (base histórica 2016-2024 y
Monitoreo Hotelero mensual 2025 → {mes_txt(ULTIMO)}), Banxico e INEGI; los limpia, los revisa con reglas de calidad,
rehace el pronóstico y actualiza este tablero.

**Revisión antes de mostrar.** Se apartan registros imposibles ({cal['cuarentena_total']} en la base histórica y
{val['puerta']['registros_cuarentena']} celdas vacías en los reportes recientes); se estiman sólo meses aislados
faltantes ({fal['huecos_imputados']} casos) y no se inventan datos donde una categoría no existía.

**Validación del pronóstico.** Se reserva el último año real, se compara SARIMAX, ingenuo estacional y su promedio, y
se publica el de menor error. Los datos recientes se validaron contra 2024: diferencia mediana de
{v24['diferencia_absoluta_mediana_pts']:.1f} pts en {v24['pares_comparados_2024']} pares destino-mes.

**Limitaciones.** La ocupación cubre hoteles registrados ante SECTUR, no renta vacacional; las cifras 2025-2026 son
preliminares y pueden revisarse; los pronósticos son estimaciones con rango, no garantías.
""")
    with st.expander("Para auditores: rastrear un dato hasta su archivo original", icon=":material/search:"):
        c1_, c2_ = st.columns([2, 3])
        ej = c1_.selectbox("Ejemplos", [f"serie|{destino}|{ult.periodo}", f"{destino}|2024-07", "Colima|2020-04",
                                        "municipio|06007"])
        id_oro = c2_.text_input("Dato a rastrear", ej, key=f"id_{ej}",
                                help="Formatos: serie|Destino|AAAA-MM · Destino|AAAA-MM · municipio|clave")
        r = linaje.rastrear(id_oro.strip(), tabla_linaje(), limite=5) if id_oro else pd.DataFrame()
        if r.empty:
            st.warning("No encontré ese dato. Revisa el formato.")
        else:
            st.dataframe(r[["fuente", "rol", "archivo_origen", "fila_origen", "fecha_ingesta"]], hide_index=True,
                         width="stretch")

cred = hero.credito_fotos(destino)
st.markdown(f"<div class='pie'>Observatorio de Ocupación Hotelera de Colima · Fuentes: SECTUR-DataTur (CC BY 4.0), "
            f"Banco de México (SIE), INEGI (DENUE y Marco Geoestadístico). Elaboración propia; no representa una "
            f"postura oficial de las instituciones.{(' Fotos: ' + cred + '.') if cred else ''}</div>",
            unsafe_allow_html=True)
