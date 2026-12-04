"""Cliente de Gemini. Solo el backend habla con Gemini; la clave nunca sale del servidor."""

import json
import logging
import re
from functools import lru_cache

from fastapi import HTTPException
from pydantic import ValidationError

from app.config import settings
from app.ia.schemas import EstrategiaIA, MensajeChat

log = logging.getLogger(__name__)

MAX_TURNOS_CHAT = 20


def disponible() -> bool:
    return bool(settings.gemini_api_key)


@lru_cache
def _cliente():
    from google import genai

    return genai.Client(api_key=settings.gemini_api_key)


def _reparar_json(texto: str) -> dict:
    """Respaldo para respuestas cortadas o envueltas en markdown. Avisa en el log cuando se usa."""
    log.warning("Respuesta de Gemini no era JSON válido; se intenta reparar")
    bloque = re.search(r"```(?:json)?\s*(.*?)(?:```|$)", texto, re.S)
    texto = bloque.group(1) if bloque else texto[max(texto.find("{"), 0):]
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        return json.loads(_cerrar(texto.rstrip().rstrip(",")))


def _cerrar(texto: str) -> str:
    """Cierra la cadena, las llaves y los corchetes que quedaron abiertos en una respuesta cortada."""
    pila, en_cadena, escape = [], False, False
    for ch in texto:
        if en_cadena:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                en_cadena = False
        elif ch == '"':
            en_cadena = True
        elif ch in "{[":
            pila.append("}" if ch == "{" else "]")
        elif ch in "}]" and pila:
            pila.pop()
    return texto + ('"' if en_cadena else "") + "".join(reversed(pila))


def _llamar(**kwargs):
    from google.genai import errors

    try:
        return _cliente().models.generate_content(model=settings.modelo_gemini, **kwargs)
    except errors.APIError as e:
        log.error("Error de Gemini: %s", e)
        raise HTTPException(502, f"Gemini no respondió correctamente ({e.code}). Intenta de nuevo.") from e


def estrategia(prompt: str) -> EstrategiaIA:
    from google.genai import types

    respuesta = _llamar(
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.4,
            max_output_tokens=8192,
            response_mime_type="application/json",
            response_schema=EstrategiaIA,
        ),
    )
    texto = respuesta.text or ""
    try:
        try:
            datos = json.loads(texto)
        except json.JSONDecodeError:
            datos = _reparar_json(texto)
        return EstrategiaIA.model_validate(datos)
    except (json.JSONDecodeError, ValidationError) as e:
        log.error("Respuesta de Gemini inválida: %s\n%s", e, texto)
        raise HTTPException(422, "La respuesta de Gemini no tiene el formato esperado. Intenta de nuevo.") from e


def chat(instruccion: str, mensajes: list[MensajeChat]) -> str:
    from google.genai import types

    contenidos = [
        types.Content(role="model" if m.rol == "assistant" else "user", parts=[types.Part(text=m.texto)])
        for m in mensajes[-MAX_TURNOS_CHAT:]
    ]
    respuesta = _llamar(
        contents=contenidos,
        config=types.GenerateContentConfig(system_instruction=instruccion, temperature=0.7),
    )
    return respuesta.text or ""
