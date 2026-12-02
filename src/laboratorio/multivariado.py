"""Mapa multivariado de destinos (Análisis Estadístico, unidad 5).

Uso:  python -m src.laboratorio.multivariado

Unidad de análisis: cada uno de los 64 destinos, con su comportamiento después de la pandemia (2022 en adelante).
Variables (7):
  ocupacion        ocupación media pospandemia (%)
  estadia          noches por turista
  extranjeros      % de llegadas de no residentes
  densidad         turistas por cuarto ocupado
  estacionalidad   amplitud del perfil mensual (mes más alto − más bajo, pts)
  tamano           log10 de cuartos disponibles por noche
  recuperacion     ocupación pospandemia / prepandemia
Grupos (pregunta E3): playas del Pacífico, playas del Golfo y Caribe, ciudades.

Pasos: matriz de covarianzas y correlaciones → normalidad multivariada (Mardia, Q-Q de Mahalanobis) → PCA sobre
datos estandarizados (sedimentación, varianza explicada, cargas, biplot y nombres de negocio) → MANOVA (Wilks y
Pillai) con respaldo por permutación → comparación con ANOVA separados → destinos gemelos de Manzanillo.

Salidas: reports/estadistica/multivariado.json, data/gold/perfiles_destino.csv (para el tablero) y figuras.
"""
from __future__ import annotations

import json
import warnings

import numpy as np
import pandas as pd

from src.pipeline import config as CFG

SALIDA = CFG.RAIZ / "reports" / "estadistica"
IMG = CFG.RAIZ / "docs" / "laboratorio" / "img"
PERFILES = CFG.ORO / "perfiles_destino.csv"
VARIABLES = ["ocupacion", "estadia", "extranjeros", "densidad", "estacionalidad", "tamano", "recuperacion"]
ETIQUETAS = {"ocupacion": "Ocupación (%)", "estadia": "Noches por turista", "extranjeros": "% extranjeros",
             "densidad": "Turistas por cuarto", "estacionalidad": "Amplitud estacional (pts)",
             "tamano": "Tamaño (log cuartos)", "recuperacion": "Recuperación pos/pre"}
SEMILLA = 2026


def matriz() -> pd.DataFrame:
    o = pd.read_csv(CFG.ORO / "destino_mes.csv", low_memory=False)
    pos, pre = o[o.periodo_covid == "Pospandemia"], o[o.periodo_covid == "Prepandemia"]

    def ocu(d):
        return 100 * d.cuartos_ocupados.sum() / d.cuartos_disponibles.sum()

    filas = []
    for c, g in pos.groupby("centro"):
        perfil = g.groupby("mes")[["cuartos_ocupados", "cuartos_disponibles"]].sum()
        perfil = 100 * perfil.cuartos_ocupados / perfil.cuartos_disponibles
        p0 = pre[pre.centro == c]
        filas.append({
            "centro": c, "tipo_centro": g.tipo_centro.iloc[0], "litoral": g.litoral.iloc[0],
            "ocupacion": ocu(g), "estadia": g.turistas_noche.sum() / g.llegadas.sum(),
            "extranjeros": 100 * g.llegadas_no_residentes.sum() / g.llegadas.sum(),
            "densidad": g.turistas_noche.sum() / g.cuartos_ocupados.sum(),
            "estacionalidad": float(perfil.max() - perfil.min()),
            "tamano": float(np.log10(g.cuartos_disponibles.sum() / g.periodo.nunique() / 30.4)),
            "recuperacion": ocu(g) / ocu(p0) if len(p0) else np.nan})
    m = pd.DataFrame(filas).dropna()
    m["grupo"] = np.where(m.tipo_centro == "Ciudades", "Ciudades",
                          np.where(m.litoral == "Pacífico", "Playa Pacífico", "Playa Golfo-Caribe"))
    return m.reset_index(drop=True)


def mardia(X: np.ndarray) -> dict:
    """Prueba de Mardia: asimetría y curtosis multivariadas."""
    from scipy import stats
    n, p = X.shape
    Xc = X - X.mean(0)
    S = np.cov(X, rowvar=False, bias=True)
    D = Xc @ np.linalg.inv(S) @ Xc.T
    b1 = (D ** 3).sum() / n ** 2
    b2 = np.mean(np.diag(D) ** 2)
    est_a = n * b1 / 6
    gl = p * (p + 1) * (p + 2) / 6
    est_k = (b2 - p * (p + 2)) / np.sqrt(8 * p * (p + 2) / n)
    return {"asimetria_b1p": round(float(b1), 3), "asimetria_p": float(stats.chi2.sf(est_a, gl)),
            "curtosis_b2p": round(float(b2), 3), "curtosis_esperada": p * (p + 2),
            "curtosis_p": float(2 * stats.norm.sf(abs(est_k))),
            "normal_multivariada": bool(stats.chi2.sf(est_a, gl) > 0.05 and 2 * stats.norm.sf(abs(est_k)) > 0.05)}


def mahalanobis2(X: np.ndarray) -> np.ndarray:
    Xc = X - X.mean(0)
    return np.einsum("ij,jk,ik->i", Xc, np.linalg.inv(np.cov(X, rowvar=False)), Xc)


def pca(Z: np.ndarray):
    from sklearn.decomposition import PCA
    return PCA().fit(Z)


def nombrar(cargas: pd.DataFrame, k: int) -> str:
    """Nombre de negocio a partir de las cargas más fuertes del componente k."""
    c = cargas.iloc[:, k]
    top = c.abs().sort_values(ascending=False).index[:3]
    pos = [v for v in top if c[v] > 0]
    neg = [v for v in top if c[v] < 0]
    nombres = {
        ("estadia", "ocupacion"): "Índice de consolidación turística",
        ("estadia", "extranjeros"): "Índice de turismo internacional de estancia larga",
        ("densidad", "recuperacion"): "Índice de recuperación con turismo familiar",
        ("ocupacion", "recuperacion"): "Índice de fortaleza de la demanda",
    }
    clave = tuple(sorted(top[:2]))
    if clave in nombres:
        return nombres[clave]
    desc = " / ".join(ETIQUETAS[v] + (" (+)" if c[v] > 0 else " (−)") for v in top)
    return f"Componente {k + 1}: {desc}"


def manova(m: pd.DataFrame) -> dict:
    from statsmodels.multivariate.manova import MANOVA
    f = " + ".join(VARIABLES) + " ~ grupo"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = MANOVA.from_formula(f, data=m).mv_test()
    t = r.results["grupo"]["stat"]
    return {k: {"valor": round(float(t.loc[k, "Value"]), 4), "F": round(float(t.loc[k, "F Value"]), 3),
                "p": float(t.loc[k, "Pr > F"])} for k in ["Wilks' lambda", "Pillai's trace"]}


def pillai_permutacion(m: pd.DataFrame, n: int = 999) -> float:
    """p-valor de la traza de Pillai por permutación de las etiquetas de grupo (no supone normalidad)."""
    rng = np.random.default_rng(SEMILLA)
    Z = ((m[VARIABLES] - m[VARIABLES].mean()) / m[VARIABLES].std()).to_numpy()
    g = m.grupo.to_numpy()

    def pillai(etq):
        T = (Z - Z.mean(0)).T @ (Z - Z.mean(0))
        W = np.zeros_like(T)
        for k in np.unique(etq):
            Zk = Z[etq == k]
            W += (Zk - Zk.mean(0)).T @ (Zk - Zk.mean(0))
        B = T - W
        return float(np.trace(B @ np.linalg.inv(T)))

    obs = pillai(g)
    cuenta = sum(pillai(rng.permutation(g)) >= obs for _ in range(n))
    return (cuenta + 1) / (n + 1)


def anovas(m: pd.DataFrame) -> dict:
    from scipy import stats
    out = {}
    for v in VARIABLES:
        grupos = [g[v].to_numpy() for _, g in m.groupby("grupo")]
        f = stats.f_oneway(*grupos)
        out[v] = {"F": round(float(f.statistic), 3), "p": float(f.pvalue),
                  "p_bonferroni": float(min(1.0, f.pvalue * len(VARIABLES)))}
    return out


def gemelos(scores: pd.DataFrame, destino: str = "Manzanillo", k: int = 3, comps: int = 3) -> list[dict]:
    cols = [f"CP{i + 1}" for i in range(comps)]
    a = scores.set_index("centro")[cols]
    d = np.sqrt(((a - a.loc[destino]) ** 2).sum(1)).drop(destino).sort_values()
    return [{"centro": c, "distancia": round(float(v), 3)} for c, v in d.head(k).items()]


def ejecutar() -> dict:
    from scipy import stats
    m = matriz()
    X = m[VARIABLES].to_numpy()
    Z = (X - X.mean(0)) / X.std(0, ddof=1)
    md = mardia(X)
    d2 = mahalanobis2(X)
    modelo = pca(Z)
    var = modelo.explained_variance_ratio_
    cargas = pd.DataFrame(modelo.components_.T, index=VARIABLES, columns=[f"CP{i + 1}" for i in range(len(VARIABLES))])
    # orientar los signos para que sean interpretables: la variable con mayor |carga| queda positiva
    for c in cargas.columns:
        if cargas[c].loc[cargas[c].abs().idxmax()] < 0:
            cargas[c] *= -1
    sc = Z @ cargas.to_numpy()
    scores = m[["centro", "grupo"]].copy()
    for i in range(len(VARIABLES)):
        scores[f"CP{i + 1}"] = sc[:, i]
    kaiser = int((modelo.explained_variance_ > 1).sum())
    nombres = {f"CP{i + 1}": nombrar(cargas, i) for i in range(max(2, kaiser))}
    mv = manova(m)
    perm = pillai_permutacion(m)
    av = anovas(m)
    medias = m.groupby("grupo")[VARIABLES].mean().round(3)
    gem = gemelos(scores)
    q = stats.chi2.ppf((np.arange(1, len(d2) + 1) - 0.5) / len(d2), df=len(VARIABLES))

    perf = scores.merge(m[["centro"] + VARIABLES], on="centro")
    perf.round(4).to_csv(PERFILES, index=False, lineterminator="\n")
    reporte = {
        "unidades": int(len(m)), "variables": VARIABLES, "grupos": m.grupo.value_counts().to_dict(),
        "vector_medias": {v: round(float(x), 4) for v, x in zip(VARIABLES, X.mean(0))},
        "covarianzas": pd.DataFrame(np.cov(X, rowvar=False), index=VARIABLES, columns=VARIABLES).round(4).to_dict(),
        "correlaciones": m[VARIABLES].corr().round(3).to_dict(),
        "mardia": md, "mahalanobis_atipicos": m.centro[d2 > stats.chi2.ppf(0.975, len(VARIABLES))].tolist(),
        "pca": {"varianza_explicada": [round(float(v), 4) for v in var],
                "acumulada": [round(float(v), 4) for v in np.cumsum(var)],
                "valores_propios": [round(float(v), 4) for v in modelo.explained_variance_],
                "componentes_kaiser": kaiser, "cargas": cargas.round(3).to_dict(), "nombres": nombres},
        "manova": mv, "pillai_permutacion_p": perm, "anovas": av,
        "medias_por_grupo": medias.to_dict(orient="index"),
        "gemelos_manzanillo": gem,
        "posicion": {c: {k: round(float(v), 3) for k, v in scores.set_index("centro").loc[c, ["CP1", "CP2"]].items()}
                     for c in ["Manzanillo", "Colima"] if c in set(scores.centro)},
    }
    reporte["figuras"] = figuras(m, cargas, var, modelo, scores, d2, q, nombres)
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / "multivariado.json").write_text(json.dumps(reporte, ensure_ascii=False, indent=2, default=str),
                                              encoding="utf-8", newline="\n")
    return reporte


def figuras(m, cargas, var, modelo, scores, d2, q, nombres) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    IMG.mkdir(parents=True, exist_ok=True)
    rutas = []
    col = {"Playa Pacífico": "#0E7C86", "Playa Golfo-Caribe": "#C98A12", "Ciudades": "#8A99A6"}

    def guardar(fig, n):
        r = IMG / f"{n}.png"
        fig.tight_layout()
        fig.savefig(r, dpi=130)
        plt.close(fig)
        rutas.append(str(r.relative_to(CFG.RAIZ)).replace("\\", "/"))

    fig, ax = plt.subplots(figsize=(6.5, 4.8))
    cm = m[VARIABLES].corr()
    im = ax.imshow(cm, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(VARIABLES)), [ETIQUETAS[v] for v in VARIABLES], rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(VARIABLES)), [ETIQUETAS[v] for v in VARIABLES], fontsize=8)
    for i in range(len(VARIABLES)):
        for j in range(len(VARIABLES)):
            ax.text(j, i, f"{cm.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=ax, shrink=.8)
    ax.set_title("Matriz de correlaciones", loc="left")
    guardar(fig, "mv_correlaciones")

    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    axs[0].scatter(q, np.sort(d2), color="#13232F", s=16)
    lim = max(q.max(), d2.max())
    axs[0].plot([0, lim], [0, lim], color="#C4472A", lw=1)
    axs[0].set_xlabel("cuantiles χ² (7 gl)")
    axs[0].set_ylabel("distancia de Mahalanobis²")
    axs[0].set_title("Q-Q de Mahalanobis")
    axs[1].bar(range(1, len(var) + 1), modelo.explained_variance_, color="#0E7C86")
    axs[1].plot(range(1, len(var) + 1), modelo.explained_variance_, color="#13232F", marker="o")
    axs[1].axhline(1, color="#C4472A", ls="--", lw=1, label="Criterio de Kaiser (λ = 1)")
    axs[1].set_xlabel("componente")
    axs[1].set_ylabel("valor propio")
    axs[1].set_title("Gráfica de sedimentación")
    axs[1].legend(frameon=False)
    guardar(fig, "mv_normalidad_sedimentacion")

    fig, ax = plt.subplots(figsize=(10, 6.2))
    for g, d in scores.groupby("grupo"):
        ax.scatter(d.CP1, d.CP2, s=34, color=col[g], label=g, alpha=.85, edgecolor="white", lw=.5)
    for _, r in scores.iterrows():
        if r.centro in ("Manzanillo", "Colima") or abs(r.CP1) > 2.4 or abs(r.CP2) > 2.4:
            ax.annotate(r.centro, (r.CP1, r.CP2), fontsize=8, xytext=(4, 3), textcoords="offset points",
                        fontweight="bold" if r.centro in ("Manzanillo", "Colima") else "normal")
    esc = 2.6
    for v in VARIABLES:
        ax.arrow(0, 0, esc * cargas.loc[v, "CP1"], esc * cargas.loc[v, "CP2"], color="#C4472A", width=.01,
                 head_width=.08, alpha=.8)
        ax.text(esc * 1.12 * cargas.loc[v, "CP1"], esc * 1.12 * cargas.loc[v, "CP2"], ETIQUETAS[v], color="#C4472A",
                fontsize=8, ha="center")
    ax.axhline(0, color="#D8DFE3", lw=1)
    ax.axvline(0, color="#D8DFE3", lw=1)
    ax.set_xlabel(f"CP1 ({100 * var[0]:.0f} %): {nombres.get('CP1', '')}")
    ax.set_ylabel(f"CP2 ({100 * var[1]:.0f} %): {nombres.get('CP2', '')}")
    ax.set_title("Biplot: mapa de perfiles de los 64 destinos (2022 →)", loc="left")
    ax.legend(frameon=False, loc="lower right")
    guardar(fig, "mv_biplot")

    fig, axs = plt.subplots(1, len(VARIABLES), figsize=(14, 3))
    for ax, v in zip(axs, VARIABLES):
        datos = [m[m.grupo == g][v] for g in col]
        ax.boxplot(datos, tick_labels=["Pac.", "Golfo", "Ciud."], widths=.6)
        ax.set_title(ETIQUETAS[v], fontsize=8)
        ax.tick_params(labelsize=7)
    guardar(fig, "mv_grupos")
    return rutas


if __name__ == "__main__":
    r = ejecutar()
    print("grupos", r["grupos"], "| Mardia", r["mardia"])
    print("varianza", r["pca"]["varianza_explicada"][:4], "kaiser", r["pca"]["componentes_kaiser"])
    print("nombres", r["pca"]["nombres"])
    print("cargas CP1", r["pca"]["cargas"]["CP1"], "\nCP2", r["pca"]["cargas"]["CP2"])
    print("MANOVA", r["manova"], "perm", r["pillai_permutacion_p"])
    print("gemelos", r["gemelos_manzanillo"], r["posicion"])
