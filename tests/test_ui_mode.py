"""Demo mode is on without a key or when forced; off only with a key and no flag."""

from __future__ import annotations

from kap_agent.ui.mode import is_demo


def test_no_key_means_demo() -> None:
    assert is_demo({}) is True
    assert is_demo({"GEMINI_API_KEY": ""}) is True


def test_key_without_flag_is_live() -> None:
    assert is_demo({"GEMINI_API_KEY": "k"}) is False


def test_flag_forces_demo_even_with_key() -> None:
    assert is_demo({"GEMINI_API_KEY": "k", "KAP_DEMO_ONLY": "1"}) is True
    assert is_demo({"GEMINI_API_KEY": "k", "KAP_DEMO_ONLY": "false"}) is False
