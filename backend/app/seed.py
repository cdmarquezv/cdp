"""Crea la base de demostración desde cero: clientes y compras sintéticos, modelo, perfil y campañas de ejemplo.

Uso:  python -m app.seed            (borra y vuelve a crear todo)
"""

import logging
from datetime import date, datetime

from sqlalchemy import insert
from sqlalchemy.orm import Session

from app.campanas import servicio as campanas
from app.campanas.schemas import CampanaCrear, ResultadoEntrada
from app.catalogos import PERFIL_DEMO, PRODUCTOS
from app.config import settings
from app.datos import demo, resumen
from app.db import Base, SessionLocal, engine
from app.modelo.servicio import entrenar_y_publicar
from app.tablas import Cliente, Compra, PerfilNegocio

log = logging.getLogger(__name__)

# Campañas pasadas, ya medidas, para que Aprendizaje y Asistente tengan historia que mostrar.
CAMPANAS_DEMO = [
    # nombre, producto, canal, incentivo, filtros, inicio, apertura %, conversión %
    ("Regreso a clases", PRODUCTOS[0], "Email", "10% de descuento", {"segmento_monto": ["MEDIO", "ALTO"]},
     date(2026, 6, 2), 31.0, 5.2),
    ("Mitad de año · inactivos", "Todos", "SMS", "10% de descuento", {"segmento_recencia": ["BAJO"]},
     date(2026, 6, 20), 0.0, 3.1),
    ("Puntos dobles julio", PRODUCTOS[0], "Email", "Puntos dobles", {"segmento_frecuencia": ["ALTO"]},
     date(2026, 7, 8), 42.5, 9.4),
    ("Crédito preaprobado", PRODUCTOS[1], "WhatsApp", "Regalo con la compra", {"segmento_monto": ["ALTO"]},
     date(2026, 8, 1), 64.0, 8.7),
    ("Amor y amistad", "Todos", "Ambos", "Envío gratis", {"sexo": ["F"], "edad": {"min": 25, "max": 45}},
     date(2026, 9, 5), 28.0, 4.6),
    ("Reactivación Bogotá", "Todos", "SMS", "Puntos dobles", {"ciudad": ["Bogotá"], "segmento_recencia": ["BAJO"]},
     date(2026, 10, 1), 0.0, 2.4),
    ("Temporada de fin de año · VIP", PRODUCTOS[0], "WhatsApp", "10% de descuento",
     {"segmento_monto": ["ALTO"], "segmento_frecuencia": ["ALTO"]}, date(2026, 11, 3), 71.0, 12.3),
]


def _insertar(db: Session, tabla, df) -> None:
    registros = df.to_dict("records")
    for i in range(0, len(registros), 5000):
        db.execute(insert(tabla), registros[i:i + 5000])
    db.commit()


def _campanas_demo(db: Session) -> None:
    for nombre, producto, canal, incentivo, filtros, inicio, apertura, conversion in CAMPANAS_DEMO:
        c = campanas.crear(db, CampanaCrear(
            nombre=nombre, producto=producto, canal=canal, incentivo=incentivo, filtros=filtros,
            fecha_inicio=inicio, fecha_fin=date(inicio.year, inicio.month, 28), estado="activa",
            variables_elegidas=list(filtros), descripcion="Campaña de ejemplo de la demo",
            mensaje=f"Mensaje de ejemplo para la campaña {nombre}.", asunto=nombre,
        ))
        c.lanzado_en = datetime.combine(inicio, datetime.min.time())
        campanas.registrar_resultado(db, c, ResultadoEntrada(
            tasa_apertura=apertura, tasa_conversion=conversion, notas="Resultado de ejemplo"))
        c.estado = "finalizada"
        db.commit()


def sembrar(n_clientes: int | None = None) -> None:
    n = n_clientes or settings.clientes_demo
    log.info("Creando la base de demostración con %s clientes sintéticos", f"{n:,}")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    clientes, compras = demo.generar(n, settings.fecha_corte, settings.semilla_demo)
    with SessionLocal() as db:
        _insertar(db, Cliente, clientes)
        _insertar(db, Compra, compras)
        log.info("%s compras cargadas", f"{len(compras):,}")
        resumen.recalcular(db, settings.fecha_corte)
        entrenar_y_publicar(db, settings.umbral_fuga_dias)
        db.add(PerfilNegocio(id=1, **PERFIL_DEMO))
        db.commit()
        _campanas_demo(db)
    log.info("Base de demostración lista")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    sembrar()
