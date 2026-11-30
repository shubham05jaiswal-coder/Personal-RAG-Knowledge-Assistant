# Personal RAG Knowledge Assistant

A hybrid personal knowledge assistant that lets you search and ask questions across your documents using Retrieval-Augmented Generation (RAG). Run generation locally with Ollama or optionally use OpenAI. Documents, embeddings, and the ChromaDB vector store remain on your machine in the default setup.

## Features

- Ingest PDF (text-based), DOCX, TXT/Markdown, CSV, XLSX/XLS, PPTX, images via Tesseract OCR, public webpages, and exported EML emails.
- Semantic retrieval using Sentence Transformers and ChromaDB.
- Local answer generation with Ollama, with optional OpenAI cloud generation.
- FastAPI backend and Streamlit web interface.
- Source names and retrieval metadata returned with answers.

## Architecture

```text
Browser
  |
Streamlit UI (ui.py)
  |
FastAPI (app/main.py)
  |-- File and website extraction (app/ingest.py)
  |-- Embeddings + vector retrieval (app/rag.py)
  |-- ChromaDB (local persistent store)
  |-- Ollama or OpenAI (answer generation)
```

## Requirements

- Windows 10/11 (the included scripts are Windows batch files) or a Python-compatible platform.
- Python 3.11 64-bit recommended.
- [Ollama](https://ollama.com/download) for local model mode.
- [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) for image OCR.

## Windows installation

Open PowerShell in the repository directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks virtual-environment activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Configure a local Ollama model

In a separate terminal:

```powershell
ollama pull qwen2.5:7b
ollama serve
```

The first application run downloads the configured embedding model (`BAAI/bge-small-en-v1.5`).

## Run the application

Terminal 1 — backend:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 — frontend:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run ui.py
```

Open the Streamlit interface at http://localhost:8501. FastAPI documentation is at http://127.0.0.1:8000/docs.

You can also run `run_backend.bat` and `run_frontend.bat` after installing dependencies and creating `.env`.

## Optional OpenAI mode

Edit your local `.env` file:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Restart the backend. In this mode, retrieved document excerpts are sent to OpenAI for answer generation. Do not use cloud mode with sensitive content unless you have permission to share it. Switch back to `LLM_PROVIDER=ollama` for local generation.

## Configuration

See [`.env.example`](.env.example) for supported settings, including model names, ChromaDB location, upload directory, retrieval count, chunk size, and upload limit.

**Never commit your actual `.env` file or API keys.** The repository includes only the safe template `.env.example`.

## Current limitations

- Email ingestion supports exported `.eml` files; live Gmail/Outlook synchronization is not implemented.
- Website ingestion fetches one public URL at a time; it is not a site crawler and cannot access authenticated pages or paywalls.
- PDF extraction reads embedded text. Scanned PDFs need OCR support, which is not implemented in this starter.
- Image OCR requires Tesseract installed and available on PATH.
- Excel files are indexed as extracted text; advanced spreadsheet calculations and structured querying are not included.
- Per-document deletion/re-indexing, authentication, roles, malware scanning, rate limiting, and automated backups are not implemented.

## Security notes

This is a development starter, not a production-hardened multi-user service. Keep the backend bound to localhost. Before exposing it to a network or the internet, add authentication, authorization, HTTPS, strict upload validation, resource limits, logging, and backups. Review data handling before enabling cloud generation.

## Project structure

```text
Personal-RAG-Knowledge-Assistant/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── ingest.py
│   ├── main.py
│   └── rag.py
├── .env.example
├── .gitignore
├── requirements.txt
├── run_backend.bat
├── run_frontend.bat
└── ui.py
```
## To run it on your PC
git clone https://github.com/shubham05jaiswal-coder/Personal-RAG-Knowledge-Assistant.git
cd Personal-RAG-Knowledge-Assistant

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
Copy-Item .env.example .env

## License

No license has been selected yet. Add a LICENSE file before allowing reuse under explicit open-source terms.
