"""Configuración de CDP. Todo sale de variables de entorno o de `backend/.env`."""

from datetime import date
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # Base de datos. SQLite para el prototipo; en producción, PostgreSQL (postgresql+psycopg://...).
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'cdp.db').as_posix()}"
    model_dir: Path = BACKEND_DIR / "data" / "modelos"

    # Gemini. Sin clave, la IA responde con contenido de ejemplo para que la demo funcione igual.
    gemini_api_key: str = ""
    modelo_gemini: str = "gemini-2.5-flash"

    cors_origins: list[str] = ["http://localhost:4200"]

    # Modelo de fuga
    fecha_corte: date = date(2026, 11, 30)
    umbral_fuga_dias: int = 270

    # Datos de demostración (sintéticos)
    auto_seed: bool = True
    clientes_demo: int = 6000
    semilla_demo: int = 42


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
