"""All user-visible UI text, in both languages."""

from __future__ import annotations

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "language": "Language",
        "disclaimer": (
            "Portfolio project, not investment advice. Figures read from scanned PDFs "
            "may contain OCR errors; unverified values are marked."
        ),
        "chat_title": "KAP Analyst",
        "chat_intro": (
            "Ask about Turkish IPOs. The agent queries a database, searches prospectus "
            "text and does the arithmetic, and shows its sources."
        ),
        "examples": "Example questions",
        "examples_note": "Answers are pre-computed, so they cost no API quota.",
        "input": "Ask a question about the IPOs",
        "thinking": "The agent is working...",
        "sources": "Sources",
        "no_sources": "No document or database source was used.",
        "steps": "How did the agent think?",
        "no_steps": "The model answered without calling any tool.",
        "cached": "Pre-computed example answer",
        "rechecked": (
            "The first draft contained figures no tool had returned; the agent was "
            "asked to redo it from tool results."
        ),
        "page": "page",
        "reader_ocr": "OCR text, not verified",
        "reader_vision": "read by a vision model, not verified",
        "tokens": "model calls: {calls}, tokens in/out: {tin}/{tout}",
        "step_limit": "The step limit was reached, so this answer may be incomplete.",
        "no_key": "No GEMINI_API_KEY is configured, so only the example questions work.",
        "error": "The model call failed ({kind}). Please try again later.",
        "left": "Questions left this session: {n}",
        "dash_title": "IPO dashboard",
        "about_title": "About and architecture",
    },
    "tr": {
        "language": "Dil",
        "disclaimer": (
            "Portföy projesidir, yatırım tavsiyesi değildir. Taranmış PDF'lerden okunan "
            "rakamlarda OCR hataları olabilir; doğrulanmamış değerler işaretlenir."
        ),
        "chat_title": "KAP Analisti",
        "chat_intro": (
            "Türkiye'deki halka arzlar hakkında sorun. Ajan veritabanını sorgular, "
            "izahname metninde arar, hesabı yapar ve kaynaklarını gösterir."
        ),
        "examples": "Örnek sorular",
        "examples_note": "Cevaplar önceden üretildi, API kotası harcamaz.",
        "input": "Halka arzlar hakkında bir soru sorun",
        "thinking": "Ajan çalışıyor...",
        "sources": "Kaynaklar",
        "no_sources": "Hiçbir belge veya veritabanı kaynağı kullanılmadı.",
        "steps": "Ajan nasıl düşündü?",
        "no_steps": "Model hiçbir araç çağırmadan cevapladı.",
        "cached": "Önceden üretilmiş örnek cevap",
        "rechecked": (
            "İlk taslakta hiçbir aracın döndürmediği rakamlar vardı; ajandan cevabı "
            "araç sonuçlarına dayanarak yeniden yazması istendi."
        ),
        "page": "sayfa",
        "reader_ocr": "OCR metni, doğrulanmamış",
        "reader_vision": "görüntü modeliyle okundu, doğrulanmamış",
        "tokens": "model çağrısı: {calls}, token giriş/çıkış: {tin}/{tout}",
        "step_limit": "Adım sınırına ulaşıldı, bu cevap eksik olabilir.",
        "no_key": "GEMINI_API_KEY tanımlı değil, yalnızca örnek sorular çalışır.",
        "error": "Model çağrısı başarısız oldu ({kind}). Lütfen daha sonra tekrar deneyin.",
        "left": "Bu oturumda kalan soru: {n}",
        "dash_title": "Halka arz panosu",
        "about_title": "Hakkında ve mimari",
    },
}


def t(lang: str, key: str, **fmt: object) -> str:
    text = STRINGS.get(lang, STRINGS["en"])[key]
    return text.format(**fmt) if fmt else text
