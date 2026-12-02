"""Experimento factorial sobre el propio pipeline (Análisis Estadístico, unidad 4 · ruta ingeniería).

Uso:  python -m src.laboratorio.experimento

Pregunta: ¿qué combinación de formato, compresión y tipos de columna guarda y vuelve a leer la capa Oro en menos
tiempo y espacio, sin perder tipos? Se corre sobre copias locales de las tablas Oro: no toca ningún sitio externo.

Factores (nivel bajo − / alto +):
  A  formato      CSV        / Parquet
  B  compresión   sin        / con (gzip en CSV, zstd en Parquet)
  C  tipos        texto      / categóricos (columnas de texto repetitivo como 'category')
  D  columnas     todas      / sólo las que usa el tablero      (sólo en el 2⁴ y el 2⁴⁻¹)

Respuestas: tiempo de escritura + lectura (s, y su logaritmo para el ANOVA), tamaño en disco (MB) y fidelidad de
tipos (% de columnas que conservan su tipo tras la ida y vuelta).

Diseños:
  1. 2³ completo (A, B, C) con 3 réplicas = 24 corridas; cada réplica es un bloque y dentro de él el orden es
     aleatorio (semilla fija, reproducible).
  2. Dos factores con interacción: formato (CSV, Parquet, JSON Lines) × compresión (sin, con), 3 réplicas = 18.
  3. 2⁴ completo (16 tratamientos) frente a 2⁴⁻¹ fraccionado con D = ABC (8): matriz, alias y ahorro; ambos se
     corren con 2 réplicas para comparar los efectos estimados.
  4. Corrida de confirmación: la combinación óptima contra la configuración actual del pipeline, 8 veces cada una.

Salidas: reports/estadistica/experimento.json, reports/estadistica/experimento_corridas.csv y figuras.
"""
from __future__ import annotations

import itertools
import json
import shutil
import tempfile
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from src.pipeline import config as CFG

SEMILLA = 2026
SALIDA = CFG.RAIZ / "reports" / "estadistica"
IMG = CFG.RAIZ / "docs" / "laboratorio" / "img"
COLS_TABLERO = {
    "destino_mes": ["centro", "periodo", "anio", "mes", "tipo_centro", "cuartos_disponibles", "cuartos_ocupados",
                    "llegadas", "llegadas_no_residentes", "turistas_noche", "ocupacion_pct", "periodo_covid"],
    "hotel_categoria_mes": ["centro", "periodo", "mes", "categoria", "cuartos_disponibles", "ocupacion_pct",
                            "periodo_covid"],
    "serie_ocupacion_destino": ["centro", "periodo", "anio", "mes", "ocupacion_pct", "cuartos_disponibles",
                                "cuartos_ocupados"],
}


def cargar_tablas() -> dict[str, pd.DataFrame]:
    return {t: pd.read_csv(CFG.ORO / f"{t}.csv", low_memory=False) for t in COLS_TABLERO}


def _preparar(df: pd.DataFrame, tabla: str, tipos: str, columnas: str) -> pd.DataFrame:
    d = df[COLS_TABLERO[tabla]].copy() if columnas == "tablero" else df.copy()
    if tipos == "categoricos":
        for c in d.select_dtypes(include="object").columns:
            if d[c].nunique() <= 0.5 * len(d):
                d[c] = d[c].astype("category")
    return d


def correr(tablas: dict, formato: str, compresion: str, tipos: str, columnas: str = "todas") -> dict:
    """Una corrida: escribe y vuelve a leer las tres tablas; mide tiempo, tamaño y fidelidad de tipos."""
    datos = {t: _preparar(df, t, tipos, columnas) for t, df in tablas.items()}
    tmp = Path(tempfile.mkdtemp(prefix="exp_"))
    try:
        t0 = time.perf_counter()
        leidas = {}
        for t, d in datos.items():
            if formato == "csv":
                ruta = tmp / (f"{t}.csv.gz" if compresion == "con" else f"{t}.csv")
                d.to_csv(ruta, index=False, compression="gzip" if compresion == "con" else None)
                leidas[t] = pd.read_csv(ruta, low_memory=False)
            elif formato == "parquet":
                ruta = tmp / f"{t}.parquet"
                d.to_parquet(ruta, index=False, compression="zstd" if compresion == "con" else None)
                leidas[t] = pd.read_parquet(ruta)
            else:
                ruta = tmp / (f"{t}.jsonl.gz" if compresion == "con" else f"{t}.jsonl")
                d.to_json(ruta, orient="records", lines=True, compression="gzip" if compresion == "con" else None)
                leidas[t] = pd.read_json(ruta, orient="records", lines=True,
                                         compression="gzip" if compresion == "con" else None)
        seg = time.perf_counter() - t0
        mb = sum(f.stat().st_size for f in tmp.iterdir()) / 1e6
        total = sum(d.shape[1] for d in datos.values())
        iguales = sum(int(str(datos[t][c].dtype) == str(leidas[t][c].dtype)) for t in datos for c in datos[t].columns)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"tiempo_s": seg, "log_tiempo": float(np.log(seg)), "tamano_mb": mb, "fidelidad_tipos_pct": 100 * iguales / total}


NIVELES = {"A": ("csv", "parquet"), "B": ("sin", "con"), "C": ("texto", "categoricos"), "D": ("todas", "tablero")}


def matriz_2k(factores: str, generador: dict | None = None) -> pd.DataFrame:
    """Matriz de signos (−1/+1). generador={'D': 'ABC'} construye la fracción 2^(k-1) con D = ABC."""
    base = [f for f in factores if not generador or f not in generador]
    filas = list(itertools.product([-1, 1], repeat=len(base)))
    m = pd.DataFrame(filas, columns=base)[base[::-1]][sorted(base)]
    if generador:
        for f, g in generador.items():
            m[f] = np.prod([m[x] for x in g], axis=0)
    return m[list(factores)]


def alias_2_4_1() -> dict:
    """Estructura de alias de la fracción 2⁴⁻¹ con I = ABCD (resolución IV)."""
    efectos = ["A", "B", "C", "D", "AB", "AC", "AD", "BC", "BD", "CD"]
    rel = set("ABCD")
    out = {}
    for e in efectos:
        a = "".join(sorted(set(e) ^ rel))
        out[e] = a
    return {"relacion_definitoria": "I = ABCD", "resolucion": "IV", "alias": out}


def _ejecutar_diseno(tablas, tratamientos: list[dict], replicas: int, rng, nombre: str) -> pd.DataFrame:
    filas = []
    for r in range(1, replicas + 1):
        orden = rng.permutation(len(tratamientos))
        for pos, i in enumerate(orden, 1):
            t = tratamientos[i]
            res = correr(tablas, t["formato"], t["compresion"], t.get("tipos", "texto"), t.get("columnas", "todas"))
            filas.append({"diseno": nombre, "bloque": r, "orden_en_bloque": pos, "tratamiento": int(i), **t, **res})
    return pd.DataFrame(filas)


def _a_niveles(m: pd.DataFrame) -> list[dict]:
    nombres = {"A": "formato", "B": "compresion", "C": "tipos", "D": "columnas"}
    return [{nombres[f]: NIVELES[f][0 if v < 0 else 1] for f, v in fila.items()} for _, fila in m.iterrows()]


def _efectos(df: pd.DataFrame, factores: str, resp: str) -> dict:
    """Efecto = media(+) − media(−) para efectos principales e interacciones de 2 y 3 factores."""
    nombres = {"A": "formato", "B": "compresion", "C": "tipos", "D": "columnas"}
    s = pd.DataFrame({f: np.where(df[nombres[f]] == NIVELES[f][1], 1, -1) for f in factores})
    out = {}
    for k in range(1, min(3, len(factores)) + 1):
        for comb in itertools.combinations(factores, k):
            signo = np.prod([s[f] for f in comb], axis=0)
            out["".join(comb)] = round(float(df[resp][signo > 0].mean() - df[resp][signo < 0].mean()), 4)
    return out


def anova(df: pd.DataFrame, formula: str) -> pd.DataFrame:
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm
    m = smf.ols(formula, data=df).fit()
    t = anova_lm(m, typ=2)
    t["eta2_parcial"] = t["sum_sq"] / (t["sum_sq"] + t.loc["Residual", "sum_sq"])
    return t, m


def permutacion(df: pd.DataFrame, factor: str, resp: str = "log_tiempo", n: int = 2000, semilla: int = SEMILLA) -> float:
    """p-valor por permutación del efecto principal de un factor, permutando etiquetas dentro de cada bloque.
    No supone normalidad: es el respaldo cuando los residuos del ANOVA no son normales (puerta 3)."""
    rng = np.random.default_rng(semilla)
    alto = NIVELES[{"formato": "A", "compresion": "B", "tipos": "C", "columnas": "D"}[factor]][1]
    y, x, b = df[resp].to_numpy(), (df[factor] == alto).to_numpy(), df["bloque"].to_numpy()
    obs = abs(y[x].mean() - y[~x].mean())
    cuenta = 0
    for _ in range(n):
        xp = x.copy()
        for blq in np.unique(b):
            i = np.where(b == blq)[0]
            xp[i] = rng.permutation(xp[i])
        cuenta += abs(y[xp].mean() - y[~xp].mean()) >= obs
    return float((cuenta + 1) / (n + 1))


def supuestos(modelo) -> dict:
    from scipy import stats
    r = modelo.resid
    grupos = [g.to_numpy() for _, g in r.groupby(modelo.model.data.frame.get("tratamiento", pd.Series(0, index=r.index)))]
    lev = stats.levene(*grupos) if len(grupos) > 1 else None
    return {"shapiro_p": round(float(stats.shapiro(r).pvalue), 4),
            "levene_p": round(float(lev.pvalue), 4) if lev is not None else None}


def ejecutar() -> dict:
    rng = np.random.default_rng(SEMILLA)
    tablas = cargar_tablas()
    correr(tablas, "csv", "sin", "texto")        # calentamiento: carga de librerías, fuera del análisis

    # ---------------- 1. 2³ completo con bloques
    m3 = matriz_2k("ABC")
    d3 = _ejecutar_diseno(tablas, _a_niveles(m3), 3, rng, "2^3")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        t3, mod3 = anova(d3, "log_tiempo ~ C(bloque) + C(formato) * C(compresion) * C(tipos)")
        t3s, _ = anova(d3, "tamano_mb ~ C(bloque) + C(formato) * C(compresion) * C(tipos)")
    medias3 = d3.groupby(["formato", "compresion", "tipos"])[["tiempo_s", "tamano_mb", "fidelidad_tipos_pct"]].mean()

    # ---------------- 2. dos factores (formato 3 niveles × compresión)
    trat2 = [{"formato": f, "compresion": c} for f in ("csv", "parquet", "json") for c in ("sin", "con")]
    d2 = _ejecutar_diseno(tablas, trat2, 3, rng, "3x2")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        t2, mod2 = anova(d2, "log_tiempo ~ C(formato) * C(compresion)")
    medias2 = d2.groupby(["formato", "compresion"])[["tiempo_s", "tamano_mb"]].mean()

    # ---------------- 3. 2⁴ completo vs 2⁴⁻¹ fraccionado
    m4, m41 = matriz_2k("ABCD"), matriz_2k("ABCD", {"D": "ABC"})
    d4 = _ejecutar_diseno(tablas, _a_niveles(m4), 2, rng, "2^4")
    d41 = _ejecutar_diseno(tablas, _a_niveles(m41), 2, rng, "2^4-1")
    ef4, ef41 = _efectos(d4, "ABCD", "log_tiempo"), _efectos(d41, "ABCD", "log_tiempo")

    # ---------------- óptimo y confirmación
    # Regla de decisión: entre las combinaciones a no más de 10 % del mejor tiempo (empate práctico), la de menor
    # tamaño en disco. Así el óptimo no cambia por el ruido de una corrida a otra.
    t_min = medias3.tiempo_s.min()
    mejor = medias3[medias3.tiempo_s <= 1.10 * t_min].sort_values("tamano_mb").index[0]
    optimo = dict(zip(["formato", "compresion", "tipos"], mejor))
    actual = {"formato": "csv", "compresion": "sin", "tipos": "texto"}
    conf = []
    for i in range(8):
        for etiqueta, cfg in rng.permutation([("actual", actual), ("optimo", optimo)]).tolist():
            conf.append({"configuracion": etiqueta, **correr(tablas, cfg["formato"], cfg["compresion"], cfg["tipos"])})
    conf = pd.DataFrame(conf)
    from scipy import stats
    a_, o_ = conf[conf.configuracion == "actual"], conf[conf.configuracion == "optimo"]
    welch = stats.ttest_ind(a_.log_tiempo, o_.log_tiempo, equal_var=False)
    pred = float(medias3.loc[mejor, "tiempo_s"])

    corridas = pd.concat([d3, d2, d4, d41], ignore_index=True)
    SALIDA.mkdir(parents=True, exist_ok=True)
    corridas.to_csv(SALIDA / "experimento_corridas.csv", index=False, lineterminator="\n")
    tab = lambda t: {i: {k: (None if pd.isna(v) else round(float(v), 5)) for k, v in fila.items()}  # noqa: E731
                     for i, fila in t.iterrows()}
    reporte = {
        "semilla": SEMILLA, "corridas_totales": int(len(corridas) + len(conf)),
        "factorial_2_3": {"corridas": int(len(d3)), "replicas": 3, "bloques": "réplica",
                          "anova_log_tiempo": tab(t3), "anova_tamano": tab(t3s),
                          "efectos_log_tiempo": _efectos(d3, "ABC", "log_tiempo"),
                          "efectos_tamano_mb": _efectos(d3, "ABC", "tamano_mb"),
                          "supuestos": supuestos(mod3),
                          "permutacion_p": {f: round(permutacion(d3, f), 5) for f in ("formato", "compresion", "tipos")},
                          "medias": [{"formato": i[0], "compresion": i[1], "tipos": i[2],
                                      **{k: round(float(v), 4) for k, v in f.items()}} for i, f in medias3.iterrows()]},
        "dos_factores": {"corridas": int(len(d2)), "anova_log_tiempo": tab(t2), "supuestos": supuestos(mod2),
                         "medias": [{"formato": i[0], "compresion": i[1], **{k: round(float(v), 4) for k, v in f.items()}}
                                    for i, f in medias2.iterrows()]},
        "completo_vs_fraccionado": {
            "matriz_2_4": m4.astype(int).values.tolist(), "matriz_2_4_1": m41.astype(int).values.tolist(),
            **alias_2_4_1(), "tratamientos_completo": 16, "tratamientos_fraccionado": 8, "ahorro_pct": 50.0,
            "efectos_completo": ef4, "efectos_fraccionado": ef41},
        "confirmacion": {"optimo": optimo, "actual": actual, "prediccion_tiempo_s": round(pred, 4),
                         "observado_optimo_s": round(float(o_.tiempo_s.median()), 4),
                         "observado_actual_s": round(float(a_.tiempo_s.median()), 4),
                         "mejora_pct": round(float(100 * (1 - o_.tiempo_s.median() / a_.tiempo_s.median())), 1),
                         "welch_p": float(welch.pvalue),
                         "tamano_optimo_mb": round(float(o_.tamano_mb.mean()), 3),
                         "tamano_actual_mb": round(float(a_.tamano_mb.mean()), 3),
                         "fidelidad_optimo_pct": round(float(o_.fidelidad_tipos_pct.mean()), 1),
                         "fidelidad_actual_pct": round(float(a_.fidelidad_tipos_pct.mean()), 1)},
    }
    reporte["figuras"] = figuras(d3, d2, ef4, ef41, mod3)
    (SALIDA / "experimento.json").write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8",
                                            newline="\n")
    return reporte


def figuras(d3, d2, ef4, ef41, mod3) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy import stats
    IMG.mkdir(parents=True, exist_ok=True)
    rutas = []

    def guardar(fig, n):
        r = IMG / f"{n}.png"
        fig.tight_layout()
        fig.savefig(r, dpi=130)
        plt.close(fig)
        rutas.append(str(r.relative_to(CFG.RAIZ)).replace("\\", "/"))

    fig, axs = plt.subplots(1, 3, figsize=(11, 3.2), sharey=True)
    for ax, f in zip(axs, ["formato", "compresion", "tipos"]):
        g = d3.groupby(f).tiempo_s.mean()
        ax.plot(range(2), g.values, marker="o", color="#0E7C86", lw=2)
        ax.set_xticks(range(2), g.index)
        ax.set_title(f"Efecto principal: {f}")
    axs[0].set_ylabel("tiempo medio (s)")
    guardar(fig, "exp_efectos_principales")

    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4))
    for c, col in zip(("sin", "con"), ("#13232F", "#0E7C86")):
        g = d2[d2.compresion == c].groupby("formato").tiempo_s.mean().reindex(["csv", "parquet", "json"])
        axs[0].plot(g.index, g.values, marker="o", color=col, lw=2, label=f"compresión: {c}")
    axs[0].set_title("Interacción formato × compresión (tiempo)")
    axs[0].set_ylabel("tiempo medio (s)")
    axs[0].legend(frameon=False)
    for c, col in zip(("sin", "con"), ("#13232F", "#0E7C86")):
        g = d2[d2.compresion == c].groupby("formato").tamano_mb.mean().reindex(["csv", "parquet", "json"])
        axs[1].plot(g.index, g.values, marker="o", color=col, lw=2, label=f"compresión: {c}")
    axs[1].set_title("Interacción formato × compresión (tamaño)")
    axs[1].set_ylabel("MB")
    guardar(fig, "exp_interaccion")

    fig, axs = plt.subplots(1, 2, figsize=(10, 3.2))
    stats.probplot(mod3.resid, plot=axs[0])
    axs[0].set_title("Q-Q de residuos (2³)")
    axs[1].scatter(mod3.fittedvalues, mod3.resid, color="#13232F", s=14)
    axs[1].axhline(0, color="#8A99A6")
    axs[1].set_title("Residuos vs. ajustados")
    guardar(fig, "exp_residuos")

    fig, ax = plt.subplots(figsize=(10, 3.4))
    claves = [k for k in ef4 if len(k) <= 2]
    x = np.arange(len(claves))
    ax.bar(x - 0.2, [ef4[k] for k in claves], 0.4, label="2⁴ completo (16 tratamientos)", color="#13232F")
    ax.bar(x + 0.2, [ef41.get(k, 0) for k in claves], 0.4, label="2⁴⁻¹ fraccionado (8)", color="#0E7C86")
    ax.set_xticks(x, claves)
    ax.axhline(0, color="#8A99A6", lw=1)
    ax.set_ylabel("efecto sobre log(tiempo)")
    ax.set_title("Efectos estimados: diseño completo vs. fraccionado (alias I = ABCD)", loc="left")
    ax.legend(frameon=False)
    guardar(fig, "exp_completo_vs_fraccionado")
    return rutas


if __name__ == "__main__":
    r = ejecutar()
    print("2^3 ANOVA log_tiempo:", {k: v["PR(>F)"] for k, v in r["factorial_2_3"]["anova_log_tiempo"].items()})
    print("efectos:", r["factorial_2_3"]["efectos_log_tiempo"])
    print("supuestos:", r["factorial_2_3"]["supuestos"], r["dos_factores"]["supuestos"])
    print("3x2:", {k: v["PR(>F)"] for k, v in r["dos_factores"]["anova_log_tiempo"].items()})
    print("confirmación:", r["confirmacion"])
