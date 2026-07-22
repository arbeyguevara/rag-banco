"""
Proveedor LLM usando la API gratuita de Groq (implementación del Strategy).
"""

from groq import Groq

from src.config import Config
from src.llm.base import LLMProvider


class GroqProvider(LLMProvider):
    def __init__(self):
        if not Config.GROQ_API_KEY:
            raise ValueError(
                "Falta GROQ_API_KEY en el archivo .env. "
                "Crea una clave gratuita en https://console.groq.com"
            )
        self.client = Groq(api_key=Config.GROQ_API_KEY)
        self.model = Config.GROQ_MODEL

    def generar(self, system_prompt: str, mensajes: list[dict]) -> str:
        respuesta = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system_prompt}] + mensajes,
            temperature=0.3,
            max_tokens=1024,
        )
        return respuesta.choices[0].message.content