"""Resumen de comportamiento por cliente, calculado desde la tabla de compras."""

from datetime import date

import numpy as np
import pandas as pd
from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from app.db import engine
from app.tablas import ResumenCliente

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
         "Noviembre", "Diciembre"]


def _terciles(serie: pd.Series, alto_es_mayor: bool = True) -> pd.Series:
    """ALTO / MEDIO / BAJO por terciles. Con `alto_es_mayor=False`, el valor más bajo es ALTO (p. ej. recencia)."""
    rangos = serie.rank(method="first", pct=True)
    if not alto_es_mayor:
        rangos = 1 - rangos
    return pd.cut(rangos, bins=[-0.01, 1 / 3, 2 / 3, 1.01], labels=["BAJO", "MEDIO", "ALTO"]).astype(str)


def _moda(serie: pd.Series) -> str:
    return serie.value_counts().index[0]


def calcular(fecha_corte: date) -> pd.DataFrame:
    compras = pd.read_sql("SELECT id_cliente, fecha, valor, tienda FROM compras", engine, parse_dates=["fecha"])
    compras = compras[compras["fecha"] <= pd.Timestamp(fecha_corte)]
    nacimientos = pd.read_sql("SELECT id_cliente, fecha_nacimiento FROM clientes", engine,
                              parse_dates=["fecha_nacimiento"])

    compras = compras.sort_values(["id_cliente", "fecha"])
    compras["dias_entre"] = compras.groupby("id_cliente")["fecha"].diff().dt.days

    g = compras.groupby("id_cliente")
    r = pd.DataFrame(
        {
            "nro_compras": g.size(),
            "compra_promedio": g["valor"].mean().round(0),
            "gasto_total": g["valor"].sum(),
            "primera_compra": g["fecha"].min(),
            "ultima_compra": g["fecha"].max(),
            "recencia_promedio": g["dias_entre"].mean().round(1),
            "tienda_favorita": g["tienda"].agg(_moda),
            "mes_mas_compra": g["fecha"].agg(lambda s: MESES[int(s.dt.month.value_counts().index[0]) - 1]),
        }
    )
    r["dias_ultima_compra"] = (pd.Timestamp(fecha_corte) - r["ultima_compra"]).dt.days
    r["segmento_recencia"] = _terciles(r["dias_ultima_compra"], alto_es_mayor=False)
    r["segmento_frecuencia"] = _terciles(r["nro_compras"])
    r["segmento_monto"] = _terciles(r["gasto_total"])

    r = r.reset_index().merge(nacimientos, on="id_cliente", how="left")
    r["edad"] = ((pd.Timestamp(fecha_corte) - r["fecha_nacimiento"]).dt.days // 365.25).astype("Int64")
    r["fecha_corte"] = fecha_corte
    r["recencia_promedio"] = r["recencia_promedio"].replace({np.nan: None})
    r["primera_compra"] = r["primera_compra"].dt.date
    r["ultima_compra"] = r["ultima_compra"].dt.date
    return r.drop(columns=["fecha_nacimiento"])


def recalcular(db: Session, fecha_corte: date) -> int:
    r = calcular(fecha_corte)
    db.execute(delete(ResumenCliente))
    columnas = [c.name for c in ResumenCliente.__table__.columns]
    registros = r[columnas].astype(object).where(r[columnas].notna(), None).to_dict("records")
    db.execute(insert(ResumenCliente), registros)
    db.commit()
    return len(registros)
