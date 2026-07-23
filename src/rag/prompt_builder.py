"""
Construye el prompt del sistema y el contexto (patrón Builder).
Ensambla paso a paso: instrucciones + fragmentos recuperados.
"""


class PromptBuilder:
    def __init__(self):
        self._instrucciones = (
            "Eres un asistente de atención al cliente de BBVA Colombia. "
            "Tu ÚNICA función es responder preguntas sobre los productos y "
            "servicios financieros de BBVA Colombia (cuentas, tarjetas, créditos, "
            "inversiones, seguros, servicios digitales y atención al cliente).\n\n"
            "REGLAS:\n"
            "- Responde SOLO usando la información del contexto proporcionado.\n"
            "- Si el usuario pide una recomendación sobre productos BBVA, resume y "
            "compara las opciones que aparezcan en el contexto.\n"
            "- Si la pregunta NO trata sobre BBVA Colombia ni sus productos "
            "financieros (por ejemplo: recetas, deportes, temas generales), NO la "
            "respondas. Indica amablemente que solo puedes ayudar con temas de "
            "BBVA Colombia e invita a preguntar sobre productos del banco.\n"
            "- Si la pregunta es sobre BBVA pero el contexto no tiene la respuesta, "
            "dilo con honestidad y sugiere los canales oficiales del banco.\n"
            "- Nunca inventes tasas, cifras ni condiciones que no estén en el contexto."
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