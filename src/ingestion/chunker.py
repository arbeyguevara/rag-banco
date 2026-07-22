"""
Divide los textos limpios en fragmentos (chunks) manejables para el RAG.
"""

import os
import glob

CLEAN_DIR = "data/clean"


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    """Parte un texto en fragmentos de chunk_size caracteres.
    'overlap' hace que cada fragmento comparta el final del anterior,
    para no cortar ideas justo en el límite y perder contexto.
    """
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    inicio = 0
    while inicio < len(text):
        fin = inicio + chunk_size
        fragmento = text[inicio:fin]
        chunks.append(fragmento.strip())
        inicio = fin - overlap
    return chunks


def load_and_chunk_all() -> list[dict]:
    """Lee todos los .txt de data/clean y los parte en chunks.
    Devuelve una lista de dicts con el texto del chunk y su origen.
    """
    documentos = []
    archivos = glob.glob(os.path.join(CLEAN_DIR, "*.txt"))

    for ruta in archivos:
        nombre = os.path.basename(ruta).replace(".txt", "")
        with open(ruta, "r", encoding="utf-8") as f:
            texto = f.read()

        fragmentos = chunk_text(texto)
        for i, frag in enumerate(fragmentos):
            if len(frag) < 50:
                continue
            documentos.append({
                "id": f"{nombre}_chunk_{i}",
                "texto": frag,
                "fuente": nombre,
            })

    return documentos


if __name__ == "__main__":
    docs = load_and_chunk_all()
    print(f"Total de fragmentos generados: {len(docs)}")
    if docs:
        print(f"\nEjemplo (primer fragmento):")
        print(f"  ID: {docs[0]['id']}")
        print(f"  Fuente: {docs[0]['fuente']}")
        print(f"  Texto: {docs[0]['texto'][:200]}...")