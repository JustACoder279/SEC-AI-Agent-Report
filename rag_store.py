import os
import uuid
from typing import List, Dict

import chromadb
from sentence_transformers import SentenceTransformer

EMBED_MODEL_NAME = "all-MiniLM-L6-v2"

def chunk_text(text: str, chunk_words: int = 900, overlap_words: int = 120) -> List[str]:
    words = text.split()
    chunks = []
    i = 0
    step = max(1, chunk_words - overlap_words)
    while i < len(words):
        chunks.append(" ".join(words[i:i + chunk_words]))
        i += step
    return chunks

def _collection_name_from_path(file_path: str) -> str:
    base = os.path.basename(file_path).replace(".txt", "")
    return base.replace(" ", "_").replace("-", "_")

def build_collection(db_path: str, collection_name: str):
    os.makedirs(db_path, exist_ok=True)
    client = chromadb.PersistentClient(path=db_path)
    return client.get_or_create_collection(name=collection_name)

def index_document(file_path: str, db_path: str = "chroma_db") -> str:
    collection_name = _collection_name_from_path(file_path)
    collection = build_collection(db_path, collection_name)

    # If already indexed, skip re-indexing
    if collection.count() > 0:
        return collection_name

    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()

    chunks = chunk_text(text)
    embedder = SentenceTransformer(EMBED_MODEL_NAME)
    embeddings = embedder.encode(chunks, normalize_embeddings=True).tolist()

    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"source": os.path.basename(file_path), "chunk_index": i} for i in range(len(chunks))]

    collection.add(ids=ids, documents=chunks, embeddings=embeddings, metadatas=metadatas)
    return collection_name

def retrieve(collection_name: str, query: str, db_path: str = "chroma_db", k: int = 5) -> List[Dict]:
    collection = build_collection(db_path, collection_name)
    embedder = SentenceTransformer(EMBED_MODEL_NAME)
    q_emb = embedder.encode([query], normalize_embeddings=True).tolist()[0]

    res = collection.query(query_embeddings=[q_emb], n_results=k)
    hits = []
    for doc, meta, _id in zip(res["documents"][0], res["metadatas"][0], res["ids"][0]):
        hits.append({"id": _id, "text": doc, "meta": meta})
    return hits
