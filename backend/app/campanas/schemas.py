from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.clientes.audiencia import Canal, RangoNumerico

Prioridad = Literal["Normal", "Alta", "Urgente"]
Origen = Literal["manual", "fuga", "ia"]


class CampanaCrear(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    producto: str = "Todos"
    canal: Canal
    descripcion: str = ""
    fecha_inicio: date
    fecha_fin: date
    filtros: dict[str, list[str] | RangoNumerico] = Field(default_factory=dict)
    variables_elegidas: list[str] = Field(default_factory=list)
    mensaje: str = ""
    asunto: str = ""
    prioridad: Prioridad = "Normal"
    incentivo: str = "Ninguno"
    estado: Literal["borrador", "activa"] = "borrador"
    origen: Origen = "manual"

    @model_validator(mode="after")
    def _fechas(self):
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha de fin no puede ser anterior a la de inicio")
        return self


class ResultadoEntrada(BaseModel):
    tasa_apertura: float = Field(ge=0, le=100, description="% de destinatarios que abrió")
    tasa_conversion: float = Field(ge=0, le=100, description="% de destinatarios que compró")
    notas: str = ""


class ResultadoSalida(ResultadoEntrada):
    model_config = ConfigDict(from_attributes=True)
    registrado_en: datetime


class CampanaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    producto: str
    estado: str
    canal: str
    alcance: int
    enviados: int
    abiertos: int
    conversiones: int
    fecha_inicio: date
    fecha_fin: date
    filtros: dict
    variables_elegidas: list
    mensaje: str
    asunto: str
    descripcion: str
    prioridad: str
    incentivo: str
    origen: str
    creado_en: datetime
    lanzado_en: datetime | None
    resultado: ResultadoSalida | None = None
