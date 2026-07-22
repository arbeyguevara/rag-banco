"""
Analítica del histórico de conversaciones almacenado en SQLite.
Calcula métricas de uso a partir de la tabla de mensajes.
"""

import sqlite3
from collections import Counter

from src.config import Config


class ConversationAnalytics:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DB_PATH

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def resumen(self) -> dict:
        with self._conn() as conn:
            total_mensajes = conn.execute(
                "SELECT COUNT(*) FROM mensajes"
            ).fetchone()[0]

            total_sesiones = conn.execute(
                "SELECT COUNT(DISTINCT sesion_id) FROM mensajes"
            ).fetchone()[0]

            preguntas_usuario = conn.execute(
                "SELECT COUNT(*) FROM mensajes WHERE rol = 'user'"
            ).fetchone()[0]

        promedio = (total_mensajes / total_sesiones) if total_sesiones else 0

        return {
            "total_mensajes": total_mensajes,
            "total_sesiones": total_sesiones,
            "preguntas_de_usuario": preguntas_usuario,
            "mensajes_por_sesion": round(promedio, 1),
        }

    def preguntas_frecuentes(self, top: int = 5) -> list[tuple]:
        """Palabras más frecuentes en las preguntas de los usuarios."""
        with self._conn() as conn:
            filas = conn.execute(
                "SELECT contenido FROM mensajes WHERE rol = 'user'"
            ).fetchall()

        # Palabras significativas (ignora conectores comunes)
        stopwords = {"que", "cual", "cuales", "como", "para", "los", "las",
                     "una", "con", "por", "del", "the", "puedo", "tiene",
                     "son", "mi", "el", "la", "de", "y", "en", "un", "es"}
        palabras = []
        for (texto,) in filas:
            for p in texto.lower().replace("¿", "").replace("?", "").split():
                if len(p) > 3 and p not in stopwords:
                    palabras.append(p)

        return Counter(palabras).most_common(top)

    def sesiones_detalle(self) -> list[dict]:
        with self._conn() as conn:
            filas = conn.execute("""
                SELECT sesion_id, COUNT(*) as n_mensajes,
                       MIN(timestamp) as inicio, MAX(timestamp) as fin
                FROM mensajes GROUP BY sesion_id
            """).fetchall()
        return [
            {"sesion_id": s, "mensajes": n, "inicio": ini, "fin": fin}
            for s, n, ini, fin in filas
        ]


if __name__ == "__main__":
    analytics = ConversationAnalytics()
    print("=== RESUMEN ===")
    for k, v in analytics.resumen().items():
        print(f"  {k}: {v}")

    print("\n=== PALABRAS MÁS FRECUENTES EN PREGUNTAS ===")
    for palabra, veces in analytics.preguntas_frecuentes():
        print(f"  {palabra}: {veces}")

    print("\n=== DETALLE DE SESIONES ===")
    for s in analytics.sesiones_detalle():
        print(f"  {s['sesion_id']}: {s['mensajes']} mensajes")