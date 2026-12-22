"""Streamlit pieces shared by every page: language switch, disclaimer, page setup."""

from __future__ import annotations

import streamlit as st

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
    return lang


def disclaimer(lang: str) -> None:
    st.caption(t(lang, "disclaimer"))
