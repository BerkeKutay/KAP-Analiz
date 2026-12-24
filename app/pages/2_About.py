"""About page: what the project is, how it is built, what was measured."""

from __future__ import annotations

import json
from pathlib import Path

import _bootstrap  # noqa: F401  (must run before kap_agent imports)
import pandas as pd
import streamlit as st

from kap_agent.ui.layout import disclaimer, setup_page
from kap_agent.ui.strings import t

ROOT = Path(__file__).resolve().parents[2]
REPO = "https://github.com/BerkeKutay/KAP-Analiz"

DIAGRAM = """
flowchart LR
    Q[Question] --> L[Agent loop<br/>plain Python]
    L <--> M[Gemini<br/>tool calling]
    L --> S[run_sql<br/>read-only SQLite]
    L --> C[get_company_info]
    L --> K[calculate<br/>AST whitelist]
    L --> D[search_documents]
    D --> R[Hybrid retrieval<br/>+ cross-encoder rerank]
    R --> E[Evidence extraction<br/>verbatim, code-checked]
    L --> A[Answer + sources]
"""

TEXT = {
    "en": {
        "what": (
            "KAP Analyst is an LLM agent over Turkish IPO prospectuses. It has no framework: "
            "the agent loop, tool schemas, retrieval and evaluation are plain Python. "
            "The model only asks for tool calls; the code decides what runs."
        ),
        "tools": "Tools",
        "tool_rows": [
            ("run_sql", "SELECT-only queries on the IPO database (several safety layers)"),
            ("get_company_info", "one company's record with sources"),
            ("calculate", "exact arithmetic through a restricted expression parser"),
            ("search_documents", "semantic and keyword search of prospectus text, with quotes"),
        ],
        "measured": "What was measured",
        "measures": [
            "Scanned-page OCR (Tesseract) on a page set with a real text layer: 93.4% of "
            "words and 90.0% of numbers matched; percentages were the weakest.",
            "Gemini vision on the same pages: 96.7% of words, 99.1% of numbers, 100% of "
            "percentages (6 of 21 pages were blocked and are excluded).",
            "Retrieval, 20 known-answer queries: dense search found the page in the top 5 "
            "for 7, a cross-encoder rerank for 12 (pool 200). These numbers are optimistic "
            "because the pool size was tuned on the same queries.",
            "Independent relevance labels by an LLM judge (12 needs): precision at 5 rose "
            "from 0.37 (dense) to 0.57 (rerank) for Turkish and 0.32 to 0.48 for English.",
        ],
        "limits": "Known limits",
        "limit_rows": [
            "7 of 9 prospectuses are scanned; their numbers come from OCR and are not "
            "verified unless marked so.",
            "Tables are read as flat text; ownership and financial tables are only partly "
            "structured.",
            "No KAP disclosures yet: kap.org.tr blocks automated requests and the "
            "project does not bypass that.",
        ],
        "code": "Source code and measurement log",
    },
    "tr": {
        "what": (
            "KAP Analisti, Türkiye'deki halka arz izahnameleri üzerinde çalışan bir LLM "
            "ajanıdır. Çatı kullanılmaz: ajan döngüsü, araç şemaları, arama ve değerlendirme "
            "düz Python'dur. Model yalnızca araç çağrısı ister, neyin çalışacağına kod karar verir."
        ),
        "tools": "Araçlar",
        "tool_rows": [
            ("run_sql", "halka arz veritabanında yalnızca SELECT (birkaç güvenlik katmanı)"),
            ("get_company_info", "bir şirketin kaynaklı kaydı"),
            ("calculate", "kısıtlı ifade çözücüyle kesin aritmetik"),
            ("search_documents", "izahname metninde anlamsal ve anahtar kelime araması, alıntılı"),
        ],
        "measured": "Ölçülenler",
        "measures": [
            "Gerçek metin katmanı olan sayfalarda taranmış sayfa OCR'ı (Tesseract): "
            "kelimelerin %93,4'ü, sayıların %90,0'ı eşleşti; en zayıf nokta yüzdelerdi.",
            "Aynı sayfalarda Gemini görüntü okuma: kelimelerin %96,7'si, sayıların %99,1'i, "
            "yüzdelerin %100'ü (21 sayfadan 6'sı engellendi ve dışarıda bırakıldı).",
            "Arama, cevabı bilinen 20 sorgu: yoğun arama sayfayı ilk 5'te 7 kez, çapraz "
            "kodlayıcıyla yeniden sıralama 12 kez buldu (havuz 200). Havuz boyutu aynı "
            "sorgularda ayarlandığı için bu sayılar iyimserdir.",
            "LLM hakemin bağımsız ilgililik etiketleri (12 ihtiyaç): ilk 5'te kesinlik, "
            "Türkçede 0,37'den 0,57'ye, İngilizcede 0,32'den 0,48'e çıktı.",
        ],
        "limits": "Bilinen sınırlar",
        "limit_rows": [
            "9 izahnamenin 7'si taranmış; rakamları OCR'dan gelir ve işaretlenmedikçe "
            "doğrulanmış değildir.",
            "Tablolar düz metin olarak okunur; pay sahipliği ve finansal tablolar yalnızca "
            "kısmen yapılandırıldı.",
            "KAP bildirimleri henüz yok: kap.org.tr otomatik isteklere kapalı ve proje bunu aşmaz.",
        ],
        "code": "Kaynak kod ve ölçüm kaydı",
    },
}


def main() -> None:
    lang = setup_page(t("en", "about_title"))
    x = TEXT[lang]
    st.title(t(lang, "about_title"))
    disclaimer(lang)
    st.write(x["what"])

    st.subheader("Architecture")
    st.graphviz_chart(_dot(), use_container_width=True)
    with st.expander("Mermaid source"):
        st.code(DIAGRAM, language="text")

    st.subheader(x["tools"])
    for name, desc in x["tool_rows"]:
        st.markdown(f"- `{name}`: {desc}")
    st.subheader(x["measured"])
    for line in x["measures"]:
        st.markdown(f"- {line}")
    st.subheader(x["limits"])
    for line in x["limit_rows"]:
        st.markdown(f"- {line}")
    _evaluation(lang)
    st.markdown(f"[{x['code']}]({REPO})")


def _evaluation(lang: str) -> None:
    """Latest evaluation run, read from eval/results/latest.json (written by eval/run_eval.py)."""
    path = ROOT / "eval" / "results" / "latest.json"
    if not path.exists():
        return
    report = json.loads(path.read_text())
    s = report["summary"]

    def pct(m: dict) -> str:
        return "n/a" if m["rate"] is None else f"{m['rate'] * 100:.0f}% (n={m['n']})"

    title = "Evaluation (latest run)" if lang == "en" else "Değerlendirme (son koşu)"
    st.subheader(title)
    rows = {
        "Answer correct, code-checked": pct(s["code_accuracy"]),
        "Answer correct, LLM judge (indicative)": pct(s["judge_accuracy_answerable"]),
        "Unanswerable questions handled, judge (indicative)": pct(s["judge_correct_refusal_traps"]),
        "...also without invented numbers": pct(s["traps_correct_and_grounded"]),
        "Source hit": pct(s["source_hit"]),
        "Answer in the question's language": pct(s["language_ok"]),
        "Answers with no ungrounded number": pct(s["answers_fully_grounded"]),
        "Average tool steps": f"{s['avg_steps']}",
        "Average latency (cold)": f"{s['avg_latency_s']} s",
        "Average input / output tokens": f"{s['avg_input_tokens']} / {s['avg_output_tokens']}",
    }
    st.table(pd.DataFrame({"": list(rows), "Result": list(rows.values())}).set_index(""))
    st.caption(
        f"{s['n_questions']} questions, commit {report['params']['commit']}. A small, "
        "fairly easy set: it does not separate good from very good systems, and it found "
        "one real fabrication (see the findings log)."
        if lang == "en"
        else f"{s['n_questions']} soru, commit {report['params']['commit']}. Küçük ve "
        "oldukça kolay bir set: iyi ile çok iyiyi ayırmaz; yine de gerçek bir uydurma "
        "yakaladı (bulgular günlüğüne bakın)."
    )


def _dot() -> str:
    return """
    digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#f3f6fa",
      color="#1f4e79", fontname="Helvetica"];
      Question -> Agent; Agent -> Gemini [dir=both];
      Agent -> run_sql; Agent -> get_company_info; Agent -> calculate;
      Agent -> search_documents -> "Hybrid retrieval + rerank" -> "Evidence extraction";
      Agent -> "Answer + sources"; }
    """


main()
