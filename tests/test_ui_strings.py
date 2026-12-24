"""The UI texts must exist in every language with the same keys and placeholders."""

from __future__ import annotations

import string

from kap_agent.ui.strings import STRINGS, t


def _fields(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_both_languages_have_identical_keys() -> None:
    assert set(STRINGS) >= {"en", "tr"}
    assert set(STRINGS["en"]) == set(STRINGS["tr"])


def test_placeholders_match_between_languages() -> None:
    for key, text in STRINGS["en"].items():
        assert _fields(text) == _fields(STRINGS["tr"][key]), key


def test_t_formats_and_falls_back_to_english() -> None:
    assert t("tr", "left", n=3) == "Bu oturumda kalan soru: 3"
    assert t("xx", "left", n=3) == "Questions left this session: 3"
