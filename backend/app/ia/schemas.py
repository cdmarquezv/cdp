import logging
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.clientes.audiencia import Canal

log = logging.getLogger(__name__)

Nivel = Literal["CRÍTICO", "ALTO", "MEDIO", "BAJO"]


class SegmentoEstrategia(BaseModel):
    nivel: Nivel
    accion: str
    canal: Canal
    timing: str
    incentivo: str
    asunto_email: str
    copy_sms: str
    copy_email: str
    razon: str

    @field_validator("asunto_email")
    @classmethod
    def _asunto(cls, v: str) -> str:
        if len(v) > 50:
            log.warning("asunto_email de %d caracteres; se recorta a 50", len(v))
        return v[:50]

    @field_validator("copy_sms")
    @classmethod
    def _sms(cls, v: str) -> str:
        v = " ".join(v.split())  # sin saltos de línea
        if len(v) > 130:
            log.warning("copy_sms de %d caracteres; se recorta a 130", len(v))
        return v[:130]


class EstrategiaIA(BaseModel):
    segmentos: list[SegmentoEstrategia]


class EntradaEstrategia(BaseModel):
    objetivo: str = Field(min_length=1, max_length=1000)
    canal: str = "SMS"
    tono: str = "Cercano y amigable"
    restricciones: str = ""


class RespuestaEstrategia(EstrategiaIA):
    fuente: Literal["gemini", "demo"]


class CrearDesdeEstrategia(BaseModel):
    segmentos: list[SegmentoEstrategia]
    niveles: list[Nivel] | None = None  # None = todos


class MensajeChat(BaseModel):
    rol: Literal["user", "assistant"]
    texto: str = Field(max_length=4000)


class EntradaChat(BaseModel):
    mensajes: list[MensajeChat] = Field(min_length=1)


class RespuestaChat(BaseModel):
    texto: str
    fuente: Literal["gemini", "demo"]
