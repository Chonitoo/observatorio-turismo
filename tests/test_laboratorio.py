"""Pruebas del laboratorio estadístico: métricas, diseños factoriales, alias y estadísticos multivariados."""
import numpy as np
import pandas as pd
import pytest

from src.laboratorio import experimento as X
from src.laboratorio import multivariado as M
from src.laboratorio import series as S


def test_metricas_de_error():
    m = S.metricas([10, 20, 30], [12, 18, 30])
    assert m["mae"] == pytest.approx(4 / 3, abs=1e-3)
    assert m["rmse"] == pytest.approx(np.sqrt(8 / 3), abs=1e-3)
    assert m["mape"] == pytest.approx(100 * (0.2 + 0.1) / 3, abs=1e-3)


def test_matriz_2k_completa_y_fraccionada():
    m4 = X.matriz_2k("ABCD")
    assert m4.shape == (16, 4) and len(m4.drop_duplicates()) == 16
    assert (m4.sum() == 0).all()                       # diseño balanceado
    m41 = X.matriz_2k("ABCD", {"D": "ABC"})
    assert m41.shape == (8, 4)
    assert (m41.D == m41.A * m41.B * m41.C).all()      # generador D = ABC
    assert (m41.prod(axis=1) == 1).all()               # relación definitoria I = ABCD
    # ortogonalidad de las columnas principales
    assert (m41.T @ m41 == 8 * np.eye(4)).all().all()


def test_alias_resolucion_iv():
    a = X.alias_2_4_1()
    assert a["resolucion"] == "IV"
    assert a["alias"]["A"] == "BCD" and a["alias"]["AB"] == "CD" and a["alias"]["AD"] == "BC"


def test_permutacion_detecta_efecto_y_no_lo_inventa():
    rng = np.random.default_rng(0)
    n = 24
    base = pd.DataFrame({"formato": np.tile(["csv", "parquet"], n // 2), "bloque": np.repeat([1, 2, 3], n // 3)})
    con_efecto = base.assign(log_tiempo=np.where(base.formato == "parquet", 0.0, 2.0) + rng.normal(0, .1, n))
    sin_efecto = base.assign(log_tiempo=rng.normal(0, 1, n))
    assert X.permutacion(con_efecto, "formato", n=500) < 0.01
    assert X.permutacion(sin_efecto, "formato", n=500) > 0.05


def test_mardia_normal_vs_no_normal():
    rng = np.random.default_rng(1)
    normal = rng.multivariate_normal(np.zeros(3), np.eye(3), 400)
    sesgada = rng.exponential(1, (400, 3)) ** 2
    assert M.mardia(normal)["normal_multivariada"]
    assert not M.mardia(sesgada)["normal_multivariada"]


def test_mahalanobis_promedio_igual_a_p():
    rng = np.random.default_rng(2)
    Xm = rng.normal(size=(500, 4))
    d2 = M.mahalanobis2(Xm)
    assert d2.mean() == pytest.approx(4 * (499 / 500), rel=0.02)   # E[D²] = p con la covarianza muestral
