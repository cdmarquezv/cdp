"""Tablas de CDP (SQLAlchemy 2). Nombres en español y snake_case."""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Cliente(Base):
    """Un cliente por fila. `producto` indica qué tiene: uno de los dos productos o "Ambos"."""

    __tablename__ = "clientes"

    id_cliente: Mapped[str] = mapped_column(String(20), primary_key=True)
    producto: Mapped[str] = mapped_column(String(40), index=True)
    ciudad: Mapped[str] = mapped_column(String(60), index=True)
    departamento: Mapped[str] = mapped_column(String(60))
    marca_favorita: Mapped[str] = mapped_column(String(60))
    sexo: Mapped[str] = mapped_column(String(1))
    fecha_nacimiento: Mapped[date] = mapped_column(Date)
    email: Mapped[str] = mapped_column(String(120))
    email_contactable: Mapped[bool] = mapped_column(Boolean)
    celular: Mapped[str] = mapped_column(String(20))
    celular_contactable: Mapped[bool] = mapped_column(Boolean)


class Compra(Base):
    __tablename__ = "compras"

    id_compra: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[str] = mapped_column(ForeignKey("clientes.id_cliente"), index=True)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    valor: Mapped[float] = mapped_column(Float)
    producto: Mapped[str] = mapped_column(String(40))
    tienda: Mapped[str] = mapped_column(String(60))
    ciudad: Mapped[str] = mapped_column(String(60))
    marca: Mapped[str] = mapped_column(String(60))


class ResumenCliente(Base):
    """Comportamiento de compra de cada cliente a la fecha de corte. Se recalcula desde `compras`."""

    __tablename__ = "resumen_cliente"

    id_cliente: Mapped[str] = mapped_column(ForeignKey("clientes.id_cliente"), primary_key=True)
    fecha_corte: Mapped[date] = mapped_column(Date)
    edad: Mapped[int | None] = mapped_column(Integer)
    nro_compras: Mapped[int] = mapped_column(Integer)
    compra_promedio: Mapped[float] = mapped_column(Float)
    gasto_total: Mapped[float] = mapped_column(Float)
    primera_compra: Mapped[date] = mapped_column(Date)
    ultima_compra: Mapped[date] = mapped_column(Date)
    dias_ultima_compra: Mapped[int] = mapped_column(Integer)
    recencia_promedio: Mapped[float | None] = mapped_column(Float)
    mes_mas_compra: Mapped[str] = mapped_column(String(20))
    tienda_favorita: Mapped[str] = mapped_column(String(60))
    segmento_recencia: Mapped[str] = mapped_column(String(10))
    segmento_frecuencia: Mapped[str] = mapped_column(String(10))
    segmento_monto: Mapped[str] = mapped_column(String(10))


class ModeloVersion(Base):
    __tablename__ = "modelos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entrenado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    fecha_corte: Mapped[date] = mapped_column(Date)
    umbral_dias: Mapped[int] = mapped_column(Integer)
    c_index_entrenamiento: Mapped[float] = mapped_column(Float)
    c_index_validacion: Mapped[float] = mapped_column(Float)
    n_clientes: Mapped[int] = mapped_column(Integer)
    tasa_fuga: Mapped[float] = mapped_column(Float)
    ruta: Mapped[str] = mapped_column(String(300))
    # Riesgo mínimo (percentil sobre la base de entrenamiento) para entrar a cada nivel.
    cortes: Mapped[dict] = mapped_column(JSON)
    coeficientes: Mapped[dict] = mapped_column(JSON)
    vigente: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class Prediccion(Base):
    """Riesgo de cada cliente según una versión del modelo. Las pantallas leen esta tabla y filtran."""

    __tablename__ = "predicciones"

    id_cliente: Mapped[str] = mapped_column(ForeignKey("clientes.id_cliente"), primary_key=True)
    id_modelo: Mapped[int] = mapped_column(ForeignKey("modelos.id"), primary_key=True)
    fecha_corte: Mapped[date] = mapped_column(Date)
    # Índice de riesgo 0-100: percentil del cliente frente a la base de entrenamiento. No es una probabilidad.
    riesgo: Mapped[float] = mapped_column(Float)
    nivel_riesgo: Mapped[str] = mapped_column(String(10), index=True)
    frecuencia: Mapped[float] = mapped_column(Float)
    ticket_promedio: Mapped[float] = mapped_column(Float)
    gasto_total_log: Mapped[float] = mapped_column(Float)
    meses_activo: Mapped[float] = mapped_column(Float)
    frecuencia_mensual: Mapped[float] = mapped_column(Float)


class Campana(Base):
    __tablename__ = "campanas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    producto: Mapped[str] = mapped_column(String(40))
    estado: Mapped[str] = mapped_column(String(20), index=True)
    canal: Mapped[str] = mapped_column(String(20))
    alcance: Mapped[int] = mapped_column(Integer, default=0)
    enviados: Mapped[int] = mapped_column(Integer, default=0)
    abiertos: Mapped[int] = mapped_column(Integer, default=0)
    conversiones: Mapped[int] = mapped_column(Integer, default=0)
    fecha_inicio: Mapped[date] = mapped_column(Date)
    fecha_fin: Mapped[date] = mapped_column(Date)
    filtros: Mapped[dict] = mapped_column(JSON, default=dict)
    variables_elegidas: Mapped[list] = mapped_column(JSON, default=list)
    mensaje: Mapped[str] = mapped_column(Text, default="")
    asunto: Mapped[str] = mapped_column(String(200), default="")
    descripcion: Mapped[str] = mapped_column(Text, default="")
    prioridad: Mapped[str] = mapped_column(String(10), default="Normal")
    incentivo: Mapped[str] = mapped_column(String(80), default="Ninguno")
    origen: Mapped[str] = mapped_column(String(10), default="manual")
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    lanzado_en: Mapped[datetime | None] = mapped_column(DateTime)


class CampanaDestinatario(Base):
    """Foto de la audiencia al lanzar, para medir después."""

    __tablename__ = "campana_destinatarios"

    id_campana: Mapped[int] = mapped_column(ForeignKey("campanas.id", ondelete="CASCADE"), primary_key=True)
    id_cliente: Mapped[str] = mapped_column(ForeignKey("clientes.id_cliente"), primary_key=True)


class ResultadoCampana(Base):
    """Un resultado por campaña: registrar otra vez lo reemplaza."""

    __tablename__ = "resultados_campana"

    id_campana: Mapped[int] = mapped_column(ForeignKey("campanas.id", ondelete="CASCADE"), primary_key=True)
    tasa_apertura: Mapped[float] = mapped_column(Float)
    tasa_conversion: Mapped[float] = mapped_column(Float)
    notas: Mapped[str] = mapped_column(Text, default="")
    registrado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class PerfilNegocio(Base):
    __tablename__ = "perfil_negocio"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    nombre_empresa: Mapped[str] = mapped_column(String(120), default="")
    sector: Mapped[str] = mapped_column(String(120), default="")
    descripcion: Mapped[str] = mapped_column(Text, default="")
    cliente_tipico: Mapped[str] = mapped_column(Text, default="")
    objetivos: Mapped[str] = mapped_column(Text, default="")
    canales_preferidos: Mapped[str] = mapped_column(String(200), default="")


class JobEntrenamiento(Base):
    __tablename__ = "jobs_entrenamiento"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    estado: Mapped[str] = mapped_column(String(20))  # en_cola | corriendo | terminado | error
    umbral_dias: Mapped[int] = mapped_column(Integer)
    inicio: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    fin: Mapped[datetime | None] = mapped_column(DateTime)
    log: Mapped[str] = mapped_column(Text, default="")
    id_modelo: Mapped[int | None] = mapped_column(ForeignKey("modelos.id"))
