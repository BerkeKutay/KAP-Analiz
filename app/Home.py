"""Chat page: ask the agent, see the sources and how it got there.

Run with: streamlit run app/Home.py
"""

from __future__ import annotations

import json
import logging

import _bootstrap  # noqa: F401  (must run before kap_agent imports)
import streamlit as st

from kap_agent.agent.loop import AgentResult
from kap_agent.config import load_settings
from kap_agent.ui.examples import EXAMPLES, ExampleStore
from kap_agent.ui.layout import demo_banner, disclaimer, footer, setup_page
from kap_agent.ui.mode import is_demo
from kap_agent.ui.paths import ROOT
from kap_agent.ui.quota import DailyQuota
from kap_agent.ui.sanitize import safe_markdown
from kap_agent.ui.sources import SourceCard, collect_sources
from kap_agent.ui.strings import t

STORE = ExampleStore(ROOT / "data" / "examples" / "answers.json")
QUOTA = DailyQuota(ROOT / "data" / "processed" / "quota.json")


@st.cache_resource(show_spinner="Loading models...")
def get_runtime():
    # Imported here so the demo (no key) never loads chromadb, torch or the Gemini client.
    from kap_agent.ui.runtime import build_runtime

    return build_runtime()


def render_source(card: SourceCard, lang: str) -> None:
    if card.kind == "database":
        with st.expander(f"{card.title}: {card.detail}"):
            st.code(card.detail or "", language="sql" if card.title == "SQL query" else None)
        return
    label = f"{card.company} · {card.title}"
    with st.expander(label):
        if card.section:
            st.caption(card.section)
        if card.reader:
            st.caption(t(lang, f"reader_{card.reader}"))
        for quote in card.quotes:
            st.markdown(f"> {safe_markdown(quote)}")


def render_steps(result: AgentResult, lang: str) -> None:
    if not result.steps:
        st.caption(t(lang, "no_steps"))
    for s in result.steps:
        mark = "error" if s.is_error else "ok"
        st.markdown(f"**{s.index}. `{s.tool}`** · {s.duration_ms:.0f} ms · {mark}")
        if s.tool == "run_sql" and "query" in s.args:
            st.code(str(s.args["query"]), language="sql")
        else:
            st.code(json.dumps(s.args, ensure_ascii=False), language="json")
        st.caption(s.result_summary)
    st.caption(
        t(
            lang,
            "tokens",
            calls=result.llm_calls,
            tin=result.input_tokens,
            tout=result.output_tokens,
        )
    )


def render_answer(result: AgentResult, lang: str, *, cached: bool = False) -> None:
    st.markdown(safe_markdown(result.answer))
    if not result.finished:
        st.warning(t(lang, "step_limit"))
    if cached:
        st.caption(t(lang, "cached"))
    if getattr(result, "grounding", "off") == "corrected":
        st.caption(t(lang, "rechecked"))
    cards = collect_sources(result.steps)
    with st.expander(f"{t(lang, 'sources')} ({len(cards)})", expanded=bool(cards)):
        if not cards:
            st.caption(t(lang, "no_sources"))
        for card in cards:
            render_source(card, lang)
    with st.expander(t(lang, "steps")):
        render_steps(result, lang)


def answer_live(question: str, lang: str) -> tuple[AgentResult | None, str | None]:
    """Run the agent if the quota and key allow. Returns (result, error message)."""
    decision = QUOTA.check(st.session_state["asked"])
    if not decision.allowed:
        return None, decision.reason
    if not load_settings().gemini_api_key:
        return None, t(lang, "no_key")
    try:
        result = get_runtime().ask(question)
    except Exception as exc:  # quota, network, auth: a polite message, not a traceback
        logging.getLogger(__name__).exception("live question failed")
        return None, t(lang, "error", kind=type(exc).__name__)
    st.session_state["asked"] += 1
    QUOTA.record()
    return result, None


def main() -> None:
    lang = setup_page(t("en", "chat_title"))
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("asked", 0)
    demo = is_demo()

    st.title(t(lang, "chat_title"))
    st.markdown(f"#### {t(lang, 'hero_sub')}")
    st.write(t(lang, "chat_intro"))
    if demo:
        demo_banner(lang)
    disclaimer(lang)

    pending: tuple[str, str | None] | None = None
    st.subheader(t(lang, "pick_example"))
    st.caption(t(lang, "examples_note"))
    mine = [ex for ex in EXAMPLES if ex.lang == lang]
    cols = st.columns(2)
    for i, ex in enumerate(mine):
        if cols[i % 2].button(ex.question, key=ex.id, use_container_width=True):
            pending = (ex.question, ex.id)
    if not demo:
        left = max(QUOTA.per_session - st.session_state["asked"], 0)
        st.caption(t(lang, "left", n=left))
        typed = st.chat_input(t(lang, "input"))
        if typed:
            pending = (typed, None)

    if pending:
        question, example_id = pending
        st.session_state["messages"].append({"role": "user", "content": question})
        cached = STORE.get(example_id) if example_id else None
        if cached:
            st.session_state["messages"].append(
                {"role": "assistant", "result": cached, "cached": True}
            )
        else:
            with st.spinner(t(lang, "thinking")):
                result, error = answer_live(question, lang)
            st.session_state["messages"].append(
                {"role": "assistant", "result": result, "error": error}
            )

    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            if msg["role"] == "user":
                st.markdown(safe_markdown(msg["content"]))
            elif msg.get("result"):
                render_answer(msg["result"], lang, cached=msg.get("cached", False))
            else:
                st.error(msg.get("error") or t(lang, "error", kind="unknown"))
    footer(lang)


main()
