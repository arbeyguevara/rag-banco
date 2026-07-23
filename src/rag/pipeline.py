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
        import time
        inicio = time.time()

        historial = self.repo.obtener_historial(sesion_id)
        fragmentos = self.retriever.buscar(pregunta)

        system_prompt = (
            PromptBuilder()
            .con_fragmentos(fragmentos)
            .construir_system_prompt()
        )

        mensajes = historial + [{"role": "user", "content": pregunta}]
        respuesta = self.llm.generar(system_prompt, mensajes)

        latencia = round(time.time() - inicio, 2)

        # Heurística sencilla: si el asistente dice "solo puedo ayudar" es fuera de dominio
        fuera_de_dominio = any(
            f in respuesta.lower()
            for f in ["solo puedo ayudar", "no trata sobre bbva",
                      "temas de bbva colombia", "fuera de mi ámbito"]
        )
        mejor_score = max((f.get("score", 0.0) for f in fragmentos), default=0.0)

        self.repo.guardar_mensaje(sesion_id, "user", pregunta)
        self.repo.guardar_mensaje(sesion_id, "assistant", respuesta)
        self.repo.guardar_interaccion(
            sesion_id, pregunta, respuesta,
            latencia, len(fragmentos), mejor_score, fuera_de_dominio,
        )

        fuentes_urls = {}
        for f in fragmentos:
            nombre = f["fuente"]
            if nombre not in fuentes_urls:
                fuentes_urls[nombre] = f.get("url", "")

        return {
            "respuesta": respuesta,
            "fuentes": fuentes_urls,
            "latencia_seg": latencia,
            "mejor_score": round(mejor_score, 3),
        }


if __name__ == "__main__":
    rag = RAGPipeline()
    sesion = "prueba-terminal"

    # Primera pregunta
    r1 = rag.responder("¿Qué beneficios tiene la cuenta de nómina?", sesion)
    print("P1: ¿Qué beneficios tiene la cuenta de nómina?")
    print("R1:", r1["respuesta"][:300], "...\n")
    print("Fuentes:")
    for f, url in r1["fuentes"].items():
        print(f"  - {f}: {url}")
    print()

    # Segunda pregunta que depende del contexto de la primera
    r2 = rag.responder("¿Y cuáles son los requisitos para abrirla?", sesion)
    print("P2: ¿Y cuáles son los requisitos para abrirla?")
    print("R2:", r2["respuesta"][:300], "...")