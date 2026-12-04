from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.campanas import servicio
from app.campanas.excel import excel_campana
from app.campanas.schemas import CampanaCrear, CampanaSalida, ResultadoEntrada
from app.db import get_db
from app.tablas import Campana

router = APIRouter(prefix="/campanas", tags=["campañas"])


@router.post("", response_model=CampanaSalida, status_code=status.HTTP_201_CREATED)
def crear(datos: CampanaCrear, db: Session = Depends(get_db)):
    return servicio.salida(db, servicio.crear(db, datos))


@router.get("", response_model=list[CampanaSalida])
def listar(estado: str | None = None, producto: str | None = None, canal: str | None = None,
           db: Session = Depends(get_db)):
    stmt = select(Campana).order_by(Campana.id.desc())
    if estado:
        stmt = stmt.where(Campana.estado == estado)
    if producto:
        stmt = stmt.where(Campana.producto == producto)
    if canal:
        stmt = stmt.where(Campana.canal == canal)
    return [servicio.salida(db, c) for c in db.scalars(stmt)]


@router.get("/{id_campana}", response_model=CampanaSalida)
def detalle(id_campana: int, db: Session = Depends(get_db)):
    return servicio.salida(db, servicio.obtener(db, id_campana))


@router.post("/{id_campana}/lanzar", response_model=CampanaSalida)
def lanzar(id_campana: int, db: Session = Depends(get_db)):
    return servicio.salida(db, servicio.lanzar(db, servicio.obtener(db, id_campana)))


@router.post("/{id_campana}/pausar", response_model=CampanaSalida)
def pausar(id_campana: int, db: Session = Depends(get_db)):
    c = servicio.cambiar_estado(db, servicio.obtener(db, id_campana), ("activa",), "pausada")
    return servicio.salida(db, c)


@router.post("/{id_campana}/reanudar", response_model=CampanaSalida)
def reanudar(id_campana: int, db: Session = Depends(get_db)):
    c = servicio.cambiar_estado(db, servicio.obtener(db, id_campana), ("pausada",), "activa")
    return servicio.salida(db, c)


@router.post("/{id_campana}/finalizar", response_model=CampanaSalida)
def finalizar(id_campana: int, db: Session = Depends(get_db)):
    c = servicio.cambiar_estado(db, servicio.obtener(db, id_campana), ("activa", "pausada"), "finalizada")
    return servicio.salida(db, c)


@router.post("/{id_campana}/resultados", response_model=CampanaSalida)
def resultados(id_campana: int, r: ResultadoEntrada, db: Session = Depends(get_db)):
    return servicio.salida(db, servicio.registrar_resultado(db, servicio.obtener(db, id_campana), r))


@router.get("/{id_campana}/excel")
def excel(id_campana: int, db: Session = Depends(get_db)):
    return excel_campana(db, servicio.obtener(db, id_campana))
