"""
Fábrica de proveedores LLM (patrón Factory).
Decide qué implementación instanciar según la configuración,
sin que el resto del código conozca las clases concretas.
"""

from src.config import Config
from src.llm.base import LLMProvider
from src.llm.groq_provider import GroqProvider


def crear_llm() -> LLMProvider:
    proveedor = Config.LLM_PROVIDER.lower()

    if proveedor == "groq":
        return GroqProvider()

    raise ValueError(f"Proveedor LLM no soportado: '{proveedor}'")