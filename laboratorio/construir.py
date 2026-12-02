"""Construye y ejecuta los cuadernos del laboratorio estadístico.

Uso (desde la raíz del repositorio):  python laboratorio/construir.py [series|experimento|multivariado ...]

Cada cuaderno llama a los módulos de src/laboratorio/ (la lógica vive en código probado, el cuaderno muestra e
interpreta) y se guarda ya ejecutado, con sus salidas, para que se pueda leer en GitHub sin correr nada.
"""
from __future__ import annotations

import sys
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = Path(__file__).parent

ARRANQUE = """import sys, warnings, json
from pathlib import Path
RAIZ = Path.cwd().parent if Path.cwd().name == "laboratorio" else Path.cwd()
sys.path.insert(0, str(RAIZ))
warnings.filterwarnings("ignore")
import pandas as pd
from IPython.display import Markdown, Image, display
pd.set_option("display.float_format", "{:.3f}".format)"""


def md(t):
    return nbf.v4.new_markdown_cell(t)


def py(t):
    return nbf.v4.new_code_cell(t)


def series():
    return [
        md("# Laboratorio 1 · Series de tiempo de la ocupación hotelera\n\n"
           "**Pregunta analítica (E1):** ¿cuál será la ocupación mensual de Manzanillo en los próximos 12 meses, con "
           "su intervalo de predicción?\n\nToda la lógica está en `src/laboratorio/series.py` (probada en "
           "`tests/test_laboratorio.py`); este cuaderno la ejecuta, muestra los resultados y los interpreta. "
           "Fuente: capa Oro, `data/gold/serie_ocupacion_destino.csv` (SECTUR-DataTur 2016-2024 + Monitoreo Hotelero "
           "2025 → último mes publicado)."),
        py(ARRANQUE + "\nfrom src.laboratorio import series as S\nR = S.ejecutar('Manzanillo')\nC = R['caracterizacion']"),
        md("## 1. Caracterización de la serie"),
        py("display(Image(str(RAIZ / R['figuras'][0])))\n"
           "pd.Series(C['promedio_anual'], name='Ocupación promedio (%)').to_frame().T"),
        py("display(Markdown(f\"\"\"\n"
           "- **Periodos:** {C['periodos']} meses ({C['inicio']} a {C['fin']}); meses sin dato interpolados: {', '.join(C['meses_sin_dato']) or 'ninguno'}.\n"
           "- **Cambio estructural:** prepandemia {C['promedio_prepandemia']} %, pandemia {C['promedio_pandemia']} %, pospandemia {C['promedio_pospandemia']} %. "
           "La caída de 2020-2021 no es parte del comportamiento normal y el nivel posterior es más alto que el previo, por eso se modela desde 2022.\n"
           "- **Estacionalidad:** el mes más fuerte es {S.MESES[C['mes_mas_alto']-1]} y el más débil {S.MESES[C['mes_mas_bajo']-1]}, con {C['amplitud_estacional_pts']} puntos de diferencia.\n"
           "- **Tendencia:** creciente de 2022 a 2025 y estable después (ver la componente de tendencia abajo).\n\"\"\"))"),
        md("## 2. Descomposición: ¿aditiva o multiplicativa?"),
        py("D = R['descomposicion']\ndisplay(Image(str(RAIZ / R['figuras'][1])))\n"
           "display(Markdown(f\"\"\"Se elige el modelo **{D['modelo_elegido']}**. La correlación entre el nivel anual y la "
           "amplitud estacional es {D['corr_nivel_amplitud']}: la estacionalidad **no crece** cuando sube el nivel, que es la "
           "condición del modelo multiplicativo. Además, la varianza residual relativa es prácticamente igual "
           "(aditivo {D['var_residual_relativa_aditivo']}, multiplicativo {D['var_residual_relativa_multiplicativo']}); "
           "ante empate se prefiere el modelo más simple y fácil de explicar: la ocupación sube o baja un número fijo "
           "de puntos cada mes del año.\"\"\"))\n"
           "pd.Series(D['componente_estacional'], name='Efecto estacional (pts)').to_frame().T"),
        md("## 3. Estacionariedad (Dickey-Fuller aumentada)"),
        py("E = pd.DataFrame(R['estacionariedad']).T\nE"),
        py("display(Markdown(f\"\"\"En nivel, la prueba ADF no rechaza raíz unitaria al 5 % (p = {E.loc['nivel_2022','adf_p']} desde 2022): la serie "
           "**no es estacionaria**. Con la diferencia estacional (lag 12) p = {E.loc['diferencia_estacional_2022','adf_p']} y con diferencia "
           "regular más estacional p = {E.loc['diferencia_1_y_12_2022','adf_p']}: ya es estacionaria. Por eso el SARIMA usa D = 1 "
           "(diferencia estacional) y el AIC decide si además conviene d = 1. KPSS se reporta como contraste.\"\"\"))"),
        md("## 4. Autocorrelación y correlación cruzada"),
        py("A = R['autocorrelacion']\ndisplay(Image(str(RAIZ / R['figuras'][2])))\n"
           "display(Markdown(f\"\"\"- **ACF:** rezagos significativos {A['acf_rezagos_significativos']} (banda ±{A['banda_95']}). El pico en 12 y 24 confirma la estacionalidad anual; el rezago 1 indica memoria de corto plazo.\n"
           "- **PACF:** rezagos significativos {A['pacf_rezagos_significativos']}. El corte después del rezago 1 sugiere un componente AR(1)–AR(2); la parte estacional se modela con un término MA(1)₁₂.\n"
           "- **Correlación cruzada con el tipo de cambio** (ambas series con diferencia estacional, sin meses de pandemia, n = {A['ccf_n']}): la mayor es {A['ccf_valor_max']} en el rezago {A['ccf_rezago_max']}, "
           "{'significativa' if A['ccf_significativa'] else 'no significativa'} (banda ±{A['ccf_banda_95']}). El peso no anticipa la ocupación de Manzanillo, coherente con que 96 % de sus turistas son nacionales.\"\"\"))"),
        md("## 5. Cuatro modelos y selección con datos que no vieron"),
        py("M = R['comparacion']\n"
           "display(Markdown(f\"Entrenamiento: {M['entrenamiento'][0]} a {M['entrenamiento'][1]} · prueba: {M['prueba'][0]} a {M['prueba'][1]} (12 meses).\"))\n"
           "T = pd.DataFrame(M['modelos']).T[['modelo','mae','rmse','mape','aic']]\n"
           "T.loc['ingenuo'] = ['Referencia: mismo mes del año anterior', *M['referencia_ingenua'].values(), None]\nT"),
        py("display(Markdown('**Orden del SARIMA por AIC** (las 8 mejores combinaciones de p, d, q, P, Q con D = 1, s = 12):'))\n"
           "pd.DataFrame(M['sarima_top_aic'])"),
        py("display(Image(str(RAIZ / R['figuras'][3])))\n"
           "g = M['ganador']\n"
           "display(Markdown(f\"\"\"**Gana {M['modelos'][g]['modelo']}** con MAE = {M['modelos'][g]['mae']} pts, RMSE = {M['modelos'][g]['rmse']} y "
           "MAPE = {M['modelos'][g]['mape']} %, contra {M['referencia_ingenua']['mae']} pts de la referencia ingenua. "
           "El suavizamiento simple y Holt no tienen componente estacional y por eso pronostican una línea plana; el SARIMA "
           "capta la estacionalidad pero sobrerreacciona en septiembre. Se elige por error en datos no vistos, no por sofisticación.\"\"\"))"),
        md("## 6. Residuos del modelo ganador"),
        py("Z = R['residuos']\ndisplay(Image(str(RAIZ / R['figuras'][4])))\n"
           "display(Markdown(f\"\"\"- **Ljung-Box:** p = {Z['ljung_box'][6]['p']} (6 rezagos) y {Z['ljung_box'][12]['p']} (12 rezagos) → "
           "{'no hay autocorrelación residual' if Z['sin_autocorrelacion'] else 'queda autocorrelación'}.\n"
           "- **Varianza:** prueba ARCH p = {Z['arch_p']} y Levene entre mitades p = {Z['levene_mitades_p']} → "
           "{'varianza estable' if Z['varianza_estable'] else 'varianza no constante'}.\n"
           "- **Normalidad (Shapiro):** p = {Z['shapiro_p']}; media de residuos {Z['media']} pts.\n"
           "Los supuestos se cumplen (puerta 3 de calidad): el pronóstico y su intervalo se pueden publicar.\"\"\"))"),
        md("## 7. Pronóstico para el cliente"),
        py("P = R['pronostico']\ndisplay(Image(str(RAIZ / R['figuras'][5])))\n"
           "display(Markdown('> ' + P['frase_cliente']))\npd.DataFrame(P['tabla'])"),
    ]


def experimento():
    return [
        md("# Laboratorio 2 · Experimento factorial sobre el pipeline (ruta ingeniería)\n\n"
           "**Pregunta analítica (E2):** ¿qué combinación de **formato** (A), **compresión** (B) y **tipos de columna** (C) "
           "guarda y vuelve a leer la capa Oro en menos tiempo y espacio, sin perder información?\n\n"
           "Se corre contra copias locales de las tablas Oro (nunca contra un sitio ajeno). Respuestas: tiempo de "
           "escritura + lectura (se analiza su logaritmo, porque el efecto del formato es multiplicativo), tamaño en "
           "disco y fidelidad de tipos. Lógica: `src/laboratorio/experimento.py`; corridas crudas: "
           "`reports/estadistica/experimento_corridas.csv`."),
        py(ARRANQUE + "\nfrom src.laboratorio import experimento as X\nR = X.ejecutar()\nF3 = R['factorial_2_3']"),
        md("## 1. Diseño 2³ con aleatorización, réplicas y bloqueo\n\n"
           "8 tratamientos × 3 réplicas = 24 corridas. Cada réplica es un **bloque** (controla el estado de la máquina "
           "en ese momento) y dentro de cada bloque el orden de los tratamientos es **aleatorio** con semilla fija "
           f"para que sea reproducible."),
        py("C3 = pd.read_csv(RAIZ / 'reports/estadistica/experimento_corridas.csv')\n"
           "C3[C3.diseno == '2^3'][['bloque','orden_en_bloque','formato','compresion','tipos','tiempo_s','tamano_mb']].head(10)"),
        md("### ANOVA de efectos fijos (respuesta: log del tiempo)"),
        py("pd.DataFrame(F3['anova_log_tiempo']).T"),
        py("display(Image(str(RAIZ / R['figuras'][0])))\n"
           "E = F3['efectos_log_tiempo']\n"
           "display(Markdown(f\"\"\"**Efectos** (cambio en log(tiempo) al pasar del nivel bajo al alto): formato A = {E['A']}, "
           "compresión B = {E['B']}, tipos C = {E['C']}; interacción AB = {E['AB']}, AC = {E['AC']}.\n\n"
           "- El **formato** domina: Parquet multiplica el tiempo por e^({E['A']}) ≈ {__import__('math').exp(E['A']):.2f}, es decir lo reduce {100*(1-__import__('math').exp(E['A'])):.0f} %.\n"
           "- La **compresión** cuesta tiempo en promedio, pero la interacción AB negativa indica que en Parquet casi no cuesta (en CSV con gzip sí).\n"
           "- Los **tipos categóricos** ayudan sobre todo en Parquet (interacción AC).\n"
           "- El **bloque** no es significativo (p = {F3['anova_log_tiempo']['C(bloque)']['PR(>F)']}): la máquina se comportó igual entre réplicas.\"\"\"))"),
        md("### Validación de supuestos"),
        py("display(Image(str(RAIZ / R['figuras'][2])))\nS = F3['supuestos']; P = F3['permutacion_p']\n"
           "display(Markdown(f\"\"\"Levene p = {S['levene_p']} (varianzas homogéneas). Shapiro p = {S['shapiro_p']}: "
           "{'los residuos se apartan de la normalidad' if S['shapiro_p'] < 0.05 else 'residuos compatibles con normalidad'}. "
           "Como respaldo que **no supone normalidad** (puerta 3 de calidad), se hizo una prueba de permutación dentro de bloques "
           "con 2,000 permutaciones: formato p = {P['formato']}, compresión p = {P['compresion']}, tipos p = {P['tipos']}. "
           "El efecto del **formato** se confirma sin depender del supuesto. El efecto *promedio* de la compresión y de los tipos no "
           "es concluyente por sí solo porque **depende del formato** (interacciones AB y AC): por eso la decisión se toma con la "
           "combinación completa (sección 4) y no factor por factor.\"\"\"))"),
        md("## 2. Dos factores con interacción: formato (3 niveles) × compresión (2 niveles)"),
        py("D2 = R['dos_factores']\ndisplay(pd.DataFrame(D2['anova_log_tiempo']).T)\ndisplay(pd.DataFrame(D2['medias']))\n"
           "display(Image(str(RAIZ / R['figuras'][1])))\n"
           "display(Markdown(f\"\"\"La interacción formato × compresión es significativa (p = {D2['anova_log_tiempo']['C(formato):C(compresion)']['PR(>F)']}): "
           "el efecto de comprimir **depende del formato**. En CSV y JSON la compresión gzip encarece mucho el tiempo; en Parquet "
           "la compresión zstd apenas lo cambia y sí reduce el tamaño. Por eso no se puede hablar del efecto de la compresión sin "
           "decir en qué formato. Supuestos: Shapiro p = {D2['supuestos']['shapiro_p']}, Levene p = {D2['supuestos']['levene_p']}.\"\"\"))"),
        md("## 3. Diseño completo 2⁴ vs. fraccionado 2⁴⁻¹\n\nSe agrega el factor **D: columnas** (todas vs. sólo las que usa el tablero)."),
        py("CF = R['completo_vs_fraccionado']\nimport numpy as np\n"
           "display(Markdown('**Matriz 2⁴ completa (16 tratamientos):**'))\n"
           "display(pd.DataFrame(CF['matriz_2_4'], columns=list('ABCD')).T)\n"
           "display(Markdown('**Matriz 2⁴⁻¹ fraccionada con generador D = ABC (8 tratamientos):**'))\n"
           "display(pd.DataFrame(CF['matriz_2_4_1'], columns=list('ABCD')).T)\n"
           "display(Markdown(f\"Relación definitoria {CF['relacion_definitoria']}, resolución {CF['resolucion']}. Ahorro: {CF['tratamientos_fraccionado']} de {CF['tratamientos_completo']} tratamientos ({CF['ahorro_pct']} % menos corridas).\"))\n"
           "pd.Series(CF['alias'], name='confundido con').to_frame().T"),
        py("display(Image(str(RAIZ / R['figuras'][3])))\n"
           "display(Markdown(\"\"\"En resolución IV los efectos principales sólo se confunden con interacciones de tres factores "
           "(A = BCD, …), que casi siempre son despreciables, pero las interacciones de dos factores quedan confundidas entre sí "
           "por pares (AB = CD, AC = BD, AD = BC). La gráfica muestra que la fracción recupera los efectos principales del diseño "
           "completo con la mitad de las corridas; lo que no puede separar es, por ejemplo, si la interacción vista viene de AB o de CD.\"\"\"))"),
        md("## 4. Combinación óptima y corrida de confirmación"),
        py("K = R['confirmacion']\n"
           "display(Markdown(f\"\"\"**Regla de decisión:** entre las combinaciones a no más de 10 % del mejor tiempo (empate práctico), se elige la de menor tamaño en disco.\n\n**Óptimo:** formato {K['optimo']['formato']}, compresión {K['optimo']['compresion']}, tipos {K['optimo']['tipos']}. "
           "Configuración actual del pipeline: CSV sin compresión con texto.\n\n"
           "| | Predicho (medias del 2³) | Observado (8 corridas de confirmación) |\n|---|---:|---:|\n"
           "| Óptimo | {K['prediccion_tiempo_s']} s | {K['observado_optimo_s']} s |\n"
           "| Actual | — | {K['observado_actual_s']} s |\n\n"
           "La confirmación reproduce la predicción y el óptimo es **{K['mejora_pct']} % más rápido** que la configuración actual "
           "(Welch sobre log-tiempo, p = {K['welch_p']:.1e}), ocupa **{K['tamano_optimo_mb']} MB contra {K['tamano_actual_mb']} MB** y conserva "
           "el {K['fidelidad_optimo_pct']} % de los tipos de columna.\"\"\"))"),
    ]


def multivariado():
    return [
        md("# Laboratorio 3 · Mapa multivariado de destinos\n\n"
           "**Pregunta analítica (E3):** ¿los destinos de playa del Pacífico, de playa del Golfo y Caribe y las ciudades se "
           "comportan distinto cuando se miran varias variables a la vez? ¿Dónde queda Manzanillo y a quién se parece?\n\n"
           "Unidad de análisis: los 64 destinos, con su comportamiento de 2022 en adelante. Lógica: "
           "`src/laboratorio/multivariado.py`; las coordenadas del mapa se publican en `data/gold/perfiles_destino.csv` y "
           "se muestran en el tablero (pestaña Perfiles)."),
        py(ARRANQUE + "\nfrom src.laboratorio import multivariado as M\nR = M.ejecutar()\nP = R['pca']"),
        md("## 1. Matriz multivariada: siete variables por destino"),
        py("display(pd.DataFrame({'Variable': [M.ETIQUETAS[v] for v in M.VARIABLES], 'Media': list(R['vector_medias'].values())}))\n"
           "display(Markdown('**Matriz de covarianzas:**'))\ndisplay(pd.DataFrame(R['covarianzas']))\n"
           "display(Image(str(RAIZ / R['figuras'][0])))"),
        py("display(Markdown(f\"\"\"Grupos: {R['grupos']}. Las correlaciones más fuertes son entre ocupación, estadía, % de "
           "extranjeros y tamaño: los destinos grandes e internacionales retienen más noches y se llenan más. La recuperación "
           "pos/pre casi no se relaciona con ellas: es otra dimensión del comportamiento.\"\"\"))"),
        md("## 2. Normalidad multivariada"),
        py("N = R['mardia']\ndisplay(Image(str(RAIZ / R['figuras'][1])))\n"
           "display(Markdown(f\"\"\"**Mardia:** asimetría b₁,ₚ = {N['asimetria_b1p']} (p = {N['asimetria_p']:.1e}); curtosis b₂,ₚ = {N['curtosis_b2p']} "
           "contra {N['curtosis_esperada']} esperada (p = {N['curtosis_p']:.1e}). "
           "{'Se rechaza' if not N['normal_multivariada'] else 'No se rechaza'} la normalidad multivariada; el Q-Q de Mahalanobis muestra la cola: "
           "destinos atípicos como {', '.join(R['mahalanobis_atipicos'][:5])}. Consecuencia (puerta 3): el MANOVA se lee con la "
           "**traza de Pillai**, la más robusta a la falta de normalidad, y se confirma con una prueba de permutación.\"\"\"))"),
        md("## 3. Componentes principales (datos estandarizados)"),
        py("display(Markdown('Se estandariza (z-score) porque las variables tienen unidades muy distintas (%, noches, log de cuartos); sin estandarizar, la de mayor varianza dominaría.'))\n"
           "display(pd.DataFrame({'Valor propio': P['valores_propios'], 'Varianza explicada': P['varianza_explicada'], 'Acumulada': P['acumulada']}, index=[f'CP{i+1}' for i in range(len(P['valores_propios']))]))\n"
           "display(pd.DataFrame(P['cargas'])[['CP1','CP2','CP3']].rename(index=M.ETIQUETAS))"),
        py("display(Markdown(f\"\"\"Por el criterio de Kaiser (valor propio > 1) se retienen **{P['componentes_kaiser']} componentes**, que explican "
           "{100*P['acumulada'][1]:.0f} % de la varianza.\n\n"
           "- **CP1 · {P['nombres']['CP1']}** ({100*P['varianza_explicada'][0]:.0f} %): cargas positivas de estadía, ocupación, % de extranjeros y tamaño. "
           "Un valor alto describe un destino grande, internacional, lleno y de estancias largas.\n"
           "- **CP2 · {P['nombres']['CP2']}** ({100*P['varianza_explicada'][1]:.0f} %): recuperación pos/pre y turistas por cuarto, con tamaño en contra. "
           "Un valor alto describe destinos más chicos que se recuperaron con fuerza después de la pandemia, con más personas por cuarto (familias).\"\"\"))"),
        md("## 4. El mapa: biplot de los 64 destinos"),
        py("display(Image(str(RAIZ / R['figuras'][2])))\nG = R['gemelos_manzanillo']; pos = R['posicion']\n"
           "display(Markdown(f\"\"\"**Lectura para el cliente.** Manzanillo (CP1 = {pos['Manzanillo']['CP1']}, CP2 = {pos['Manzanillo']['CP2']}) está en el centro del "
           "índice de consolidación: todavía no es un destino internacional de estancia larga como Los Cabos, Nuevo Nayarit o Cancún "
           "(extremo derecho), pero sí está arriba en recuperación con turismo familiar. Su camino de crecimiento es moverse hacia la "
           "derecha: más turismo internacional y más noches por visita. Colima capital (CP1 = {pos['Colima']['CP1']}) se comporta como "
           "una ciudad de negocios chica.\n\n"
           "**Destinos gemelos de Manzanillo** (los más cercanos en los tres primeros componentes): "
           "{', '.join(g['centro'] for g in G)}. Son los mejores puntos de comparación para medir su desempeño.\"\"\"))"),
        md("## 5. MANOVA: ¿los tres grupos son distintos?"),
        py("display(pd.DataFrame(R['manova']).T)\ndisplay(Image(str(RAIZ / R['figuras'][3])))\n"
           "V = R['manova']\n"
           "display(Markdown(f\"\"\"Lambda de Wilks = {V[\"Wilks' lambda\"]['valor']} (p = {V[\"Wilks' lambda\"]['p']:.1e}) y traza de Pillai = "
           "{V[\"Pillai's trace\"]['valor']} (p = {V[\"Pillai's trace\"]['p']:.1e}). La permutación de etiquetas (999 veces) da p = "
           "{R['pillai_permutacion_p']}: los grupos **sí** tienen perfiles multivariados distintos, aun sin suponer normalidad. "
           "Nota: el grupo Golfo-Caribe sólo tiene 5 destinos, por eso se privilegia Pillai.\"\"\"))"),
        md("### ¿Por qué no basta con siete ANOVA separados?"),
        py("A = pd.DataFrame(R['anovas']).T.rename(index=M.ETIQUETAS)\ndisplay(A)\n"
           "display(Markdown(f\"\"\"Correr un ANOVA por variable infla el error tipo I: con 7 pruebas al 5 %, la probabilidad de al menos un falso "
           "positivo es 1 − 0.95⁷ ≈ 30 %. Además, los ANOVA ignoran que las variables están correlacionadas (sección 1) y pueden no "
           "ver diferencias que sólo aparecen en la combinación de variables. El MANOVA prueba todo a la vez con un solo nivel de "
           "significancia y usa la matriz de covarianzas; los ANOVA con corrección de Bonferroni sólo sirven después, para ver qué "
           "variables explican la diferencia.\"\"\"))\n"
           "pd.DataFrame(R['medias_por_grupo']).T.rename(columns=M.ETIQUETAS)"),
    ]


CUADERNOS = {"series": ("01_series_tiempo.ipynb", series),
             "multivariado": ("03_multivariado.ipynb", multivariado),
             "experimento": ("02_experimento_factorial.ipynb", experimento)}


def construir(nombre: str) -> Path:
    archivo, celdas = CUADERNOS[nombre]
    nb = nbf.v4.new_notebook()
    nb.cells = celdas()
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(CARPETA)}}).execute()
    ruta = CARPETA / archivo
    nbf.write(nb, ruta)
    return ruta


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(CUADERNOS)):
        print(construir(n))
