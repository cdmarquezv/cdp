from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.aprendizaje import servicio
from app.db import get_db

router = APIRouter(prefix="/aprendizaje", tags=["aprendizaje"])


@router.get("")
def aprendizaje(db: Session = Depends(get_db)):
    return servicio.resumen(db)
