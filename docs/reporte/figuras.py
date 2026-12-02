"""Figuras del reporte final a partir de la capa Oro.

Uso (desde la raíz del repositorio):  python docs/reporte/figuras.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
ORO = RAIZ / "data" / "gold"
IMG = Path(__file__).parent / "img"
NOCHE, TEAL, CORAL, GRIS = "#13232F", "#0E7C86", "#C4472A", "#8A99A6"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#C5CED8"})


def pronostico(destino: str = "Manzanillo") -> Path:
    s = pd.read_csv(ORO / "serie_ocupacion_destino.csv")
    p = pd.read_csv(ORO / "pronostico_destino_mes.csv")
    s = s[(s.centro == destino) & (s.periodo >= "2023-01")].copy()
    p = p[p.centro == destino].copy()
    s["f"] = pd.PeriodIndex(s.periodo, freq="M").to_timestamp()
    p["f"] = pd.PeriodIndex(p.periodo, freq="M").to_timestamp()
    # hueco real (mes no reportado) se deja como hueco
    s = s.set_index("f").reindex(pd.date_range(s.f.min(), s.f.max(), freq="MS"))
    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=160)
    ax.fill_between(p.f, p.li95, p.ls95, color=TEAL, alpha=.10, lw=0, label="Rango posible (95 %)")
    ax.fill_between(p.f, p.li80, p.ls80, color=TEAL, alpha=.22, lw=0, label="Rango probable (80 %)")
    ax.plot(s.index, s.ocupacion_pct, color=NOCHE, lw=2, label="Dato oficial SECTUR")
    ax.plot(p.f, p.pronostico_pct, color=TEAL, lw=2.4, ls="--", marker="o", ms=3, label="Pronóstico")
    ax.axvline(p.f.iloc[0] - pd.Timedelta(days=15), color=GRIS, ls=":", lw=1)
    ax.set_ylabel("% de cuartos ocupados")
    ax.set_ylim(20, 85)
    ax.grid(axis="y", color="#EEF1F5")
    ax.legend(loc="lower left", ncol=4, frameon=False, fontsize=8)
    ax.set_title(f"{destino}: ocupación mensual y pronóstico {p.periodo.iloc[0]} a {p.periodo.iloc[-1]}",
                 loc="left", fontsize=11, color=NOCHE)
    fig.tight_layout()
    ruta = IMG / f"pronostico_{destino.lower()}.png"
    fig.savefig(ruta)
    plt.close(fig)
    return ruta


if __name__ == "__main__":
    IMG.mkdir(parents=True, exist_ok=True)
    print(pronostico())
