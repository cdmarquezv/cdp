from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.aprendizaje.servicio import contexto_para_ia
from app.campanas import servicio as campanas
from app.campanas.schemas import CampanaSalida
from app.catalogos import NIVELES, PRODUCTOS
from app.clientes import audiencia
from app.clientes.audiencia import FiltroAudiencia
from app.config import settings
from app.db import get_db
from app.ia import demo, gemini, prompts
from app.ia.schemas import (
    CrearDesdeEstrategia, EntradaChat, EntradaEstrategia, RespuestaChat, RespuestaEstrategia,
)
from app.negocio.router import Perfil, obtener_perfil
from app.tablas import Cliente, Prediccion, ResumenCliente

router = APIRouter(prefix="/ia", tags=["IA generativa"])


def estadisticas_por_nivel(db: Session) -> list[dict]:
    """Agregados por nivel de riesgo. Es exactamente lo que va al prompt: sin datos de ningún cliente."""
    total = audiencia.contar(db, FiltroAudiencia(filtros={"nivel_riesgo": NIVELES})) or 1
    salida = []
    for nivel in NIVELES:
        f = FiltroAudiencia(filtros={"nivel_riesgo": [nivel]})
        n, compra, compras, inactivo = db.execute(audiencia.aplicar(audiencia.consulta_base(
            db, func.count(Cliente.id_cliente), func.avg(ResumenCliente.compra_promedio),
            func.avg(ResumenCliente.nro_compras), func.avg(ResumenCliente.dias_ultima_compra)), f)).one()
        salida.append({
            "nivel": nivel,
            "clientes": n,
            "porcentaje": round(100 * n / total, 1),
            "compra_promedio": round(compra or 0),
            "nro_compras_promedio": round(compras or 0, 1),
            "dias_inactivo_promedio": round(inactivo or 0),
            "top_ciudades": [d["valor"] for d in audiencia.conteo_por(db, f, Cliente.ciudad, 3)],
            "top_segmento_monto": [d["valor"] for d in audiencia.conteo_por(db, f, ResumenCliente.segmento_monto, 2)],
        })
    return salida


@router.get("/estado")
def estado():
    return {"gemini": gemini.disponible(), "modelo": settings.modelo_gemini if gemini.disponible() else None}


@router.get("/segmentos")
def segmentos(db: Session = Depends(get_db)):
    return estadisticas_por_nivel(db)


@router.post("/estrategia", response_model=RespuestaEstrategia)
def estrategia(entrada: EntradaEstrategia, db: Session = Depends(get_db)):
    stats = estadisticas_por_nivel(db)
    if not gemini.disponible():
        return RespuestaEstrategia(fuente="demo", segmentos=demo.estrategia(stats, entrada).segmentos)

    perfil = obtener_perfil(db)
    prompt = prompts.prompt_estrategia(
        nombre_empresa=perfil.nombre_empresa or "la empresa", desc_negocio=perfil.descripcion, segmentos=stats,
        contexto_aprendizaje=contexto_para_ia(db), objetivo=entrada.objetivo, canal=entrada.canal,
        tono=entrada.tono, restricciones=entrada.restricciones,
    )
    return RespuestaEstrategia(fuente="gemini", segmentos=gemini.estrategia(prompt).segmentos)


@router.post("/estrategia/campanas", response_model=list[CampanaSalida])
def crear_campanas(datos: CrearDesdeEstrategia, db: Session = Depends(get_db)):
    """Una campaña activa por nivel. Se salta los nombres que ya existen (no duplica al pulsar dos veces)."""
    creadas = []
    for s in datos.segmentos:
        if datos.niveles and s.nivel not in datos.niveles:
            continue
        nombre = f"CDP · {s.nivel} · {date.today():%d/%m/%Y}"
        if campanas.existe_nombre(db, nombre):
            continue
        c = campanas.crear_para_nivel(
            db, nivel=s.nivel, canal=s.canal, origen="ia", nombre=nombre,
            mensaje=s.copy_sms or s.copy_email, asunto=s.asunto_email, descripcion=s.razon,
            incentivo=s.incentivo, prioridad="Alta" if s.nivel in ("CRÍTICO", "ALTO") else "Normal",
        )
        creadas.append(campanas.salida(db, c))
    return creadas


@router.get("/segmentos/{nivel}/clientes")
def muestra(nivel: str, limite: int = Query(200, ge=1, le=500), db: Session = Depends(get_db)):
    if nivel not in NIVELES:
        raise HTTPException(404, f"Nivel desconocido: {nivel}")
    columnas = [Cliente.id_cliente, Cliente.producto, Cliente.ciudad, ResumenCliente.compra_promedio,
                ResumenCliente.nro_compras, ResumenCliente.dias_ultima_compra, Prediccion.riesgo]
    stmt = audiencia.aplicar(audiencia.consulta_base(db, *columnas), FiltroAudiencia(filtros={"nivel_riesgo": [nivel]}))
    stmt = stmt.order_by(Prediccion.riesgo.desc()).limit(limite)
    return [dict(fila._mapping) for fila in db.execute(stmt)]


@router.post("/chat", response_model=RespuestaChat)
def chat(entrada: EntradaChat, db: Session = Depends(get_db)):
    if not gemini.disponible():
        return RespuestaChat(fuente="demo", texto=demo.chat(entrada.mensajes, estadisticas_por_nivel(db), PRODUCTOS))
    perfil = obtener_perfil(db)
    instruccion = prompts.instruccion_chat(
        nombre_empresa=perfil.nombre_empresa or "la empresa",
        perfil=Perfil.model_validate(perfil).model_dump(),
        contexto_aprendizaje=contexto_para_ia(db),
        productos=PRODUCTOS,
    )
    return RespuestaChat(fuente="gemini", texto=gemini.chat(instruccion, entrada.mensajes))
