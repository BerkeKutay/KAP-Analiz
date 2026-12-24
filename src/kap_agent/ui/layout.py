"""Streamlit pieces shared by every page: language switch, disclaimer, page setup."""

from __future__ import annotations

import streamlit as st

from kap_agent.ui.mode import REPO_URL, RUN_YOURSELF_URL, is_demo
from kap_agent.ui.strings import t


def setup_page(title: str) -> str:
    """Page config + language radio in the sidebar. Returns the language code."""
    st.set_page_config(page_title=f"{title} | KAP Analyst", layout="wide")
    if "lang" not in st.session_state:
        st.session_state["lang"] = "en"
    lang = st.sidebar.radio(
        t(st.session_state["lang"], "language"),
        ["en", "tr"],
        format_func={"en": "English", "tr": "Türkçe"}.get,
        key="lang",
        horizontal=True,
    )
    st.sidebar.divider()
    st.sidebar.link_button(t(lang, "source_code"), REPO_URL, use_container_width=True)
    if is_demo():
        st.sidebar.link_button(t(lang, "run_yourself"), RUN_YOURSELF_URL, use_container_width=True)
    return lang


def disclaimer(lang: str) -> None:
    st.caption(t(lang, "disclaimer"))


def demo_banner(lang: str) -> None:
    """Tell visitors, plainly, that only the example questions work."""
    st.info(f"**{t(lang, 'demo_title')}**\n\n{t(lang, 'demo_body')}", icon="ℹ️")
    st.link_button(t(lang, "run_yourself"), RUN_YOURSELF_URL)


def footer(lang: str) -> None:
    st.divider()
    st.caption(f"{t(lang, 'footer')} · [{t(lang, 'source_code')}]({REPO_URL})")
