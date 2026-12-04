from datetime import date

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campanas import servicio as campanas
from app.campanas.schemas import CampanaSalida
from app.catalogos import NIVELES, RECOMENDACIONES
from app.db import get_db
from app.modelo.prediccion import modelo_vigente
from app.tablas import Prediccion

router = APIRouter(prefix="/fuga", tags=["prevención de fuga"])


def _conteo_por_nivel(db: Session, id_modelo: int) -> dict[str, int]:
    niveles = db.scalars(select(Prediccion.nivel_riesgo).where(Prediccion.id_modelo == id_modelo)).all()
    return {n: niveles.count(n) for n in NIVELES}


@router.get("/resumen")
def resumen(db: Session = Depends(get_db)):
    modelo = modelo_vigente(db)
    if not modelo:
        raise HTTPException(503, "No hay un modelo de fuga entrenado")
    riesgos = np.array(db.scalars(select(Prediccion.riesgo).where(Prediccion.id_modelo == modelo.id)).all())
    conteo = _conteo_por_nivel(db, modelo.id)
    total = int(len(riesgos))
    return {
        "analizados": total,
        "en_riesgo": conteo["CRÍTICO"] + conteo["ALTO"],
        "riesgo_promedio": round(float(riesgos.mean()), 1) if total else 0,
        "riesgo_p75": round(float(np.percentile(riesgos, 75)), 1) if total else 0,
        "distribucion": [{"nivel": n, "clientes": conteo[n], "porcentaje": round(100 * conteo[n] / total, 1)}
                         for n in NIVELES],
        "umbral_dias": modelo.umbral_dias,
        "id_modelo": modelo.id,
        "fecha_corte": modelo.fecha_corte,
    }


@router.get("/recomendaciones")
def recomendaciones(db: Session = Depends(get_db)):
    modelo = modelo_vigente(db)
    conteo = _conteo_por_nivel(db, modelo.id) if modelo else {}
    return [{"nivel": n, "clientes": conteo.get(n, 0), **RECOMENDACIONES[n]} for n in NIVELES]


@router.post("/recomendaciones/{nivel}/campana", response_model=CampanaSalida, status_code=status.HTTP_201_CREATED)
def crear_campana(nivel: str, db: Session = Depends(get_db)):
    if nivel not in RECOMENDACIONES:
        raise HTTPException(404, f"Nivel desconocido: {nivel}")
    rec = RECOMENDACIONES[nivel]
    c = campanas.crear_para_nivel(
        db, nivel=nivel, canal=rec["canal"], origen="fuga",
        nombre=f"Prevención de fuga · {nivel} · {date.today():%d/%m/%Y}",
        mensaje=rec["mensaje"], descripcion=rec["accion"], incentivo=rec["incentivo"], prioridad=rec["prioridad"],
    )
    return campanas.salida(db, c)
