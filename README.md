# KAP Analyst Agent

A framework-free, bilingual (TR/EN) LLM agent that answers questions about Turkish IPO prospectuses and KAP disclosures using SQL, semantic search and calculation tools, with cited sources.

[Türkçe README](README.tr.md)

> **Status: work in progress (Stage 0 of 7).** Only the LLM layer exists so far. The agent, data pipeline, UI, evaluation and deployment are planned in [PROJECT_PLAN.md](PROJECT_PLAN.md).
>
> This is a portfolio project, not investment advice.

## What exists today

A provider-agnostic LLM layer (`src/kap_agent/llm/`) built to live inside the Gemini free tier:

| Module | Purpose |
|---|---|
| `base.py` | Provider-independent types (`Message`, `ToolSpec`, `ToolCall`, `ToolResult`, `LLMResponse`) and the `LLMClient` interface |
| `gemini.py` | Gemini implementation with function calling, retry with exponential backoff, and thought-signature round-tripping |
| `rate_limiter.py` | Client-side sliding-window requests-per-minute limiter |
| `cache.py` | On-disk response cache keyed by model, system prompt, messages and tool schemas |
| `usage.py` | Per-day request and token counter |

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and a free [Google AI Studio](https://aistudio.google.com/apikey) key from a project **without billing attached**.

```bash
uv sync
cp .env.example .env        # then put your key in .env (never in .env.example)
uv run python scripts/hello_llm.py   # run twice: the second run is served from cache
uv run pytest
```

Model ids change over time. `.env.example` shows how to list the models your key can use.

## Design decisions

- **No agent framework.** The agent loop will be plain Python so every step is visible and explainable.
- **Provider-agnostic types.** Only `gemini.py` knows about the Google SDK; swapping providers or mocking the LLM in tests does not touch agent code.
- **Zero cost by construction.** Free tier only, a client-side rate limiter to avoid 429s, retry with backoff for the ones that still happen, a disk cache so repeated calls cost no quota, and a daily usage log. If the server asks to wait longer than a minute (daily quota), the client gives up instead of sleeping.
- **Tests never call the network.** Gemini is mocked with real SDK response types.

## Limitations

- No agent, data, retrieval or UI yet.
- The response cache has no expiry; disable it with `LLM_CACHE_ENABLED=false`.
- Free-tier quotas change; set `GEMINI_RPM` from the limits shown in AI Studio.
