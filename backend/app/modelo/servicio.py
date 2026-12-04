"""Entrenar, guardar, calificar la base y publicar una nueva versión del modelo."""

import logging
import pickle
from collections.abc import Callable
from datetime import datetime

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.modelo.entrenamiento import entrenar
from app.modelo.prediccion import calcular_predicciones
from app.tablas import JobEntrenamiento, ModeloVersion

log = logging.getLogger(__name__)


def entrenar_y_publicar(db: Session, umbral_dias: int, avisar: Callable[[str], None] = log.info) -> ModeloVersion:
    artefacto = entrenar(umbral_dias, settings.fecha_corte, settings.semilla_demo, avisar)
    m = artefacto.pop("metricas")

    modelo = ModeloVersion(
        fecha_corte=m["fecha_corte"],
        umbral_dias=m["umbral_dias"],
        c_index_entrenamiento=m["c_index_entrenamiento"],
        c_index_validacion=m["c_index_validacion"],
        n_clientes=m["n_clientes"],
        tasa_fuga=m["tasa_fuga"],
        coeficientes=m["coeficientes"],
        cortes=artefacto["cortes"],
        ruta="",
        vigente=False,
    )
    db.add(modelo)
    db.flush()

    settings.model_dir.mkdir(parents=True, exist_ok=True)
    ruta = settings.model_dir / f"modelo_fuga_v{modelo.id}.pkl"
    with open(ruta, "wb") as f:
        pickle.dump(artefacto, f)
    modelo.ruta = str(ruta)
    db.commit()

    avisar("Calificando a toda la base")
    n = calcular_predicciones(db, modelo, settings.fecha_corte)
    avisar(f"{n:,} predicciones guardadas")

    # Cambio de versión en un solo paso: las pantallas nunca ven una calificación a medias.
    db.execute(update(ModeloVersion).values(vigente=False))
    db.execute(update(ModeloVersion).where(ModeloVersion.id == modelo.id).values(vigente=True))
    db.commit()
    avisar(f"Modelo v{modelo.id} publicado")
    return modelo


def ejecutar_job(id_job: str) -> None:
    """Corre en segundo plano. Usa su propia sesión de base."""
    with SessionLocal() as db:
        job = db.get(JobEntrenamiento, id_job)
        job.estado = "corriendo"
        db.commit()

        def avisar(mensaje: str) -> None:
            log.info(mensaje)
            job.log = (job.log + f"{datetime.now():%H:%M:%S}  {mensaje}\n")[-4000:]
            db.commit()

        try:
            modelo = entrenar_y_publicar(db, job.umbral_dias, avisar)
            job.id_modelo = modelo.id
            job.estado = "terminado"
        except Exception as e:  # el job tiene que quedar en error, no colgado
            log.exception("Falló el reentrenamiento")
            db.rollback()
            job = db.get(JobEntrenamiento, id_job)
            job.log += f"Error: {e}\n"
            job.estado = "error"
        job.fin = datetime.now()
        db.commit()
