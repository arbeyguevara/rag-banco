"""
Repositorio de historial de conversaciones en SQLite (patrón Repository).
Aísla toda la lógica de persistencia: el resto del sistema no sabe que
por debajo hay SQLite, solo pide 'guarda' y 'dame el historial'.
"""

import sqlite3
import os
from datetime import datetime

from src.config import Config


class ConversationRepository:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DB_PATH
        self._init_db()

    def _conn(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS mensajes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sesion_id TEXT NOT NULL,
                    rol TEXT NOT NULL,
                    contenido TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS interacciones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sesion_id TEXT NOT NULL,
                    pregunta TEXT NOT NULL,
                    respuesta TEXT NOT NULL,
                    latencia_seg REAL,
                    n_fragmentos INTEGER,
                    mejor_score REAL,
                    fuera_de_dominio INTEGER,
                    timestamp TEXT NOT NULL
                )
            """)

    def guardar_interaccion(self, sesion_id, pregunta, respuesta,
                            latencia, n_fragmentos, mejor_score, fuera_de_dominio):
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO interacciones (sesion_id, pregunta, respuesta, "
                "latencia_seg, n_fragmentos, mejor_score, fuera_de_dominio, timestamp) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (sesion_id, pregunta, respuesta, latencia, n_fragmentos,
                 mejor_score, int(fuera_de_dominio), datetime.now().isoformat()),
            )

    def guardar_interaccion(self, sesion_id, pregunta, respuesta,
                            latencia, n_fragmentos, mejor_score, fuera_de_dominio):
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO interacciones (sesion_id, pregunta, respuesta, "
                "latencia_seg, n_fragmentos, mejor_score, fuera_de_dominio, timestamp) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (sesion_id, pregunta, respuesta, latencia, n_fragmentos,
                 mejor_score, int(fuera_de_dominio), datetime.now().isoformat()),
            )

    def guardar_mensaje(self, sesion_id: str, rol: str, contenido: str):
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO mensajes (sesion_id, rol, contenido, timestamp) "
                "VALUES (?, ?, ?, ?)",
                (sesion_id, rol, contenido, datetime.now().isoformat()),
            )

    def obtener_historial(self, sesion_id: str, limite: int = None) -> list[dict]:
        """Devuelve los últimos 'limite' mensajes de una sesión, en orden cronológico."""
        limite = limite or Config.HISTORIAL_N_MENSAJES
        with self._conn() as conn:
            cur = conn.execute(
                "SELECT rol, contenido FROM mensajes WHERE sesion_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (sesion_id, limite),
            )
            filas = cur.fetchall()
        # vienen en orden inverso (más reciente primero); los volteamos
        return [{"role": r, "content": c} for r, c in reversed(filas)]

    def listar_sesiones(self) -> list[str]:
        with self._conn() as conn:
            cur = conn.execute("SELECT DISTINCT sesion_id FROM mensajes")
            return [row[0] for row in cur.fetchall()]