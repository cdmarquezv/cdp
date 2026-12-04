"""Lo propio del negocio. En el prototipo vive aquí; en producción debe salir de la base o de configuración."""

PRODUCTOS = ["Tarjeta Club", "Crédito"]
AMBOS = "Ambos"

CANALES = ["Email", "SMS", "Ambos", "WhatsApp"]

INCENTIVOS = ["Ninguno", "10% de descuento", "Puntos dobles", "Envío gratis", "Regalo con la compra"]

PRIORIDADES = ["Normal", "Alta", "Urgente"]

ESTADOS_CAMPANA = ["borrador", "activa", "pausada", "finalizada"]

# Niveles de riesgo, de mayor a menor, con el % de la base de entrenamiento que cae en cada uno.
# Qué % va en CRÍTICO es una decisión de negocio: este reparto es solo el punto de partida.
NIVELES = ["CRÍTICO", "ALTO", "MEDIO", "BAJO"]
PORCENTAJE_POR_NIVEL = {"CRÍTICO": 15, "ALTO": 20, "MEDIO": 30, "BAJO": 35}

# Recomendación fija por nivel (pantalla Prevención de fuga). El canal ya es uno de CANALES.
RECOMENDACIONES = {
    "CRÍTICO": {
        "accion": "Campaña urgente: alta probabilidad de fuga",
        "canal": "WhatsApp",
        "incentivo": "Oferta personalizada",
        "prioridad": "Urgente",
        "mensaje": "Te extrañamos. Tenemos una oferta solo para ti: vuelve esta semana y recíbela en tu próxima compra.",
    },
    "ALTO": {
        "accion": "Recuperación prioritaria",
        "canal": "Ambos",
        "incentivo": "10% de descuento",
        "prioridad": "Alta",
        "mensaje": "Hace tiempo no te vemos. Usa tu 10% de descuento en tu próxima compra antes de fin de mes.",
    },
    "MEDIO": {
        "accion": "Fidelización",
        "canal": "Email",
        "incentivo": "Puntos dobles",
        "prioridad": "Normal",
        "mensaje": "Gracias por elegirnos. Este mes tus compras suman puntos dobles.",
    },
    "BAJO": {
        "accion": "Monitoreo",
        "canal": "Email",
        "incentivo": "Ninguno",
        "prioridad": "Normal",
        "mensaje": "Mira las novedades de la temporada que preparamos para ti.",
    },
}

# Datos de la empresa ficticia que usa la demo.
PERFIL_DEMO = {
    "nombre_empresa": "Empresa Demo",
    "sector": "Retail de moda y hogar",
    "descripcion": "Cadena de tiendas con presencia en las principales ciudades de Colombia y tienda en línea. "
    "Ofrece una tarjeta de fidelización (Tarjeta Club) y crédito de consumo propio.",
    "cliente_tipico": "Persona de 25 a 55 años que compra varias veces al año, sensible a promociones de temporada.",
    "objetivos": "Reducir la fuga de clientes y reactivar a quienes llevan meses sin comprar.",
    "canales_preferidos": "Email, SMS y WhatsApp",
}
