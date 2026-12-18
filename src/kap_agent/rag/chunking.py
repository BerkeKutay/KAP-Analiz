"""Split prospectus pages into chunks that remember where they came from.

A chunk never crosses a page boundary, so "source file + page" in an answer is exact.
Each chunk also carries the section heading in force (for example "RİSK FAKTÖRLERİ"), which
helps both the embedding and the reader of the answer.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

CHUNK_CHARS = 800
OVERLAP_CHARS = 120
MIN_PAGE_CHARS = 80  # shorter pages (blank, a lone stamp, a cover) carry nothing to search

# SPK prospectuses number their sections ("5. RİSK FAKTÖRLERİ", "19. ANA PAY SAHİPLERİ").
# Unnumbered capital lines are mostly OCR noise ("THINS PEER"), so they are not headings.
_HEADING = re.compile(r"^\d{1,2}(?:\.\d{1,2}){0,2}\.\s+[A-ZÇĞİÖŞÜ][A-ZÇĞİÖŞÜ0-9 ,&'/()\-.]{4,80}$")


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    company: str  # ticker, for example "BALSU"
    source_file: str  # for example "BALSU_prospectus.pdf"
    page: int  # 1-based PDF page
    section: str  # heading in force, or ""
    reader: str  # "ocr" (Tesseract) or "vision" (Gemini)


def detect_heading(line: str) -> str | None:
    line = line.strip()
    if len(line) < 6 or len(line) > 90:
        return None
    if not _HEADING.match(line):
        return None
    words = [w for w in re.split(r"[^A-Za-zÇĞİÖŞÜçğıöşü]+", line) if len(w) >= 3]
    return line if len(words) >= 2 else None


def clean_vision_text(text: str) -> str:
    """Merged table cells come back repeated ("A | A | A"); keep one copy of each run."""
    out = []
    for line in text.splitlines():
        cells: list[str] = []
        for cell in line.split(" | "):
            if not cells or cells[-1] != cell:
                cells.append(cell)
        out.append(" | ".join(cells))
    return "\n".join(out)


def _split_long(line: str, size: int) -> list[str]:
    """A single very long line (a flattened table row) is cut at spaces."""
    parts, current = [], ""
    for word in line.split(" "):
        if current and len(current) + len(word) + 1 > size:
            parts.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        parts.append(current)
    return parts


def chunk_page(
    text: str,
    *,
    company: str,
    source_file: str,
    page: int,
    reader: str,
    section: str = "",
    size: int = CHUNK_CHARS,
    overlap: int = OVERLAP_CHARS,
) -> tuple[list[Chunk], str]:
    """Chunks of one page plus the heading in force at its end (for the next page)."""
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = detect_heading(line)
        if heading:
            section = heading
        lines.extend(_split_long(line, size) if len(line) > size else [line])
    if sum(len(ln) for ln in lines) < MIN_PAGE_CHARS:
        return [], section

    chunks: list[Chunk] = []
    current: list[str] = []

    def flush() -> None:
        body = "\n".join(current).strip()
        if body:
            digest = hashlib.sha1(body.encode("utf-8")).hexdigest()[:10]
            chunk_id = f"{source_file}:{page}:{len(chunks)}:{digest}"
            chunks.append(Chunk(chunk_id, body, company, source_file, page, section, reader))

    for line in lines:
        if current and sum(len(c) + 1 for c in current) + len(line) > size:
            flush()
            # carry the tail of the previous chunk so a sentence cut in two stays findable
            tail: list[str] = []
            for prev in reversed(current):
                if sum(len(t) + 1 for t in tail) + len(prev) > overlap:
                    break
                tail.insert(0, prev)
            current = tail
        current.append(line)
    flush()
    return chunks, section
