"""Informe de decisión: completo, coherente con el pronóstico y sin fechas de decisión en el pasado."""
import pandas as pd
import pytest

from src import decision
from src.pipeline import config as C


@pytest.fixture(scope="module")
def datos():
    serie = pd.read_csv(C.ORO / "serie_ocupacion_destino.csv")
    pron = pd.read_csv(C.ORO / "pronostico_destino_mes.csv")
    oro = pd.read_csv(C.ORO / "destino_mes.csv", low_memory=False)
    return serie, pron, oro


@pytest.mark.parametrize("destino,playa", [("Manzanillo", True), ("Colima", False)])
def test_informe_completo(datos, destino, playa):
    serie, pron, oro = datos
    ranking = pd.DataFrame({"ocupacion": [70.0, 50.0]}, index=["Otro", destino])
    inf = decision.informe(destino, serie, pron, oro, ranking, playa)
    assert len(inf["conclusion"]) >= 3 and inf["decision"]
    assert inf["tendencia"] in {"crecimiento", "estabilidad", "contracción"}
    assert inf["riesgo"] in {"alta", "media", "baja"}
    assert len(inf["plan"]) == 12 and len(inf["medidas"]) >= 6
    assert set(inf["plan"]["Temporada"]) == {"Alta", "Media", "Baja"}
    esc = inf["escenarios"]
    assert esc["Pesimista"] <= esc["Base"] <= esc["Optimista"]
    # el promedio de los próximos 12 meses es exactamente el del pronóstico publicado
    p = pron[pron.centro == destino]
    assert inf["ocupacion_proximos_12"] == pytest.approx(p.pronostico_pct.mean())
    # ninguna fecha límite de decisión queda en el pasado
    hoy = pd.Timestamp.today().normalize()
    for x in inf["plan"]["Decidir antes del"]:
        if x not in ("—", "Inmediato"):
            d, _, mes, anio = x.split()
            assert pd.Timestamp(int(anio), decision.MESES_L.index(mes) + 1, int(d)) >= hoy
    assert "## Plan de acción mensual" in decision.a_markdown(destino, inf)
