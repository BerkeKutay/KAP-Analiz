import pytest

from kap_agent.ingestion.compare import category_stems, judge_item, judge_items
from kap_agent.ingestion.fund_use import FundItem


def item(category, lo, hi):
    return FundItem(category, None, lo, hi, None)


def test_range_in_prose_agrees():
    lines = ["gelirlerin yaklaşık %35-%45'lik kısmıyla finansal borçlarını kapatır"]
    v = judge_item(item("Finansal borçluluk seviyesinin azaltılması", 35, 45), lines)
    assert v.verdict == "agree"


def test_single_value_on_the_category_line_agrees():
    v = judge_item(item("Yatırım", 40, 40), ["%40 yatırım harcamalarında kullanılacaktır"])
    assert v.verdict == "agree"
    assert "yatırım" in v.evidence


def test_figure_on_the_next_line_counts():
    lines = ["Yatırımlarda kullanılacak", "%40"]
    assert judge_item(item("Yatırım", 40, 40), lines).verdict == "agree"


def test_different_number_is_a_conflict():
    # The real Mopaş case: tesseract read %5, the vision model read 15.
    lines = ["— %5’inin tarımsal yatırımlarda,"]
    v = judge_item(item("%15’inin tarımsal yatırımlarda", 15, 15), lines)
    assert v.verdict == "conflict"
    assert "%5" in v.evidence


def test_garbled_digits_are_silent_not_agreement():
    lines = ["Yatırım Finansmanı 455-9965"]
    assert judge_item(item("Yatırım Finansmanı", 55, 65), lines).verdict == "silent"


def test_category_not_found_is_silent():
    assert judge_item(item("Pazarlama giderleri", 5, 5), ["%5 başka bir şey"]).verdict == "silent"


def test_item_without_values_is_silent():
    assert judge_item(item("Yatırım", None, None), ["%40 yatırım"]).verdict == "silent"


def test_stems_ignore_short_and_filler_words():
    assert category_stems("Yatırım için ve işletme") == {"yatir", "isletme"[:5]}


def test_judge_items_keeps_order():
    items = (item("Yatırım", 40, 40), item("Pazarlama", 5, 5))
    out = judge_items(items, "%40 yatırım\nbaşka")
    assert [v.verdict for v in out] == ["agree", "silent"]


def test_neighbouring_bullet_number_is_not_borrowed():
    lines = ["— %5’inin tarımsal yatırımlarda,", "— %15’inin işletme sermayesinde,"]
    assert judge_item(item("tarımsal yatırımlarda", 15, 15), lines).verdict == "conflict"


def test_generic_word_alone_does_not_match_another_item():
    lines = ["Pazarlama ve genel yönetim giderlerinin finansmanı %5"]
    assert judge_item(item("Modernyaka projesinin finansmanı", 45, 45), lines).verdict == "silent"


def test_half_readable_range_is_silent_not_conflict():
    lines = ["— %40 ila 9645'inin yeni mağaza yatırımlarında,"]
    assert judge_item(item("yeni mağaza yatırımlarında", 40, 45), lines).verdict == "silent"


def test_percent_column_in_table_order_agrees():
    items = (item("A kalemi", 40, 40), item("B kalemi", 30, 30), item("C kalemi", 30, 30))
    text = "Kullanım Yüzdesi\n%40\n%30\n%30\n%100\nnot"
    assert [v.verdict for v in judge_items(items, text)] == ["agree"] * 3


def test_percent_column_in_wrong_order_does_not_agree():
    items = (item("A kalemi", 40, 40), item("B kalemi", 30, 30), item("C kalemi", 30, 30))
    text = "%30\n%40\n%30\n%100\n"
    assert all(v.verdict != "agree" for v in judge_items(items, text))


def test_bare_trailing_number_in_a_table_row_agrees():
    lines = ["Kekliktepe projesinin finansmanı 40"]
    assert judge_item(item("Kekliktepe projesinin finansmanı", 40, 40), lines).verdict == "agree"


def test_unrelated_next_line_percent_is_not_borrowed():
    lines = ["Pazarlama giderlerini finansmanı “x", "payın halka arz sonrası sermayeye oranı %21"]
    assert judge_item(item("Pazarlama giderlerini finansmanı", 5, 5), lines).verdict == "silent"


def test_words_shared_between_items_do_not_identify_a_row():
    # "Modemyaka" is an OCR misspelling, so only the shared words could match Kekliktepe's row.
    items = (
        item("Modernyaka projesinin finansmanı", 45, 45),
        item("Kekliktepe projesinin finansmanı", 40, 40),
    )
    out = judge_items(items, "Kekliktepe projesinin finansmanı 40")
    assert [v.verdict for v in out] == ["silent", "agree"]


def test_single_distinctive_word_in_an_unrelated_sentence_is_not_enough():
    items = (item("tarımsal yatırımlarda", 15, 15), item("yeni mağaza yatırımlarında", 40, 40))
    out = judge_items(items, "tarım faaliyetleri yürütmektedir; halka arzın %15'i")
    assert out[0].verdict != "agree"


def test_short_acronym_separates_items_with_the_same_generic_word():
    # Real Çitlekçi case: "GES Yatırımı" was "verified" by the line of "Yeni Depo Yatırımları".
    items = (item("Yurt İçi Yeni Depo Yatırımları", 10, 20), item("GES Yatırımı", 10, 20))
    text = (
        "c) Yurt İçi Yeni Depo Yatırımları: net gelirinin %10 – %20\n"
        "d) GES Yatırımı: net gelirinin %10 – %20"
    )
    out = judge_items(items, text)
    assert [v.verdict for v in out] == ["agree", "agree"]
    assert "GES" in out[1].evidence and "Depo" in out[0].evidence


def test_acronym_does_not_match_inside_other_words():
    lines = ["Değerlendirilmesi için %10 – %20 yatırım"]
    assert judge_item(item("GES Yatırımı", 10, 20), lines).verdict == "silent"


@pytest.mark.parametrize("garbled", ["Diğer projelerin finansmanı “010", "Pazarlama giderleri “5"])
def test_garbled_trailing_figure_is_not_evidence(garbled):
    category = garbled.rsplit(" ", 1)[0]
    value = 10 if "010" in garbled else 5
    assert judge_item(item(category, value, value), [garbled]).verdict == "silent"
