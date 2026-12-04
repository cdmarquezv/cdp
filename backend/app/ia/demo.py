"""Respuestas de ejemplo para cuando no hay GEMINI_API_KEY. Se marcan con fuente "demo" en la API y la pantalla."""

from app.ia.schemas import EntradaEstrategia, EstrategiaIA, MensajeChat, SegmentoEstrategia

PLANTILLAS = {
    "CRÍTICO": dict(
        accion="Reactivación inmediata con oferta personal",
        timing="Mismo día, entre 11am y 1pm",
        incentivo="20% de descuento por 7 días",
        asunto_email="Te extrañamos: 20% solo para ti",
        copy_sms="Hace tiempo no te vemos. Vuelve esta semana y llévate 20% de descuento en tu compra. Válido 7 días.",
        copy_email="Queremos verte de nuevo: preparamos un 20% de descuento solo para ti, válido esta semana.",
        razon="Llevan más tiempo sin comprar y su riesgo es el más alto: hace falta un motivo fuerte y urgente.",
    ),
    "ALTO": dict(
        accion="Recuperación con beneficio por tiempo limitado",
        timing="Martes 10am",
        incentivo="10% de descuento",
        asunto_email="Tu 10% de descuento te espera",
        copy_sms="Tenemos novedades para ti y un 10% de descuento en tu próxima compra. Válido hasta fin de mes.",
        copy_email="Llegó la nueva temporada y queremos que la estrenes con un 10% de descuento.",
        razon="Muestran señales de alejamiento, pero todavía responden a un incentivo moderado.",
    ),
    "MEDIO": dict(
        accion="Fidelización con puntos dobles",
        timing="Jueves 6pm",
        incentivo="Puntos dobles",
        asunto_email="Este mes tus compras valen doble",
        copy_sms="Este mes tus compras suman puntos dobles. Aprovecha y acércate a tu próximo beneficio.",
        copy_email="Gracias por seguir con nosotros: este mes cada compra te da el doble de puntos.",
        razon="Compran con regularidad media: conviene premiar la frecuencia sin regalar margen.",
    ),
    "BAJO": dict(
        accion="Mantener la relación con contenido de valor",
        timing="Primer sábado del mes, 9am",
        incentivo="Acceso anticipado a la temporada",
        asunto_email="Acceso anticipado para clientes como tú",
        copy_sms="Como cliente frecuente tienes acceso anticipado a la nueva temporada. Te esperamos.",
        copy_email="Por ser de nuestros mejores clientes, conoces la nueva colección antes que nadie.",
        razon="Son clientes leales y activos: un descuento erosiona margen; el reconocimiento los retiene.",
    ),
}


def _canal(preferido: str) -> str:
    if "+" in preferido or "Ambos" in preferido:
        return "Ambos"
    for c in ("WhatsApp", "SMS", "Email"):
        if c in preferido:
            return c
    return "Email"


def estrategia(segmentos: list[dict], entrada: EntradaEstrategia) -> EstrategiaIA:
    canal = _canal(entrada.canal)
    return EstrategiaIA(segmentos=[
        SegmentoEstrategia(nivel=s["nivel"], canal=canal if s["nivel"] != "BAJO" else "Email",
                           **PLANTILLAS[s["nivel"]])
        for s in segmentos if s["clientes"] > 0
    ])


def chat(mensajes: list[MensajeChat], segmentos: list[dict], productos: list[str]) -> str:
    critico = next((s for s in segmentos if s["nivel"] == "CRÍTICO"), None)
    resumen = ""
    if critico and critico["clientes"]:
        resumen = (f"Hoy tienes {critico['clientes']:,} clientes en riesgo CRÍTICO "
                   f"({critico['porcentaje']:.1f}% de la base), con {critico['dias_inactivo_promedio']:.0f} días "
                   f"promedio sin comprar. Se concentran en {', '.join(critico['top_ciudades'])}.\n\n")
    return (
        "(Respuesta de ejemplo: configura GEMINI_API_KEY para conversar con Gemini.)\n\n"
        f"{resumen}Te sugiero empezar por ese grupo con un mensaje directo y un incentivo con fecha límite:\n\n"
        "---CAMPAÑA SUGERIDA---\n"
        f"Producto: {productos[0]}\n"
        "Canal: WhatsApp\n"
        "Segmentación: Nivel de riesgo de fuga = CRÍTICO\n"
        "Mensaje: Hace tiempo no te vemos. Vuelve esta semana y llévate 20% de descuento en tu compra.\n"
        "Incentivo: 20% de descuento por 7 días\n"
        "---FIN CAMPAÑA---"
    )
