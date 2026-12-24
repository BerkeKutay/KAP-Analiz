"""All user-visible UI text, in both languages.

The texts live in ``i18n/<lang>.json`` so a translation can be edited or added
without touching Python code.
"""

from __future__ import annotations

import json
from pathlib import Path

I18N_DIR = Path(__file__).parent / "i18n"
DEFAULT_LANG = "en"


def _load() -> dict[str, dict[str, str]]:
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(I18N_DIR.glob("*.json"))
    }


STRINGS: dict[str, dict[str, str]] = _load()


def t(lang: str, key: str, **fmt: object) -> str:
    text = STRINGS.get(lang, STRINGS[DEFAULT_LANG])[key]
    return text.format(**fmt) if fmt else text
