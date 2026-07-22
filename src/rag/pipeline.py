"""
Pipeline RAG: recupera contexto, construye el prompt, genera respuesta
y persiste la conversación.
"""

from src.rag.retriever import Retriever
from src.rag.prompt_builder import PromptBuilder
from src.llm.factory import crear_llm
from src.memory.repository import ConversationRepository


class RAGPipeline:
    def __init__(self):
        self.retriever = Retriever()
        self.llm = crear_llm()
        self.repo = ConversationRepository()

    def responder(self, pregunta: str, sesion_id: str = "default") -> dict:
        # 1. Recuperar historial previo de esta sesión
        historial = self.repo.obtener_historial(sesion_id)

        # 2. Recuperar fragmentos relevantes
        fragmentos = self.retriever.buscar(pregunta)

        # 3. Construir prompt con contexto (Builder)
        system_prompt = (
            PromptBuilder()
            .con_fragmentos(fragmentos)
            .construir_system_prompt()
        )

        # 4. Mensajes: historial + pregunta actual
        mensajes = historial + [{"role": "user", "content": pregunta}]

        # 5. Generar respuesta
        respuesta = self.llm.generar(system_prompt, mensajes)

        # 6. Persistir ambos mensajes
        self.repo.guardar_mensaje(sesion_id, "user", pregunta)
        self.repo.guardar_mensaje(sesion_id, "assistant", respuesta)

        return {
            "respuesta": respuesta,
            "fuentes": list({f["fuente"] for f in fragmentos}),
        }


if __name__ == "__main__":
    rag = RAGPipeline()
    sesion = "prueba-terminal"

    # Primera pregunta
    r1 = rag.responder("¿Qué beneficios tiene la cuenta de nómina?", sesion)
    print("P1: ¿Qué beneficios tiene la cuenta de nómina?")
    print("R1:", r1["respuesta"][:300], "...\n")

    # Segunda pregunta que depende del contexto de la primera
    r2 = rag.responder("¿Y cuáles son los requisitos para abrirla?", sesion)
    print("P2: ¿Y cuáles son los requisitos para abrirla?")
    print("R2:", r2["respuesta"][:300], "...")