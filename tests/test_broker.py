import pytest

from kap_agent.ingestion.broker import parse_summary, parse_tr_number

SAMPLE = """Talep Toplama Tarihleri : 12-13-14 Şubat 2025
Halka Arz Fiyatı: 17,57 TL
İhraççı
Balsu Gıda Sanayi ve Ticaret A.Ş.
Halka Arz Fiyatı
17,57 TL
Halka Arz Miktarı
278.000.000 TL (Sermaye Artırımı: 112.000.000 TL,
Ortak Satışı: 166.000.000 TL)
Halka Arz Büyüklüğü
4.884.460.000 TL
Halka Açıklık Oranı
%25,00
"""


@pytest.mark.parametrize(
    ("raw", "value"),
    [("17,57", 17.57), ("4.884.460.000", 4884460000.0), ("25,00", 25.0), ("35", 35.0)],
)
def test_turkish_numbers(raw, value):
    assert parse_tr_number(raw) == value


def test_parses_all_fields():
    s = parse_summary(SAMPLE)
    assert s.offer_price == 17.57
    assert s.total_shares_offered == 278_000_000  # first number, not the capital increase
    assert s.offering_size_try == 4_884_460_000
    assert s.free_float_ratio == 25.0
    assert (s.offering_start, s.offering_end) == ("2025-02-12", "2025-02-14")
    assert s.problems == [] and s.warnings == []


def test_missing_fields_are_none_and_reported():
    s = parse_summary("Halka Arz Fiyatı: 10,00 TL")
    assert s.offer_price == 10.0
    assert s.offering_size_try is None and s.offering_start is None
    assert "could not parse offering_size_try" in s.problems


def test_inconsistent_size_raises_a_warning():
    s = parse_summary(SAMPLE.replace("4.884.460.000", "4.000.000.000"))
    assert s.offering_size_try == 4_000_000_000  # value kept as stated
    assert s.warnings and "price x shares" in s.warnings[0]


def test_unknown_month_leaves_dates_empty():
    s = parse_summary(SAMPLE.replace("Şubat", "Foo"))
    assert s.offering_start is None and s.offering_end is None
