"""Per-page text extraction for prospectus PDFs, with OCR fallback for scanned pages.

Many SPK-approved prospectuses are scanned images: the only real text on a page is the
SPK verification stamp. For each page we use the PDF text layer when it has enough
content, otherwise we render the page and run tesseract. One .txt file is written per
page, so an interrupted run resumes where it stopped.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import time
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pymupdf

logger = logging.getLogger(__name__)

# Lines of the SPK verification stamp that sit in the text layer of scanned pages too.
# OCR garbles them ("Doğrulama Kodu;", "pk.gov.tr/dokuman-dogrulama"), so the patterns are
# loose; the URL pattern is limited to short lines so real content is never dropped.
_STAMP_PATTERNS = (
    re.compile(r"^\s*Do.rulama\s+Kodu\W.*$", re.IGNORECASE),
    re.compile(r"^(?=.{0,90}$).*dokuman.{0,2}dogrulama.*$", re.IGNORECASE),
)
MIN_TEXT_CHARS = 200  # below this (after removing the stamp) a page counts as scanned
DEFAULT_DPI = 200
DEFAULT_LANG = "tur+eng"

Method = Literal["text", "ocr", "skipped"]


@dataclass(frozen=True)
class PageResult:
    page: int  # 1-based
    method: Method
    chars: int


def strip_stamp(text: str) -> str:
    """Remove SPK verification-stamp lines so they do not count as page content."""
    kept = [ln for ln in text.splitlines() if not any(p.match(ln) for p in _STAMP_PATTERNS)]
    return "\n".join(kept).strip()


def page_path(out_dir: Path, page: int) -> Path:
    return out_dir / f"page_{page:04d}.txt"


def tesseract_ocr(png: bytes, tessdata: Path | None, lang: str = DEFAULT_LANG) -> str:
    """Run tesseract on PNG bytes (via stdin) and return the recognised text."""
    env = {**os.environ, "OMP_THREAD_LIMIT": "1"}  # one thread per process; we parallelise pages
    if tessdata is not None:
        env["TESSDATA_PREFIX"] = str(tessdata)
    proc = subprocess.run(
        ["tesseract", "stdin", "stdout", "-l", lang, "--psm", "3"],
        input=png,
        capture_output=True,
        env=env,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"tesseract failed: {proc.stderr.decode(errors='replace')[:300]}")
    return proc.stdout.decode("utf-8", errors="replace").strip()


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)  # a crash never leaves a half-written page file


def process_page(
    pdf_path: Path,
    page_no: int,
    out_dir: Path,
    tessdata: Path | None = None,
    dpi: int = DEFAULT_DPI,
    force: bool = False,
) -> PageResult:
    """Extract one page (1-based) to out_dir/page_NNNN.txt and report how it was done."""
    target = page_path(out_dir, page_no)
    if target.exists() and not force:
        return PageResult(page_no, "skipped", len(target.read_text(encoding="utf-8")))

    with pymupdf.open(pdf_path) as doc:
        page = doc[page_no - 1]
        layer = strip_stamp(page.get_text())
        if len(layer) >= MIN_TEXT_CHARS:
            text, method = layer, "text"
        else:
            # Gray 200 dpi A4 is ~4 MB: small enough to render one page at a time.
            png = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY).tobytes("png")
            text, method = strip_stamp(tesseract_ocr(png, tessdata)), "ocr"

    _write_atomic(target, text)
    return PageResult(page_no, method, len(text))


def _process_page_args(args: tuple) -> PageResult:
    return process_page(*args)  # top-level so ProcessPoolExecutor can pickle it


def process_pdf(
    pdf_path: Path,
    out_root: Path,
    pages: Iterable[int] | None = None,
    tessdata: Path | None = None,
    dpi: int = DEFAULT_DPI,
    workers: int = 1,
    force: bool = False,
) -> list[PageResult]:
    """Process a PDF into out_root/<pdf stem>/page_NNNN.txt. `pages` is 1-based."""
    out_dir = out_root / pdf_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf_path) as doc:
        total = doc.page_count
    wanted = [p for p in (pages if pages is not None else range(1, total + 1)) if 1 <= p <= total]

    jobs = [(pdf_path, p, out_dir, tessdata, dpi, force) for p in wanted]
    started = time.perf_counter()
    results: list[PageResult] = []

    def log_progress() -> None:
        done = len(results)
        if done % 25 == 0 or done == len(jobs):
            logger.info(
                "%s: %d/%d pages (%.0fs)",
                pdf_path.name,
                done,
                len(jobs),
                time.perf_counter() - started,
            )

    if workers <= 1:
        for job in jobs:
            results.append(process_page(*job))
            log_progress()
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for result in pool.map(_process_page_args, jobs):  # keeps page order
                results.append(result)
                log_progress()
    return results
