from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.campanas.schemas import CampanaCrear, CampanaSalida, ResultadoEntrada, ResultadoSalida
from app.clientes import audiencia
from app.clientes.audiencia import FiltroAudiencia
from app.tablas import Campana, CampanaDestinatario, ResultadoCampana


def filtro_de(c: Campana) -> FiltroAudiencia:
    return FiltroAudiencia(producto=c.producto, canal=c.canal, filtros=c.filtros or {})


def salida(db: Session, c: Campana) -> CampanaSalida:
    r = db.get(ResultadoCampana, c.id)
    s = CampanaSalida.model_validate(c)
    s.resultado = ResultadoSalida.model_validate(r) if r else None
    return s


def obtener(db: Session, id_campana: int) -> Campana:
    c = db.get(Campana, id_campana)
    if not c:
        raise HTTPException(404, "Campaña no encontrada")
    return c


def crear(db: Session, datos: CampanaCrear) -> Campana:
    c = Campana(**datos.model_dump(exclude={"estado"}), estado="borrador")  # rangos quedan como {min, max}
    c.alcance = audiencia.contar(db, filtro_de(c))
    db.add(c)
    db.flush()
    if datos.estado == "activa":
        lanzar(db, c)
    db.commit()
    return c


def lanzar(db: Session, c: Campana) -> Campana:
    """No envía nada: marca la campaña activa y guarda la foto de los destinatarios para medir después."""
    if c.estado != "borrador":
        raise HTTPException(409, f"Solo se lanza una campaña en borrador (está {c.estado})")
    destinatarios = audiencia.ids(db, filtro_de(c))
    db.execute(delete(CampanaDestinatario).where(CampanaDestinatario.id_campana == c.id))
    if destinatarios:
        db.execute(insert(CampanaDestinatario), [{"id_campana": c.id, "id_cliente": i} for i in destinatarios])
    c.alcance = c.enviados = len(destinatarios)
    c.estado = "activa"
    c.lanzado_en = datetime.now()
    db.commit()
    return c


def cambiar_estado(db: Session, c: Campana, desde: tuple[str, ...], hacia: str) -> Campana:
    if c.estado not in desde:
        raise HTTPException(409, f"La campaña está {c.estado}; se esperaba {' o '.join(desde)}")
    c.estado = hacia
    db.commit()
    return c


def registrar_resultado(db: Session, c: Campana, r: ResultadoEntrada) -> Campana:
    """Un resultado por campaña: registrar otra vez reemplaza el anterior, no suma."""
    if c.enviados == 0:
        raise HTTPException(409, "La campaña no se ha lanzado")
    actual = db.get(ResultadoCampana, c.id) or ResultadoCampana(id_campana=c.id)
    actual.tasa_apertura, actual.tasa_conversion, actual.notas = r.tasa_apertura, r.tasa_conversion, r.notas
    actual.registrado_en = datetime.now()
    db.add(actual)
    c.abiertos = round(c.enviados * r.tasa_apertura / 100)
    c.conversiones = round(c.enviados * r.tasa_conversion / 100)
    db.commit()
    return c


def crear_para_nivel(
    db: Session, *, nivel: str, canal: str, origen: str, nombre: str, mensaje: str, asunto: str = "",
    descripcion: str = "", incentivo: str = "Ninguno", prioridad: str = "Normal", dias: int = 15,
) -> Campana:
    """Campaña activa sobre todos los clientes de un nivel de riesgo (Prevención de fuga y Generar con IA)."""
    hoy = date.today()
    return crear(db, CampanaCrear(
        nombre=nombre, producto="Todos", canal=canal, descripcion=descripcion, fecha_inicio=hoy,
        fecha_fin=hoy + timedelta(days=dias), filtros={"nivel_riesgo": [nivel]},
        variables_elegidas=["Nivel de riesgo de fuga"], mensaje=mensaje, asunto=asunto, prioridad=prioridad,
        incentivo=incentivo, estado="activa", origen=origen,
    ))


def existe_nombre(db: Session, nombre: str) -> bool:
    return db.scalar(select(Campana.id).where(Campana.nombre == nombre)) is not None
