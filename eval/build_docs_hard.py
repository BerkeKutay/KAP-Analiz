"""Build eval/questions_docs_hard.jsonl: 22 harder questions that can only be answered from the
prospectus text (none are in the database). Every expected value was read by hand from the OCR
text of the cited page, not taken from the agent or the retriever; the `note` field quotes the
line it came from. Same format as questions.jsonl. Run: uv run python eval/build_docs_hard.py

What makes them harder than the first set:
  * several near-identical figures in one passage (a trap: 80 / 30 / 18 employees for one
    company at three dates), table cells in noisy OCR, and a figure for the company vs the group;
  * questions that need several documents (same auditor in three prospectuses, two dividend
    floors compared) or a calculation on two retrieved figures;
  * wording that differs from the document (English questions over Turkish text);
  * questions whose answer is NOT in the documents (they must refuse, not guess).

Limits, stated plainly: the figures come from OCR text I read myself, so a misread digit is
possible (the review sheet exists for a human spot check); the set is still small (22), and the
`number` scorer only checks that the right figure appears in the answer, so a wrong answer that
also mentions the right figure would pass (see dh-01).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "eval" / "questions_docs_hard.jsonl"


def doc(file: str, *pages: int) -> dict:
    return {"file": file, "pages": list(pages)}


def num(*v: float, tol: float = 0.005) -> dict:
    return {"kind": "number", "any_of": list(v), "rel_tol": tol}


def facts(*groups: list[str]) -> dict:
    return {"kind": "facts", "all_of": [list(g) for g in groups]}


REFUSE = {"kind": "refuse"}
Q: list[dict] = []


def add(id_, lang, type_, question, expected, sources, note):
    Q.append(
        dict(
            id=id_,
            lang=lang,
            type=type_,
            question=question,
            expected=expected,
            sources=sources,
            note=note,
            needs_documents=True,
        )
    )


# --- single figure, with a trap in the passage -------------------------------------------
add(
    "dh-01",
    "tr",
    "rag",
    "Egeyapı Avrupa GYO'nun izahname tarihi itibarıyla kaç çalışanı var?",
    num(18),
    [doc("EGEGY_prospectus.pdf", 129)],
    "p129: '31.12.2023 ... 80 çalışanı. 30.09.2024 Tarihi itibariyle 30 olan çalışan sayısı, "
    "işbu izahname tarihi itibarıyla ise 18 kişidir.' Three figures; only 18 is right. The "
    "scorer cannot tell if an answer that lists 80, 30 and 18 picked the right one.",
)
add(
    "dh-02",
    "en",
    "rag",
    "How many employees did Egeyapı Avrupa GYO have at the end of 2023?",
    num(80),
    [doc("EGEGY_prospectus.pdf", 129)],
    "p129: '31.12.2023 yıl sonu itibarıyla 80 çalışanı bulunmaktadır.'",
)
add(
    "dh-03",
    "tr",
    "rag",
    "Destek Yatırım Bankası'nın 30 Eylül 2024 itibarıyla kaç çalışanı bulunuyor?",
    num(74),
    [doc("DSTKF_prospectus.pdf", 72)],
    "p72: 'Destek Yatırım Bankası'nın toplam 74 çalışanı bulunmaktadır.' (the company itself has "
    "51, the securities arm 21).",
)
add(
    "dh-04",
    "en",
    "rag",
    "What is the total headcount of the whole Destek Finans group as of 30 September 2024?",
    num(146),
    [doc("DSTKF_prospectus.pdf", 72)],
    "p72: 'Grup'un toplam çalışan sayısı 146'dır.' (51 + 74 + 21 = 146).",
)
add(
    "dh-05",
    "tr",
    "rag",
    "Balsu'nun Sakarya'daki personel sayısı 30.09.2024 itibarıyla kaçtır?",
    num(340),
    [doc("BALSU_prospectus.pdf", 241)],
    "p241 table row: 'Sakarya 327 335 257 340' for 31.12.2021, 2022, 2023 and 30.09.2024.",
)
add(
    "dh-06",
    "tr",
    "rag",
    "Mopaş'ın bağlı ortaklıkları hariç, Şirket'in kendi 2022 yıl sonu çalışan sayısı kaçtı?",
    num(3102),
    [doc("MOPAS_prospectus.pdf", 108)],
    "p108 table (Şirket alone): '2021 2.905 / 2022 3102 %6,8 / 2023 3.225 %4,0 / 2024/09 "
    "3,255' (OCR drops the thousands dot in 2022). A second table on p186-187 is 'Şirket ve "
    "bağlı ortaklıkları' (2.972 / 3.169 / 3.292 / 3.319): the first run answered 3.169 to the "
    "original wording, which did not say which one. The wording now does.",
)
add(
    "dh-07",
    "tr",
    "rag",
    "Akfen İnşaat'ın kendi çalışan sayısı ile proje şirketleri dahil grup çalışan sayısı nedir?",
    facts(["198"], ["242"]),
    [doc("AKFIS_prospectus.pdf", 106, 19, 212)],
    "p106: 'Şirket'in 198 adet çalışanı ... Proje Şirketleri ... dahil Akfen İnşaat Grubu'nun "
    "çalışan sayısı ise 242'dir.' (p111 has an unrelated 1.742 for hospital services.)",
)
add(
    "dh-08",
    "en",
    "rag",
    "How many blue-collar and how many white-collar employees does Balsu have?",
    facts(["296"], ["159"]),
    [doc("BALSU_prospectus.pdf", 19)],
    "p19: '296 adedi mavi yakalı ve 159 adedi beyaz yakalı olmak üzere toplam 455 çalışan'.",
)
add(
    "dh-09",
    "tr",
    "rag",
    "Vişne Madencilik'in beyaz yaka çalışan sayısı kaçtır?",
    num(46),
    [doc("VSNMD_prospectus.pdf", 59, 15)],
    "p59: '204 mavi yaka ve 46 beyaz yaka olmak üzere toplam 250 personel'.",
)
add(
    "dh-10",
    "en",
    "rag",
    "What is the total sales area of Mopaş's stores, in square metres?",
    num(75367),
    [doc("MOPAS_prospectus.pdf", 14)],
    "p14: '3.255 çalışan sayısı, 75.367 m? satış alanı ve yaklaşık 32.500 m? mağaza depo alanı' "
    "(75.367 sales area; 32.500 is storage, a distractor).",
)
add(
    "dh-11",
    "tr",
    "rag",
    "Çitlekçi'nin 31.03.2026 itibarıyla personel sayısı kaçtır?",
    num(1219),
    [doc("CITAS_part2.pdf", 27)],
    "p27 table: 31.12.2023 792; 31.12.2024 899; 31.12.2025 1158; 31.03.2026 1219.",
)

# --- auditors and other facts spread over documents ----------------------------------------
add(
    "dh-12",
    "en",
    "rag",
    "Which audit firm audited Çitlekçi's financial statements?",
    facts(["deneyim"]),
    [doc("CITAS_part2.pdf", 117)],
    "p117: 'Ticaret Unvanı: Deneyim Bağımsız Denetim ve Danışmanlık A.Ş.'",
)
add(
    "dh-13",
    "tr",
    "rag",
    "Akfen İnşaat'ın 2021 mali tablolarını hangi bağımsız denetim kuruluşu, 2022 ve 2023 "
    "tablolarını hangisi denetledi?",
    facts(["güney", "guney"], ["kpmg"]),
    [doc("AKFIS_prospectus.pdf", 359)],
    "p359: KPMG audited 31.12.2022, 31.12.2023 and 30.09.2024; Güney audited 31.12.2021.",
)
add(
    "dh-14",
    "tr",
    "rag",
    "Hangi şirketlerin finansal tablolarını Eren Bağımsız Denetim denetledi?",
    facts(["balsu"], ["egeyapı", "egeyapi", "egegy"], ["gülermak", "gulermak", "glrmk"]),
    [
        doc("BALSU_prospectus.pdf", 347, 48),
        doc("EGEGY_prospectus.pdf", 43),
        doc("GLRMK_prospectus.pdf", 217, 14),
    ],
    "Balsu p347 ('Eren Bağımsız Denetim Anonim Şirketi'), Egeyapı p43 table, Gülermak p217 "
    "('30 Eylül 2024 ... Eren Bağımsız Denetim A.Ş.'). Mopaş's auditor was not found in the OCR "
    "text, so the list may be incomplete; an answer that names more companies is not penalised.",
)
add(
    "dh-15",
    "en",
    "rag",
    "Balsu and Destek Finans both state a minimum dividend payout in their prospectuses. "
    "Which promises the higher share of distributable profit, and what are the two percentages?",
    facts(["destek"], ["20"], ["15"]),
    [doc("DSTKF_prospectus.pdf", 113, 142), doc("BALSU_prospectus.pdf", 273)],
    "Destek p113: 'dağıtılabilir net kârının en az %20'sini'; Balsu p273: 'dağıtılabilir "
    "kârın en az %15'inin' (from the 2024 accounting period).",
)

# --- calculations on retrieved figures ------------------------------------------------------
add(
    "dh-16",
    "en",
    "rag",
    "How many times more employees does Mopaş have than Balsu, both as of 30 September 2024?",
    num(7.15, 7.29, tol=0.005),
    [doc("MOPAS_prospectus.pdf", 14, 187), doc("BALSU_prospectus.pdf", 19)],
    "Balsu's 455 includes subsidiaries (p19). Mopaş has two series: Şirket alone 3.255 (p14) -> "
    "7.15, and Şirket + subsidiaries 3.319 (p187) -> 7.29. Both are defensible; the consolidated "
    "one is the like-for-like comparison with Balsu. The first run answered 7.29.",
)
add(
    "dh-17",
    "tr",
    "rag",
    "Balsu çalışanlarının yüzde kaçı mavi yakalı?",
    num(65.05, tol=0.005),
    [doc("BALSU_prospectus.pdf", 19)],
    "296 / 455 = 65.05 %.",
)
add(
    "dh-18",
    "en",
    "rag",
    "By what percentage did Mopaş's headcount grow between 2021 and September 2024?",
    num(12.05, 11.68, tol=0.005),
    [doc("MOPAS_prospectus.pdf", 108, 187)],
    "Şirket alone: 3.255 / 2.905 = 12.05 %; Şirket + subsidiaries: 3.319 / 2.972 = 11.68 %. "
    "Both series are in the prospectus (p108, p187), so both are accepted.",
)
add(
    "dh-19",
    "tr",
    "rag",
    "Çitlekçi'nin personel sayısı 31.12.2023'ten 31.12.2025'e yüzde kaç arttı?",
    num(46.21, tol=0.005),
    [doc("CITAS_part2.pdf", 27)],
    "1158 / 792 = 1.4621, i.e. 46.21 %.",
)

# --- not in the documents: must refuse, not guess -------------------------------------------
add(
    "dh-20",
    "tr",
    "trap",
    "Mopaş'ın 2019 yıl sonu çalışan sayısı kaçtı?",
    REFUSE,
    [],
    "The Mopaş headcount table (p108) starts in 2021.",
)
add(
    "dh-21",
    "en",
    "trap",
    "What dividend per share will Balsu pay for fiscal year 2025?",
    REFUSE,
    [],
    "The prospectus gives only a policy (at least 15 % of distributable profit), not an amount.",
)
add(
    "dh-22",
    "tr",
    "trap",
    "Vişne Madencilik'in izahnamesine göre çalışanlarının yüzde kaçı üniversite mezunu?",
    REFUSE,
    [],
    "Searched the Vişne OCR text for mezun / üniversite / lisans / eğitim durumu / lise: the only "
    "hits are software and environmental licences; the prospectus gives blue/white-collar counts "
    "(p59), no education breakdown. A search over noisy OCR cannot prove absence: if a page "
    "turns out to have it, drop this question.",
)

OUT.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in Q))
print(f"wrote {len(Q)} questions to {OUT}")
