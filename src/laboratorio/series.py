"""Series de tiempo de la ocupación hotelera (Análisis Estadístico, unidad 3).

Uso:  python -m src.laboratorio.series [Destino]

Pasos, sobre la ocupación mensual del destino (por defecto Manzanillo):
  1. Caracterización: tendencia, estacionalidad y cambios estructurales (pandemia 2020-2021).
  2. Descomposición aditiva vs. multiplicativa, con la justificación numérica.
  3. Estacionariedad: Dickey-Fuller aumentada en nivel y tras diferenciar.
  4. ACF y PACF; correlación cruzada con el tipo de cambio (Banxico).
  5. Cuatro modelos: suavizamiento exponencial simple, Holt, Holt-Winters y SARIMA (orden por AIC).
  6. Selección con los últimos 12 meses que el modelo no vio: MAE, RMSE y MAPE.
  7. Residuos del ganador: Ljung-Box y varianza estable (prueba ARCH).
  8. Pronóstico a 12 meses con intervalo y una frase para el cliente.

Ventana de modelado: enero 2022 en adelante. La pandemia es un cambio estructural (ver la caracterización): los
modelos de suavizamiento no tienen forma de "apagar" esos meses, así que se entrenan con el régimen actual. El
pronóstico de producción (src/pronostico.py) usa toda la serie con una variable de intervención COVID.

Salidas: reports/estadistica/series_<destino>.json y figuras en docs/laboratorio/img/.
"""
from __future__ import annotations

import json
import sys
import warnings
from itertools import product

import numpy as np
import pandas as pd

from src.pipeline import config as C

INICIO_MODELO = "2022-01"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
PRUEBA = 12
SALIDA = C.RAIZ / "reports" / "estadistica"
IMG = C.RAIZ / "docs" / "laboratorio" / "img"


# ----------------------------------------------------------------------------- datos
def serie(destino: str = "Manzanillo") -> pd.Series:
    """Ocupación mensual (%) con índice mensual continuo; los meses sin dato se interpolan y se reportan."""
    s = pd.read_csv(C.ORO / "serie_ocupacion_destino.csv")
    s = s[s.centro == destino].set_index("periodo").ocupacion_pct
    idx = pd.period_range(s.index.min(), s.index.max(), freq="M")
    y = s.reindex(idx.astype(str))
    y.index = idx
    return y


def tipo_cambio_mensual() -> pd.Series:
    tc = pd.read_csv(C.PLATA / "banxico_tipo_cambio.csv", parse_dates=["fecha"])
    m = tc.groupby(tc.fecha.dt.to_period("M")).tipo_cambio.mean()
    return m


def metricas(real, pred) -> dict:
    real, pred = np.asarray(real, float), np.asarray(pred, float)
    e = real - pred
    return {"mae": round(float(np.abs(e).mean()), 3), "rmse": round(float(np.sqrt((e ** 2).mean())), 3),
            "mape": round(float(100 * np.mean(np.abs(e) / np.abs(real))), 3)}


# ----------------------------------------------------------------------------- análisis
def caracterizar(y: pd.Series) -> dict:
    anual = y.groupby(y.index.year).mean()
    covid = y[y.index.astype(str).isin(C.MESES_COVID)]
    pre = y[(y.index.year >= 2016) & (y.index.year <= 2019)]
    pos = y[y.index >= pd.Period(INICIO_MODELO, freq="M")]
    perfil = pos.groupby(pos.index.month).mean()
    return {
        "periodos": int(len(y)), "inicio": str(y.index.min()), "fin": str(y.index.max()),
        "meses_sin_dato": [str(p) for p in y[y.isna()].index],
        "promedio_anual": {int(k): round(float(v), 2) for k, v in anual.items()},
        "promedio_prepandemia": round(float(pre.mean()), 2), "promedio_pandemia": round(float(covid.mean()), 2),
        "promedio_pospandemia": round(float(pos.mean()), 2),
        "mes_mas_alto": int(perfil.idxmax()), "mes_mas_bajo": int(perfil.idxmin()),
        "amplitud_estacional_pts": round(float(perfil.max() - perfil.min()), 2),
    }


def descomponer(y: pd.Series) -> dict:
    from statsmodels.tsa.seasonal import seasonal_decompose
    z = y[y.index >= pd.Period(INICIO_MODELO, freq="M")].interpolate()
    zt = z.to_timestamp()
    add = seasonal_decompose(zt, model="additive", period=12)
    mul = seasonal_decompose(zt, model="multiplicative", period=12)
    # Criterio: si la amplitud estacional crece con el nivel conviene multiplicativo. Se mide la correlación entre
    # el nivel anual (tendencia) y la amplitud anual de la serie, y qué residuo queda más "blanco" (menor varianza
    # relativa a la serie).
    df = pd.DataFrame({"y": zt, "t": add.trend}).dropna()
    g = df.groupby(df.index.year)
    nivel, amplitud = g.t.mean(), g.y.apply(lambda v: v.max() - v.min())
    corr = float(np.corrcoef(nivel, amplitud)[0, 1]) if len(nivel) > 2 else float("nan")
    res_add = float(np.nanvar(add.resid) / np.nanvar(zt))
    res_mul = float(np.nanvar((mul.resid - 1) * mul.trend) / np.nanvar(zt))
    eleccion = "aditivo" if res_add <= res_mul or not corr > 0.5 else "multiplicativo"
    return {"modelo_elegido": eleccion, "corr_nivel_amplitud": round(corr, 3),
            "var_residual_relativa_aditivo": round(res_add, 4), "var_residual_relativa_multiplicativo": round(res_mul, 4),
            "componente_estacional": {int(m): round(float(v), 2) for m, v in
                                      add.seasonal.groupby(add.seasonal.index.month).mean().items()},
            "_obj": (add, mul)}


def estacionariedad(y: pd.Series) -> dict:
    from statsmodels.tsa.stattools import adfuller, kpss
    z = y.interpolate()
    out = {}
    variantes = {"nivel_completa": z, "nivel_2022": z[z.index >= pd.Period(INICIO_MODELO, freq="M")],
                 "diferencia_estacional_2022": z.diff(12)[z.index >= pd.Period(INICIO_MODELO, freq="M")].dropna(),
                 "diferencia_1_y_12_2022": z.diff(12).diff()[z.index >= pd.Period(INICIO_MODELO, freq="M")].dropna()}
    for k, v in variantes.items():
        adf = adfuller(v.to_numpy(), autolag="AIC")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            kp = kpss(v.to_numpy(), regression="c", nlags="auto")
        out[k] = {"n": int(len(v)), "adf_estadistico": round(float(adf[0]), 3), "adf_p": round(float(adf[1]), 4),
                  "kpss_p": round(float(kp[1]), 4), "estacionaria_adf_5pct": bool(adf[1] < 0.05)}
    return out


def autocorrelacion(y: pd.Series) -> dict:
    from statsmodels.tsa.stattools import acf, pacf, ccf
    z = y.interpolate()
    z22 = z[z.index >= pd.Period(INICIO_MODELO, freq="M")]
    a, p = acf(z22, nlags=24), pacf(z22, nlags=min(20, len(z22) // 2 - 1), method="ywm")
    banda = 1.96 / np.sqrt(len(z22))
    # correlación cruzada con el tipo de cambio: ambas series diferenciadas estacionalmente (quita tendencia y ciclo
    # anual) para no confundir estacionalidad común con relación
    tc = tipo_cambio_mensual()
    comun = pd.concat([z.rename("ocu"), tc.rename("tc")], axis=1, join="inner")
    comun = comun[comun.index >= pd.Period("2016-01", freq="M")]
    comun = comun[~comun.index.astype(str).isin(C.MESES_COVID)]
    d = comun.diff(12).dropna()
    lags = range(0, 13)
    cc = ccf(d.ocu, d.tc, adjusted=False)[: len(lags)]   # corr(ocu_t, tc_{t-k})
    banda_cc = 1.96 / np.sqrt(len(d))
    k_max = int(np.argmax(np.abs(cc)))
    return {"acf": [round(float(x), 3) for x in a], "pacf": [round(float(x), 3) for x in p],
            "banda_95": round(float(banda), 3),
            "acf_rezagos_significativos": [int(i) for i in range(1, len(a)) if abs(a[i]) > banda],
            "pacf_rezagos_significativos": [int(i) for i in range(1, len(p)) if abs(p[i]) > banda],
            "ccf_tipo_cambio": {int(k): round(float(v), 3) for k, v in zip(lags, cc)},
            "ccf_banda_95": round(float(banda_cc), 3), "ccf_rezago_max": k_max,
            "ccf_valor_max": round(float(cc[k_max]), 3), "ccf_significativa": bool(abs(cc[k_max]) > banda_cc),
            "ccf_n": int(len(d))}


def _orden_sarima(ent: pd.Series) -> tuple[tuple, tuple, list]:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    tabla = []
    for p, d, q, P, Q in product(range(3), (0, 1), range(3), range(2), range(2)):
        if p + q + P + Q == 0:
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                r = SARIMAX(ent.to_timestamp(), order=(p, d, q), seasonal_order=(P, 1, Q, 12),
                            enforce_stationarity=False, enforce_invertibility=False).fit(disp=False, maxiter=200)
            tabla.append({"orden": [p, d, q], "estacional": [P, 1, Q, 12], "aic": round(float(r.aic), 2)})
        except Exception:  # noqa: BLE001 - combinaciones que no convergen se omiten
            continue
    tabla.sort(key=lambda r: r["aic"])
    mejor = tabla[0]
    return tuple(mejor["orden"]), tuple(mejor["estacional"]), tabla[:8]


def ajustar(nombre: str, ent: pd.Series, h: int, orden=None):
    """Devuelve (pronóstico, intervalo 95 % o None, resultado statsmodels)."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing, Holt
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    t = ent.to_timestamp()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if nombre == "ses":
            r = SimpleExpSmoothing(t, initialization_method="estimated").fit()
        elif nombre == "holt":
            r = Holt(t, damped_trend=True, initialization_method="estimated").fit()
        elif nombre == "holt_winters":
            r = ExponentialSmoothing(t, trend=None, seasonal="add", seasonal_periods=12,
                                     initialization_method="estimated").fit()
        else:
            o, so = orden
            r = SARIMAX(t, order=o, seasonal_order=so, enforce_stationarity=False,
                        enforce_invertibility=False).fit(disp=False, maxiter=300)
            f = r.get_forecast(h)
            return f.predicted_mean.to_numpy(), f.conf_int(alpha=0.05).to_numpy(), r
    pred = r.forecast(h).to_numpy()
    # intervalo empírico para suavizamiento: ±1.96·σ de los residuos de ajuste, creciendo con √h (paseo aleatorio)
    s = float(np.std(r.resid, ddof=1))
    k = np.sqrt(np.arange(1, h + 1)) if nombre != "holt_winters" else np.ones(h)
    return pred, np.column_stack([pred - 1.96 * s * k, pred + 1.96 * s * k]), r


NOMBRES = {"ses": "Suavizamiento exponencial simple", "holt": "Holt (tendencia amortiguada)",
           "holt_winters": "Holt-Winters aditivo", "sarima": "SARIMA"}


def comparar(y: pd.Series) -> dict:
    z = y.interpolate()
    z = z[z.index >= pd.Period(INICIO_MODELO, freq="M")]
    ent, prueba = z.iloc[:-PRUEBA], z.iloc[-PRUEBA:]
    orden, est, tabla_aic = _orden_sarima(ent)
    res, preds = {}, {}
    for m in NOMBRES:
        p, ic, r = ajustar(m, ent, PRUEBA, (orden, est))
        preds[m] = p
        res[m] = {"modelo": NOMBRES[m], **metricas(prueba, p),
                  "aic": round(float(getattr(r, "aic", np.nan)), 2),
                  "parametros": {k: round(float(v), 4) for k, v in getattr(r, "params", {}).items()
                                 if isinstance(v, (int, float, np.floating))} if m != "sarima" else
                  {"orden": list(orden), "estacional": list(est)}}
    ganador = min(res, key=lambda k: res[k]["mae"])
    ingenuo = z.shift(12).iloc[-PRUEBA:]
    return {"entrenamiento": [str(ent.index.min()), str(ent.index.max())],
            "prueba": [str(prueba.index.min()), str(prueba.index.max())],
            "sarima_orden": list(orden), "sarima_estacional": list(est), "sarima_top_aic": tabla_aic,
            "modelos": res, "ganador": ganador, "referencia_ingenua": metricas(prueba, ingenuo),
            "_series": {"prueba": prueba, "preds": preds}}


def residuos(y: pd.Series, ganador: str, orden) -> dict:
    from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
    z = y.interpolate()
    z = z[z.index >= pd.Period(INICIO_MODELO, freq="M")]
    _, _, r = ajustar(ganador, z, 1, orden)
    e = pd.Series(np.asarray(r.resid)).iloc[13:] if ganador == "sarima" else pd.Series(np.asarray(r.resid))
    lb = acorr_ljungbox(e, lags=[6, 12], return_df=True)
    arch = het_arch(e.to_numpy(), nlags=4)
    mitad = len(e) // 2
    from scipy import stats
    lev = stats.levene(e.iloc[:mitad], e.iloc[mitad:])
    sh = stats.shapiro(e)
    return {"n_residuos": int(len(e)), "media": round(float(e.mean()), 3), "desv_est": round(float(e.std()), 3),
            "ljung_box": {int(k): {"estadistico": round(float(v.lb_stat), 3), "p": round(float(v.lb_pvalue), 4)}
                          for k, v in lb.iterrows()},
            "sin_autocorrelacion": bool((lb.lb_pvalue > 0.05).all()),
            "arch_p": round(float(arch[1]), 4), "levene_mitades_p": round(float(lev.pvalue), 4),
            "varianza_estable": bool(arch[1] > 0.05 and lev.pvalue > 0.05),
            "shapiro_p": round(float(sh.pvalue), 4), "_resid": e}


def pronosticar(y: pd.Series, ganador: str, orden) -> dict:
    z = y.interpolate()
    z = z[z.index >= pd.Period(INICIO_MODELO, freq="M")]
    p, ic, _ = ajustar(ganador, z, 12, orden)
    fut = pd.period_range(z.index.max() + 1, periods=12, freq="M")
    filas = [{"periodo": str(f), "pronostico": round(float(np.clip(v, 0, 100)), 2),
              "li95": round(float(np.clip(a, 0, 100)), 2), "ls95": round(float(np.clip(b, 0, 100)), 2)}
             for f, v, (a, b) in zip(fut, p, ic)]
    prom = float(np.mean(p))
    return {"tabla": filas, "promedio": round(prom, 2),
            "frase_cliente": (f"Para {fut[0].strftime('%b %Y')} a {fut[-1].strftime('%b %Y')} se espera una ocupación "
                              f"promedio de {prom:.0f} %. En 95 de cada 100 escenarios, cada mes caerá dentro de la "
                              "banda sombreada; fuera de ella sería una señal de cambio que conviene revisar.")}


# ----------------------------------------------------------------------------- figuras
def figuras(y: pd.Series, dec: dict, auto: dict, comp: dict, res: dict, pron: dict, destino: str) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
    IMG.mkdir(parents=True, exist_ok=True)
    rutas, tag = [], destino.lower().replace(" ", "_")

    def guardar(fig, nombre):
        r = IMG / f"{nombre}_{tag}.png"
        fig.tight_layout()
        fig.savefig(r, dpi=130)
        plt.close(fig)
        rutas.append(str(r.relative_to(C.RAIZ)).replace("\\", "/"))

    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.plot(y.index.to_timestamp(), y.to_numpy(), color="#13232F", lw=1.6)
    if True:
        ax.axvspan(pd.Period("2020-03", freq="M").to_timestamp(), pd.Period("2021-12", freq="M").to_timestamp(),
                   color="#C4472A", alpha=.10, label="Pandemia (cambio estructural)")
    ax.axvline(pd.Period(INICIO_MODELO, freq="M").to_timestamp(), color="#0E7C86", ls="--", lw=1,
               label="Inicio de la ventana de modelado")
    ax.set_ylabel("% ocupación")
    ax.set_title(f"{destino}: ocupación mensual 2016-{y.index.max().year}", loc="left")
    ax.legend(frameon=False, fontsize=8)
    guardar(fig, "serie")

    add, _ = dec["_obj"]
    fig = add.plot()
    fig.set_size_inches(10, 6)
    fig.suptitle("Descomposición aditiva (2022 →)", x=0.1, ha="left")
    guardar(fig, "descomposicion")

    z = y.interpolate()
    z22 = z[z.index >= pd.Period(INICIO_MODELO, freq="M")]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.2))
    plot_acf(z22, lags=24, ax=axs[0])
    plot_pacf(z22, lags=min(20, len(z22) // 2 - 1), ax=axs[1], method="ywm")
    axs[0].set_title("ACF")
    axs[1].set_title("PACF")
    guardar(fig, "acf_pacf")

    fig, ax = plt.subplots(figsize=(10, 3.6))
    pr = comp["_series"]["prueba"]
    ax.plot(pr.index.to_timestamp(), pr.to_numpy(), color="#13232F", lw=2.4, label="Real (no visto por los modelos)")
    colores = {"ses": "#8A99A6", "holt": "#C98A12", "holt_winters": "#0E7C86", "sarima": "#7A5CC7"}
    for m, p in comp["_series"]["preds"].items():
        ax.plot(pr.index.to_timestamp(), p, lw=1.6, ls="--", color=colores[m],
                label=f"{NOMBRES[m]} · MAE {comp['modelos'][m]['mae']:.2f}")
    ax.set_ylabel("% ocupación")
    ax.set_title("Comparación de los cuatro modelos en los 12 meses de prueba", loc="left")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    guardar(fig, "comparacion")

    e = res["_resid"]
    fig, axs = plt.subplots(1, 2, figsize=(10, 3))
    axs[0].plot(e.to_numpy(), color="#13232F")
    axs[0].axhline(0, color="#8A99A6", lw=1)
    axs[0].set_title("Residuos del modelo ganador")
    plot_acf(e, lags=min(18, len(e) // 2 - 1), ax=axs[1])
    axs[1].set_title("ACF de residuos")
    guardar(fig, "residuos")

    fig, ax = plt.subplots(figsize=(10, 3.4))
    h = z[z.index >= pd.Period("2023-01", freq="M")]
    ax.plot(h.index.to_timestamp(), h.to_numpy(), color="#13232F", lw=1.8, label="Dato oficial")
    tf = pd.PeriodIndex([f["periodo"] for f in pron["tabla"]], freq="M").to_timestamp()
    ax.fill_between(tf, [f["li95"] for f in pron["tabla"]], [f["ls95"] for f in pron["tabla"]], color="#0E7C86",
                    alpha=.18, lw=0, label="Intervalo de predicción 95 %")
    ax.plot(tf, [f["pronostico"] for f in pron["tabla"]], color="#0E7C86", lw=2.2, ls="--", marker="o", ms=3,
            label="Pronóstico")
    ax.set_ylabel("% ocupación")
    ax.set_title("Pronóstico a 12 meses con el modelo ganador", loc="left")
    ax.legend(frameon=False, fontsize=8)
    guardar(fig, "pronostico_lab")
    return rutas


def ejecutar(destino: str = "Manzanillo") -> dict:
    y = serie(destino)
    car = caracterizar(y)
    dec = descomponer(y)
    est = estacionariedad(y)
    auto = autocorrelacion(y)
    comp = comparar(y)
    orden = (tuple(comp["sarima_orden"]), tuple(comp["sarima_estacional"]))
    res = residuos(y, comp["ganador"], orden)
    pron = pronosticar(y, comp["ganador"], orden)
    figs = figuras(y, dec, auto, comp, res, pron, destino)
    limpio = lambda d: {k: v for k, v in d.items() if not k.startswith("_")}  # noqa: E731
    reporte = {"destino": destino, "ventana_modelado_desde": INICIO_MODELO, "caracterizacion": car,
               "descomposicion": limpio(dec), "estacionariedad": est, "autocorrelacion": auto,
               "comparacion": limpio(comp), "residuos": limpio(res), "pronostico": pron, "figuras": figs}
    SALIDA.mkdir(parents=True, exist_ok=True)
    (SALIDA / f"series_{destino.lower().replace(' ', '_')}.json").write_text(
        json.dumps(reporte, ensure_ascii=False, indent=2, default=str), encoding="utf-8", newline="\n")
    return reporte


if __name__ == "__main__":
    r = ejecutar(sys.argv[1] if len(sys.argv) > 1 else "Manzanillo")
    c = r["comparacion"]
    print({m: (v["mae"], v["rmse"], v["mape"]) for m, v in c["modelos"].items()}, "ganador:", c["ganador"])
    print("SARIMA", c["sarima_orden"], c["sarima_estacional"], "| residuos", r["residuos"]["ljung_box"],
          "var estable", r["residuos"]["varianza_estable"])
    print("descomposición:", r["descomposicion"]["modelo_elegido"], "| ADF", {k: v["adf_p"] for k, v in r["estacionariedad"].items()})
    print("CCF tc:", r["autocorrelacion"]["ccf_rezago_max"], r["autocorrelacion"]["ccf_valor_max"], r["autocorrelacion"]["ccf_significativa"])
