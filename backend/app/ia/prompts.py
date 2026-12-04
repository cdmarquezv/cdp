"""Prompts de Gemini. Solo llevan agregados por segmento y el texto del usuario: nunca datos de un cliente."""

import json

DESCRIPCION_GENERICA = "Empresa con clientes recurrentes que quiere reducir la fuga y reactivar a sus clientes."


def linea_segmento(s: dict) -> str:
    return (
        f"  - {s['nivel']}: {s['clientes']:,} clientes ({s['porcentaje']:.1f}%) | "
        f"compra promedio ${s['compra_promedio']:,.0f}, {s['nro_compras_promedio']:.0f} compras promedio, "
        f"{s['dias_inactivo_promedio']:.0f} días inactivo, ciudades: {', '.join(s['top_ciudades'])}, "
        f"segmento: {', '.join(s['top_segmento_monto'])}"
    )


def prompt_estrategia(*, nombre_empresa: str, desc_negocio: str, segmentos: list[dict], contexto_aprendizaje: str,
                      objetivo: str, canal: str, tono: str, restricciones: str) -> str:
    seg_lines = "\n".join(linea_segmento(s) for s in segmentos if s["clientes"] > 0)
    return f"""Eres el asistente de CDP, experto en marketing relacional para {nombre_empresa}.

NEGOCIO:
{desc_negocio or DESCRIPCION_GENERICA}

SEGMENTACIÓN DE CLIENTES (modelo de supervivencia CoxPH — riesgo de fuga):
{seg_lines}

HISTORIAL DE CAMPAÑAS ANTERIORES:
{contexto_aprendizaje}

OBJETIVO DE ESTA CAMPAÑA:
{objetivo}

CANAL PREFERIDO: {canal}
TONO: {tono}
RESTRICCIONES: {restricciones or "Ninguna"}

INSTRUCCIONES:
Diseña una estrategia de campaña para CADA segmento con clientes (no incluyas segmentos vacíos).
Para cada segmento entrega EXACTAMENTE este JSON y nada más fuera del JSON:

{{
  "segmentos": [
    {{
      "nivel": "CRÍTICO",
      "accion": "frase corta que describe la acción principal",
      "canal": "SMS | Email | Ambos | WhatsApp",
      "timing": "cuándo enviar (ej: martes 10am, mismo día, etc.)",
      "incentivo": "qué ofrecer",
      "asunto_email": "línea de asunto del email (max 50 chars)",
      "copy_sms": "texto SMS (max 130 chars, sin saltos de línea)",
      "copy_email": "primera línea del email (max 150 chars)",
      "razon": "por qué esta estrategia para este segmento (1 línea)"
    }}
  ]
}}

Responde SOLO con el JSON. Sin markdown, sin explicaciones, sin texto antes o después."""


def instruccion_chat(*, nombre_empresa: str, perfil: dict, contexto_aprendizaje: str, productos: list[str]) -> str:
    perfil_texto = ""
    if any(perfil.values()):
        perfil_texto = "\nPERFIL DEL NEGOCIO:\n" + json.dumps(perfil, ensure_ascii=False, indent=2)
    return f"""Eres el asistente de CDP, experto en marketing y retención de clientes para {nombre_empresa}.
{perfil_texto}
{contexto_aprendizaje}
Responde siempre en español. Sé conciso y orientado a acciones concretas.
Cuando sugieras una campaña, usa este formato exacto:
---CAMPAÑA SUGERIDA---
Producto: [{" / ".join(productos)}]
Canal: [Email / SMS / WhatsApp]
Segmentación: [variables y valores]
Mensaje: [texto del mensaje]
Incentivo: [qué ofrecer]
---FIN CAMPAÑA---"""
