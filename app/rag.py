import uuid

import chromadb
import requests
from openai import OpenAI
from sentence_transformers import SentenceTransformer

from . import config
from .ingest import chunk_text

_embedder = None
_client = None
_collection = None


def get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=str(config.CHROMA_PATH))
        _collection = _client.get_or_create_collection(
            "personal_knowledge", metadata={"hnsw:space": "cosine"}
        )
    return _collection


def embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(config.EMBEDDING_MODEL)
    return _embedder


def index_text(text: str, source: str, source_type: str) -> int:
    chunks = chunk_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
    if not chunks:
        raise ValueError("No content to index.")

    vectors = embedder().encode(chunks, normalize_embeddings=True).tolist()
    ids = [str(uuid.uuid4()) for _ in chunks]
    metadata = [
        {"source": source[:500], "source_type": source_type, "chunk": index}
        for index in range(len(chunks))
    ]
    get_collection().add(
        ids=ids, documents=chunks, embeddings=vectors, metadatas=metadata
    )
    return len(chunks)


def retrieve(question: str) -> list[dict]:
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return []

    vector = embedder().encode([question], normalize_embeddings=True).tolist()
    result = collection.query(
        query_embeddings=vector,
        n_results=min(config.TOP_K, count),
        include=["documents", "metadatas", "distances"],
    )
    documents = result.get("documents", [[]])[0]
    metadata = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]
    return [
        {
            "text": document,
            "source": meta.get("source", "unknown"),
            "type": meta.get("source_type", "unknown"),
            "distance": round(float(distance), 4),
        }
        for document, meta, distance in zip(documents, metadata, distances)
    ]


def generate_answer(question: str, contexts: list[dict]) -> str:
    context = "\n\n".join(
        f"[Source {index + 1}: {item['source']}]\n{item['text']}"
        for index, item in enumerate(contexts)
    )
    system = (
        "You are a careful personal knowledge assistant. Answer using supplied "
        "context only. If the answer is absent, say so. Do not invent facts. "
        "Cite evidence as [Source 1], etc."
    )
    prompt = f"CONTEXT:\n{context}\n\nQUESTION:\n{question}\n\nAnswer with source citations."

    if config.LLM_PROVIDER == "openai":
        if not config.OPENAI_API_KEY:
            raise RuntimeError("Set OPENAI_API_KEY in .env")
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""

    if config.LLM_PROVIDER != "ollama":
        raise RuntimeError("LLM_PROVIDER must be 'ollama' or 'openai'.")

    response = requests.post(
        f"{config.OLLAMA_BASE_URL}/api/chat",
        json={
            "model": config.OLLAMA_MODEL,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def answer_question(question: str) -> dict:
    contexts = retrieve(question)
    if not contexts:
        return {
            "answer": "Knowledge base is empty. Add a document or website first.",
            "sources": [],
        }
    return {
        "answer": generate_answer(question, contexts),
        "sources": [
            {
                "source": item["source"],
                "type": item["type"],
                "distance": item["distance"],
            }
            for item in contexts
        ],
    }
