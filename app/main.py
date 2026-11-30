from pathlib import Path
import sqlite3
import uuid

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from . import config
from .ingest import SUPPORTED, extract_file, extract_website
from .rag import answer_question, get_collection, index_text

app = FastAPI(title="Personal RAG API", version="1.0.0")
DB = config.BASE_DIR / "data" / "registry.sqlite3"


def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            name TEXT,
            source_type TEXT,
            chunks INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    connection.commit()
    return connection


class Question(BaseModel):
    question: str


class Website(BaseModel):
    url: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "provider": config.LLM_PROVIDER,
        "collection_count": get_collection().count(),
    }


@app.post("/ingest/file")
async def ingest_file(file: UploadFile = File(...)):
    name = Path(file.filename or "upload").name
    extension = Path(name).suffix.lower()
    if extension not in SUPPORTED:
        raise HTTPException(400, f"Unsupported file type: {extension}")

    content = await file.read()
    if len(content) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, "File exceeds upload limit.")

    stored = config.UPLOAD_DIR / f"{uuid.uuid4().hex}_{name}"
    stored.write_bytes(content)
    try:
        extracted_text = extract_file(stored)
        chunk_count = index_text(extracted_text, name, extension.lstrip("."))
        connection = db()
        connection.execute(
            "INSERT INTO documents(id,name,source_type,chunks) VALUES(?,?,?,?)",
            (stored.stem, name, extension.lstrip("."), chunk_count),
        )
        connection.commit()
        connection.close()
        return {"message": "Indexed successfully", "name": name, "chunks": chunk_count}
    except Exception as error:
        stored.unlink(missing_ok=True)
        raise HTTPException(500, str(error)) from error


@app.post("/ingest/website")
def ingest_website(item: Website):
    try:
        extracted_text = extract_website(item.url)
        chunk_count = index_text(extracted_text, item.url, "website")
        connection = db()
        connection.execute(
            "INSERT INTO documents(id,name,source_type,chunks) VALUES(?,?,?,?)",
            (uuid.uuid4().hex, item.url, "website", chunk_count),
        )
        connection.commit()
        connection.close()
        return {"message": "Website indexed", "url": item.url, "chunks": chunk_count}
    except Exception as error:
        raise HTTPException(400, str(error)) from error


@app.post("/chat")
def chat(item: Question):
    if not item.question.strip():
        raise HTTPException(400, "Question cannot be empty.")
    try:
        return answer_question(item.question)
    except Exception as error:
        raise HTTPException(500, str(error)) from error


@app.get("/documents")
def documents():
    connection = db()
    rows = connection.execute(
        "SELECT id,name,source_type,chunks,created_at "
        "FROM documents ORDER BY created_at DESC"
    ).fetchall()
    connection.close()
    return [
        {
            "id": row[0],
            "name": row[1],
            "type": row[2],
            "chunks": row[3],
            "created_at": row[4],
        }
        for row in rows
    ]
