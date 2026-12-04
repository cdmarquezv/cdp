"""Predicción: carga el modelo vigente una vez y califica a toda la base."""

import logging
import pickle
import threading
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.catalogos import NIVELES
from app.modelo.entrenamiento import FEATURES, leer_compras, variables_desde_compras
from app.tablas import ModeloVersion, Prediccion

log = logging.getLogger(__name__)


class Predictor:
    def __init__(self, artefacto: dict):
        self.cph = artefacto["cph"]
        self.referencia = artefacto["referencia"]
        self.cortes = artefacto["cortes"]

    @classmethod
    def desde_archivo(cls, ruta: str | Path) -> "Predictor":
        with open(ruta, "rb") as f:
            return cls(pickle.load(f))

    def riesgo(self, variables: pd.DataFrame) -> pd.DataFrame:
        """Índice de riesgo 0-100 y nivel. No depende de qué otros clientes vengan en el lote."""
        log_hazard = np.log(self.cph.predict_partial_hazard(variables[FEATURES]).to_numpy())
        indice = np.interp(log_hazard, self.referencia, np.linspace(0, 100, len(self.referencia)))
        niveles = np.full(len(indice), NIVELES[-1], dtype=object)
        for nivel in reversed(NIVELES[:-1]):  # de MEDIO a CRÍTICO: el más alto que cumple gana
            niveles[indice >= self.cortes[nivel]] = nivel
        return pd.DataFrame({"riesgo": indice.round(2), "nivel_riesgo": niveles}, index=variables.index)


_cache: dict = {"id_modelo": None, "predictor": None}
_lock = threading.Lock()


def modelo_vigente(db: Session) -> ModeloVersion | None:
    return db.scalar(select(ModeloVersion).where(ModeloVersion.vigente.is_(True)))


def id_modelo_vigente(db: Session) -> int | None:
    return db.scalar(select(ModeloVersion.id).where(ModeloVersion.vigente.is_(True)))


def predictor_de(modelo: ModeloVersion) -> Predictor:
    with _lock:
        if _cache["id_modelo"] != modelo.id:
            log.info("Cargando modelo %s desde %s", modelo.id, modelo.ruta)
            _cache["predictor"] = Predictor.desde_archivo(modelo.ruta)
            _cache["id_modelo"] = modelo.id
        return _cache["predictor"]


def calcular_predicciones(db: Session, modelo: ModeloVersion, fecha_corte: date) -> int:
    """Califica a todos los clientes con compras y guarda el resultado con la versión del modelo."""
    variables = variables_desde_compras(leer_compras(fecha_corte), fecha_corte)
    resultado = predictor_de(modelo).riesgo(variables).join(variables[FEATURES])
    resultado = resultado.reset_index()
    resultado["id_modelo"] = modelo.id
    resultado["fecha_corte"] = fecha_corte

    db.execute(delete(Prediccion).where(Prediccion.id_modelo == modelo.id))
    columnas = [c.name for c in Prediccion.__table__.columns]
    db.execute(insert(Prediccion), resultado[columnas].to_dict("records"))
    db.commit()
    return len(resultado)
