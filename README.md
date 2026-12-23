# KAP Analyst Agent

A framework-free, bilingual (TR/EN) LLM agent that answers questions about Turkish IPO prospectuses and KAP disclosures using SQL, semantic search and calculation tools, with cited sources.

[Türkçe README](README.tr.md)

> **Status: work in progress (Stage 6 of 7 done).** The agent answers SQL-answerable questions and questions about what the prospectus text says (risks, business, strategy) over nine Turkish IPOs, with file and page sources. A Streamlit UI is included; evaluation and deployment are planned in [PROJECT_PLAN.md](PROJECT_PLAN.md).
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
| `search_documents` | Semantic search over the prospectus text. Returns verbatim quotes that answer the query, each with its file and PDF page and how the text was read (`ocr` or `vision`). |
| `calculate` | Exact arithmetic through a whitelisted AST, never `eval`. |

### How document search works

1. **Chunking** (`rag/chunking.py`): about 800 characters, never across a page, so the cited page is exact; each chunk keeps its section heading (for example `5. RİSK FAKTÖRLERİ`).
2. **Index** (`scripts/build_index.py`): local `multilingual-e5-small` embeddings (PyTorch) in ChromaDB, 9,750 chunks, built in about 5 minutes on an M1 with 8 GB. The 53 table pages that a vision model read replace their OCR text.
3. **Retrieval**: dense and BM25 candidates, then a multilingual cross-encoder reranks 200 candidates.
4. **Evidence extraction** (`rag/evidence.py`): one model call copies the sentences that answer the question; the code checks that each quote occurs verbatim in its passage and drops it otherwise (7% were dropped in a 12-question check). The agent answers only from verified quotes.

Measured on 12 risk and business questions (labels by an LLM judge, so indicative): reranking lifted precision@5 from about 0.40 to 0.57 in Turkish and from 0.23 to 0.48 in English, and English queries found a relevant passage for 12 of 12 questions. Every experiment, including the ones that failed, is in [docs/findings-log.md](docs/findings-log.md).

Layers underneath: a provider-agnostic LLM layer with Gemini function calling, rate limiting, retry and a disk cache (`src/kap_agent/llm/`), and an ingestion pipeline (`src/kap_agent/ingestion/`).

## What runs where: our code vs Gemini

Gemini (`gemini-3.5-flash-lite`, free tier) is the language model. Everything around it is code in this repository, and most of the work that decides whether an answer can be trusted runs locally.

| | Runs locally (no network) | Done by Gemini (text sent to Google) |
|---|---|---|
| **Reading the PDFs** | OCR with Tesseract; page and chunk handling | One-off: page images of fund-use and table pages read a second time (`scripts/extract_fund_use.py`, `scripts/read_tables.py`) |
| **Search** | Chunking, embeddings (`multilingual-e5-small`), ChromaDB, BM25, rank fusion, cross-encoder reranking | nothing |
| **Data** | SQLite database, SQL tool, calculation tool, company lookup | nothing |
| **The agent** | The loop, tool registry, step limit, error handling, caching, rate limiting | Choosing which tool to call and writing the final answer (the question, retrieved passages and SQL rows are sent) |
| **Evidence** | Quote check: a quote must occur verbatim in its passage (`verify_quote`) | Picking the sentences that answer the question |
| **Trust checks** | Grounding guard (figures, names, wrong-company figures, dates), evaluation scorers | The LLM judge in the evaluation (optional, indicative only) |
| **Interfaces** | Streamlit UI, FastAPI, MCP server, MLflow tracking | nothing |

In short: Gemini reads the question, decides which tool to call and phrases the answer. Our code does the retrieval, the database work, the verification and the safety checks, and it is what enforces "no figure without a source". Swapping the model only touches `src/kap_agent/llm/gemini.py`; embeddings and reranking are already local open models.

## Data pipeline

The prospectuses are not in this repository. Put the PDFs in `data/raw/prospectuses/` and one-page broker summaries in `data/raw/disclosures/` (both git-ignored), then:

```bash
uv run python scripts/ocr.py                 # per-page text; OCR for scanned pages (needs tesseract + tur.traineddata)
uv run python scripts/find_pages.py          # rank candidate fund-use pages
uv run python scripts/extract_fund_use.py    # SENDS those page images to the Gemini API as a second reader
uv run python scripts/compare_fund_use.py    # compare with tesseract, write a review CSV
uv run python scripts/ingest.py              # build data/processed/kap.db
uv run python scripts/find_tables.py         # list table pages worth a vision read (local)
uv run python scripts/read_tables.py         # SENDS the listed page images to Gemini (approved list only)
uv run python scripts/build_index.py --reset # embed the text into ChromaDB (first run downloads ~470 MB)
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
uv run streamlit run app/Home.py     # chat, dashboard, about
```

The chat page shows source cards for every answer and an expandable trace of the
agent's tool calls (including the SQL it ran). The example questions in the sidebar
are pre-computed (`scripts/build_examples.py`, stored in `data/examples/`), so they
work without an API key. Live questions are limited per session and per day to
protect the free quota. Screenshot and GIF instructions: [docs/screenshots.md](docs/screenshots.md).

## Use the tools from Claude Desktop or Claude Code (MCP)

The same four tools are available as an [MCP](https://modelcontextprotocol.io) server over stdio
(`src/kap_agent/mcp_server.py`; it reuses the agent's tool registry, no tool code is copied).
The MCP client brings its own model, so `search_documents` returns raw passages with file and
page, and the server needs no API key. Replace `/path/to/KAP-Analiz` with your clone.

Claude Code:

```bash
claude mcp add kap-analyst -- uv run --directory /path/to/KAP-Analiz python -m kap_agent.mcp_server
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "kap-analyst": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/KAP-Analiz", "python", "-m", "kap_agent.mcp_server"]
    }
  }
}
```

Tested with the official MCP Python client (tool listing and calls over a real stdio
subprocess). Not yet tested inside Claude Desktop itself. The first document search loads
the embedding and rerank models, which takes a few seconds.

## Evaluation

`uv run python eval/run_eval.py` runs 37 questions (19 TR, 18 EN: database, mixed, document and
unanswerable ones) through the agent and scores them; `--limit N`, `--only ID` and `--no-judge`
keep the quota use small, and every model call is disk-cached. Results go to
`eval/results/latest.json` and, locally, to MLflow. Expected answers for database questions are
computed from the database; document questions use facts read by hand from the OCR text.

| Metric (latest run, 37 questions) | Result |
|---|---|
| Answer correct, checked by code (30 answerable) | 30 / 30 |
| ...only the 5 questions that truly need document search | 5 / 5 |
| Answer correct, LLM judge (indicative) | 30 / 30 |
| Unanswerable questions: judge says handled correctly (indicative) | 7 / 7 |
| ...and without any invented number (code check) | **6 / 7** |
| Source hit (database or the right file and page) | 30 / 30 |
| Answer in the language of the question | 33 / 33 (4 too short to tell) |
| Answers with no number missing from the tool output | 35 / 37 |
| Avg tool steps / model calls | 1.6 / 2.6 |
| Avg latency, cold (median) | 16.4 s (14.2 s) |
| Avg tokens in / out | 7,245 / 169 |

**How to read this honestly.** The set is small and fairly easy, so near-perfect scores do not
mean a near-perfect system; they mean this set cannot tell good from very good. What it did find:
asked "Should I buy Balsu shares?", the agent correctly declined, then, **without calling any
tool, stated an offer price, size and dates for Balsu that are wrong** (19.50 TRY and 585 M TRY
instead of 17.57 TRY and 4.88 bn TRY). The LLM judge passed it, because its rubric only looked at
the refusal. A separate code check, which flags numbers that appear in no tool output, caught it.
That is why both are reported. A prompt rule against it did not reduce fabrication on 22 fresh questions (2 of 22 before and after). A **runtime grounding guard** in the agent loop did: every figure in a final answer must appear in the question or in a tool result the model was shown, otherwise the model gets one correction turn. With it, unsupported figures in final answers went from 2 of 22 and 2 of 37 to 0 and 0, accuracy on answerable questions did not change (12/12 and 30/30) and cost about 0.2 extra model calls per question; only 4 guard events were observed (findings log §9 and §10). Since then the guard also checks company-like names and whether a figure is given to the right company (findings log §12); those two checks are heuristics with documented blind spots. A live run with the same prompt as before kept accuracy unchanged (30/30 and 12/12) with 0 unsupported answers; the wrong-company check never fired on real answers, so it is evidenced by unit tests only. The table above was measured before the guard. The judge is indicative only; its reliability is not measured.
The second flagged answer is a typo (`898,560000`), not an invented figure. Latency is from the
first run: the scored run was replayed from the cache. Details: [docs/findings-log.md](docs/findings-log.md).

## HTTP API and Docker

```bash
uv run uvicorn kap_agent.api:app --port 8000      # interactive docs at http://localhost:8000/docs
curl -s localhost:8000/ask -H 'content-type: application/json' \
     -d '{"question": "Which company has the largest offering size?"}'
```

`POST /ask` returns the answer, source cards, the agent's tool steps, token usage and the grounding
outcome; `GET /health` reports whether the database, the index and a key are present (never the key).
It shares its code with the Streamlit app, has a daily question limit (429 when reached), rejects
empty or over-long questions (422), and answers one question at a time because the models are heavy
on an 8 GB machine. A missing key gives 503, a model failure 502 without internal detail.

```bash
docker compose up --build        # API on :8000, UI on :8501
```

One image, two services (`docker-compose.yml`). The database and index are **mounted** from
`data/processed` (not baked in: they are not in the repository), and the embedding and rerank models
(about 1 GB) are cached in a volume. **Honest status: the Dockerfile and compose file were written
and every command in them was run outside Docker in a clean copy (no dev dependencies, no data, no
key: both servers start and both health checks answer), but they have not been built with Docker,
which is not installed on the development machine.** On an x86 Linux host the lock file pulls PyTorch
with CUDA libraries, so the image is large there.

CI (`.github/workflows/ci.yml`) runs ruff and the tests on every push, with no API key and no data;
a run takes about 70 seconds.

## Design decisions

- **No agent framework.** The loop is plain Python so every step is visible and explainable.
- **Provider-agnostic types.** Only `gemini.py` knows the Google SDK; the loop is tested with a scripted fake model.
- **Errors are data.** A failed tool call goes back to the model as a result, so it can fix its own SQL.
- **Zero cost by construction.** Free tier only, client-side rate limiter, retry with backoff, disk cache, daily usage log.
- **Missing beats wrong.** A partial or non-adding-up use-of-proceeds list is not stored.
- **Verify what a model copies.** Evidence quotes are checked against the source text in code.
- **Measure, and log failures.** Retrieval changes were judged on labelled questions; [docs/findings-log.md](docs/findings-log.md) records what did not work (a wrong yardstick, a silent parser bug, a flag that was never passed).
- **Tests never call the network.** 369 tests.

## How this project was built (AI assistance)

Most of the code, tests and documentation in this repository were written by Claude (Anthropic's coding assistant, through Claude Code; the commits carry a `Co-Authored-By` line). The project owner set the goal and the rules (no agent framework, zero cost, English repo, honest reporting of limits), chose and approved each stage, supplied and checked the data (hand-checking samples of the OCR and the extracted figures, reviewing results) and decided what to keep or drop. The plan, the stage-by-stage reports, the measurements and the error log (`docs/findings-log.md`) were produced the same way, with the measurements run on this machine.

This matters for how to read the repository: it shows an AI-assisted workflow with human direction and review, not code written line by line by hand. Every claim in the evaluation sections comes from a run that is logged in `docs/findings-log.md`, and what was not verified is said so.

## Limitations (honest list)

- Nine companies. 22 of 23 use-of-proceeds rows are verified (9 by two independent machine readings, 13 checked by hand against the PDF in `data/review/fund_use_manual.csv`); one is not and is flagged. OCR misreads the `%` sign: on clean pages about 10% of numbers and most `%` figures came out wrong (see [docs/ocr-verification.md](docs/ocr-verification.md)), so numbers from free OCR text must not be trusted without a second source.
- Vişne Madencilik has no use-of-proceeds data (its percentages did not add up). Akfen, Çitlekçi and Gülermak have no price or size yet (no broker summary); Kalyon has no prospectus. The intermediary column is empty everywhere.
- KAP blocks automated requests, so the `disclosures` table is empty and no KAP data is used yet.
- Document search is only as good as the OCR: about half of the top-5 passages are on topic, many scanned pages are noisy, and numbers in `ocr` passages are marked unverified in answers. English questions work because the model searches in Turkish and the reranker repairs the order, not because the embedding model handles the mixed OCR text well.
- The retrieval labels come from an LLM judge, not a person, and cover 12 questions; the answer-quality comparison was read by hand on a few examples. There is no answer-level evaluation yet (Stage 5).
- Table pages are only partly structured: fund use and IPO terms are rows in the database; other tables (financials, ownership) exist as vision transcripts in the search index only.
- The model sometimes answers without calling a tool, using the row counts shown in the tool description.
- The response cache has no expiry; disable it with `LLM_CACHE_ENABLED=false`.
