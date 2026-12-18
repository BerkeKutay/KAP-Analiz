import math

from kap_agent.ingestion.ocr_eval import aggregate, edit_distance, score_page, tokens


def test_tokens_strip_punctuation_and_lower_turkish_capitals():
    assert tokens("İŞLETME, (Sermayesi) %25,00.") == ["işletme", "sermayesi", "%25,00"]


def test_edit_distance_basics():
    assert edit_distance(["a", "b", "c"], ["a", "b", "c"]) == 0
    assert edit_distance(["a", "b", "c"], ["a", "x", "c"]) == 1  # substitution
    assert edit_distance(["a", "b", "c"], ["a", "c"]) == 1  # deletion
    assert edit_distance([], ["a", "b"]) == 2


def test_perfect_ocr_scores_perfectly():
    s = score_page("Halka arz fiyatı 17,57 TL", "Halka arz fiyatı 17,57 TL")
    assert (s.wer, s.word_recall, s.numeric_recall) == (0.0, 1.0, 1.0)


def test_wrong_digit_is_counted_as_numeric_error():
    s = score_page("fiyat 17,57 TL", "fiyat 17,51 TL")
    assert s.numeric_tokens == 1 and s.numeric_recall == 0.0
    assert math.isclose(s.wer, 1 / 3)


def test_diacritic_only_errors_are_separated():
    s = score_page("işletme sermayesi", "isletme sermayesi")
    assert s.word_recall == 0.5 and s.word_recall_no_diacritics == 1.0


def test_empty_reference_is_skipped():
    assert score_page("   ", "anything") is None


def test_word_order_does_not_affect_recall():
    s = score_page("a b c d", "d c b a")
    assert s.word_recall == 1.0 and s.wer > 0


def test_aggregate_is_weighted_by_reference_length():
    big = score_page("a b c d e f g h i j", "a b c d e f g h i j")  # 10 tokens, perfect
    small = score_page("x y", "z w")  # 2 tokens, all wrong
    agg = aggregate([big, small])
    assert agg["tokens"] == 12 and math.isclose(agg["word_recall"], 10 / 12)


def test_typographic_apostrophe_and_degree_sign_are_equivalent():
    s = score_page("BIST 30’da %120’si", "BIST 30'da %120°si")
    assert s.word_recall == 1.0 and s.numeric_recall == 1.0


def test_signature_timestamps_are_not_counted_as_numbers():
    s = score_page("tarih 2026.08.05 22:12:56 +03'00 fiyat 17", "tarih fiyat 17")
    assert s.numeric_tokens == 1 and s.numeric_recall == 1.0


def test_percent_sign_misread_as_nine_is_caught():
    s = score_page("gelirin %20 ve %45 kadar", "gelirin 9620 ve %45 kadar")
    assert s.percent_tokens == 2 and s.percent_recall == 0.5
