"""
Recupera los fragmentos más relevantes del índice para una pregunta.
Usa un reranker (cross-encoder) para refinar los resultados de ChromaDB:
recupera muchos candidatos y los reordena por relevancia real.
Cada resultado incluye la URL real de la página fuente.
"""

import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder

from src.config import Config


class Retriever:
    def __init__(self):
        self.model = SentenceTransformer(Config.EMBEDDING_MODEL)
        self.reranker = CrossEncoder(Config.RERANKER_MODEL)
        client = chromadb.PersistentClient(path=Config.CHROMA_DIR)
        self.collection = client.get_collection(Config.COLLECTION_NAME)

    def buscar(self, pregunta: str, n: int = None) -> list[dict]:
        n = n or Config.N_RESULTADOS
        n_candidatos = Config.N_CANDIDATOS

        # 1. Recuperación amplia con ChromaDB (rápida pero imprecisa)
        emb = self.model.encode([pregunta]).tolist()
        res = self.collection.query(query_embeddings=emb, n_results=n_candidatos)

        # Ahora extraemos también la URL de los metadatos
        candidatos = []
        for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
            candidatos.append({
                "texto": doc,
                "fuente": meta["fuente"],
                "url": meta.get("url", ""),
            })

        # 2. Reranking: el cross-encoder puntúa cada par (pregunta, fragmento)
        pares = [[pregunta, c["texto"]] for c in candidatos]
        scores = self.reranker.predict(pares)

        for c, s in zip(candidatos, scores):
            c["score"] = float(s)

        # 3. Ordenar por score y quedarnos con los n mejores
        candidatos.sort(key=lambda x: x["score"], reverse=True)
        return candidatos[:n]