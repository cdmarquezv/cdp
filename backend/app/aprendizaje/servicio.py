"""Qué funcionó: se calcula siempre desde campañas y resultados, nunca con contadores acumulados.

Las tasas por grupo son ponderadas: conversiones / enviados del grupo. Una campaña de 50 personas no pesa lo mismo
que una de 50.000.
"""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clientes.audiencia import VARIABLES
from app.tablas import Campana, ResultadoCampana

UMBRAL_GANADOR = 8.0  # % de conversión


def _medidas(db: Session) -> list[tuple[Campana, ResultadoCampana]]:
    stmt = select(Campana, ResultadoCampana).join(ResultadoCampana, ResultadoCampana.id_campana == Campana.id)
    return [(c, r) for c, r in db.execute(stmt).all() if c.enviados > 0]


def _tasas(campanas: int, enviados: int, abiertos: int, conversiones: int) -> dict:
    return {
        "campanas": campanas,
        "enviados": enviados,
        "abiertos": abiertos,
        "conversiones": conversiones,
        "tasa_apertura": round(100 * abiertos / enviados, 2) if enviados else 0.0,
        "tasa_conversion": round(100 * conversiones / enviados, 2) if enviados else 0.0,
    }


def _agrupar(medidas, clave) -> list[dict]:
    grupos: dict = defaultdict(lambda: [0, 0, 0, 0])
    for c, _ in medidas:
        g = grupos[clave(c)]
        g[0] += 1
        g[1] += c.enviados
        g[2] += c.abiertos
        g[3] += c.conversiones
    filas = [{"grupo": k, **_tasas(*v)} for k, v in grupos.items()]
    return sorted(filas, key=lambda f: -f["tasa_conversion"])


def _describir_filtros(filtros: dict) -> str:
    partes = []
    for campo, valor in (filtros or {}).items():
        etiqueta = VARIABLES.get(campo, (campo,))[0]
        partes.append(f"{etiqueta}: {', '.join(valor)}" if isinstance(valor, list)
                      else f"{etiqueta}: {valor['min']:,.0f}-{valor['max']:,.0f}")
    return "; ".join(partes) or "Toda la base"


def resumen(db: Session) -> dict:
    medidas = _medidas(db)
    totales = _tasas(len(medidas), sum(c.enviados for c, _ in medidas), sum(c.abiertos for c, _ in medidas),
                     sum(c.conversiones for c, _ in medidas))
    ganadores = sorted((m for m in medidas if m[1].tasa_conversion >= UMBRAL_GANADOR),
                       key=lambda m: -m[1].tasa_conversion)[:10]
    return {
        "totales": totales,
        "por_canal": _agrupar(medidas, lambda c: c.canal),
        "por_incentivo": _agrupar(medidas, lambda c: c.incentivo),
        "por_origen": _agrupar(medidas, lambda c: c.origen),
        "por_mes": sorted(_agrupar(medidas, lambda c: c.fecha_inicio.strftime("%Y-%m")), key=lambda f: f["grupo"]),
        "segmentos_ganadores": [
            {"id": c.id, "nombre": c.nombre, "canal": c.canal, "incentivo": c.incentivo,
             "segmento": _describir_filtros(c.filtros), "tasa_conversion": r.tasa_conversion}
            for c, r in ganadores
        ],
    }


def contexto_para_ia(db: Session) -> str:
    """Texto agregado para los prompts. Sin datos de clientes."""
    r = resumen(db)
    t = r["totales"]
    if not t["campanas"]:
        return "Aún no hay campañas registradas."

    def top(filas, n):
        return ", ".join(f"{f['grupo']} ({f['tasa_conversion']}%)" for f in filas[:n]) or "sin datos"

    lineas = [
        f"{t['campanas']} campañas medidas, {t['enviados']:,} enviados, apertura {t['tasa_apertura']}%, "
        f"conversión {t['tasa_conversion']}%.",
        f"Mejores canales por conversión: {top(r['por_canal'], 3)}.",
        f"Mejores incentivos por conversión: {top(r['por_incentivo'], 3)}.",
    ]
    if r["segmentos_ganadores"]:
        lineas.append("Segmentos ganadores: " + "; ".join(
            f"{g['segmento']} por {g['canal']} con {g['incentivo']} ({g['tasa_conversion']}%)"
            for g in r["segmentos_ganadores"][:5]) + ".")
    return "\n".join(lineas)
