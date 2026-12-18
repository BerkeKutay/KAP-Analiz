from kap_agent.ingestion.tables import classify_page, find_table_pages, table_likeness

BOARD = "Yönetim Kurulu Üyeleri\n" + "\n".join(
    f"Ad Soyad {i} Başkan 2023 2024 {i}00.000 TL %{i}" for i in range(1, 12)
)


def test_table_page_with_topic_is_classified():
    kinds = classify_page(BOARD + "\nGörev süresi 3 yıl, bağımsız üye 2 kişi")
    assert "board" in kinds


def test_prose_page_is_not_a_table_even_if_topic_matches():
    prose = "Yönetim kurulu üyeleri şirketi yönetir.\n" * 10
    assert classify_page(prose) == {}


def test_numbers_without_topic_give_no_kind():
    assert classify_page("\n".join(f"{i} {i * 7} {i * 11}" for i in range(30))) == {}


def test_table_likeness_counts_numbers_and_lines():
    assert table_likeness("a 1 2\n\nb 3") == (3, 2)


def test_find_table_pages_reads_folder(tmp_path):
    d = tmp_path / "ACME"
    d.mkdir()
    (d / "page_0007.txt").write_text(BOARD + "\nGörev süresi bağımsız üye", encoding="utf-8")
    (d / "page_0008.txt").write_text("plain prose", encoding="utf-8")
    found = find_table_pages(tmp_path)
    assert [(c.company, c.page, c.kind) for c in found] == [("ACME", 7, "board")]
