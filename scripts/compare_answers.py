"""Run the same questions with raw passages vs. verified evidence and save both answers.

Sends questions and OCR text passages to Gemini (no images). Output for a human reader:
data/processed/review/answer_compare.md

Usage: python scripts/compare_answers.py [--limit N]
"""

import argparse
import time
from pathlib import Path

from kap_agent.agent.loop import run_agent
from kap_agent.agent.prompts import SYSTEM_PROMPT
from kap_agent.config import load_settings
from kap_agent.llm.gemini import GeminiClient
from kap_agent.tools.default import build_registry

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = [
    "How many stores does Mopaş have and in which regions, according to its prospectus?",
    "Gülermak izahnamesine göre döviz kuru riski şirketi nasıl etkiliyor?",
    "What supply and raw material price risks does Balsu face with hazelnuts?",
    "Vişne Madencilik'in ruhsat ve izinlerle ilgili riskleri nelerdir?",
    "What are the main credit risks of Destek Finans Faktoring's receivables?",
    "Çitlekçi'nin mağaza kira sözleşmeleriyle ilgili riskleri neler?",
    "Which countries does Balsu export to and who are its main customers?",
    "Mopaş'ın rekabet avantajları ve güçlü yönleri nelerdir?",
    "What are Gülermak's ongoing projects and its order backlog?",
    "Vişne'nin üretim kapasitesi ve fabrikaları hakkında izahname ne diyor?",
    "What risks does Akfen İnşaat describe around customer concentration in construction?",
    "Egeyapı Avrupa GYO için kira geliri ve değerleme riskleri nelerdir?",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=len(QUESTIONS))
    args = ap.parse_args()
    settings = load_settings()
    client = GeminiClient(settings)
    db = ROOT / settings.db_path
    idx = ROOT / settings.index_dir
    modes = {"A raw passages": None, "B verified evidence": client}
    registries = {m: build_registry(db, idx, client=c) for m, c in modes.items()}
    out = ["# Answer comparison: raw passages (A) vs. verified evidence (B)\n"]
    totals = {m: [0, 0, 0.0] for m in modes}
    for q in QUESTIONS[: args.limit]:
        out.append(f"\n## {q}\n")
        for mode, reg in registries.items():
            t = time.time()
            r = run_agent(q, client, reg, system=SYSTEM_PROMPT, max_steps=8)
            sec = time.time() - t
            tot = totals[mode]
            tot[0] += r.llm_calls
            tot[1] += r.input_tokens
            tot[2] += sec
            out.append(
                f"### {mode} ({r.llm_calls} model calls, {r.input_tokens} in-tokens, "
                f"{sec:.0f}s, finished={r.finished})\n\n{r.answer}\n"
            )
            print(f"{mode}: {q[:50]} -> {r.llm_calls} calls, {sec:.0f}s")
    out.append("\n## Totals\n")
    for mode, (calls, toks, sec) in totals.items():
        out.append(f"- {mode}: {calls} model calls, {toks} input tokens, {sec:.0f}s\n")
    path = ROOT / "data/processed/review/answer_compare.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(out), encoding="utf-8")
    print(f"written: {path}")


if __name__ == "__main__":
    main()
