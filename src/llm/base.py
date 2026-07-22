"""
Interfaz base para proveedores de LLM (patrón Strategy).
Cualquier proveedor (Groq, Ollama, etc.) debe implementar este contrato,
lo que permite intercambiarlos sin tocar el resto del sistema.
"""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    @abstractmethod
    def generar(self, system_prompt: str, mensajes: list[dict]) -> str:
        """Genera una respuesta.
        mensajes: lista de {"role": "user"|"assistant", "content": str}
        """
        ...