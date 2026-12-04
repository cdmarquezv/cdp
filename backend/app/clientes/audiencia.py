"""Filtros de audiencia: producto, canal y variables de segmentación.

Una sola consulta base (cliente + resumen + predicción vigente) sirve a Nueva campaña, Clientes, Prevención de fuga y
Generar con IA. Así los conteos coinciden entre pantallas.
"""

from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.orm import Session

from app.catalogos import AMBOS, PRODUCTOS
from app.modelo.prediccion import id_modelo_vigente
from app.tablas import Cliente, Prediccion, ResumenCliente

Canal = Literal["Email", "SMS", "Ambos", "WhatsApp"]


class RangoNumerico(BaseModel):
    min: float
    max: float


class FiltroAudiencia(BaseModel):
    producto: str = "Todos"
    canal: Canal | None = None
    filtros: dict[str, list[str] | RangoNumerico] = Field(default_factory=dict)


# campo -> (etiqueta, columna, tipo)
VARIABLES = {
    "compra_promedio": ("Compra promedio", ResumenCliente.compra_promedio, "numerica"),
    "nro_compras": ("Número de compras", ResumenCliente.nro_compras, "numerica"),
    "dias_ultima_compra": ("Días desde la última compra", ResumenCliente.dias_ultima_compra, "numerica"),
    "recencia_promedio": ("Días promedio entre compras", ResumenCliente.recencia_promedio, "numerica"),
    "edad": ("Edad", ResumenCliente.edad, "numerica"),
    "ciudad": ("Ciudad", Cliente.ciudad, "categorica"),
    "departamento": ("Departamento", Cliente.departamento, "categorica"),
    "marca_favorita": ("Marca favorita", Cliente.marca_favorita, "categorica"),
    "sexo": ("Sexo", Cliente.sexo, "categorica"),
    "mes_mas_compra": ("Mes de más compra", ResumenCliente.mes_mas_compra, "categorica"),
    "tienda_favorita": ("Tienda favorita", ResumenCliente.tienda_favorita, "categorica"),
    "segmento_recencia": ("Segmento de recencia", ResumenCliente.segmento_recencia, "categorica"),
    "segmento_frecuencia": ("Segmento de frecuencia", ResumenCliente.segmento_frecuencia, "categorica"),
    "segmento_monto": ("Segmento de monto", ResumenCliente.segmento_monto, "categorica"),
    "nivel_riesgo": ("Nivel de riesgo de fuga", Prediccion.nivel_riesgo, "categorica"),
}


def consulta_base(db: Session, *columnas) -> Select:
    """SELECT de las columnas pedidas sobre cliente + resumen + predicción del modelo vigente."""
    return (
        select(*columnas)
        .select_from(Cliente)
        .outerjoin(ResumenCliente, ResumenCliente.id_cliente == Cliente.id_cliente)
        .outerjoin(
            Prediccion,
            and_(Prediccion.id_cliente == Cliente.id_cliente, Prediccion.id_modelo == id_modelo_vigente(db)),
        )
    )


def filtro_producto(producto: str):
    """Con un producto entran sus clientes y los que tienen ambos; con "Todos", todos."""
    if producto in PRODUCTOS:
        return Cliente.producto.in_([producto, AMBOS])
    if producto in ("Todos", "", None):
        return None
    if producto == AMBOS:
        return Cliente.producto == AMBOS
    raise HTTPException(422, f"Producto desconocido: {producto}")


def filtro_canal(canal: str | None):
    """Solo entran contactables por el canal. WhatsApp exige celular contactable."""
    match canal:
        case None:
            return None
        case "Email":
            return Cliente.email_contactable.is_(True)
        case "SMS" | "WhatsApp":
            return Cliente.celular_contactable.is_(True)
        case "Ambos":
            return or_(Cliente.email_contactable.is_(True), Cliente.celular_contactable.is_(True))
    raise HTTPException(422, f"Canal desconocido: {canal}")


def aplicar(stmt: Select, f: FiltroAudiencia) -> Select:
    for condicion in (filtro_producto(f.producto), filtro_canal(f.canal)):
        if condicion is not None:
            stmt = stmt.where(condicion)
    for campo, valor in f.filtros.items():
        if campo not in VARIABLES:
            raise HTTPException(422, f"Variable de segmentación desconocida: {campo}")
        columna = VARIABLES[campo][1]
        if isinstance(valor, RangoNumerico):
            stmt = stmt.where(columna.between(valor.min, valor.max))
        elif valor:
            stmt = stmt.where(columna.in_(valor))
    return stmt


def contar(db: Session, f: FiltroAudiencia) -> int:
    return db.scalar(aplicar(consulta_base(db, func.count(Cliente.id_cliente)), f)) or 0


def ids(db: Session, f: FiltroAudiencia) -> list[str]:
    return list(db.scalars(aplicar(consulta_base(db, Cliente.id_cliente), f)))


def conteo_por(db: Session, f: FiltroAudiencia, columna, limite: int | None = None) -> list[dict]:
    stmt = aplicar(consulta_base(db, columna, func.count(Cliente.id_cliente).label("n")), f)
    stmt = stmt.group_by(columna).order_by(func.count(Cliente.id_cliente).desc())
    if limite:
        stmt = stmt.limit(limite)
    return [{"valor": v if v is not None else "Sin dato", "clientes": n} for v, n in db.execute(stmt)]


def vista_previa(db: Session, f: FiltroAudiencia) -> dict:
    total = contar(db, f)
    base = db.scalar(select(func.count(Cliente.id_cliente))) or 1
    return {
        "total": total,
        "porcentaje_base": round(100 * total / base, 2),
        "por_producto": conteo_por(db, f, Cliente.producto),
        "top_ciudades": conteo_por(db, f, Cliente.ciudad, 6),
    }
