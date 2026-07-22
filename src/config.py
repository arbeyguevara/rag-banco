"""
Configuración centralizada del proyecto. Lee variables del archivo .env.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma_db")
    COLLECTION_NAME = os.getenv("COLLECTION_NAME", "bbva_colombia")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")

    N_RESULTADOS = int(os.getenv("N_RESULTADOS", "5"))
    HISTORIAL_N_MENSAJES = int(os.getenv("HISTORIAL_N_MENSAJES", "6"))
    RERANKER_MODEL = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    N_CANDIDATOS = int(os.getenv("N_CANDIDATOS", "25"))
    DB_PATH = os.getenv("DB_PATH", "data/conversaciones.sqlite")