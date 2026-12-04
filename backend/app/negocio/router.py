from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db import get_db
from app.tablas import PerfilNegocio

router = APIRouter(prefix="/negocio", tags=["negocio"])


class Perfil(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    nombre_empresa: str = ""
    sector: str = ""
    descripcion: str = ""
    cliente_tipico: str = ""
    objetivos: str = ""
    canales_preferidos: str = ""


def obtener_perfil(db: Session) -> PerfilNegocio:
    perfil = db.get(PerfilNegocio, 1)
    if not perfil:
        perfil = PerfilNegocio(id=1)
        db.add(perfil)
        db.commit()
    return perfil


@router.get("/perfil", response_model=Perfil)
def leer(db: Session = Depends(get_db)):
    return obtener_perfil(db)


@router.put("/perfil", response_model=Perfil)
def guardar(datos: Perfil, db: Session = Depends(get_db)):
    perfil = obtener_perfil(db)
    for campo, valor in datos.model_dump().items():
        setattr(perfil, campo, valor)
    db.commit()
    return perfil
