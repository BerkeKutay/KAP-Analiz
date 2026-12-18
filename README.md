# KAP Analyst Agent

A framework-free, bilingual (TR/EN) LLM agent that answers questions about Turkish IPO prospectuses and KAP disclosures using SQL, semantic search and calculation tools, with cited sources.

[Türkçe README](README.tr.md)

> **Status: work in progress (Stage 1 of 7 done).** The agent answers SQL-answerable questions over nine Turkish IPOs. Semantic search over the prospectus text, a UI, evaluation and deployment are planned in [PROJECT_PLAN.md](PROJECT_PLAN.md).
>
> This is a portfolio project, not investment advice.

## What it does today

```bash
uv run python -m kap_agent.cli --trace "Balsu ve Mopaş'ın halka arz büyüklükleri arasındaki fark kaç TL?"
```

The model decides which tools to call; plain Python runs them and feeds the results back (`src/kap_agent/agent/loop.py`, about 60 lines, max 8 steps, every tool call is traced):

| Tool | Purpose |
|---|---|
| `run_sql` | Read-only SQL over the IPO database. The schema is read from the database and put into the tool description. Writes are rejected in four layers (read-only connection, SQLite authorizer, single SELECT/WITH statement, row and time caps). |
| `get_company_info` | One call for a company: IPO terms, use of proceeds, source documents. Matches tickers and names ignoring case and Turkish letters. |
| `calculate` | Exact arithmetic through a whitelisted AST, never `eval`. |

Layers underneath: a provider-agnostic LLM layer with Gemini function calling, rate limiting, retry and a disk cache (`src/kap_agent/llm/`), and an ingestion pipeline (`src/kap_agent/ingestion/`).

## Data pipeline

The prospectuses are not in this repository. Put the PDFs in `data/raw/prospectuses/` and one-page broker summaries in `data/raw/disclosures/` (both git-ignored), then:

```bash
uv run python scripts/ocr.py                 # per-page text; OCR for scanned pages (needs tesseract + tur.traineddata)
uv run python scripts/find_pages.py          # rank candidate fund-use pages
uv run python scripts/extract_fund_use.py    # SENDS those page images to the Gemini API as a second reader
uv run python scripts/compare_fund_use.py    # compare with tesseract, write a review CSV
uv run python scripts/ingest.py              # build data/processed/kap.db
```

Most SPK prospectuses are scanned images, and tesseract misreads digits inside table cells (for example `%55-%65` came out as `455-9965`). So a number is never trusted on one reading:

- a vision model reads the fund-use pages as an independent second reader;
- the two readings are compared line by line; agreement (or a human check recorded in a CSV) sets `verified = 1`;
- percentages must be able to add up to 100, otherwise the company's fund use is not stored at all;
- every figure keeps its source file and page, and the agent may only cite sources the tools return;
- anything unreadable stays `NULL` and the agent says it does not know.

Details and measurements: [docs/ocr-verification.md](docs/ocr-verification.md).

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and a free [Google AI Studio](https://aistudio.google.com/apikey) key from a project **without billing attached**.

```bash
uv sync
cp .env.example .env        # then put your key in .env (never in .env.example)
uv run pytest
```

## Design decisions

- **No agent framework.** The loop is plain Python so every step is visible and explainable.
- **Provider-agnostic types.** Only `gemini.py` knows the Google SDK; the loop is tested with a scripted fake model.
- **Errors are data.** A failed tool call goes back to the model as a result, so it can fix its own SQL.
- **Zero cost by construction.** Free tier only, client-side rate limiter, retry with backoff, disk cache, daily usage log.
- **Missing beats wrong.** A partial or non-adding-up use-of-proceeds list is not stored.
- **Tests never call the network.** 213 tests.

## Limitations (honest list)

- Nine companies. 22 of 23 use-of-proceeds rows are verified (9 by two independent machine readings, 13 checked by hand against the PDF in `data/review/fund_use_manual.csv`); one is not and is flagged. OCR misreads the `%` sign: on clean pages about 10% of numbers and most `%` figures came out wrong (see [docs/ocr-verification.md](docs/ocr-verification.md)), so numbers from free OCR text must not be trusted without a second source.
- Vişne Madencilik has no use-of-proceeds data (its percentages did not add up). Akfen, Çitlekçi and Gülermak have no price or size yet (no broker summary); Kalyon has no prospectus. The intermediary column is empty everywhere.
- KAP blocks automated requests, so the `disclosures` table is empty and no KAP data is used yet.
- No semantic search over prospectus text yet (Stage 2). Questions about risks or business descriptions cannot be answered.
- The model sometimes answers without calling a tool, using the row counts shown in the tool description.
- The response cache has no expiry; disable it with `LLM_CACHE_ENABLED=false`.
