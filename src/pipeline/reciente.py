"""Serie reciente (2025 en adelante) desde los reportes mensuales de Monitoreo Hotelero de DataTur.

Cada Excel mensual trae, por centro turístico, los cuartos disponibles y ocupados promedio diario y el %
de ocupación del mes para tres años (p. ej. 2024, 2025 y 2026). De cada archivo se toman todos los años:
  * el año en curso es preliminar; si un reporte posterior trae el mismo mes (como "año anterior"), se usa
    el más reciente porque incorpora revisiones;
  * los valores de 2024 sirven para VALIDAR la consistencia con la base histórica (Base70centros).

Salidas:
  data/silver/datatur_monitoreo_mensual.csv   centro × mes (2024 en adelante) con linaje al ZIP y fila del Excel
  data/gold/serie_ocupacion_destino.csv       serie mensual continua 2016 → mes más reciente (histórico + reciente)
  reports/E4/validacion_monitoreo.json        comparación 2024: Monitoreo vs Base70centros
"""
from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
import zipfile

import numpy as np
import pandas as pd
import pandera.pandas as pa

from . import calidad
from . import config as C

PREFIJO = "datatur_monitoreo_"


def _norm(t: str) -> str:
    t = re.sub(r"/\s*\d+", "", str(t)).split(",")[0]
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", t.lower())


MAPA_CENTROS = {_norm(c): c for c in C.CENTRO_ESTADO}


def capturas() -> list[dict]:
    """Última captura 'nuevo' de cada mes del monitoreo."""
    with C.BITACORA_BRONCE.open(encoding="utf-8", newline="") as f:
        filas = [r for r in csv.DictReader(f) if r["fuente"].startswith(PREFIJO) and r["estado"] == "nuevo"]
    ultimas = {}
    for r in filas:
        ultimas[r["fuente"]] = r
    return sorted(ultimas.values(), key=lambda r: r["fuente"])


def _leer_excel(cap: dict) -> pd.DataFrame:
    anio_pub, mes = map(int, cap["fuente"].removeprefix(PREFIJO).split("_"))
    with zipfile.ZipFile(C.RAIZ / cap["archivo"]) as z:
        nombre = next(n for n in z.namelist() if n.lower().endswith(".xlsx"))
        libro = pd.ExcelFile(io.BytesIO(z.read(nombre)))
        hoja = "ExcelMes" if "ExcelMes" in libro.sheet_names else libro.sheet_names[0]   # ene-2025: "Mes_Enero"
        x = libro.parse(hoja, header=None)
    fila_anios = next(i for i in range(12) if str(x.iloc[i, 2]).strip()[:4].isdigit())
    anios = [int(str(x.iloc[fila_anios, c]).strip()[:4]) for c in (2, 3, 4)]
    registros = []
    for i in range(fila_anios + 1, len(x)):
        centro = MAPA_CENTROS.get(_norm(x.iloc[i, 1])) if pd.notna(x.iloc[i, 1]) else None
        if not centro:
            continue   # totales, subtotales y subzonas (p. ej. Playacar) no son centros de la serie
        for k, anio in enumerate(anios):
            registros.append({
                "centro": centro, "anio": anio, "mes": mes, "periodo": f"{anio}-{mes:02d}",
                "cuartos_disponibles_prom": pd.to_numeric(x.iloc[i, 2 + k], errors="coerce"),
                "cuartos_ocupados_prom": pd.to_numeric(x.iloc[i, 9 + k], errors="coerce"),
                "ocupacion_pct": pd.to_numeric(x.iloc[i, 16 + k], errors="coerce"),
                "anio_publicacion": anio_pub, "es_preliminar": anio == anio_pub,
                "id_bronce": f"{cap['fuente']}:{cap['sha256'][:10]}:{i + 1}",
                "archivo_origen": cap["archivo"], "fila_origen": i + 1,   # fila del Excel (1 = primera)
                "sha256_bronce": cap["sha256"], "fecha_ingesta": cap["fecha_utc"],
            })
    return pd.DataFrame(registros)


def esquema() -> pa.DataFrameSchema:
    return pa.DataFrameSchema(
        {"centro": pa.Column(str, pa.Check.isin(list(C.CENTRO_ESTADO))),
         "anio": pa.Column(int, pa.Check.in_range(2023, 2100)),
         "mes": pa.Column(int, pa.Check.in_range(1, 12)),
         "cuartos_disponibles_prom": pa.Column(float, pa.Check.gt(0, error="sin cuartos disponibles")),
         "cuartos_ocupados_prom": pa.Column(float, pa.Check.ge(0)),
         "ocupacion_pct": pa.Column(float, pa.Check.in_range(0, 100, error="ocupación fuera de 0-100"))},
        checks=[pa.Check(lambda d: d[["cuartos_ocupados_prom", "cuartos_disponibles_prom"]].isna().any(axis=1)
                         | (d.cuartos_ocupados_prom <= d.cuartos_disponibles_prom * 1.001),
                         error="M1: ocupados mayores que disponibles"),
                pa.Check(lambda d: d[["ocupacion_pct", "cuartos_ocupados_prom"]].isna().any(axis=1)
                         | (d.cuartos_disponibles_prom <= 0)
                         | ((d.ocupacion_pct - 100 * d.cuartos_ocupados_prom / d.cuartos_disponibles_prom).abs() < 1),
                         error="M2: % de ocupación inconsistente con cuartos")],
        coerce=True, name="datatur_monitoreo")


def ejecutar(oro_destino: pd.DataFrame) -> dict:
    crudo = pd.concat([_leer_excel(c) for c in capturas()], ignore_index=True)
    ok, q, r = calidad.puerta(crudo, esquema(), "datatur_monitoreo", "M_entrada")
    # para cada centro-mes, el valor del reporte publicado más tarde (incorpora revisiones)
    ok = ok.sort_values(["centro", "periodo", "anio_publicacion"]).drop_duplicates(["centro", "periodo"], keep="last")

    # --- validación 2024: monitoreo vs base histórica
    h24 = oro_destino[oro_destino.anio == 2024][["centro", "periodo", "ocupacion_pct"]]
    v = ok[ok.anio == 2024].merge(h24, on=["centro", "periodo"], suffixes=("_monitoreo", "_base70"))
    v["dif"] = v.ocupacion_pct_monitoreo - v.ocupacion_pct_base70
    validacion = {
        "pares_comparados_2024": int(len(v)),
        "diferencia_media_pts": round(float(v.dif.mean()), 2),
        "diferencia_absoluta_mediana_pts": round(float(v.dif.abs().median()), 2),
        "pct_pares_dentro_de_2pts": round(float(100 * (v.dif.abs() <= 2).mean()), 1),
        "correlacion": round(float(v.ocupacion_pct_monitoreo.corr(v.ocupacion_pct_base70)), 4),
        "mayores_diferencias": v.reindex(v.dif.abs().sort_values(ascending=False).index)
        .head(8)[["centro", "periodo", "ocupacion_pct_monitoreo", "ocupacion_pct_base70", "dif"]]
        .round(2).to_dict("records"),
    }

    # --- serie continua: histórico (hasta dic-2024) + reciente (2025 en adelante)
    hist = oro_destino[["centro", "periodo", "anio", "mes", "ocupacion_pct", "cuartos_disponibles",
                        "cuartos_ocupados", "id_oro"]].assign(fuente="DataTur Base70centros (datos abiertos)")
    hist = hist.rename(columns={"id_oro": "origen"})
    rec = ok[ok.anio >= 2025].copy()
    dias = pd.to_datetime(rec.periodo).dt.days_in_month
    rec = rec.assign(cuartos_disponibles=rec.cuartos_disponibles_prom * dias,
                     cuartos_ocupados=rec.cuartos_ocupados_prom * dias,
                     fuente=np.where(rec.es_preliminar, "DataTur Monitoreo Hotelero (preliminar)",
                                     "DataTur Monitoreo Hotelero (revisado)"),
                     origen=rec.id_bronce)
    cols = ["centro", "periodo", "anio", "mes", "ocupacion_pct", "cuartos_disponibles", "cuartos_ocupados",
            "fuente", "origen"]
    serie = pd.concat([hist[cols], rec[cols]], ignore_index=True).sort_values(["centro", "periodo"])
    serie.insert(0, "id_oro", "serie|" + serie.centro + "|" + serie.periodo)
    resumen = {"archivos": len(capturas()), "registros_leidos": int(len(crudo)), "puerta": r,
               "centros": int(ok.centro.nunique()), "ultimo_periodo": str(ok.periodo.max()),
               "meses_recientes": int(rec.periodo.nunique()), "validacion_2024": validacion}
    return {"plata": ok, "cuarentena": q, "puerta": r, "serie": serie, "recientes": rec, "resumen": resumen}
