from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from pypdf import PdfReader

from app.processing.text_utils import word_count, char_count


MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def _safe_filename(name: str) -> str:
    name = Path(name or "upload").name
    # keep simple safe chars
    cleaned = "".join(ch for ch in name if ch.isalnum() or ch in ("-", "_", ".", " ")).strip()
    return cleaned or "upload"


def extract_text_from_bytes(filename: str, data: bytes) -> dict:
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise ValueError(f"File too large ({len(data)} bytes). Max allowed is {MAX_FILE_SIZE_BYTES} bytes.")

    filename = _safe_filename(filename)
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")

    warnings: list[str] = []
    page_count: int | None = None
    text = ""

    if ext == ".txt" or ext == ".md":
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1", errors="ignore")
            warnings.append("File was not UTF-8; decoded with fallback encoding.")
        page_count = None

    elif ext == ".docx":
        doc = Document(io.BytesIO(data))
        parts: list[str] = []
        for para in doc.paragraphs:
            t = para.text.strip()
            if t:
                parts.append(t)
        # also extract table text simply
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        text = "\n\n".join(parts)
        page_count = None

    elif ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        page_count = len(reader.pages)
        parts = []
        for page in reader.pages:
            try:
                page_text = page.extract_text() or ""
            except Exception:
                page_text = ""
                warnings.append("Some PDF pages could not be extracted fully.")
            if page_text.strip():
                parts.append(page_text.strip())
        text = "\n\n".join(parts).strip()
        if not text:
            warnings.append(
                "No extractable text found in this PDF. It may be scanned/image-only. OCR is not enabled in this build."
            )

    text = text.strip()
    return {
        "filename": filename,
        "file_type": ext.lstrip("."),
        "char_count": char_count(text),
        "word_count": word_count(text),
        "page_count": page_count,
        "text": text,
        "warnings": warnings,
    }
