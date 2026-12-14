import re
from typing import Iterable


WHITESPACE_RE = re.compile(r"\s+")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")
WORD_RE = re.compile(r"\b[\w'-]+\b", flags=re.UNICODE)


def normalize_whitespace(text: str) -> str:
    # Preserve paragraph breaks, normalize spaces within lines.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text)]
    cleaned = []
    for p in paragraphs:
        if not p:
            continue
        lines = [WHITESPACE_RE.sub(" ", line).strip() for line in p.split("\n")]
        lines = [ln for ln in lines if ln]
        cleaned.append("\n".join(lines))
    return "\n\n".join(cleaned).strip()


def split_sentences(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    # Simple heuristic splitter; good enough for backend processing.
    parts = SENTENCE_SPLIT_RE.split(text)
    out = []
    for p in parts:
        p = p.strip()
        if p:
            out.append(p)
    return out if out else [text]


def split_paragraphs(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def _trim_span(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def _push_paragraph(out: list[dict], text: str, start: int, end: int) -> None:
    start, end = _trim_span(text, start, end)
    if start >= end:
        return
    out.append({"index": len(out), "text": text[start:end], "start": start, "end": end})


def split_paragraphs_with_offsets(text: str) -> list[dict]:
    """Split text into paragraphs while retaining absolute character offsets.

    Offsets index into the exact input string so callers (detector, PDF report)
    can highlight the precise analyzed segments without re-tokenizing.
    """
    if not text or not text.strip():
        return []
    out: list[dict] = []
    cursor = 0
    for match in re.finditer(r"\n[ \t]*\n", text):
        _push_paragraph(out, text, cursor, match.start())
        cursor = match.end()
    _push_paragraph(out, text, cursor, len(text))
    return out


def split_sentences_with_offsets(text: str) -> list[dict]:
    """Split text into sentences with paragraph index and absolute offsets."""
    if not text or not text.strip():
        return []

    out: list[dict] = []
    for paragraph in split_paragraphs_with_offsets(text):
        paragraph_text = paragraph["text"]
        base = paragraph["start"]
        boundaries = list(SENTENCE_SPLIT_RE.finditer(paragraph_text))
        starts = [0] + [b.end() for b in boundaries]
        ends = [b.start() for b in boundaries] + [len(paragraph_text)]
        for rel_start, rel_end in zip(starts, ends):
            rel_start, rel_end = _trim_span(paragraph_text, rel_start, rel_end)
            if rel_start >= rel_end:
                continue
            out.append(
                {
                    "index": len(out),
                    "text": paragraph_text[rel_start:rel_end],
                    "start": base + rel_start,
                    "end": base + rel_end,
                    "paragraph_index": paragraph["index"],
                }
            )
    return out


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def char_count(text: str) -> int:
    return len(text)


def clamp(n: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, n))


def protect_terms(text: str, terms: Iterable[str]) -> tuple[str, dict[str, str]]:
    """
    Replace protected terms with placeholders to prevent accidental modification.
    Returns (protected_text, mapping).
    """
    mapping: dict[str, str] = {}
    protected = text
    # Sort by length desc to avoid partial overlaps.
    unique = []
    seen = set()
    for t in terms:
        t = (t or "").strip()
        if not t:
            continue
        key = t.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(t)
    unique.sort(key=len, reverse=True)
    for i, term in enumerate(unique):
        placeholder = f"__PROTECTED_TERM_{i}__"
        # Case-sensitive first, then case-insensitive fallback.
        pattern = re.compile(re.escape(term))
        if pattern.search(protected):
            protected = pattern.sub(placeholder, protected)
            mapping[placeholder] = term
        else:
            pattern_i = re.compile(re.escape(term), flags=re.IGNORECASE)
            if pattern_i.search(protected):
                protected = pattern_i.sub(placeholder, protected)
                mapping[placeholder] = term
    return protected, mapping


def restore_terms(text: str, mapping: dict[str, str]) -> str:
    restored = text
    for placeholder, term in mapping.items():
        restored = restored.replace(placeholder, term)
    return restored


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Chunk text by paragraphs/sentences while respecting a rough char limit."""
    if len(text) <= chunk_size:
        return [text]
    paragraphs = split_paragraphs(text)
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        # If a single paragraph is huge, split by sentences.
        units = [para] if len(para) <= chunk_size else split_sentences(para)
        for unit in units:
            candidate = (current + "\n\n" + unit).strip() if current else unit
            if len(candidate) <= chunk_size:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                # if unit itself is too big, hard-split
                if len(unit) > chunk_size:
                    start = 0
                    while start < len(unit):
                        end = min(len(unit), start + chunk_size)
                        chunks.append(unit[start:end].strip())
                        start = max(end - overlap, end)
                    current = ""
                else:
                    current = unit
    if current:
        chunks.append(current)

    if overlap > 0 and len(chunks) > 1:
        # Add light overlap context (prefix) to help continuity; we keep it simple.
        overlapped = [chunks[0]]
        for i in range(1, len(chunks)):
            prev = overlapped[-1]
            tail = prev[-overlap:] if len(prev) > overlap else prev
            # avoid duplicating if already present
            if tail and not chunks[i].startswith(tail):
                overlapped.append((tail + " " + chunks[i]).strip())
            else:
                overlapped.append(chunks[i])
        return overlapped
    return chunks
