"""Entrenamiento del modelo de riesgo de fuga (CoxPH, lifelines).

Diseño heredado del prototipo, con dos ajustes:
- las variables se calculan siempre desde las compras, igual al entrenar y al predecir;
- el C-index se reporta también sobre un 20 % de clientes que el modelo no vio.

El diseño de la duración (dos relojes distintos según haya o no fuga) está pendiente de revisión con analítica.
"""

import logging
from collections.abc import Callable
from datetime import date

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.utils import concordance_index

from app.catalogos import NIVELES, PORCENTAJE_POR_NIVEL
from app.db import engine

log = logging.getLogger(__name__)

FEATURES = ["frecuencia", "ticket_promedio", "gasto_total_log", "meses_activo", "frecuencia_mensual"]
DIAS_POR_MES = 30.44


def leer_compras(fecha_corte: date) -> pd.DataFrame:
    compras = pd.read_sql(
        "SELECT id_cliente, fecha, valor FROM compras WHERE valor > 0", engine, parse_dates=["fecha"]
    )
    return compras[compras["fecha"] <= pd.Timestamp(fecha_corte)]


def variables_desde_compras(compras: pd.DataFrame, fecha_corte: date) -> pd.DataFrame:
    """Las 5 variables del modelo y la recencia, una fila por cliente."""
    g = compras.groupby("id_cliente")
    primera, ultima = g["fecha"].min(), g["fecha"].max()
    v = pd.DataFrame(
        {
            "frecuencia": g["fecha"].nunique().astype(float),
            "ticket_promedio": g["valor"].mean(),
            "gasto_total_log": np.log10(g["valor"].sum() + 1),
            "meses_activo": (ultima - primera).dt.days / DIAS_POR_MES,
        }
    )
    meses = v["meses_activo"]
    v["frecuencia_mensual"] = np.where(meses > 0, v["frecuencia"] / meses.replace(0, np.nan), v["frecuencia"])
    v["recencia_dias"] = (pd.Timestamp(fecha_corte) - ultima).dt.days
    return v


def cortes_por_nivel() -> dict[str, float]:
    """Índice de riesgo mínimo (0-100) para entrar a cada nivel, según el reparto configurado."""
    cortes, acumulado = {}, 100.0
    for nivel in NIVELES:
        acumulado -= PORCENTAJE_POR_NIVEL[nivel]
        cortes[nivel] = max(round(acumulado, 4), 0.0)
    return cortes


def entrenar(umbral_dias: int, fecha_corte: date, semilla: int = 42,
             avisar: Callable[[str], None] = log.info) -> dict:
    """Entrena y devuelve el artefacto del modelo junto con sus métricas."""
    avisar(f"Leyendo compras hasta {fecha_corte}")
    datos = variables_desde_compras(leer_compras(fecha_corte), fecha_corte)
    avisar(f"{len(datos):,} clientes con compras")

    # La recencia define el evento. No entra como variable: el modelo aprendería la tautología.
    datos["evento"] = (datos["recencia_dias"] > umbral_dias).astype(int)
    datos["duracion"] = np.where(
        datos["evento"] == 1, datos["meses_activo"], datos["recencia_dias"] / DIAS_POR_MES
    ).clip(min=0.1)
    tasa_fuga = float(datos["evento"].mean())
    avisar(f"Umbral de fuga: {umbral_dias} días. Tasa de fuga: {tasa_fuga:.1%}")
    if tasa_fuga < 0.05:
        avisar("Aviso: tasa de fuga menor que 5 %. Considera bajar el umbral.")
    elif tasa_fuga > 0.5:
        avisar("Aviso: tasa de fuga mayor que 50 %. Considera subir el umbral.")

    rng = np.random.default_rng(semilla)
    es_validacion = rng.random(len(datos)) < 0.2
    entreno, validacion = datos[~es_validacion], datos[es_validacion]

    avisar("Entrenando CoxPH")
    cph = CoxPHFitter(penalizer=0.1)
    cph.fit(entreno[FEATURES + ["duracion", "evento"]], duration_col="duracion", event_col="evento")

    def c_index(df: pd.DataFrame) -> float:
        return float(concordance_index(df["duracion"], -cph.predict_partial_hazard(df[FEATURES]), df["evento"]))

    c_entreno, c_valid = c_index(entreno), c_index(validacion)
    avisar(f"C-index: entrenamiento {c_entreno:.3f}, validación {c_valid:.3f}")

    # Referencia para el índice de riesgo: percentiles del log-hazard de toda la base en la fecha de corte.
    log_hazard = np.log(cph.predict_partial_hazard(datos[FEATURES]).to_numpy())
    referencia = np.quantile(log_hazard, np.linspace(0, 1, 1001))

    return {
        "cph": cph,
        "features": FEATURES,
        "referencia": referencia,
        "cortes": cortes_por_nivel(),
        "feature_stats": datos[FEATURES].describe().to_dict(),
        "metricas": {
            "umbral_dias": umbral_dias,
            "fecha_corte": fecha_corte,
            "c_index_entrenamiento": round(c_entreno, 4),
            "c_index_validacion": round(c_valid, 4),
            "n_clientes": int(len(datos)),
            "tasa_fuga": round(tasa_fuga, 4),
            "coeficientes": {f: round(float(np.exp(c)), 4) for f, c in cph.params_.items()},
        },
    }
