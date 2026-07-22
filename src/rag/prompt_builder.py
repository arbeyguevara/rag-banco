"""
Construye el prompt del sistema y el contexto (patrón Builder).
Ensambla paso a paso: instrucciones + fragmentos recuperados.
"""


class PromptBuilder:
    def __init__(self):
        self._instrucciones = (
            "Eres un asistente de atención al cliente de BBVA Colombia. "
            "Respondes preguntas sobre productos y servicios del banco de forma "
            "clara, precisa y amable. Usa ÚNICAMENTE la información del contexto "
            "proporcionado. Si la respuesta no está en el contexto, dilo "
            "honestamente y sugiere consultar los canales oficiales del banco. "
            "No inventes datos, tasas ni condiciones."
        )
        self._contexto = ""

    def con_fragmentos(self, fragmentos: list[dict]) -> "PromptBuilder":
        partes = []
        for i, f in enumerate(fragmentos, 1):
            partes.append(f"[Fragmento {i} - fuente: {f['fuente']}]\n{f['texto']}")
        self._contexto = "\n\n".join(partes)
        return self

    def construir_system_prompt(self) -> str:
        if not self._contexto:
            return self._instrucciones
        return (
            f"{self._instrucciones}\n\n"
            f"=== CONTEXTO (información de BBVA Colombia) ===\n"
            f"{self._contexto}\n"
            f"=== FIN DEL CONTEXTO ==="
        )