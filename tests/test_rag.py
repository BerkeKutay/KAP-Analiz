import hashlib
import json

from kap_agent.rag.chunking import chunk_page, clean_vision_text, detect_heading
from kap_agent.rag.index import build_index, count, iter_chunks, known_companies, search


class FakeEmbedder:
    """Deterministic 8-dim vectors from word hashes: texts sharing words are close."""

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * 8
        for w in text.lower().replace("passage:", "").replace("query:", "").split():
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 8] += 1.0
        norm = sum(x * x for x in v) ** 0.5 or 1.0
        return [x / norm for x in v]

    def embed_passages(self, texts):
        return [self._vec(t) for t in texts]

    def embed_query(self, text):
        return self._vec(text)


def test_detect_heading():
    assert detect_heading("19. ANA PAY SAHİPLERİ") == "19. ANA PAY SAHİPLERİ"
    assert detect_heading("5. RİSK FAKTÖRLERİ") == "5. RİSK FAKTÖRLERİ"
    assert detect_heading("RİSK FAKTÖRLERİ") is None  # unnumbered capitals are often OCR noise
    assert detect_heading("THINS PEER") is None
    assert detect_heading("Şirket yönetim kurulu kararı ile halka arz edilecektir.") is None
    assert detect_heading("TL") is None


def test_chunks_keep_page_and_section():
    text = "5. RİSK FAKTÖRLERİ\n" + "\n".join(
        f"Risk cümlesi numara {i} metin metin." for i in range(60)
    )
    chunks, section = chunk_page(
        text, company="ACME", source_file="ACME_prospectus.pdf", page=7, reader="ocr", size=300
    )
    assert len(chunks) > 3
    assert all(c.page == 7 and c.section == "5. RİSK FAKTÖRLERİ" for c in chunks)
    assert all(len(c.text) <= 300 + 60 for c in chunks)
    assert section == "5. RİSK FAKTÖRLERİ"
    assert len({c.id for c in chunks}) == len(chunks)


def test_chunks_overlap_so_cut_sentences_survive():
    lines = [f"satir {i:02d} " + "x" * 40 for i in range(20)]
    chunks, _ = chunk_page(
        "\n".join(lines), company="A", source_file="a.pdf", page=1, reader="ocr",
        size=200, overlap=100,
    )  # fmt: skip
    first_last = chunks[0].text.splitlines()[-1]
    assert first_last in chunks[1].text


def test_section_carries_across_pages_and_tiny_pages_are_skipped():
    _, section = chunk_page(
        "11. FON KULLANIMI\n" + "metin " * 40,
        company="A",
        source_file="a.pdf",
        page=1,
        reader="ocr",
    )
    chunks, _ = chunk_page(
        "devam eden metin " * 20, company="A", source_file="a.pdf", page=2, reader="ocr",
        section=section,
    )  # fmt: skip
    assert chunks[0].section == "11. FON KULLANIMI"
    assert chunk_page("1", company="A", source_file="a.pdf", page=3, reader="ocr")[0] == []


def test_clean_vision_text_dedupes_merged_cells():
    assert clean_vision_text("A | A | A | B | B | C") == "A | B | C"


def test_vision_text_replaces_ocr_and_no_table_does_not(tmp_path):
    text_dir, vision = tmp_path / "text", tmp_path / "vision"
    (text_dir / "ACME_prospectus").mkdir(parents=True)
    vision.mkdir()
    (text_dir / "ACME_prospectus" / "page_0001.txt").write_text("ocr sayfa bir " * 20)
    (text_dir / "ACME_prospectus" / "page_0002.txt").write_text("ocr sayfa iki " * 20)
    (vision / "ACME_prospectus_p0001.txt").write_text("Ortak | Pay\nAli | 60\nVeli | 40 " * 3)
    (vision / "ACME_prospectus_p0002.txt").write_text("NO_TABLE")
    got = {c.page: c for c in iter_chunks(text_dir, vision)}
    assert got[1].reader == "vision" and "Ali" in got[1].text
    assert got[2].reader == "ocr" and got[2].company == "ACME"


def test_build_and_search_with_filter(tmp_path):
    from kap_agent.rag.chunking import Chunk

    chunks = [
        Chunk("a1", "risk faktörleri döviz kuru riski", "AAA", "AAA_prospectus.pdf", 5, "", "ocr"),
        Chunk("b1", "fon kullanımı yatırım harcaması", "BBB", "BBB_prospectus.pdf", 9, "", "ocr"),
        Chunk("b2", "risk faktörleri faiz riski", "BBB", "BBB_prospectus.pdf", 4, "S", "vision"),
    ]
    idx = tmp_path / "chroma"
    emb = FakeEmbedder()
    assert build_index(idx, chunks, emb, batch_size=2) == 3
    assert build_index(idx, chunks, emb) == 3  # re-running upserts, no duplicates
    assert count(idx) == 3
    assert known_companies(idx) == ["AAA", "BBB"]

    hits = search(idx, emb, "risk faktörleri", top_k=3)
    assert {h.company for h in hits} >= {"AAA", "BBB"}
    only_b = search(idx, emb, "risk faktörleri", top_k=3, company="BBB")
    assert {h.company for h in only_b} == {"BBB"}
    top = only_b[0]
    assert (top.source_file, top.page, top.reader) == ("BBB_prospectus.pdf", 4, "vision")


def test_search_tool_returns_sources_and_validates(tmp_path):
    from kap_agent.llm.base import ToolCall
    from kap_agent.rag.chunking import Chunk
    from kap_agent.tools.base import ToolRegistry
    from kap_agent.tools.search import make_search_documents_tool

    idx = tmp_path / "chroma"
    emb = FakeEmbedder()
    build_index(
        idx,
        [
            Chunk("a", "risk faktörleri döviz " * 60, "AAA", "AAA_prospectus.pdf", 5, "", "ocr"),
            Chunk("b", "risk faktörleri faiz", "BBB", "BBB_prospectus.pdf", 9, "5. RİSK", "vision"),
        ],
        emb,
    )  # fmt: skip
    reg = ToolRegistry([make_search_documents_tool(idx, emb)])
    assert "AAA, BBB" in reg.specs()[0].description

    ok = reg.execute(ToolCall("search_documents", {"query": "risk faktörleri", "company": "bbb"}))
    assert not ok.is_error
    (res,) = ok.content["results"]
    assert res["source"] == "BBB_prospectus.pdf, p.9" and res["reader"] == "vision"

    long = reg.execute(ToolCall("search_documents", {"query": "risk faktörleri döviz"}))
    assert all(len(r["text"]) <= 700 for r in long.content["results"])

    assert reg.execute(ToolCall("search_documents", {"query": "x", "company": "ZZZ"})).is_error
    assert reg.execute(ToolCall("search_documents", {"query": "  "})).is_error
    assert reg.execute(ToolCall("search_documents", {})).is_error


def test_registry_has_search_only_with_an_index(tmp_path):
    from kap_agent.db.connection import connect_rw
    from kap_agent.tools.default import build_registry

    db = tmp_path / "t.db"
    connect_rw(db).close()  # creates the schema
    names = [s.name for s in build_registry(db, tmp_path / "missing").specs()]
    assert "search_documents" not in names


def test_bm25_matches_turkish_suffixes_and_diacritics():
    from kap_agent.rag.lexical import BM25

    docs = ["Halka arz gelirinin kullanım yerleri aşağıdadır", "Şirketin yönetim kurulu üyeleri"]
    scores = BM25(docs).scores("KULLANIM YERLERİNİN dağılımı")
    assert scores[0] > 0 and scores[1] == 0


def test_hybrid_search_finds_keyword_match_and_modes_work(tmp_path):
    from kap_agent.rag.chunking import Chunk

    chunks = [
        Chunk("a", "bilanço dönen varlıklar stoklar", "AAA", "a.pdf", 1, "", "ocr"),
        Chunk("b", "fon kullanım yerleri yatırım", "AAA", "a.pdf", 2, "", "ocr"),
        Chunk("c", "yönetim kurulu üyeleri", "AAA", "a.pdf", 3, "", "ocr"),
    ]
    idx, emb = tmp_path / "c", FakeEmbedder()
    build_index(idx, chunks, emb)
    for mode in ("dense", "lexical", "hybrid"):
        hits = search(idx, emb, "kullanım yerleri", top_k=2, company="AAA", mode=mode)
        assert hits[0].page == 2, mode
    assert search(idx, emb, "zzzz", top_k=2, mode="lexical") == []


def test_reranker_reorders_candidates_and_search_tool_uses_it(tmp_path):
    from kap_agent.llm.base import ToolCall
    from kap_agent.rag.chunking import Chunk
    from kap_agent.tools.base import ToolRegistry
    from kap_agent.tools.search import make_search_documents_tool

    class PreferPage9:
        def score(self, query, passages):
            return [10.0 if "ikinci" in p else 0.0 for p in passages]

    chunks = [
        Chunk("a", "risk faktörleri birinci metin", "AAA", "a.pdf", 1, "", "ocr"),
        Chunk("b", "risk faktörleri ikinci metin", "AAA", "a.pdf", 9, "", "ocr"),
    ]
    idx, emb = tmp_path / "c", FakeEmbedder()
    build_index(idx, chunks, emb)
    plain = search(idx, emb, "risk faktörleri birinci", top_k=2, company="AAA")
    assert plain[0].page == 1
    reranked = search(
        idx, emb, "risk faktörleri birinci", top_k=1, company="AAA", reranker=PreferPage9()
    )
    assert [h.page for h in reranked] == [9] and reranked[0].score == 10.0

    reg = ToolRegistry([make_search_documents_tool(idx, emb, PreferPage9())])
    out = reg.execute(ToolCall("search_documents", {"query": "risk faktörleri birinci"}))
    assert out.content["results"][0]["source"] == "a.pdf, p.9"


class ScriptedClient:
    def __init__(self, text):
        self.text, self.calls = text, 0

    def generate(self, messages, *, system=None, tools=None):
        from kap_agent.llm.base import LLMResponse

        self.calls += 1
        return LLMResponse(text=self.text)


def _hits():
    from kap_agent.rag.index import Hit

    return [
        Hit("Şirket 127 adet satış mağazası işletmektedir.\nBaşka.", "A", "a.pdf", 5, "", "ocr", 1),
        Hit("Genel kurul toplantısı yapılır.", "A", "a.pdf", 9, "", "ocr", 1),
    ]  # fmt: skip


def test_verify_quote_is_verbatim_but_ignores_whitespace_and_case():
    from kap_agent.rag.evidence import verify_quote

    passage = "Şirket 127 adet\nsatış mağazası işletmektedir."
    assert verify_quote("şirket 127 adet satış mağazası", passage)
    assert not verify_quote("Şirket 128 adet satış mağazası", passage)  # changed number
    assert not verify_quote("kısa", "kısa metin")  # too short to count as evidence
    assert verify_quote("Şirket 127 adet ... işletmektedir.", passage)  # ellipsis joins pieces


def test_extraction_keeps_verified_quotes_and_drops_invented_ones():
    from kap_agent.rag.evidence import extract_evidence

    reply = (
        '{"evidence": [{"passage": 1, "quotes": ["Şirket 127 adet satış mağazası işletmektedir.", '
        '"Şirket 500 adet mağaza işletmektedir bence."]}, {"passage": 7, "quotes": ["x" ]}]}'
    )
    client = ScriptedClient(reply)
    got = extract_evidence(client, "kaç mağaza?", _hits())
    assert [(e.hit.page, e.quotes) for e in got.evidence] == [
        (5, ("Şirket 127 adet satış mağazası işletmektedir.",))
    ]
    assert got.dropped_quotes == 2 and got.passages_read == 2 and client.calls == 1


def test_extraction_rejects_unparseable_reply():
    import pytest

    from kap_agent.rag.evidence import extract_evidence

    with pytest.raises(ValueError):
        extract_evidence(ScriptedClient("sorry, no"), "q", _hits())


def test_search_tool_returns_evidence_and_falls_back(tmp_path):
    from kap_agent.llm.base import ToolCall
    from kap_agent.rag.chunking import Chunk
    from kap_agent.tools.base import ToolRegistry
    from kap_agent.tools.search import make_search_documents_tool

    idx, emb = tmp_path / "c", FakeEmbedder()
    build_index(
        idx,
        [Chunk("a", "Şirket 127 adet satış mağazası işletmektedir.", "A", "a.pdf", 5, "", "ocr")],
        emb,
    )
    quote = "Şirket 127 adet satış mağazası işletmektedir."
    good = ScriptedClient(json.dumps({"evidence": [{"passage": 1, "quotes": [quote]}]}))
    reg = ToolRegistry([make_search_documents_tool(idx, emb, None, good)])
    out = reg.execute(ToolCall("search_documents", {"query": "mağaza sayısı"}))
    assert out.content["evidence"][0]["source"] == "a.pdf, p.5"
    assert out.content["evidence"][0]["quotes"] == ["Şirket 127 adet satış mağazası işletmektedir."]

    empty = ToolRegistry(
        [make_search_documents_tool(idx, emb, None, ScriptedClient('{"evidence": []}'))]
    )
    out = empty.execute(ToolCall("search_documents", {"query": "mağaza sayısı"}))
    assert out.content["evidence"] == [] and "rephrase" in out.content["note"]

    broken = ToolRegistry([make_search_documents_tool(idx, emb, None, ScriptedClient("nonsense"))])
    out = broken.execute(ToolCall("search_documents", {"query": "mağaza sayısı"}))
    assert "results" in out.content  # fell back to raw passages


def test_parse_reply_accepts_passage_as_list_or_string_and_rejects_junk():
    import pytest

    from kap_agent.rag.evidence import parse_reply

    reply = (
        '```json\n{"evidence": [{"passage": [1], "quotes": ["a"]}, '
        '{"passage": "2", "quotes": ["b"]}, {"passage": 3, "quotes": []}]}\n```'
    )
    assert parse_reply(reply) == [(1, ["a"]), (2, ["b"]), (3, [])]
    with pytest.raises(ValueError):  # a silent drop hid this bug once: fail loudly instead
        parse_reply('{"evidence": [{"passage": "first", "quotes": ["a"]}]}')
