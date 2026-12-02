"""Fuente 5: SECTUR / DataTur — Reporte de Monitoreo Hotelero mensual (2025 en adelante).

Por qué: el archivo abierto de datos.gob.mx (Fuente 1) sólo llega a dic-2024. DataTur publica cada mes un
ZIP público con un Excel de resultados preliminares por centro turístico (cuartos disponibles, ocupados
y % de ocupación del mes, comparado con los dos años anteriores). Con él la serie llega al mes más reciente
y el pronóstico cubre los próximos 12 meses reales.

Página:   https://datatur.sectur.gob.mx/SitePages/hoteleria.aspx   (sección "Reportes del Monitoreo Hotelero")
Archivos: https://datatur.sectur.gob.mx/Documentoscompartidos/monitoreo/AAAA-MES_MM_Publico.zip
robots.txt: datatur.sectur.gob.mx responde 404 (sin restricciones, RFC 9309).

Cada mes es una fuente propia en la bitácora (`datatur_monitoreo_AAAA_MM`) para que la deduplicación por
SHA-256 funcione archivo por archivo. Se vuelven a revisar los últimos 3 meses porque SECTUR revisa cifras
preliminares; los meses más antiguos ya capturados no se vuelven a pedir (menos carga al servidor).
"""
from __future__ import annotations

import csv
import re
from datetime import date

import requests

from src.comun import BITACORA, USER_AGENT, ResultadoCaptura, descargar_crudo

PAGINA = "https://datatur.sectur.gob.mx/SitePages/hoteleria.aspx"
BASE = "https://datatur.sectur.gob.mx/Documentoscompartidos/monitoreo/{anio}-MES_{mes:02d}_Publico.zip"
DESDE = (2025, 1)
REVISAR_ULTIMOS = 3


def fuente(anio: int, mes: int) -> str:
    return f"datatur_monitoreo_{anio}_{mes:02d}"


def meses_publicados() -> list[tuple[int, int]]:
    """Meses con ZIP enlazado en la página de DataTur (desde 2025)."""
    html = requests.get(PAGINA, headers={"User-Agent": USER_AGENT}, timeout=60).text
    meses = {(int(a), int(m)) for a, m in re.findall(r"/(\d{4})-MES_(\d{2})_Publico\.zip", html, re.I)}
    return sorted(x for x in meses if x >= DESDE)


def _ya_capturados() -> set[str]:
    if not BITACORA.exists():
        return set()
    with BITACORA.open(encoding="utf-8", newline="") as f:
        return {r["fuente"] for r in csv.DictReader(f) if r["estado"] in ("nuevo", "sin_cambios")}


def capturar(revisar: bool = True) -> list[ResultadoCaptura]:
    """revisar=False (captura diaria): sólo meses nuevos; True: además vuelve a revisar los últimos meses."""
    try:
        meses = meses_publicados()
    except requests.RequestException:
        meses = []
    hechos = _ya_capturados()
    hoy = date.today()
    resultados = []
    for i, (anio, mes) in enumerate(meses):
        reciente = revisar and i >= len(meses) - REVISAR_ULTIMOS
        if fuente(anio, mes) in hechos and not reciente:
            continue
        resultados.append(descargar_crudo(fuente(anio, mes), BASE.format(anio=anio, mes=mes),
                                          f"{anio}-MES_{mes:02d}_Publico", "zip"))
    return resultados


if __name__ == "__main__":
    for r in capturar():
        print(r.fuente, r.estado, r.http, r.bytes)
