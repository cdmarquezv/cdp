from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalogos import AMBOS, NIVELES, PRODUCTOS
from app.clientes import audiencia
from app.clientes.audiencia import VARIABLES, FiltroAudiencia
from app.clientes.excel import excel_clientes
from app.db import get_db
from app.tablas import Campana, Cliente, Prediccion, ResumenCliente

router = APIRouter(tags=["clientes"])


@router.get("/resumen")
def resumen(db: Session = Depends(get_db)):
    """Dashboard: clientes por producto, campañas activas y top 10 ciudades."""
    por_producto = dict(db.execute(select(Cliente.producto, func.count()).group_by(Cliente.producto)).all())
    todos = FiltroAudiencia()
    return {
        "total_clientes": sum(por_producto.values()),
        "por_producto": [{"producto": p, "clientes": por_producto.get(p, 0)} for p in [*PRODUCTOS, AMBOS]],
        "campanas": db.scalar(select(func.count(Campana.id))) or 0,
        "campanas_activas": db.scalar(select(func.count(Campana.id)).where(Campana.estado == "activa")) or 0,
        "top_ciudades": audiencia.conteo_por(db, todos, Cliente.ciudad, 10),
    }


@router.get("/catalogos")
def catalogos():
    from app import catalogos as c

    return {
        "productos": c.PRODUCTOS,
        "canales": c.CANALES,
        "incentivos": c.INCENTIVOS,
        "prioridades": c.PRIORIDADES,
        "niveles": c.NIVELES,
        "estados": c.ESTADOS_CAMPANA,
    }


@router.get("/segmentacion/variables")
def variables(producto: str = "Todos", db: Session = Depends(get_db)):
    """Variables de segmentación con su rango o sus opciones, dentro de los clientes del producto."""
    f = FiltroAudiencia(producto=producto)
    salida = []
    for campo, (etiqueta, columna, tipo) in VARIABLES.items():
        if tipo == "numerica":
            minimo, maximo = db.execute(audiencia.aplicar(
                audiencia.consulta_base(db, func.min(columna), func.max(columna)), f)).one()
            salida.append({"campo": campo, "etiqueta": etiqueta, "tipo": tipo,
                           "min": float(minimo or 0), "max": float(maximo or 0)})
        else:
            stmt = audiencia.aplicar(audiencia.consulta_base(db, columna).distinct(), f).where(columna.is_not(None))
            opciones = sorted(db.scalars(stmt))
            if campo == "nivel_riesgo":
                opciones = [n for n in NIVELES if n in opciones]
            salida.append({"campo": campo, "etiqueta": etiqueta, "tipo": tipo, "opciones": opciones})
    return salida


@router.post("/audiencia/vista-previa")
def vista_previa(f: FiltroAudiencia, db: Session = Depends(get_db)):
    return audiencia.vista_previa(db, f)


@router.post("/audiencia/exportar")
def exportar_audiencia(f: FiltroAudiencia, db: Session = Depends(get_db)):
    return excel_clientes(db, f, "segmento.xlsx", orden=Cliente.id_cliente)


ORDENES = {
    "riesgo_desc": Prediccion.riesgo.desc(),
    "riesgo_asc": Prediccion.riesgo.asc(),
    "compra_desc": ResumenCliente.compra_promedio.desc(),
    "inactividad_desc": ResumenCliente.dias_ultima_compra.desc(),
}


def _filtro_clientes(producto: str, ciudad: list[str], segmento_monto: list[str], nivel_riesgo: list[str]):
    filtros = {}
    if ciudad:
        filtros["ciudad"] = ciudad
    if segmento_monto:
        filtros["segmento_monto"] = segmento_monto
    if nivel_riesgo:
        filtros["nivel_riesgo"] = nivel_riesgo
    return FiltroAudiencia(producto=producto, filtros=filtros)


@router.get("/clientes")
def listar_clientes(
    producto: str = "Todos",
    ciudad: list[str] = Query(default=[]),
    segmento_monto: list[str] = Query(default=[]),
    nivel_riesgo: list[str] = Query(default=[]),
    orden: Literal["riesgo_desc", "riesgo_asc", "compra_desc", "inactividad_desc"] = "riesgo_desc",
    pagina: int = Query(1, ge=1),
    tamano: int = Query(25, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Página de clientes con su riesgo. Sin datos de contacto."""
    f = _filtro_clientes(producto, ciudad, segmento_monto, nivel_riesgo)
    columnas = [Cliente.id_cliente, Cliente.producto, Cliente.ciudad, ResumenCliente.segmento_monto,
                ResumenCliente.nro_compras, ResumenCliente.compra_promedio, ResumenCliente.dias_ultima_compra,
                Prediccion.riesgo, Prediccion.nivel_riesgo]
    stmt = audiencia.aplicar(audiencia.consulta_base(db, *columnas), f)
    stmt = stmt.order_by(ORDENES[orden], Cliente.id_cliente).offset((pagina - 1) * tamano).limit(tamano)
    items = [dict(fila._mapping) for fila in db.execute(stmt)]

    # Conteo por nivel con los demás filtros, para las tarjetas.
    sin_nivel = _filtro_clientes(producto, ciudad, segmento_monto, [])
    por_nivel = {d["valor"]: d["clientes"] for d in audiencia.conteo_por(db, sin_nivel, Prediccion.nivel_riesgo)}
    return {
        "total": audiencia.contar(db, f),
        "pagina": pagina,
        "tamano": tamano,
        "items": items,
        "por_nivel": [{"nivel": n, "clientes": por_nivel.get(n, 0)} for n in NIVELES],
    }


@router.get("/clientes/exportar")
def exportar_clientes(
    producto: str = "Todos",
    ciudad: list[str] = Query(default=[]),
    segmento_monto: list[str] = Query(default=[]),
    nivel_riesgo: list[str] = Query(default=[]),
    orden: Literal["riesgo_desc", "riesgo_asc", "compra_desc", "inactividad_desc"] = "riesgo_desc",
    db: Session = Depends(get_db),
):
    f = _filtro_clientes(producto, ciudad, segmento_monto, nivel_riesgo)
    return excel_clientes(db, f, "clientes.xlsx", orden=ORDENES[orden])
