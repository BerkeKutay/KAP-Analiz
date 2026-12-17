import base64

import pymupdf

from kap_agent.ingestion.fund_use import (
    FundItem,
    build_prompt,
    check_sum,
    parse_response,
    render_pages_b64,
)


def item(lo, hi, category="x"):
    return FundItem(category, None, lo, hi, 1)


def test_parses_a_clean_reply_with_ranges():
    reply = """```json
    {"found": true, "items": [
      {"category": "Borç", "category_en": "Debt", "pct_min": 35, "pct_max": 45, "page": 44},
      {"category": "Yatırım", "pct_min": 55, "pct_max": 65, "page": 44}],
     "notes": ""}
    ```"""
    result = parse_response(reply)
    assert result.found and result.problems == ()
    assert [(i.pct_min, i.pct_max, i.page) for i in result.items] == [(35, 45, 44), (55, 65, 44)]
    assert result.items[1].category_en is None


def test_garbage_reply_is_not_found_and_explained():
    result = parse_response("I cannot read this page")
    assert not result.found and result.items == ()
    assert result.problems


def test_invalid_json_does_not_raise():
    assert not parse_response('{"found": true, "items": [').found


def test_bad_numbers_become_none_and_are_reported():
    reply = (
        '{"found": true, "items": ['
        '{"category": "a", "pct_min": 150, "pct_max": 160},'
        '{"category": "b", "pct_min": 50, "pct_max": 40},'
        '{"category": "c", "pct_min": "40%", "pct_max": 40},'
        '{"category": "", "pct_min": 1, "pct_max": 1}]}'
    )
    result = parse_response(reply)
    assert [(i.pct_min, i.pct_max) for i in result.items] == [(None, None)] * 3
    assert len(result.problems) == 4  # three bad values + one missing category


def test_found_false_when_no_items():
    assert not parse_response('{"found": true, "items": []}').found


def test_sum_check_with_ranges_and_single_values():
    assert check_sum((item(35, 45), item(55, 65))) == "ok"  # 100 lies inside [90, 110]
    assert check_sum((item(40, 40), item(30, 30), item(30, 30))) == "ok"
    assert check_sum((item(40, 40), item(30, 30), item(20, 20))) == "mismatch"
    assert check_sum((item(10, 20), item(10, 20))) == "mismatch"


def test_sum_check_is_incomplete_when_a_value_is_missing():
    assert check_sum((item(40, 40), item(None, None))) == "incomplete"
    assert check_sum(()) == "incomplete"


def test_prompt_lists_the_pages():
    assert "44, 45" in build_prompt([44, 45])


def test_render_pages_returns_base64_png(tmp_path):
    pdf = tmp_path / "a.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.new_page()
    doc.save(pdf)
    doc.close()
    [png] = render_pages_b64(pdf, [2], dpi=40)
    assert base64.b64decode(png)[:4] == b"\x89PNG"
