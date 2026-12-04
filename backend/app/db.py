from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

_es_sqlite = settings.database_url.startswith("sqlite")

if _es_sqlite:
    # La carpeta de la base tiene que existir antes de conectar.
    from pathlib import Path

    ruta = settings.database_url.removeprefix("sqlite:///")
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if _es_sqlite else {},
)

if _es_sqlite:

    @event.listens_for(engine, "connect")
    def _pragmas(conexion, _):
        # WAL deja leer mientras el reentrenamiento escribe predicciones.
        cursor = conexion.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
