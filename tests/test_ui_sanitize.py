from kap_agent.ui.sanitize import safe_markdown


def test_inline_image_becomes_alt_text():
    out = safe_markdown("Total ![chart](https://evil.example/?q=secret) done")
    assert "evil.example" not in out and "chart" in out


def test_reference_image_and_definition_are_removed():
    out = safe_markdown("see ![x][1]\n\n[1]: https://evil.example/p.png")
    assert "evil.example" not in out


def test_html_tags_that_load_resources_are_removed():
    assert "evil" not in safe_markdown('a <img src="https://evil.example/x.png"> b')
    assert "evil" not in safe_markdown('<iframe src="https://evil.example"></iframe>')


def test_plain_text_numbers_and_links_are_untouched():
    text = "Fiyat 12,50 TL. Kaynak: [KAP](https://www.kap.org.tr) sayfa 3"
    assert safe_markdown(text) == text
