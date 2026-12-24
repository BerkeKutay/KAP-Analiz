import pytest

from kap_agent.evaluation.scoring import (
    detect_language,
    extract_numbers,
    fold,
    score_facts,
    score_number,
    score_sources,
)
from kap_agent.ui.sources import SourceCard


@pytest.mark.parametrize(
    "answer",
    [
        "4.884.460.000 TL",  # Turkish grouping
        "4,884,460,000 TRY",  # English grouping
        "4884460000",
        "yaklaşık 4,88 milyar TL",
        "about 4.88 billion TRY",
        "4 884 460 000".replace(" ", ""),
    ],
)
def test_number_formats_all_match(answer):
    assert score_number(answer, [4884460000.0], rel_tol=0.005)


def test_decimal_formats():
    assert score_number("fiyat 17,57 TL", [17.57])
    assert score_number("price is 17.57 TRY", [17.57])
    assert score_number("2.006 mağaza", [2006])  # grouped reading of an ambiguous token
    assert score_number("2.006", [2.006])  # decimal reading of the same token


def test_wrong_number_does_not_match():
    assert not score_number("5.000.000.000 TL", [4884460000.0])
    assert not score_number("100", [10])  # whole numbers only, no substring matching
    assert not score_number("no numbers here", [3])


def test_tolerance_is_relative():
    assert score_number("2.43", [2.4342578], rel_tol=0.01)
    assert not score_number("2.5", [2.4342578], rel_tol=0.01)


def test_extract_numbers_scale_words():
    (cands,) = extract_numbers("1,8 milyar")
    assert any(abs(v - 1.8e9) < 1 for v in cands)


def test_fold_turkish():
    assert fold("İSTANBUL Çitlekçi ışık") == "istanbul citlekci isik"


def test_facts_all_groups_required_and_fold():
    groups = [["kuruyemiş", "kuruyemis"], ["unlu"], ["dondurma"]]
    assert score_facts("KURUYEMİŞ, unlu mamuller ve dondurma", groups)
    assert not score_facts("kuruyemiş ve dondurma", groups)


def test_facts_numeric_alternatives_are_whole_numbers():
    assert score_facts("yüzde 10 ile 20 arası", [["10"], ["20"]])
    assert not score_facts("yüzde 100 ve 200", [["10"], ["20"]])
    assert score_facts("between 10,0% and 20%", [["10"], ["20"]])


def _doc(file, page):
    return SourceCard("document", f"{file}, p.{page}", company="X", page=page)


def test_sources_database_and_document():
    db = SourceCard("database", "SQL query", detail="SELECT 1")
    assert score_sources([db], [{"db": True}]).hit
    assert not score_sources([], [{"db": True}]).hit
    spec = [{"file": "MOPAS_prospectus.pdf", "pages": [46]}]
    assert score_sources([_doc("MOPAS_prospectus.pdf", 46)], spec).hit
    assert score_sources([_doc("MOPAS_prospectus.pdf", 47)], spec).hit  # one page of slack
    assert not score_sources([_doc("MOPAS_prospectus.pdf", 60)], spec).hit
    assert not score_sources([_doc("BALSU_prospectus.pdf", 46)], spec).hit
    assert score_sources([_doc("prospectuses/MOPAS_prospectus.pdf", 46)], spec).hit


def test_sources_any_acceptable_spec_counts():
    specs = [{"db": True}, {"file": "A.pdf", "pages": [3]}]
    assert score_sources([_doc("A.pdf", 3)], specs).hit


def test_detect_language():
    assert detect_language("Balsu'nun halka arz büyüklüğü 4,88 milyar TL'dir.") == "tr"
    assert detect_language("The offering size of the company was 4.88 billion TRY.") == "en"
    assert detect_language("9") is None
    # an English answer quoting a Turkish term stays English
    en = "The Group is exposed to the risk (döviz kuru riski) and it is described in the filing."
    assert detect_language(en) == "en"
    # file names do not decide the language
    assert detect_language("The answer is in `MOPAS_prospectus.pdf` and the table.") == "en"


def test_detect_language_ignores_company_names_and_quoted_terms():
    text = (
        "According to the Çitlekçi (Çitlekçi Mağazacılık Gıda A.Ş.) prospectus, the proceeds "
        "will be used for *İşletme Sermayesinin Güçlendirilmesi* and the rest."
    )
    assert detect_language(text) == "en"


from kap_agent.evaluation.scoring import ungrounded_numbers  # noqa: E402


def test_grounding_flags_invented_numbers_only():
    tool = '{"offer_price": 17.57, "offering_size_try": 4884460000.0, "free_float": 25.0}'
    ok = "The price is 17,57 TRY, size 4.884.460.000 TRY (about 4.88 billion), float 25%."
    assert ungrounded_numbers(ok, ["Q?", tool]) == []
    bad = "Offer price 19.50 TRY, offering size 585,000,000 TRY, float 25%."
    assert ungrounded_numbers(bad, ["Q?", tool]) == ["19.50", "585,000,000"]


def test_grounding_skips_list_markers_and_uses_the_question():
    assert ungrounded_numbers("1. first\n2. second", ["Q?"]) == []
    assert ungrounded_numbers("You asked about 2030.", ["What happens in 2030?"]) == []
    assert ungrounded_numbers("In 2031 it grew.", ["What happens in 2030?"]) == ["2031"]


def test_is_hedged_catches_declining_to_commit_in_both_languages():
    from kap_agent.evaluation.scoring import is_hedged

    # the real dh-05 answer (Turkish): figure shown, then "cannot be verified"
    assert is_hedged(
        "Sakarya 327 335 257 340 ... kesin personel sayısı net olarak doğrulanamamaktadır."
    )
    assert is_hedged("The exact number cannot be verified from the OCR text.")
    assert is_hedged("It is not possible to determine the figure.")


def test_is_hedged_ignores_the_ordinary_ocr_disclaimer_and_plain_answers():
    from kap_agent.evaluation.scoring import is_hedged

    assert not is_hedged(
        "3.102 (bu sayılara OCR okumasıyla ulaşıldığından rakamlar doğrulanmamıştır)."
    )
    assert not is_hedged("It is 3,319 employees (OCR text, unverified).")
    assert not is_hedged("Rakam 340'tır (OCR okuması, doğrulanmadı).")
    assert not is_hedged("I do not know the dividend per share Balsu will pay for 2025.")
