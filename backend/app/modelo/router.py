import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.modelo.prediccion import modelo_vigente
from app.modelo.servicio import ejecutar_job
from app.tablas import JobEntrenamiento

router = APIRouter(prefix="/modelo", tags=["modelo"])


class Reentrenar(BaseModel):
    umbral_dias: int = Field(default_factory=lambda: settings.umbral_fuga_dias, ge=30, le=730)


@router.get("")
def vigente(db: Session = Depends(get_db)):
    m = modelo_vigente(db)
    if not m:
        raise HTTPException(503, "No hay un modelo de fuga entrenado")
    return {
        "id": m.id,
        "entrenado_en": m.entrenado_en,
        "fecha_corte": m.fecha_corte,
        "umbral_dias": m.umbral_dias,
        "c_index_entrenamiento": m.c_index_entrenamiento,
        "c_index_validacion": m.c_index_validacion,
        "n_clientes": m.n_clientes,
        "tasa_fuga": m.tasa_fuga,
        "razones_de_riesgo": m.coeficientes,
        "cortes": m.cortes,
    }


@router.post("/reentrenar", status_code=status.HTTP_202_ACCEPTED)
def reentrenar(tareas: BackgroundTasks, datos: Reentrenar | None = None, db: Session = Depends(get_db)):
    """Lanza el entrenamiento en segundo plano y devuelve el id del job para consultarlo."""
    en_curso = db.scalar(select(JobEntrenamiento).where(JobEntrenamiento.estado.in_(["en_cola", "corriendo"])))
    if en_curso:
        raise HTTPException(409, f"Ya hay un reentrenamiento en curso ({en_curso.id})")
    job = JobEntrenamiento(id=str(uuid.uuid4()), estado="en_cola",
                           umbral_dias=(datos or Reentrenar()).umbral_dias)
    db.add(job)
    db.commit()
    tareas.add_task(ejecutar_job, job.id)
    return {"job_id": job.id}


@router.get("/jobs/{job_id}")
def estado_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(JobEntrenamiento, job_id)
    if not job:
        raise HTTPException(404, "Job no encontrado")
    return {"id": job.id, "estado": job.estado, "umbral_dias": job.umbral_dias, "inicio": job.inicio,
            "fin": job.fin, "log": job.log, "id_modelo": job.id_modelo}
