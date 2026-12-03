"""Genera el reporte final (E4) con las cifras reales del repositorio.

Uso (desde la raíz del repositorio):
    python docs/reporte/figuras.py            # figuras a partir de la capa Oro
    python docs/reporte/generar_reporte.py    # docs/reporte/reporte-final.html y docs/reporte-final.pdf

El PDF se imprime con Microsoft Edge o Google Chrome en modo headless (sin dependencias extra). Si no se
encuentra ninguno, queda el HTML para imprimirlo desde cualquier navegador.
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
REP, ORO, DOCS = RAIZ / "reports", RAIZ / "data" / "gold", RAIZ / "docs"
SALIDA_HTML = DOCS / "reporte" / "reporte-final.html"
SALIDA_PDF = DOCS / "reporte-final.pdf"
REPO = "https://github.com/Chonitoo/observatorio-turismo"
AUTOR = "Maximiliano Encarnación Velázquez Rodríguez"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def leer(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def mes(per: str) -> str:
    a, m = per.split("-")
    return f"{MESES[int(m) - 1]} {a}"


def e(x) -> str:
    return html.escape(str(x))


def tabla(filas: list[list], cab: list[str], alinear: str = "") -> str:
    """alinear: cadena con 'l' o 'r' por columna."""
    al = alinear or "l" * len(cab)
    th = "".join(f"<th class='{a}'>{e(c)}</th>" for c, a in zip(cab, al))
    tr = "".join("<tr>" + "".join(f"<td class='{a}'>{c}</td>" for c, a in zip(f, al)) + "</tr>" for f in filas)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>"


def num(x, d=0) -> str:
    return f"{x:,.{d}f}"


# ============================================================================= datos
cal = leer(REP / "E1" / "calidad.json")
fal = leer(REP / "E1" / "faltantes.json")
atp = leer(REP / "E1" / "atipicos.json")
integ = leer(REP / "E1" / "integracion_reduccion.json")
lin = leer(REP / "E2" / "linaje.json")
geo = leer(REP / "E2" / "geoespacial.json")
cmp_ = leer(REP / "E3" / "comparativa.json")
val = leer(REP / "E4" / "validacion_monitoreo.json")
pm = leer(REP / "E4" / "pronostico_metricas.json")
lab_s = leer(REP / "estadistica" / "series_manzanillo.json")
lab_x = leer(REP / "estadistica" / "experimento.json")
lab_m = leer(REP / "estadistica" / "multivariado.json")
calq = leer(REP / "calidad" / "metricas_calidad.json")
paquete = leer(RAIZ / "dataset" / "datapackage.json")
serie = pd.read_csv(ORO / "serie_ocupacion_destino.csv")
pron = pd.read_csv(ORO / "pronostico_destino_mes.csv")
tiempo = pd.read_csv(RAIZ / "calidad" / "tiempo-maximiliano.csv")
defectos = pd.read_csv(RAIZ / "calidad" / "defectos-maximiliano.csv")

ULTIMO = serie.periodo.max()
v24 = val["validacion_2024"]
mz = serie[serie.centro == "Manzanillo"].dropna(subset=["cuartos_ocupados"]).sort_values("periodo")
u12 = mz[mz.periodo > str(pd.Period(ULTIMO, freq="M") - 12)]
oc_u12 = 100 * u12.cuartos_ocupados.sum() / u12.cuartos_disponibles.sum()
pmz = pron[pron.centro == "Manzanillo"].reset_index(drop=True)
pico, valle = pmz.loc[pmz.pronostico_pct.idxmax()], pmz.loc[pmz.pronostico_pct.idxmin()]
mmz = pm["por_destino"]["Manzanillo"]
total_revisados = sum(p["registros_entrada"] for p in cal["puertas"] if "entrada" in p["etapa"])
total_cuarentena = sum(p["registros_cuarentena"] for p in cal["puertas"])
conteo_metodos = pm["metodo_elegido_por_destinos"]
mejora_pron = 100 * (1 - pm["mae_mediano_publicado_pts"] / pm["mae_mediano_ingenuo_pts"])
t_total = int(tiempo.delta_min.sum())

# ============================================================================= secciones
S: list[tuple[str, str]] = []

S.append(("Resumen ejecutivo", f"""
<p>El <b>Observatorio de Ocupación Hotelera de Colima</b> es un sistema de datos de punta a punta que le dice a un
hotel de Manzanillo o de Colima <b>cuánto se va a llenar su destino en los próximos 12 meses y qué hacer al
respecto</b>. Integra cinco productos oficiales y públicos (SECTUR-DataTur, Banco de México e INEGI), los captura
de forma automática y ética, los limpia por capas Bronce → Plata → Oro con puertas de calidad, pronostica la
ocupación y la convierte en un plan de acción con fechas dentro de un tablero para el cliente.</p>
<div class="cifras">
<div><b>{num(total_revisados)}</b><span>registros revisados por puertas de calidad</span></div>
<div><b>{100 * (lin['ids_oro'] - lin['registros_oro_sin_linaje']) / lin['ids_oro']:.0f} %</b><span>de las cifras con linaje hasta su archivo y fila</span></div>
<div><b>{mes(ULTIMO)}</b><span>último mes con dato oficial integrado</span></div>
<div><b>±{pm['mae_mediano_publicado_pts']:.1f} pts</b><span>error mediano del pronóstico ({mejora_pron:.0f} % mejor que la referencia ingenua)</span></div>
</div>
<p><b>Resultado para Manzanillo.</b> Ocupación de {oc_u12:.1f} % en los últimos 12 meses con dato
({mes(u12.periodo.min())} a {mes(ULTIMO)}). Para {mes(pmz.periodo.iloc[0])} a {mes(pmz.periodo.iloc[-1])} se
espera un promedio de <b>{pmz.pronostico_pct.mean():.1f} %</b>, con el pico en {mes(pico.periodo)}
(≈ {pico.pronostico_pct:.0f} %) y el mes más bajo en {mes(valle.periodo)} (≈ {valle.pronostico_pct:.0f} %).</p>
<p><b>Ingeniería de datos.</b> El pipeline corre solo en GitHub Actions cada lunes y cada día 5. La optimización de
E3 redujo el tiempo de ejecución 32.5 % y la memoria de Python 30 %, y llevó a cero los errores que llegaban a la
capa Oro. El dataset curado se publica bajo licencia CC BY 4.0 con su ficha técnica.</p>
<p><b>Para quién.</b> Hoteles independientes 3★ y 4★, asociaciones hoteleras y la Secretaría de Turismo del Estado,
mediante una suscripción mensual (sección 15).</p>
"""))

S.append(("Contexto, cliente y pregunta de negocio", """
<p><b>El problema.</b> En la entrevista de campo (10/11/2026), el gerente de operaciones y reservaciones de un hotel
4★ de Manzanillo, con 14 años de experiencia, explicó que planean compras y personal eventual con apenas 3 o 4
semanas de anticipación, comparando «a ojo» con el mismo mes del año anterior y con el ritmo de reservaciones. No
tienen ningún modelo predictivo. Eso provoca horas extra no presupuestadas cuando llegan más huéspedes, o personal
de sobra y tarifas rematadas en semanas bajas.</p>
<p><b>Lo que validó la entrevista.</b> La estacionalidad que muestran los datos coincide con su operación: julio,
agosto, diciembre y Semana Santa son los techos de ocupación; septiembre y octubre son «meses de supervivencia».
También confirmó que 85-90 % del turismo es nacional carretero (Guadalajara y el Bajío), que la estadía bajó a unas
2 noches y que Manzanillo compite con Puerto Vallarta, Ixtapa-Zihuatanejo y Mazatlán.</p>
<p><b>Pregunta analítica principal (E1):</b> ¿cuál será el porcentaje mensual de ocupación hotelera de Manzanillo en
los próximos 12 meses, con su rango probable? El sistema la responde para los 64 destinos monitoreados, con
enfoque en Colima: los demás destinos sirven para comparar a Manzanillo con su competencia.</p>
<p><b>Enfoque.</b> El cliente es Colima (Manzanillo y Colima capital). Como SECTUR publica los datos de todo el país
en un mismo archivo, el pipeline procesa 64 destinos; eso permite el análisis de competencia y demuestra que el
mismo sistema escala a cualquier destino.</p>
"""))

S.append(("Arquitectura", f"""
<div class="flujo">
<div class="caja f"><b>Fuentes</b><span>SECTUR-DataTur (histórico 2016-2024 y Monitoreo mensual 2025 →), Banxico SIE, INEGI DENUE y Marco Geoestadístico</span></div>
<div class="flecha">→</div>
<div class="caja b"><b>Bronce</b><span>Archivo crudo intacto, SHA-256, bitácora de captura</span></div>
<div class="flecha">→</div>
<div class="caja p"><b>Plata</b><span>Tipos y nombres normalizados; puertas de calidad (Pandera) con cuarentena</span></div>
<div class="flecha">→</div>
<div class="caja o"><b>Oro</b><span>Tablas de negocio, pronóstico y linaje por registro</span></div>
<div class="flecha">→</div>
<div class="caja c"><b>Productos</b><span>Tablero (Streamlit), dataset abierto, informe de decisión</span></div>
</div>
<p><b>Orquestación.</b> <code>.github/workflows/captura.yml</code> corre en GitHub Actions cada lunes y cada día 5 a
las 14:00 UTC (y a demanda): pruebas → captura → pipeline → pronóstico → publicación y validación Frictionless →
commit automático de las capas. Si una prueba o una puerta falla, la corrida se detiene y no publica nada.</p>
<p><b>Organización del código.</b></p>
{tabla([
    ["<code>src/comun.py</code>", "Descarga ética: robots.txt (RFC 9309), User-Agent honesto, sin evasión de bloqueos, SHA-256 y bitácora"],
    ["<code>src/extractores/</code>", "Un extractor por fuente: <code>datatur</code>, <code>banxico</code>, <code>inegi</code>, <code>monitoreo</code>"],
    ["<code>src/captura.py</code>", "Ejecuta todos los extractores y resume cuántas capturas fueron exitosas"],
    ["<code>src/pipeline/</code>", "<code>bronce</code> (captura vigente), <code>calidad</code> (esquemas Pandera), <code>faltantes</code>, <code>atipicos</code>, <code>integracion</code>, <code>transformacion</code>, <code>geo</code>, <code>reciente</code> (Monitoreo 2025 →), <code>linaje</code>, <code>ejecutar</code> (orquestador)"],
    ["<code>src/pronostico.py</code>", "Pronóstico a 12 meses por destino con validación fuera de muestra"],
    ["<code>src/decision.py</code>", "Informe de decisión: conclusión, medidas, plan mensual, riesgos e indicadores"],
    ["<code>src/publicar.py</code>", "Dataset curado: CSV, Parquet, diccionario, datapackage, licencia y SHA-256"],
    ["<code>src/benchmark.py</code>", "Benchmark A/B entre dos commits (tiempo, memoria, errores)"],
    ["<code>dashboard/</code>", "Tablero para el cliente (Streamlit + Plotly)"],
    ["<code>src/laboratorio/</code>, <code>laboratorio/</code>", "Laboratorio estadístico: series de tiempo, experimento factorial y análisis multivariado (cuadernos ejecutados)"],
    ["<code>src/fiabilidad.py</code>", "Métricas de fiabilidad, disponibilidad y calidad de datos (ISO/IEC 25012)"],
    ["<code>tests/</code>", "49 pruebas automáticas (pytest), cobertura 66 %"],
], ["Módulo", "Responsabilidad"])}
"""))

S.append(("Fuentes, ética y privacidad", f"""
{tabla([
    ["SECTUR-DataTur, Base70centros", "Serie histórica por destino y categoría", "ene-2016 → dic-2024", "403 geográfico: se respeta, copia manual con SHA-256", "CC BY 4.0"],
    ["SECTUR-DataTur, Monitoreo Hotelero", "Meses recientes (21 archivos)", f"ene-2025 → {mes(ULTIMO)}", "404 → permitido", "Información pública; cifras preliminares"],
    ["Banco de México, API SIE", "Tipo de cambio FIX e INPC", "2015 → mes actual", "Ruta permitida; token como secret", "Uso del API citando la fuente"],
    ["INEGI, DENUE Colima", f"{geo['denue_hospedaje_bronce'] if isinstance(geo.get('denue_hospedaje_bronce'), int) else 295} establecimientos de hospedaje", f"edición {geo.get('edicion_denue', '')}", "Ruta permitida", "Libre Uso INEGI"],
    ["INEGI, Marco Geoestadístico", "Municipios y población", "dic-2025 / Censo 2020", "404 → permitido", "Libre Uso INEGI"],
], ["Fuente", "Uso", "Cobertura", "robots.txt", "Términos"])}
<p><b>Principios del extractor.</b> Revisa <code>robots.txt</code> antes de cada descarga y lo registra en la
bitácora; se identifica como <i>ObservatorioTurismoColima/0.1</i> con enlace al repositorio; hace una petición por
recurso, sin paralelismo ni reintentos agresivos; y <b>nunca evade un bloqueo</b>: si un servidor responde 403, se
registra como <code>bloqueado</code>. OpenStreetMap (Overpass) se descartó porque su robots.txt prohíbe el acceso
automático.</p>
<p><b>Datos personales.</b> Sólo el DENUE trae datos personales potenciales (nombre o razón social, teléfono,
correo, domicilio). Se aplicó <b>exclusión</b>: {len(geo['columnas_descartadas_por_privacidad'])} columnas se descartan al leer Bronce y
nunca llegan a Plata, Oro ni al dataset. Una prueba automática y el publicador bloquean cualquier fuga. El token de
Banxico vive sólo como <i>secret</i> cifrado de GitHub.</p>
<p>Detalle completo: <code>docs/etica-datos.md</code> y <code>docs/E4/ficha-tecnica-fuentes.md</code>.</p>
"""))

puertas = [[e(p["etapa"]), e(p.get("fuente", "")), num(p["registros_entrada"]), num(p["registros_validos"]),
            num(p["registros_cuarentena"])] for p in cal["puertas"]]
S.append(("Pipeline de datos: calidad, faltantes, atípicos y linaje", f"""
<h3>Puertas de calidad</h3>
<p>Cada etapa valida su entrada con un esquema Pandera. Los registros que fallan no se borran: van a
<code>data/quarantine/</code> con el nombre de la regla. Reglas principales: <b>R1</b> ocupados ≤ disponibles;
<b>R2</b> ocupación implica llegadas; <b>R3</b> turistas-noche ≥ llegadas; <b>R4</b> densidad plausible;
<b>R5</b> llave única (año, mes, destino, categoría); <b>R6</b> estadía plausible; <b>G1-G2</b> coordenadas dentro de
Colima y esquema del DENUE; <b>M1-M2</b> rangos del Monitoreo; <b>O1</b> consistencia de la capa Oro.</p>
{tabla(puertas, ["Puerta", "Fuente", "Entrada", "Válidos", "Cuarentena"], "llrrr")}
<h3>Datos faltantes</h3>
<p>La rejilla esperada (destino × categoría × mes) tiene {num(fal['rejilla_esperada'])} celdas; faltan
{num(fal['faltantes_implicitos'])} ({fal['pct_implicitos']:.1f} %). Las pruebas χ² <b>rechazan MCAR</b>: la ausencia
depende de la categoría, del año y del tipo de destino. Por eso sólo se imputan huecos internos de hasta 3 meses
(tratados como MAR, {fal['huecos_imputados']} casos), nunca durante la pandemia ({fal['huecos_en_choque_no_imputados']}
huecos se dejan sin imputar), y los huecos largos se consideran ausencia estructural (MNAR).</p>
<h3>Atípicos</h3>
<p>Se detectan sobre el residuo después de quitar tendencia y estacionalidad, con consenso de IQR y Z-score robusto.
En la ocupación hubo {atp['ocupacion_pct']['consenso']} atípicos por consenso, de los cuales
{atp['ocupacion_pct']['consenso_en_choque_conocido']} corresponden a choques reales (pandemia, huracán Otis) y se
conservan; sólo {atp['ocupacion_pct']['winsorizados']} ({atp['ocupacion_pct']['pct_winsorizado']} %) se winsorizan.
Isolation Forest multivariado confirma {atp['isolation_forest']['atipicos']} casos.</p>
<h3>Integración y reducción</h3>
<p>La ocupación se integra con tipo de cambio e inflación por periodo sin huecos de cobertura. La agregación de
categoría a destino reduce {num(integ['reduccion_agregacion']['registros_plata'])} registros de Plata a
{num(integ['reduccion_agregacion']['registros_oro'])} de Oro (factor {integ['reduccion_agregacion']['factor']}). La
serie reciente 2025 → se valida contra 2024: <b>{v24['pct_pares_dentro_de_2pts']} %</b> de {v24['pares_comparados_2024']}
pares coinciden dentro de ±2 puntos (diferencia mediana {v24['diferencia_absoluta_mediana_pts']} pts, r = {v24['correlacion']}).</p>
<h3>Linaje</h3>
<p>Cada registro de Oro guarda su <code>id_oro</code> y apunta a su archivo crudo, fila, huella SHA-256 y fecha de
ingesta en <code>data/gold/linaje_oro.csv</code>: {num(lin['registros_linaje'])} registros de linaje para
{num(lin['ids_oro'])} identificadores, con {lin['registros_oro_sin_linaje']} sin rastro. <code>linaje.rastrear()</code>
recupera la fila cruda y <code>linaje.verificar()</code> comprueba que los archivos y las huellas sigan vigentes.</p>
"""))

S.append(("Hallazgos principales", f"""
<ul>
<li><b>Estacionalidad marcada.</b> En Manzanillo la diferencia entre el mes pico y el más bajo del próximo año es de
{pico.pronostico_pct - valle.pronostico_pct:.0f} puntos: tarifas, personal y compras deben planearse por temporada.</li>
<li><b>La categoría importa más que el destino.</b> Después de la pandemia, los hoteles 4★ de Manzanillo ocupan
82.4 % contra 44.5 % de los 3★, que son la mitad de la oferta.</li>
<li><b>Turismo de fin de semana.</b> La estadía promedio es de unas 2 noches y sólo alrededor de 4 % de los turistas
son extranjeros; los líderes del Pacífico retienen más noches y más turismo internacional.</li>
<li><b>Competencia.</b> En 2026 (enero a {MESES[int(ULTIMO[5:]) - 1]}) Manzanillo ocupa el lugar 6 de 14 destinos de playa del
Pacífico; el líder es Puerto Vallarta.</li>
<li><b>Oferta concentrada.</b> Manzanillo concentra cerca de la mitad de los establecimientos de hospedaje del
estado; Armería tiene la mayor densidad por habitante y Villa de Álvarez casi no tiene hoteles pese a su población.</li>
</ul>
<img src="img/categorias_manzanillo.png" alt="Ocupación de Manzanillo por categoría hotelera">
"""))

met_rows = []
for k, nombre in [("modelo", "SARIMAX(1,0,1)(0,1,1)₁₂ + intervención COVID"), ("ingenuo", "Ingenuo estacional"),
                  ("ensamble", "Ensamble (promedio)"), ("holt_winters", "Holt-Winters aditivo (régimen 2022 →)")]:
    met_rows.append([nombre, str(conteo_metodos.get(k, 0)), f"{mmz[k]['mae']:.2f}" + (" ← publicado" if mmz['elegido'] == k else "")])
S.append(("Pronóstico a 12 meses", f"""
<p><b>Datos.</b> Serie continua por destino: base histórica 2016-2024 más el Monitoreo Hotelero de 2025 a
{mes(ULTIMO)}. Sin la serie reciente el pronóstico habría cubierto 2025, un año ya transcurrido.</p>
<p><b>Método.</b> Para cada destino se reserva el último año real, se ajustan cuatro candidatos con lo anterior y se
publica el que menos se equivoca (MAE). SARIMAX incluye una variable de intervención para aislar la caída de la
pandemia; Holt-Winters se ajusta con el régimen pospandemia (2022 en adelante), porque el suavizamiento no puede
«apagar» esos meses. Las bandas de 80 % y 95 % de los candidatos sin intervalo propio se construyen con el error real
de validación. El análisis completo de la serie (descomposición, estacionariedad, ACF/PACF y residuos) está en la
sección siguiente.</p>
{tabla(met_rows, ["Candidato", "Destinos donde gana", "Error en Manzanillo (pts)"], "lrr")}
<p>Error mediano del método publicado en los {pm['destinos']} destinos: <b>{pm['mae_mediano_publicado_pts']} pts</b>,
contra {pm['mae_mediano_ingenuo_pts']} pts de la referencia «mismo mes del año anterior» ({mejora_pron:.0f} % menos).</p>
<img src="img/pronostico_manzanillo.png" alt="Pronóstico de ocupación de Manzanillo">
<p><b>Del pronóstico a la decisión.</b> <code>src/decision.py</code> convierte el pronóstico en un informe para el
hotelero: conclusión ejecutiva (tendencia, pico, valle, incertidumbre), decisión recomendada, perspectiva
trimestral, medidas por área con fecha límite y el dato que las respalda, plan mensual, riesgos e indicadores a
vigilar con disparadores. Los meses que ya pasaron pero aún no tienen dato oficial se marcan como estimación.</p>
"""))

ls_c, ls_d, ls_e, ls_a, ls_r = (lab_s["comparacion"], lab_s["descomposicion"], lab_s["estacionariedad"],
                                lab_s["autocorrelacion"], lab_s["residuos"])
filas_mod = [[e(v["modelo"]), f"{v['mae']:.2f}", f"{v['rmse']:.2f}", f"{v['mape']:.1f} %",
              ("<b>ganador</b>" if k == ls_c["ganador"] else "")] for k, v in ls_c["modelos"].items()]
filas_mod.append(["Referencia: mismo mes del año anterior", f"{ls_c['referencia_ingenua']['mae']:.2f}",
                  f"{ls_c['referencia_ingenua']['rmse']:.2f}", f"{ls_c['referencia_ingenua']['mape']:.1f} %", ""])
F3, K = lab_x["factorial_2_3"], lab_x["confirmacion"]
mv_, pca_ = lab_m["manova"], lab_m["pca"]
S.append(("Laboratorio estadístico: series, experimento y multivariado", f"""
<p>Tres cuadernos reproducibles en <code>laboratorio/</code> (generados y ejecutados con
<code>python laboratorio/construir.py</code>); la lógica está en <code>src/laboratorio/</code> con pruebas.</p>
<h3>1. Series de tiempo de Manzanillo</h3>
<p><b>Caracterización y descomposición.</b> 129 meses (2016-01 a {mes(ULTIMO)}), con un cambio estructural en 2020-2021
(pandemia) y un nivel pospandemia más alto que el previo; se modela desde 2022. Descomposición <b>aditiva</b>: la
amplitud estacional no crece con el nivel (correlación {ls_d['corr_nivel_amplitud']}) y la varianza residual es
equivalente a la del modelo multiplicativo.</p>
<p><b>Estacionariedad y autocorrelación.</b> Dickey-Fuller aumentada en nivel p = {ls_e['nivel_2022']['adf_p']}
(no estacionaria); con diferencia estacional p = {ls_e['diferencia_estacional_2022']['adf_p']} (estacionaria). ACF
significativa en los rezagos {ls_a['acf_rezagos_significativos']} (estacionalidad anual) y PACF en
{ls_a['pacf_rezagos_significativos']}. La correlación cruzada con el tipo de cambio no es significativa
({ls_a['ccf_valor_max']} en el rezago {ls_a['ccf_rezago_max']}). SARIMA elegido por AIC:
({','.join(map(str, ls_c['sarima_orden']))})({','.join(map(str, ls_c['sarima_estacional'][:3]))})₁₂.</p>
{tabla(filas_mod, ["Modelo (12 meses de prueba no vistos)", "MAE", "RMSE", "MAPE", ""], "lrrrl")}
<p><b>Supuestos del ganador (puerta 3).</b> Ljung-Box p = {ls_r['ljung_box']['6']['p']} y {ls_r['ljung_box']['12']['p']}
(sin autocorrelación residual); ARCH p = {ls_r['arch_p']} y Levene p = {ls_r['levene_mitades_p']} (varianza estable).
Por eso el pronóstico y su intervalo se publican.</p>
<h3>2. Experimento factorial sobre el pipeline (ruta ingeniería)</h3>
<p>Diseño 2³ (A formato CSV/Parquet, B compresión sin/con, C tipos texto/categóricos) con 3 réplicas como bloques y
orden aleatorio dentro de cada bloque ({F3['corridas']} corridas). El formato domina (efecto sobre log-tiempo
{F3['efectos_log_tiempo']['A']}); la compresión y los tipos interactúan con el formato (AB = {F3['efectos_log_tiempo']['AB']},
AC = {F3['efectos_log_tiempo']['AC']}). Supuestos: Levene p = {F3['supuestos']['levene_p']}, Shapiro p =
{F3['supuestos']['shapiro_p']}; respaldo por permutación dentro de bloques (formato p = {F3['permutacion_p']['formato']}).
Diseño de dos factores formato (3 niveles) × compresión con interacción significativa, y 2⁴ completo frente a 2⁴⁻¹
fraccionado (I = ABCD, resolución IV, 50 % menos corridas), que recupera los mismos efectos principales.</p>
<p><b>Confirmación:</b> el óptimo (Parquet + zstd + categóricos) tarda {K['observado_optimo_s']} s contra
{K['observado_actual_s']} s de la configuración actual (<b>{K['mejora_pct']} % menos</b>, predicción {K['prediccion_tiempo_s']} s)
y ocupa {K['tamano_optimo_mb']} MB contra {K['tamano_actual_mb']} MB, sin perder tipos.</p>
<h3>3. Mapa multivariado de los 64 destinos</h3>
<p>Siete variables por destino (ocupación, noches por turista, % de extranjeros, turistas por cuarto, amplitud
estacional, tamaño y recuperación pos/pre) y tres grupos (playas del Pacífico, del Golfo y Caribe, ciudades). Mardia
rechaza la normalidad multivariada, así que el MANOVA se lee con la traza de Pillai y se confirma por permutación.
PCA sobre datos estandarizados: {pca_['componentes_kaiser']} componentes con valor propio mayor que 1 explican
{100 * pca_['acumulada'][1]:.0f} % de la varianza: <b>CP1 · {pca_['nombres']['CP1']}</b> y <b>CP2 · {pca_['nombres']['CP2']}</b>.
MANOVA: Wilks {mv_["Wilks' lambda"]['valor']}, Pillai {mv_["Pillai's trace"]['valor']} (p &lt; 0.001; permutación p =
{lab_m['pillai_permutacion_p']}). Destinos gemelos de Manzanillo: {', '.join(g['centro'] for g in lab_m['gemelos_manzanillo'])}.</p>
<img src="../laboratorio/img/mv_biplot.png" alt="Biplot de los 64 destinos">
"""))

fia, cd_ = calq["fiabilidad"], calq["calidad_datos"]
S.append(("Sistema de calidad", f"""
<p>Detalle: <code>docs/calidad/sistema-calidad.md</code> (plan SQA compacto, requerimientos verificables, ISO/IEC
25010 y 25012, modelos de proceso, retrospectiva PSP y criterios del Sello TDL).</p>
{tabla([
    ["Disponibilidad (MTBF / (MTBF + MTTR))", f"{fia['disponibilidad_pct']} %", f"{fia['incidentes']} incidente en {fia['horas_observadas']} h; MTBF {fia['mtbf_horas']} h, MTTR {fia['mttr_horas']} h"],
    ["Corridas exitosas de GitHub Actions", f"{fia['tasa_exito_pct']} %", f"{fia['exitosas']} de {fia['corridas']}"],
    ["Vulnerabilidades en dependencias (pip-audit)", "0", "requests y pytest actualizados"],
    ["Secretos en el historial", "0", "búsqueda en todos los commits"],
    ["Cobertura de pruebas", "66 %", "49 pruebas, incluidas de integración de punta a punta"],
    ["Completitud de la capa Oro (ISO 25012)", f"{cd_['completitud_oro_pct']} %", "columnas clave de destino_mes"],
    ["Exactitud (validación cruzada)", f"{cd_['exactitud_pct_dentro_2pts']} %", f"r = {cd_['exactitud_correlacion']}"],
    ["Consistencia con reglas de negocio", f"{cd_['consistencia_reglas_pct']} %", "ocupados ≤ disponibles, noches ≥ llegadas"],
    ["Actualidad", f"{cd_['actualidad_rezago_meses']} meses", f"último dato {mes(cd_['ultimo_periodo'])}"],
    ["Trazabilidad", f"{cd_['trazabilidad_pct']} %", "linaje Oro → Bronce"],
], ["Métrica", "Valor", "Detalle"], "lrl")}
<p><b>Auditoría.</b> Proyecto individual: no hubo auditoría cruzada con otro equipo. Se hizo una autoauditoría de los
cuatro puntos críticos con apoyo de un asistente de IA; sus hallazgos se corrigieron (ver
<code>docs/E4/checkin-consolidacion.pdf</code>).</p>
"""))

opt = [[e(m["metrica"]), f"{m['antes']:,} {e(m['unidad'])}", f"{m['despues']:,} {e(m['unidad'])}",
        f"{m['cambio_pct']:+.1f} %"] for m in cmp_["metricas"]]
S.append(("Optimización medida", f"""
<p>Benchmark A/B con <code>src/benchmark.py</code>: commit <code>{cmp_['antes']['commit']}</code> (antes) contra
<code>{cmp_['despues']['commit']}</code> (después), {cmp_['repeticiones']} repeticiones por versión en procesos nuevos e
intercalados.</p>
{tabla(opt, ["Métrica", "Antes", "Después", "Cambio"], "lrrr")}
<p><b>Qué se cambió.</b> Escritura con comillas mínimas y atómica (con reintentos ante archivos bloqueados),
lectura selectiva del DENUE, cálculo vectorizado de meses faltantes y salidas deterministas (si no hay datos nuevos,
ningún archivo cambia). En E4 se sumaron: dependencias declaradas tras las fallas de las corridas #6 y #7 de
Actions (de 0 de 2 a todas en verde desde la #8), datos 21 meses más recientes y un pronóstico 19 % más preciso que
la referencia. Detalle: <code>docs/E4/optimizacion-medida.md</code>.</p>
"""))

recursos = [[f"<code>{e(r['name'])}.csv</code>", num(r["rows"]), str(len(r["schema"]["fields"])), e(r["description"])]
            for r in paquete["resources"]]
S.append(("Dataset publicado", f"""
<p>Carpeta <code>dataset/</code>, versión <b>{paquete['version']}</b>, licencia <b>CC BY 4.0</b>. Incluye CSV y Parquet,
diccionario de datos, <code>datapackage.json</code> (Frictionless, validado en cada corrida), <code>LICENSE.md</code> con
atribución a las fuentes y <code>SHA256SUMS.txt</code>. Ficha técnica (datasheet): <code>docs/E3/datasheet.md</code>.</p>
{tabla(recursos, ["Tabla", "Filas", "Columnas", "Contenido"], "lrrl")}
"""))

S.append(("Sistema para el cliente: el tablero", """
<p>Tablero ejecutivo en Streamlit. Arriba se elige el grupo (Colima primero; luego Pacífico, Golfo y Caribe, y
Ciudades) y el destino. La primera vista muestra cinco indicadores: ocupación de los últimos 12 meses, último mes,
pronóstico del próximo mes, promedio de los próximos 12 meses y posición en el año.</p>
""" + tabla([
    ["Resumen y decisión", "Gráfica de 3 años más 12 meses de pronóstico, conclusión ejecutiva, decisión recomendada, escenarios y perspectiva trimestral"],
    ["Plan de acción", "Medidas por área con prioridad, fecha y dato que las respalda; plan mensual; riesgos; indicadores con disparadores; informe descargable"],
    ["Mi hotel", "Ingreso esperado y camaristas por mes según categoría, cuartos y tarifa; simulador de estrategias de tarifa"],
    ["Explorador", "Comparación de hasta 8 destinos por mes, año o acumulado del año, con descarga"],
    ["Competencia", "Ranking del grupo con la ocupación acumulada del año en curso"],
    ["Mapa", "Los 295 establecimientos de hospedaje del estado (DENUE) por tipo y tamaño"],
    ["Confiabilidad", "Fuentes, registros revisados, validación y rastreo de cualquier cifra hasta su archivo"],
], ["Pestaña", "Qué ofrece"]) + "<p>Guía de uso para el cliente: <code>docs/GUIA_TABLERO.md</code>.</p>"))

S.append(("Guía de operación (para un tercero)", f"""
<h3>Instalación</h3>
<pre>git clone {REPO}.git
cd observatorio-turismo
python -m venv .venv
.venv\\Scripts\\python -m pip install -r requirements.txt -r requirements-dashboard.txt</pre>
<h3>Comandos</h3>
{tabla([
    ["<code>python -m src.captura</code>", "Descarga las fuentes a Bronce (necesita <code>BANXICO_TOKEN</code> en el entorno)"],
    ["<code>python -m src.pipeline.ejecutar</code>", "Bronce → Plata → Oro con puertas de calidad, faltantes, atípicos, geoespacial y linaje"],
    ["<code>python -m src.pronostico</code>", "Pronóstico a 12 meses y métricas de validación"],
    ["<code>python -m src.publicar</code>", "Regenera y valida el dataset publicado"],
    ["<code>python -m pytest -q</code>", "Pruebas automáticas"],
    ["<code>python -m streamlit run dashboard/app.py</code>", "Tablero en http://localhost:8501"],
    ["<code>python -m src.benchmark</code>", "Benchmark A/B entre dos commits"],
    ["<code>python docs/reporte/generar_reporte.py</code>", "Este reporte"],
], ["Comando", "Qué hace"])}
<h3>Secretos y automatización</h3>
<p>Solicitar un token gratuito del API SIE de Banco de México y guardarlo en GitHub en <i>Settings → Secrets and
variables → Actions</i> con el nombre <code>BANXICO_TOKEN</code>. Nunca se escribe en el código ni en archivos del
repositorio. El workflow necesita permiso de escritura de contenido para guardar las capas; se puede lanzar a mano
desde <i>Actions → Captura Bronce y pipeline → Run workflow</i>.</p>
<h3>Solución de problemas</h3>
{tabla([
    ["DataTur responde 403", "Bloqueo geográfico a clientes automatizados fuera de México. No evadirlo: el pipeline usa la última copia válida. Para actualizar, descargar a mano el CSV desde un navegador en México y guardarlo en <code>data/bronze/datatur/</code>"],
    ["Una fuente cambió su esquema (p. ej. DENUE 11/2026 con encabezados en mayúsculas)", "La verificación de esquema detiene la corrida antes de contaminar Plata u Oro. Ajustar el lector en <code>src/pipeline/</code> y agregar una prueba"],
    ["Banxico rechaza el token o llega al límite", "Renovar el token y actualizar el secret. Límites: 200 consultas cada 5 min y 10,000 al día; el pipeline usa 2 por corrida"],
    ["Falta una dependencia en Actions", "Declararla con versión fija en <code>requirements.txt</code> y correr las pruebas en un entorno virtual limpio"],
    ["Un mes nuevo del Monitoreo no aparece", "SECTUR publica con unos dos meses de retraso; el extractor revisa los 3 últimos meses en cada corrida"],
], ["Síntoma", "Qué hacer"])}
<p>Plan B para presentaciones en vivo: <code>docs/E4/plan-b-demo.md</code>.</p>
"""))

por_etapa = tiempo.groupby("entrega").delta_min.sum()
por_fase = tiempo.groupby("fase").delta_min.sum()
remocion = defectos.groupby("fase_remocion").size().to_dict()
S.append(("Calidad del proceso (PSP)", f"""
<p>Registro personal de tiempo y defectos en <code>calidad/</code>.</p>
{tabla([[k, num(v), f"{v / 60:.1f}"] for k, v in por_etapa.items()] + [["<b>Total</b>", f"<b>{num(t_total)}</b>", f"<b>{t_total / 60:.1f}</b>"]],
       ["Etapa", "Minutos", "Horas"], "lrr")}
<p><b>Por fase:</b> {", ".join(f"{k} {v} min" for k, v in por_fase.items())}.</p>
<p><b>Defectos:</b> {len(defectos)} registrados, {int(defectos.tiempo_correccion_min.sum())} minutos de corrección. Se
removieron en {", ".join(f"{k}: {v}" for k, v in remocion.items())}. Los más frecuentes fueron de función e interfaz con
fuentes externas (bloqueos, formatos y esquemas cambiantes), lo que justificó las verificaciones de esquema y las
pruebas automáticas.</p>
"""))

S.append(("Modelo de negocio y sostenibilidad", """
<p><b>Propuesta de valor.</b> Tres meses de ventaja para decidir tarifas, personal y compras, con datos oficiales y
verificables, a un costo accesible para el hotel independiente que hoy no tiene ninguna herramienta de pronóstico.</p>
""" + tabla([
    ["Hotel independiente (3★ y 4★)", "Tablero de su destino, Mi hotel, simulador e informe de decisión mensual", "$990 MXN / mes"],
    ["Asociación hotelera", "Acceso para todos sus socios, comparativos por categoría y competencia", "$6,000 MXN / mes"],
    ["Secretaría de Turismo del Estado", "Informe trimestral, mapa de oferta y datos abiertos para política pública", "Licencia anual por cotizar"],
], ["Segmento", "Qué recibe", "Precio (supuesto)"]) + """
<p class="nota">Los precios son <b>supuestos de trabajo</b>, no resultado de un estudio de mercado. El siguiente paso es
validarlos con al menos cinco hoteles de Manzanillo. Como referencia aritmética, 20 hoteles y una asociación
sumarían $25,800 MXN al mes.</p>
<p><b>Por qué suscripción.</b> El valor está en la actualización: cada mes que publica SECTUR cambia el pronóstico,
el plan y las fechas límite. Un pago único entregaría un pronóstico que envejece en semanas.</p>
<p><b>Costos y sostenibilidad.</b> La operación cuesta casi cero: GitHub Actions es gratuito para repositorios
públicos y las fuentes son públicas. El costo principal es el mantenimiento cuando una fuente cambia de formato,
mitigado con verificaciones de esquema, pruebas automáticas y alertas de corridas fallidas. El mismo código sirve
para cualquier destino del país, así que crecer no exige reescribir el sistema.</p>
<p><b>Riesgos del negocio.</b> Que SECTUR deje de publicar o cambie su formato (mitigación: bitácora, cuarentena y
última captura válida); que el cliente no confíe en el pronóstico (mitigación: rango probable, validación publicada y
linaje); y competencia de sistemas de revenue de cadenas (diferenciación: precio y enfoque en hoteles
independientes).</p>
<p><b>Siguientes pasos.</b> Publicarlo en línea, piloto con hoteles de Manzanillo, informe semanal automático y
comparación con «destinos gemelos» agrupados por comportamiento.</p>
"""))

S.append(("Relatoría final de aprendizajes", """
<p>La relatoría completa (cronología, decisiones, defectos, evidencias y declaración de uso de IA) está en
<code>docs/relatoria-final.md</code>. Aquí, lo aprendido por etapa y por materia.</p>
<p><b>E1 · Calidad.</b> Al analizar los datos encontré problemas que no esperaba: registros con más cuartos ocupados
que disponibles, cuartos ocupados con cero turistas y más de 2,400 meses que no aparecían. Implementé una puerta de
calidad que no borra lo que falla, sino que lo aparta con su motivo. Aprendí que antes de rellenar faltantes hay que
analizar por qué faltan: sólo se rellenan los huecos que se pueden explicar con la información que sí existe.</p>
<p><b>E2 · Datos geoespaciales y privacidad.</b> Con el DENUE y el Marco Geoestadístico ubiqué el hospedaje de
Colima y descubrí que Manzanillo concentra casi la mitad. Aprendí que un nombre de negocio puede ser el nombre de
una persona y que la mejor protección es no conservar lo que no se necesita, además de cumplir los términos de cada
fuente (citar, avisar transformaciones y no sugerir aval).</p>
<p><b>E3 · Medir antes de mejorar.</b> Medir bien no fue sencillo: la herramienta de medición alteraba los tiempos.
Separé las corridas de medición de las de análisis y repetí cada versión varias veces. Así encontré lo que realmente
era lento (escribir CSV, calcular faltantes uno por uno, leer completo el DENUE) y lo mejoré con evidencia.</p>
<p><b>E4 · Del dato a la decisión.</b> La lección más importante fue que un pronóstico técnicamente correcto no
sirve si llega tarde: la base abierta terminaba en 2024 y el pronóstico cubría un año que ya había pasado. Integrar
los reportes mensuales de 2025-2026, validarlos contra 2024 y convertir el pronóstico en un plan con fechas fue lo
que transformó el proyecto en algo que un hotel podría usar. También aprendí que la automatización se rompe por
detalles pequeños (una dependencia sin declarar, un cambio de mayúsculas en una fuente) y que las pruebas y las
puertas de calidad son las que permiten detectarlo a tiempo.</p>
<p><b>Ingeniería de Datos.</b> Una puerta de calidad que aparta lo que falla vale más que una que lo borra, y las
verificaciones de esquema son parte del sistema: la corrida #7 se detuvo antes de contaminar Plata cuando el DENUE
cambió su formato.</p>
<p><b>Análisis Estadístico.</b> Un modelo más sofisticado no es necesariamente mejor (Holt-Winters superó a SARIMA en
Manzanillo) y los supuestos importan: cuando no se cumplieron, las conclusiones se confirmaron con pruebas de
permutación.</p>
<p><b>Calidad.</b> Medir en lugar de suponer: la disponibilidad real fue 99.78 %, pero la tasa de éxito por corrida no
alcanzó la meta por un solo incidente, algo que sólo se ve con bitácoras.</p>
<p><b>Uso de IA.</b> Se usó Claude (Anthropic) como asistente de programación y redacción, y como revisor en la
pre-auditoría; las decisiones, la entrevista, la verificación de resultados y los aprendizajes son del autor.</p>
<p><b>Lo que haría distinto.</b> Validar antes la vigencia de las fuentes, probar en un entorno limpio desde el
inicio y entrevistar a más hoteleros para validar el modelo de negocio.</p>
"""))

S.append(("Limitaciones y trabajo futuro", f"""
<ul>
<li>La ocupación cubre hoteles registrados ante SECTUR; no incluye renta vacacional (Airbnb y similares).</li>
<li>Las cifras 2025-2026 son preliminares y SECTUR publica con unos dos meses de retraso (al cierre de este reporte el
último mes es {mes(ULTIMO)}).</li>
<li>La base histórica abierta sólo se puede descargar desde México: la actualización de esa fuente es manual.</li>
<li>Los indicadores de Banxico son nacionales; no hay un indicador económico regional mensual.</li>
<li>El modelo de negocio y los precios se basan en una entrevista y en supuestos; falta validarlos con más clientes.</li>
<li><b>Trabajo futuro:</b> variables de puentes y Semana Santa en el pronóstico, agrupamiento de destinos gemelos,
informe semanal automático, despliegue en la nube y piloto con hoteles de Manzanillo.</li>
</ul>
<p><b>Enlaces.</b> Repositorio: {REPO} · Relatorías por etapa: <code>docs/relatoria-E1.md</code> a
<code>docs/relatoria-E3.md</code> · Defensa ante el jurado: <code>docs/E4/defensa-jurado.md</code>.</p>
"""))

# ============================================================================= documento
indice = "".join(f"<li>{e(t)}</li>" for t, _ in S)
cuerpo = "".join(f"<section><h2>{i}. {e(t)}</h2>{c}</section>" for i, (t, c) in enumerate(S, 1))
documento = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>Reporte final · Observatorio de Ocupación Hotelera de Colima</title>
<style>
@page {{ size: Letter; margin: 18mm 16mm 16mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; color: #13232F; font-size: 10.3pt; line-height: 1.5; }}
.portada {{ height: 230mm; display: flex; flex-direction: column; justify-content: space-between; page-break-after: always;
           border-left: 6px solid #0E7C86; padding-left: 22px; }}
.portada .ceja {{ color: #0E7C86; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; font-size: 10pt; margin-top: 30mm; }}
.portada h1 {{ font-size: 30pt; line-height: 1.1; margin: 8px 0 12px; letter-spacing: -.01em; }}
.portada .sub {{ font-size: 13pt; color: #4A5A68; max-width: 150mm; }}
.portada .datos {{ font-size: 10.5pt; color: #4A5A68; line-height: 1.7; }}
.indice {{ page-break-after: always; }} .indice ol {{ font-size: 11.5pt; line-height: 2; }}
h2 {{ font-size: 15pt; color: #0E7C86; border-bottom: 1.5px solid #0E7C86; padding-bottom: 4px; margin: 0 0 10px; }}
h3 {{ font-size: 11.5pt; margin: 14px 0 6px; break-after: avoid; page-break-after: avoid; }}
section {{ page-break-before: always; }} section:first-of-type {{ page-break-before: auto; }}
p {{ margin: 6px 0; text-align: justify; }} ul {{ padding-left: 18px; }} li {{ margin: 4px 0; }}
table {{ width: 100%; border-collapse: collapse; font-size: 9pt; margin: 8px 0 10px; page-break-inside: avoid; }}
th {{ background: #EEF2F5; text-align: left; padding: 5px 7px; border-bottom: 1px solid #C5CED8; }}
td {{ padding: 4px 7px; border-bottom: 1px solid #E2E8EE; vertical-align: top; }}
.r {{ text-align: right; white-space: nowrap; }}
code {{ font-family: Consolas, monospace; font-size: 8.8pt; background: #F1F4F6; padding: 0 3px; border-radius: 3px; }}
pre {{ background: #F1F4F6; padding: 8px 10px; border-radius: 6px; font-size: 8.8pt; white-space: pre-wrap; }}
img {{ width: 100%; margin: 8px 0; border: 1px solid #E2E8EE; border-radius: 4px; }}
.cifras {{ display: flex; gap: 10px; margin: 12px 0; }}
.cifras div {{ flex: 1; border-top: 3px solid #0E7C86; padding-top: 6px; }}
.cifras b {{ display: block; font-size: 15pt; }} .cifras span {{ font-size: 8.5pt; color: #4A5A68; }}
.flujo {{ display: flex; align-items: stretch; gap: 4px; margin: 10px 0 14px; }}
.caja {{ flex: 1; border-radius: 6px; padding: 8px; font-size: 8.6pt; }} .caja b {{ display: block; font-size: 10pt; }}
.caja.f {{ background: #F4F6F8; border: 1px solid #D8DFE3; }} .caja.b {{ background: #EAD9C6; }}
.caja.p {{ background: #DCE3E8; }} .caja.o {{ background: #F2DFA4; }} .caja.c {{ background: #D5ECEC; }}
.flecha {{ display: flex; align-items: center; color: #4A5A68; font-size: 14pt; }}
.nota {{ background: #FBF3DF; border-left: 3px solid #E8B04B; padding: 6px 10px; }}
</style></head><body>
<div class="portada">
<div><p class="ceja">Reporte final · Entrega E4</p>
<h1>Observatorio de Ocupación Hotelera de Colima</h1>
<p class="sub">Documentación técnica, guía de operación, resultados, modelo de negocio y relatoría final de un sistema
de datos que pronostica la ocupación hotelera y la convierte en decisiones.</p></div>
<div class="datos"><b>{AUTOR}</b> (proyecto individual)<br>
Análisis de Ciencia de Datos · Tecnológico, 7.º semestre<br>
Repositorio: {REPO}<br>
Datos hasta {mes(ULTIMO)} · generado el {date.today().strftime('%d/%m/%Y')}</div>
</div>
<div class="indice"><h2>Contenido</h2><ol>{indice}</ol></div>
{cuerpo}
</body></html>"""

SALIDA_HTML.write_text(documento, encoding="utf-8", newline="\n")
print("HTML:", SALIDA_HTML)

navegadores = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
               Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
               Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")]
exe = next((str(n) for n in navegadores if n.exists()), shutil.which("msedge") or shutil.which("google-chrome")
           or shutil.which("chromium"))
if exe:
    subprocess.run([exe, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={SALIDA_PDF}",
                    SALIDA_HTML.resolve().as_uri()], check=False, capture_output=True, timeout=120)
    print("PDF:", SALIDA_PDF if SALIDA_PDF.exists() else "no se generó; imprime el HTML desde un navegador")
else:
    print("No encontré Edge ni Chrome: abre el HTML e imprímelo como PDF.")
