from kap_agent.ingestion.pages import find_candidates, fold, score_page


def test_fold_handles_turkish_capitals_and_diacritics():
    assert fold("HALKA ARZ GELİRİNİN KULLANIM YERİ") == "halka arz gelirinin kullanim yeri"


def test_section_heading_scores_high():
    text = "28.2. Halka arzın gerekçesi ve halka arz gelirlerinin kullanım yerleri:\n%40 yatırım"
    score, _ = score_page(text, "fund_use")
    assert score >= 6


def test_weak_mention_alone_is_not_a_candidate():
    balance_sheet = "İşletme sermayesi 1.234 | %5\nBorç ödeme 99 | %3"
    assert score_page(balance_sheet, "fund_use") == (0.0, ())


def test_price_page_with_money_amounts():
    text = "Halka arz fiyatı 12,50 TL olup satış fiyatı 12,50 TL'dir. Talep toplama 3 gün."
    score, _ = score_page(text, "price")
    assert score >= 8


def test_find_candidates_ranks_and_limits(tmp_path):
    d = tmp_path / "ACME"
    d.mkdir()
    (d / "page_0001.txt").write_text("alakasiz metin", encoding="utf-8")
    (d / "page_0002.txt").write_text(
        "Halka arz gelirinin kullanım yerleri %40 %60", encoding="utf-8"
    )
    (d / "page_0003.txt").write_text("Fon kullanım yeri raporu", encoding="utf-8")
    pages = [c.page for c in find_candidates(tmp_path, top=2) if c.kind == "fund_use"]
    assert pages == [2, 3]
