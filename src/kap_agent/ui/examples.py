"""Ready-made example questions with pre-computed answers.

The answers are produced once by `scripts/build_examples.py` and stored in a tracked JSON
file, so the demo shows them instantly and without spending any Gemini quota.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from kap_agent.agent.loop import AgentResult, Step


@dataclass(frozen=True)
class Example:
    id: str
    lang: str  # "tr" | "en"
    question: str


EXAMPLES: tuple[Example, ...] = (
    Example("tr-companies", "tr", "Veritabanında hangi şirketlerin halka arzı var?"),
    Example("tr-balsu-fund", "tr", "Balsu halka arz gelirini nerelerde kullanacak?"),
    Example("tr-mopas-stores", "tr", "Mopaş'ın kaç mağazası var ve nerelerde?"),
    Example("tr-compare", "tr", "Balsu ile Mopaş'ın halka arz büyüklüklerini karşılaştır."),
    Example("en-companies", "en", "Which IPOs are in the database and when were they listed?"),
    Example("en-gulermak-risk", "en", "What currency risks does Gülermak describe?"),
    Example("en-citas-fund", "en", "How will Çitlekçi use the IPO proceeds?"),
)


def result_to_dict(result: AgentResult) -> dict[str, Any]:
    return asdict(result)


def result_from_dict(data: dict[str, Any]) -> AgentResult:
    steps = [Step(**s) for s in data.get("steps", [])]
    return AgentResult(**{**data, "steps": steps})


class ExampleStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def _load(self) -> dict[str, Any]:
        try:
            return json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}

    def get(self, example_id: str) -> AgentResult | None:
        data = self._load().get(example_id)
        return result_from_dict(data) if data else None

    def put(self, example_id: str, result: AgentResult) -> None:
        data = self._load()
        data[example_id] = result_to_dict(result)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
