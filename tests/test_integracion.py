"""Pruebas de integración: corren el pipeline real de punta a punta sobre la capa Bronce del repositorio.

Son deterministas (mismos archivos de entrada → mismas salidas), así que regenerar las capas no cambia el
repositorio. Verifican lo que promete el observatorio: puertas de calidad, linaje íntegro, pronóstico válido,
perfiles multivariados y dataset publicable.
"""
import json

import pandas as pd
import pytest

from src.pipeline import config as C


@pytest.fixture(scope="module")
def corrida():
    from src.pipeline import ejecutar
    assert ejecutar.main() == 0


def test_pipeline_puebla_plata_y_oro_con_puertas(corrida):
    cal = json.loads((C.RAIZ / "reports" / "E1" / "calidad.json").read_text(encoding="utf-8"))
    etapas = {p["etapa"] for p in cal["puertas"]}
    assert {"1_entrada", "2_plata", "3_oro", "G1_entrada", "G2_plata", "M_entrada"} <= etapas
    for p in cal["puertas"]:
        assert p["registros_validos"] + p["registros_cuarentena"] == p["registros_entrada"]
    oro = pd.read_csv(C.ORO / "destino_mes.csv", low_memory=False)
    assert oro.ocupacion_pct.between(0, 100).all()
    assert not oro.duplicated(["centro", "periodo"]).any()


def test_linaje_integro_tras_la_corrida(corrida):
    from src.pipeline import linaje
    v = linaje.verificar()
    assert v["integro"], v["problemas"][:3]
    r = linaje.rastrear("Manzanillo|2024-07", limite=2)
    assert not r.empty and r["registro_crudo"].notna().all()


def test_serie_reciente_continua_y_validada(corrida):
    s = pd.read_csv(C.ORO / "serie_ocupacion_destino.csv")
    assert s.periodo.min() == "2016-01" and s.periodo.max() >= "2026-01"
    val = json.loads((C.RAIZ / "reports" / "E4" / "validacion_monitoreo.json").read_text(encoding="utf-8"))
    assert val["validacion_2024"]["pct_pares_dentro_de_2pts"] > 90


def test_pronostico_y_multivariado_de_punta_a_punta(corrida):
    from src import pronostico
    from src.laboratorio import multivariado
    r = pronostico.pronosticar()
    assert r["destinos"] >= 60 and r["mae_mediano_publicado_pts"] <= r["mae_mediano_ingenuo_pts"]
    m = multivariado.ejecutar()
    assert m["unidades"] >= 60 and m["pca"]["acumulada"][1] > 0.5
    assert m["pillai_permutacion_p"] < 0.05


def test_dataset_publicable(corrida):
    from src import publicar
    r = publicar.publicar()
    assert len(r["filas"]) >= 7
    from frictionless import validate
    assert validate(str(C.RAIZ / "dataset" / "datapackage.json")).valid
