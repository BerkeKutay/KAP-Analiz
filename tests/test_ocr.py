import pymupdf
import pytest

from kap_agent.ingestion import ocr

STAMP = "https://spk.gov.tr/dokuman-dogrulama"
LONG_TEXT = "Halka arz gelirinin kullanimi hakkinda bilgi. " * 12  # well above MIN_TEXT_CHARS


def make_pdf(path, page_texts):
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(40, 40, 550, 800), text, fontsize=9)
    doc.save(path)
    doc.close()
    return path


@pytest.fixture
def fake_tesseract(monkeypatch):
    calls = []

    def fake(png, tessdata, lang=ocr.DEFAULT_LANG):
        calls.append(len(png))
        return "OCR RESULT\nDoğrulama Kodu: abc-123"

    monkeypatch.setattr(ocr, "tesseract_ocr", fake)
    return calls


def test_strip_stamp_removes_only_stamp_lines():
    text = "Doğrulama Kodu: 524cd157\nhttps://spk.gov.tr/dokuman-dogrulama\nReal content\n"
    assert ocr.strip_stamp(text) == "Real content"


@pytest.mark.parametrize(
    "noisy",
    [
        "Doğrulama Kodu; 524cd157- - — -",
        "Dogrulama Kodu. 524cd157-aa",
        "pk.gov.tr/dokuman-dogrulama",
        "ps://spk.gov.tr/dokuman-dogrulama",
        "oğrulama Mesai dk gov tridokuman-dogrulama 524cd157",
    ],
)
def test_strip_stamp_handles_ocr_garbled_stamp(noisy):
    assert ocr.strip_stamp(f"{noisy}\nReal content") == "Real content"


def test_strip_stamp_keeps_long_lines_mentioning_verification():
    line = "Belge dokuman-dogrulama sayfasindan dogrulanabilir; " + "ayrinti " * 20
    assert ocr.strip_stamp(line) == line.strip()


def test_page_with_text_layer_is_not_ocred(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [LONG_TEXT])
    [result] = ocr.process_pdf(pdf, tmp_path / "out")
    assert result.method == "text"
    assert fake_tesseract == []
    assert "Halka arz gelirinin" in ocr.page_path(tmp_path / "out" / "a", 1).read_text()


def test_stamp_only_page_is_ocred_and_stamp_is_stripped(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [STAMP])
    [result] = ocr.process_pdf(pdf, tmp_path / "out")
    assert result.method == "ocr"
    assert len(fake_tesseract) == 1
    assert ocr.page_path(tmp_path / "out" / "a", 1).read_text() == "OCR RESULT"


def test_mixed_document_uses_the_right_method_per_page(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [LONG_TEXT, STAMP, LONG_TEXT])
    methods = [r.method for r in ocr.process_pdf(pdf, tmp_path / "out")]
    assert methods == ["text", "ocr", "text"]


def test_rerun_skips_finished_pages(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [STAMP, STAMP])
    ocr.process_pdf(pdf, tmp_path / "out")
    results = ocr.process_pdf(pdf, tmp_path / "out")
    assert [r.method for r in results] == ["skipped", "skipped"]
    assert len(fake_tesseract) == 2  # only the first run called tesseract


def test_force_reprocesses(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [STAMP])
    ocr.process_pdf(pdf, tmp_path / "out")
    ocr.process_pdf(pdf, tmp_path / "out", force=True)
    assert len(fake_tesseract) == 2


def test_page_selection_ignores_out_of_range_pages(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [STAMP, STAMP, STAMP])
    results = ocr.process_pdf(pdf, tmp_path / "out", pages=[2, 3, 99])
    assert [r.page for r in results] == [2, 3]
    assert not ocr.page_path(tmp_path / "out" / "a", 1).exists()


def test_no_temp_files_are_left_behind(tmp_path, fake_tesseract):
    pdf = make_pdf(tmp_path / "a.pdf", [STAMP])
    ocr.process_pdf(pdf, tmp_path / "out")
    assert [p.name for p in (tmp_path / "out" / "a").iterdir()] == ["page_0001.txt"]
