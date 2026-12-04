import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from app.aprendizaje.router import router as aprendizaje
from app.campanas.router import router as campanas
from app.clientes.router import router as clientes
from app.config import settings
from app.db import Base, SessionLocal, engine
from app.fuga.router import router as fuga
from app.ia.router import router as ia
from app.modelo.prediccion import modelo_vigente, predictor_de
from app.modelo.router import router as modelo
from app.negocio.router import router as negocio
from app.tablas import Cliente

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("cdp")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        vacia = not db.scalar(select(func.count(Cliente.id_cliente)))
    if vacia and settings.auto_seed:
        from app.seed import sembrar

        sembrar()
    with SessionLocal() as db:
        m = modelo_vigente(db)
        if m:
            predictor_de(m)  # el modelo se carga una vez, no en cada petición
        else:
            log.warning("No hay modelo de fuga. Ejecuta: python -m app.seed")
    yield


app = FastAPI(
    title="CDP",
    description="Inteligencia comercial para prevenir la fuga de clientes. Prototipo con datos sintéticos.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

for r in (clientes, campanas, fuga, ia, negocio, aprendizaje, modelo):
    app.include_router(r, prefix="/api")


@app.get("/api/salud", tags=["sistema"])
def salud():
    return {"estado": "ok"}
