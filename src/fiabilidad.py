"""Métricas de calidad del sistema: fiabilidad, disponibilidad y calidad de datos (ISO/IEC 25012).

Uso:  python -m src.fiabilidad [--actualizar]

  --actualizar  descarga el historial público de corridas de GitHub Actions (API sin token) y lo guarda en
                reports/calidad/actions_corridas.json; sin la opción se usa la copia guardada (reproducible).

Fiabilidad (sobre las corridas programadas y manuales del workflow de captura):
  incidente = una o más corridas fallidas consecutivas; termina con la siguiente corrida exitosa.
  MTTR = tiempo medio desde la primera corrida fallida hasta la siguiente exitosa.
  MTBF = tiempo en operación / número de incidentes.     Disponibilidad A = MTBF / (MTBF + MTTR).
Además: tasa de éxito por corrida y, desde la bitácora de Bronce, la tasa de éxito por fuente.

Calidad de datos de la capa Oro (ISO/IEC 25012): completitud, exactitud (validación cruzada contra la base
histórica), consistencia (reglas de negocio), actualidad (rezago del último dato), credibilidad y trazabilidad.

Salida: reports/calidad/metricas_calidad.json
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

import pandas as pd

from src.pipeline import config as C

CARPETA = C.RAIZ / "reports" / "calidad"
CORRIDAS = CARPETA / "actions_corridas.json"
API = "https://api.github.com/repos/Chonitoo/observatorio-turismo/actions/runs?per_page=100"


def actualizar_corridas() -> list[dict]:
    import requests
    from src.comun import USER_AGENT
    r = requests.get(API, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}, timeout=30)
    r.raise_for_status()
    corridas = [{"numero": x["run_number"], "evento": x["event"], "estado": x["status"], "conclusion": x["conclusion"],
                 "inicio": x["created_at"], "fin": x["updated_at"], "commit": x["head_sha"][:7]}
                for x in r.json()["workflow_runs"]]
    CARPETA.mkdir(parents=True, exist_ok=True)
    CORRIDAS.write_text(json.dumps(sorted(corridas, key=lambda c: c["numero"]), indent=2), encoding="utf-8",
                        newline="\n")
    return corridas


def fiabilidad(corridas: list[dict], hasta: datetime | None = None) -> dict:
    df = pd.DataFrame([c for c in corridas if c["estado"] == "completed"]).sort_values("numero")
    df["inicio"] = pd.to_datetime(df.inicio, utc=True)
    df["fin"] = pd.to_datetime(df.fin, utc=True)
    hasta = pd.Timestamp(hasta or datetime.now(timezone.utc))
    total_h = (hasta - df.inicio.min()).total_seconds() / 3600
    incidentes, abierto = [], None
    for _, r in df.iterrows():
        if r.conclusion != "success" and abierto is None:
            abierto = r.inicio
        elif r.conclusion == "success" and abierto is not None:
            incidentes.append((abierto, r.fin))
            abierto = None
    if abierto is not None:
        incidentes.append((abierto, hasta))
    caida_h = sum((b - a).total_seconds() / 3600 for a, b in incidentes)
    n = len(incidentes)
    mttr = caida_h / n if n else 0.0
    mtbf = (total_h - caida_h) / n if n else total_h
    return {"periodo": [str(df.inicio.min()), str(hasta)], "horas_observadas": round(total_h, 1),
            "corridas": int(len(df)), "exitosas": int((df.conclusion == "success").sum()),
            "tasa_exito_pct": round(100 * (df.conclusion == "success").mean(), 1),
            "incidentes": n, "detalle_incidentes": [{"inicio": str(a), "fin": str(b),
                                                     "minutos": round((b - a).total_seconds() / 60, 1)}
                                                    for a, b in incidentes],
            "mttr_horas": round(mttr, 3), "mtbf_horas": round(mtbf, 1),
            "disponibilidad_pct": round(100 * mtbf / (mtbf + mttr), 3) if n else 100.0,
            "corridas_programadas": int((df.evento == "schedule").sum()),
            "programadas_exitosas_pct": round(100 * (df[df.evento == "schedule"].conclusion == "success").mean(), 1)}


def captura_por_fuente() -> dict:
    b = pd.read_csv(C.BITACORA_BRONCE)
    b["fuente_base"] = b.fuente.str.replace(r"_\d{4}_\d{2}$", "", regex=True)
    out = {}
    for f, g in b.groupby("fuente_base"):
        ok = g.estado.isin(["nuevo", "sin_cambios"])
        out[f] = {"intentos": int(len(g)), "exitosos": int(ok.sum()),
                  "bloqueados": int((g.estado == "bloqueado").sum()), "errores": int((g.estado == "error").sum()),
                  "tasa_exito_pct": round(100 * ok.mean(), 1)}
    return out


def calidad_datos() -> dict:
    o = pd.read_csv(C.ORO / "destino_mes.csv", low_memory=False)
    s = pd.read_csv(C.ORO / "serie_ocupacion_destino.csv")
    claves = ["centro", "periodo", "cuartos_disponibles", "cuartos_ocupados", "llegadas", "turistas_noche",
              "ocupacion_pct", "tipo_cambio", "inflacion_anual_pct"]
    completitud = float(100 * o[claves].notna().to_numpy().mean())
    completitud_serie = float(100 * s.ocupacion_pct.notna().mean())
    ocupados = o.cuartos_ocupados <= o.cuartos_disponibles
    noches = o.turistas_noche >= o.llegadas
    consistencia = float(100 * (ocupados & noches & o.ocupacion_pct.between(0, 100)).mean())
    val = json.loads((C.RAIZ / "reports" / "E4" / "validacion_monitoreo.json").read_text(encoding="utf-8"))
    lin = json.loads((C.RAIZ / "reports" / "E2" / "linaje.json").read_text(encoding="utf-8"))
    ultimo = pd.Period(s.periodo.max(), freq="M")
    rezago = (pd.Timestamp.now().to_period("M") - ultimo).n
    return {
        "completitud_oro_pct": round(completitud, 2), "completitud_serie_reciente_pct": round(completitud_serie, 2),
        "exactitud_pct_dentro_2pts": val["validacion_2024"]["pct_pares_dentro_de_2pts"],
        "exactitud_correlacion": val["validacion_2024"]["correlacion"],
        "consistencia_reglas_pct": round(consistencia, 3),
        "unicidad_llave_pct": round(float(100 * (1 - o.duplicated(["centro", "periodo"]).mean())), 3),
        "actualidad_rezago_meses": int(rezago), "ultimo_periodo": str(ultimo),
        "trazabilidad_pct": round(100 * (lin["ids_oro"] - lin["registros_oro_sin_linaje"]) / lin["ids_oro"], 2),
        "credibilidad": "Fuentes oficiales (SECTUR, Banxico, INEGI); validación cruzada publicada",
    }


def ejecutar(actualizar: bool = False) -> dict:
    corridas = actualizar_corridas() if actualizar or not CORRIDAS.exists() else json.loads(
        CORRIDAS.read_text(encoding="utf-8"))
    fin = max(pd.to_datetime([c["fin"] for c in corridas], utc=True))
    r = {"fiabilidad": fiabilidad(corridas, hasta=fin.to_pydatetime()), "captura_por_fuente": captura_por_fuente(),
         "calidad_datos": calidad_datos()}
    CARPETA.mkdir(parents=True, exist_ok=True)
    (CARPETA / "metricas_calidad.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8",
                                                   newline="\n")
    return r


if __name__ == "__main__":
    print(json.dumps(ejecutar("--actualizar" in sys.argv), ensure_ascii=False, indent=2))
