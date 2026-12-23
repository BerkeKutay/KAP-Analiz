"""Would neighbour expansion help? Local measurement, no Gemini.

For every hard document question whose expected figure is printed on a cited page, search with
the production setting (hybrid + reranker, pool 200, filtered to the cited company, the question
text as the query) and ask: is the figure in the text of the top-5 chunks? And if not, is it in a
chunk next to one of them (same company and page, +-1 chunk)? This measures the potential gain,
not answer quality.

Usage: python scripts/eval_neighbors.py [--index-dir data/processed/chroma] [--k 5] [--window 1]
"""

import argparse
import json
from pathlib import Path

from kap_agent.numbers import extract_numbers
from kap_agent.rag.embedder import E5Embedder
from kap_agent.rag.index import _collection, search
from kap_agent.rag.rerank import CrossEncoderReranker

ROOT = Path(__file__).resolve().parent.parent


def has_figure(text: str, wanted: list[float], tol: float) -> bool:
    return any(
        abs(v - w) <= tol * max(abs(w), 1e-9)
        for cands in extract_numbers(text)
        for v in cands
        for w in wanted
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index-dir", type=Path, default=ROOT / "data/processed/chroma")
    ap.add_argument("--questions", type=Path, default=ROOT / "eval/questions_docs_hard.jsonl")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--window", type=int, default=1)
    args = ap.parse_args()
    col = _collection(args.index_dir)
    emb, rer = E5Embedder(), CrossEncoderReranker()

    def page_chunks(source: str, page: int) -> list[tuple[int, str]]:
        got = col.get(
            where={"$and": [{"source_file": source}, {"page": page}]}, include=["documents"]
        )
        rows = [
            (int(i.split(":")[2]), d) for i, d in zip(got["ids"], got["documents"], strict=True)
        ]
        return sorted(rows)

    rows = []
    for line in args.questions.read_text().splitlines():
        q = json.loads(line)
        exp = q["expected"]
        if exp["kind"] != "number" or len(q["sources"]) != 1:
            continue
        src = q["sources"][0]
        wanted, tol = exp["any_of"], exp.get("rel_tol", 0.005)
        # keep only questions whose figure is really printed on a cited page
        on_page = any(
            has_figure(t, wanted, tol) for p in src["pages"] for _, t in page_chunks(src["file"], p)
        )
        if not on_page:
            continue
        ticker = src["file"].split("_")[0]
        hits = search(
            args.index_dir,
            emb,
            q["question"],
            top_k=args.k,
            company=ticker,
            reranker=rer,
            pool=200,
            rerank_pool=200,
        )
        direct = any(has_figure(h.text, wanted, tol) for h in hits)
        chars = sum(len(h.text) for h in hits)
        extra, via_neighbour = 0, False
        seen = set()
        for h in hits:
            chunks = page_chunks(h.source_file, h.page)
            idx = next((i for i, t in chunks if t == h.text), None)
            if idx is None:
                continue
            for i, t in chunks:
                if 0 < abs(i - idx) <= args.window and (h.source_file, h.page, i) not in seen:
                    seen.add((h.source_file, h.page, i))
                    if not any(t == x.text for x in hits):
                        extra += len(t)
                        via_neighbour |= has_figure(t, wanted, tol)
        rows.append(
            (
                q["id"],
                direct,
                via_neighbour and not direct,
                chars,
                extra,
                any(h.page in src["pages"] for h in hits),
            )
        )
        print(
            f"{q['id']:6} page_hit={rows[-1][5]!s:5} figure_in_top{args.k}={direct!s:5} "
            f"only_via_neighbour={rows[-1][2]!s:5} chars={chars} +neighbour_chars={extra}"
        )
    n = len(rows)
    print(f"\n{n} questions with the figure on a cited page")
    print(f"figure in top-{args.k} text:            {sum(r[1] for r in rows)}/{n}")
    print(f"extra, only via neighbours (+-{args.window}):  {sum(r[2] for r in rows)}/{n}")
    shown = sum(r[3] for r in rows) / n
    added = sum(r[4] for r in rows) / n
    print(f"avg text shown: {shown:.0f} chars; neighbours add {added:.0f}")


if __name__ == "__main__":
    main()
