"""Genera una base de clientes y compras **sintética** para la demo. Ningún dato es real.

El comportamiento es verosímil a propósito: quien compra más seguido y gasta más tiende a quedarse más tiempo, y
una parte de la base deja de comprar en algún momento. Así el modelo de fuga tiene algo que aprender.
"""

from datetime import date, timedelta

import numpy as np
import pandas as pd

from app.catalogos import AMBOS, PRODUCTOS

CIUDADES = [  # ciudad, departamento, peso
    ("Bogotá", "Cundinamarca", 30),
    ("Medellín", "Antioquia", 16),
    ("Cali", "Valle del Cauca", 12),
    ("Barranquilla", "Atlántico", 9),
    ("Cartagena", "Bolívar", 6),
    ("Bucaramanga", "Santander", 5),
    ("Pereira", "Risaralda", 4),
    ("Manizales", "Caldas", 3),
    ("Cúcuta", "Norte de Santander", 3),
    ("Ibagué", "Tolima", 3),
    ("Santa Marta", "Magdalena", 3),
    ("Villavicencio", "Meta", 2),
    ("Pasto", "Nariño", 2),
    ("Montería", "Córdoba", 1),
    ("Neiva", "Huila", 1),
]
MARCAS = ["Andina", "Brisa", "Cumbre", "Delta", "Faro", "Galeón", "Horizonte", "Marea"]
TIENDAS = ["Tienda Centro", "Tienda Norte", "Tienda Sur", "Tienda en línea", "Outlet"]


def generar(n_clientes: int, fecha_corte: date, semilla: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (clientes, compras)."""
    rng = np.random.default_rng(semilla)

    pesos = np.array([c[2] for c in CIUDADES], dtype=float)
    idx_ciudad = rng.choice(len(CIUDADES), size=n_clientes, p=pesos / pesos.sum())
    edades = np.clip(rng.normal(40, 12, n_clientes), 18, 78)

    clientes = pd.DataFrame(
        {
            "id_cliente": [f"C{i:06d}" for i in range(1, n_clientes + 1)],
            "producto": rng.choice([PRODUCTOS[0], PRODUCTOS[1], AMBOS], size=n_clientes, p=[0.55, 0.30, 0.15]),
            "ciudad": [CIUDADES[i][0] for i in idx_ciudad],
            "departamento": [CIUDADES[i][1] for i in idx_ciudad],
            "marca_favorita": rng.choice(MARCAS, size=n_clientes),
            "sexo": rng.choice(["F", "M"], size=n_clientes, p=[0.56, 0.44]),
            "fecha_nacimiento": [
                fecha_corte - timedelta(days=int(e * 365.25) + int(rng.integers(0, 365))) for e in edades
            ],
            "email": [f"cliente{i:06d}@ejemplo.com" for i in range(1, n_clientes + 1)],
            "email_contactable": rng.random(n_clientes) < 0.72,
            "celular": [f"3{int(x):09d}" for x in rng.integers(0, 10**9, n_clientes)],
            "celular_contactable": rng.random(n_clientes) < 0.80,
        }
    )

    # Comportamiento latente de cada cliente
    tasa_mensual = np.clip(rng.lognormal(np.log(0.7), 0.75, n_clientes), 0.05, 6)
    ticket = np.clip(rng.lognormal(np.log(140_000), 0.55, n_clientes), 20_000, 2_000_000)
    inicio_dias = rng.integers(30, 3 * 365, n_clientes)  # antigüedad: días antes del corte
    # Vida esperada como cliente: más larga si compra seguido o gasta más.
    vida_meses = rng.exponential(5 + 16 * np.sqrt(tasa_mensual) * (ticket / 140_000) ** 0.25)

    filas = []
    for i in range(n_clientes):
        inicio = fecha_corte - timedelta(days=int(inicio_dias[i]))
        fin = min(fecha_corte, inicio + timedelta(days=int(vida_meses[i] * 30.44)))
        dias_activo = max((fin - inicio).days, 0)
        n_compras = 1 + rng.poisson(tasa_mensual[i] * dias_activo / 30.44)
        offsets = np.sort(np.concatenate([[0], rng.integers(0, dias_activo + 1, n_compras - 1)]))
        id_cli = clientes.at[i, "id_cliente"]
        prod_cli = clientes.at[i, "producto"]
        marca_fav = clientes.at[i, "marca_favorita"]
        tienda_fav = TIENDAS[int(rng.integers(0, len(TIENDAS)))]
        for off in offsets:
            filas.append(
                (
                    id_cli,
                    inicio + timedelta(days=int(off)),
                    round(float(ticket[i] * rng.lognormal(0, 0.35)), -2),
                    prod_cli if prod_cli != AMBOS else PRODUCTOS[int(rng.integers(0, 2))],
                    tienda_fav if rng.random() < 0.65 else TIENDAS[int(rng.integers(0, len(TIENDAS)))],
                    clientes.at[i, "ciudad"],
                    marca_fav if rng.random() < 0.5 else MARCAS[int(rng.integers(0, len(MARCAS)))],
                )
            )

    compras = pd.DataFrame(filas, columns=["id_cliente", "fecha", "valor", "producto", "tienda", "ciudad", "marca"])
    return clientes, compras
