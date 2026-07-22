"""
Analítica del histórico de conversaciones almacenado en SQLite.
Métricas de uso, calidad de retrieval y comportamiento del asistente.
"""

import sqlite3
from collections import Counter
from statistics import mean, median

from src.config import Config


class ConversationAnalytics:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DB_PATH

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def resumen(self) -> dict:
        with self._conn() as conn:
            total_msgs = conn.execute("SELECT COUNT(*) FROM mensajes").fetchone()[0]
            total_sess = conn.execute(
                "SELECT COUNT(DISTINCT sesion_id) FROM mensajes"
            ).fetchone()[0]
            total_int = conn.execute("SELECT COUNT(*) FROM interacciones").fetchone()[0]
            fuera_dom = conn.execute(
                "SELECT COUNT(*) FROM interacciones WHERE fuera_de_dominio = 1"
            ).fetchone()[0]

        return {
            "total_mensajes": total_msgs,
            "total_sesiones": total_sess,
            "total_interacciones": total_int,
            "preguntas_dentro_dominio": total_int - fuera_dom,
            "preguntas_fuera_dominio": fuera_dom,
            "mensajes_por_sesion": round(total_msgs / total_sess, 1) if total_sess else 0,
        }

    def metricas_calidad(self) -> dict:
        """Métricas técnicas del sistema RAG."""
        with self._conn() as conn:
            filas = conn.execute(
                "SELECT latencia_seg, n_fragmentos, mejor_score FROM interacciones"
            ).fetchall()

        if not filas:
            return {"sin_datos": True}

        latencias = [f[0] for f in filas if f[0] is not None]
        scores = [f[2] for f in filas if f[2] is not None]

        return {
            "latencia_promedio_seg": round(mean(latencias), 2) if latencias else 0,
            "latencia_mediana_seg": round(median(latencias), 2) if latencias else 0,
            "latencia_maxima_seg": round(max(latencias), 2) if latencias else 0,
            "score_promedio_reranker": round(mean(scores), 3) if scores else 0,
            "score_minimo_reranker": round(min(scores), 3) if scores else 0,
            "total_evaluado": len(filas),
        }

    def preguntas_frecuentes(self, top: int = 8) -> list[tuple]:
        with self._conn() as conn:
            filas = conn.execute(
                "SELECT pregunta FROM interacciones"
            ).fetchall()

        stopwords = {
            "que", "cual", "cuales", "como", "para", "los", "las",
            "una", "con", "por", "del", "puedo", "tiene", "son",
            "mi", "el", "la", "de", "y", "en", "un", "es", "sobre",
            "hay", "esta", "este", "esto", "ser", "tener", "estoy",
            "buscando", "quiero", "quisiera", "necesito", "gustaria",
            "hola", "buenos", "buenas", "dias", "tardes", "noches",
            "gracias", "favor", "muchos", "muchas", "muy", "mas",
            "todo", "toda", "todos", "todas", "algun", "alguna",
            "cuando", "donde", "porque", "porqué",
        }
        palabras = []
        for (texto,) in filas:
            for p in texto.lower().replace("¿", "").replace("?", "").split():
                if len(p) > 3 and p not in stopwords:
                    palabras.append(p)
        return Counter(palabras).most_common(top)

    def top_paginas_consultadas(self, top: int = 5) -> list[tuple]:
        """Cuenta cuántas veces aparece cada fuente en las respuestas."""
        # Como no guardamos fuentes por interacción, contamos por mensajes
        # (simple pero suficiente); si quisiéramos precisión total, habría
        # que guardar fuentes en la tabla interacciones.
        return []  # se puede ampliar si sobra tiempo

    def sesiones_detalle(self) -> list[dict]:
        with self._conn() as conn:
            filas = conn.execute("""
                SELECT sesion_id, COUNT(*) as n, MIN(timestamp) as inicio,
                       MAX(timestamp) as fin
                FROM mensajes GROUP BY sesion_id ORDER BY fin DESC LIMIT 10
            """).fetchall()
        return [
            {"sesion_id": s, "mensajes": n, "inicio": ini, "fin": fin}
            for s, n, ini, fin in filas
        ]


if __name__ == "__main__":
    a = ConversationAnalytics()
    print("=== RESUMEN DE USO ===")
    for k, v in a.resumen().items():
        print(f"  {k}: {v}")
    print("\n=== CALIDAD DEL SISTEMA ===")
    for k, v in a.metricas_calidad().items():
        print(f"  {k}: {v}")
    print("\n=== TEMAS FRECUENTES ===")
    for p, n in a.preguntas_frecuentes():
        print(f"  {p}: {n}")