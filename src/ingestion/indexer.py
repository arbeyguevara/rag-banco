"""
Genera embeddings de los fragmentos y los indexa en ChromaDB (persistente en disco).
Modelo de embeddings multilingüe porque el corpus está en español.
Los metadatos incluyen la URL real de cada fragmento, para poder mostrarla
como fuente clicable en la interfaz.
"""

import chromadb
from sentence_transformers import SentenceTransformer

from src.ingestion.chunker import load_and_chunk_all

CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "bbva_colombia"
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"

BATCH_SIZE = 500  # indexamos por lotes para no saturar memoria


def build_index():
    print("Cargando y fragmentando el corpus...")
    docs = load_and_chunk_all()
    print(f"  {len(docs)} fragmentos listos.")

    print(f"Cargando modelo de embeddings ({EMBEDDING_MODEL})...")
    model = SentenceTransformer(EMBEDDING_MODEL)

    print("Conectando a ChromaDB...")
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Si la colección ya existe, la borramos para re-indexar desde cero
    try:
        client.delete_collection(COLLECTION_NAME)
        print("  Colección anterior eliminada (re-indexando desde cero).")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},  # similitud coseno, estándar para texto
    )

    print("Generando embeddings e indexando por lotes...")
    for i in range(0, len(docs), BATCH_SIZE):
        lote = docs[i:i + BATCH_SIZE]
        textos = [d["texto"] for d in lote]
        ids = [d["id"] for d in lote]
        # Ahora guardamos también la URL real en los metadatos
        metadatos = [
            {"fuente": d["fuente"], "url": d.get("url", "")}
            for d in lote
        ]

        embeddings = model.encode(textos, show_progress_bar=False).tolist()

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=textos,
            metadatas=metadatos,
        )
        print(f"  Indexados {min(i + BATCH_SIZE, len(docs))}/{len(docs)}")

    print(f"\nÍndice construido: {collection.count()} fragmentos en '{COLLECTION_NAME}'.")


def probar_busqueda(pregunta: str, n_resultados: int = 3):
    """Prueba rápida: busca los fragmentos más relevantes para una pregunta."""
    model = SentenceTransformer(EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = client.get_collection(COLLECTION_NAME)

    embedding_pregunta = model.encode([pregunta]).tolist()
    resultados = collection.query(
        query_embeddings=embedding_pregunta,
        n_results=n_resultados,
    )

    print(f"\nPregunta: {pregunta}")
    print("-" * 60)
    for doc, meta, dist in zip(
        resultados["documents"][0],
        resultados["metadatas"][0],
        resultados["distances"][0],
    ):
        url = meta.get("url", "")
        print(f"[distancia: {dist:.3f}] (fuente: {meta['fuente']})")
        if url:
            print(f"  URL: {url}")
        print(f"  {doc[:250]}...\n")


if __name__ == "__main__":
    build_index()
    probar_busqueda("¿Qué beneficios tiene la cuenta de nómina?")
    probar_busqueda("¿Cómo solicito un crédito de vehículo?")