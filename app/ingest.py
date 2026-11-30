from email import policy
from email.parser import BytesParser
from pathlib import Path
import re
from urllib.parse import urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from docx import Document
from PIL import Image
from pptx import Presentation
from pypdf import PdfReader
import pytesseract

SUPPORTED = {
    ".pdf", ".docx", ".txt", ".md", ".csv", ".xlsx", ".xls", ".pptx",
    ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".eml",
}


def extract_file(path: Path | str) -> str:
    path = Path(path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    elif ext == ".docx":
        doc = Document(str(path))
        parts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    elif ext in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8", errors="ignore")
    elif ext in {".csv", ".xlsx", ".xls"}:
        if ext == ".csv":
            text = pd.read_csv(path).fillna("").to_csv(index=False)
        else:
            workbook = pd.ExcelFile(path)
            parts = []
            for sheet in workbook.sheet_names:
                frame = pd.read_excel(path, sheet_name=sheet).fillna("")
                parts.append(f"Sheet: {sheet}\n{frame.to_csv(index=False)}")
            text = "\n\n".join(parts)
    elif ext == ".pptx":
        presentation = Presentation(str(path))
        parts = []
        for number, slide in enumerate(presentation.slides, 1):
            values = [
                shape.text for shape in slide.shapes
                if getattr(shape, "has_text_frame", False) and shape.text.strip()
            ]
            parts.append(f"Slide {number}\n" + "\n".join(values))
        text = "\n\n".join(parts)
    elif ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        text = pytesseract.image_to_string(Image.open(path))
    elif ext == ".eml":
        message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        body = []
        for part in message.walk():
            if part.get_content_type() == "text/plain":
                try:
                    body.append(part.get_content())
                except Exception:
                    continue
        text = (
            f"Subject: {message.get('subject', '')}\n"
            f"From: {message.get('from', '')}\n"
            f"To: {message.get('to', '')}\n"
            f"Date: {message.get('date', '')}\n\n" + "\n".join(body)
        )
    else:
        raise ValueError(f"Unsupported extension: {ext}")

    if not text.strip():
        raise ValueError("No text extracted. Scanned PDFs need OCR support.")
    return text


def extract_website(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Enter a valid http(s) URL.")

    response = requests.get(
        url, timeout=20, headers={"User-Agent": "PersonalRAG/1.0"}
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    title = soup.title.get_text(" ", strip=True) if soup.title else url
    text = soup.get_text("\n", strip=True)
    if not text.strip():
        raise ValueError("No readable page text found.")
    return f"Website: {title}\nURL: {url}\n\n{text}"


def chunk_text(text: str, size: int = 900, overlap: int = 150) -> list[str]:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if overlap >= size:
        raise ValueError("Overlap must be smaller than chunk size.")

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + size // 2, end)
            if boundary > start:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks
