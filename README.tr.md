# KAP Analyst Agent

Türkçe halka arz izahnameleri ve KAP açıklamaları üzerinde SQL, anlamsal arama ve hesaplama araçlarıyla çalışan, kaynak gösteren, framework kullanmayan, iki dilli (TR/EN) bir LLM agent'ı.

[English README](README.md)

> **Durum: devam ediyor (7 aşamanın 1. aşaması tamam).** Agent, dokuz Türk halka arzı üzerinde SQL ile cevaplanabilen soruları yanıtlıyor. İzahname metninde anlamsal arama, arayüz, değerlendirme ve deploy [PROJECT_PLAN.md](PROJECT_PLAN.md) içinde planlandı.
>
> Bu bir portföy projesidir, yatırım tavsiyesi değildir.

## Bugün ne yapıyor

```bash
uv run python -m kap_agent.cli --trace "Balsu ve Mopaş'ın halka arz büyüklükleri arasındaki fark kaç TL?"
```

Hangi aracın çağrılacağına model karar verir; araçları sade Python çalıştırır ve sonucu modele geri verir (`src/kap_agent/agent/loop.py`, yaklaşık 60 satır, en fazla 8 adım, her araç çağrısı kayda geçer):

| Araç | Görevi |
|---|---|
| `run_sql` | Halka arz veritabanında salt okunur SQL. Şema veritabanından okunup araç açıklamasına konur. Yazma girişimleri dört katmanda reddedilir (salt okunur bağlantı, SQLite authorizer, tek SELECT/WITH ifadesi, satır ve süre sınırı). |
| `get_company_info` | Bir şirket için tek çağrı: halka arz koşulları, fon kullanımı, kaynak belgeler. Ticker ve adı büyük/küçük harf ve Türkçe karakter farkı gözetmeden eşler. |
| `calculate` | Beyaz listeli AST ile tam hesaplama, `eval` yok. |

Altında: Gemini function calling, rate limit, retry ve disk cache'li provider'dan bağımsız LLM katmanı (`src/kap_agent/llm/`) ve veri hattı (`src/kap_agent/ingestion/`).

## Veri hattı

İzahnameler repoda yok. PDF'leri `data/raw/prospectuses/`, tek sayfalık aracı kurum özetlerini `data/raw/disclosures/` altına koy (ikisi de git'e girmez), sonra:

```bash
uv run python scripts/ocr.py                 # sayfa sayfa metin; taranmış sayfalar için OCR (tesseract + tur.traineddata gerekir)
uv run python scripts/find_pages.py          # fon kullanımı aday sayfalarını sırala
uv run python scripts/extract_fund_use.py    # bu sayfaların görüntülerini ikinci okuyucu olarak Gemini API'ye GÖNDERİR
uv run python scripts/compare_fund_use.py    # tesseract ile karşılaştır, inceleme CSV'si yaz
uv run python scripts/ingest.py              # data/processed/kap.db oluştur
```

SPK izahnamelerinin çoğu taranmış resimdir ve tesseract tablo hücrelerindeki rakamları yanlış okur (örneğin `%55-%65`, `455-9965` çıktı). Bu yüzden bir rakama tek okumayla güvenilmez:

- görüntü okuyabilen bir model, fon kullanımı sayfalarını bağımsız ikinci okuyucu olarak okur;
- iki okuma satır satır karşılaştırılır; uyuşma (ya da CSV'ye kaydedilmiş bir insan kontrolü) `verified = 1` yapar;
- yüzdeler 100'e ulaşabilmeli, değilse şirketin fon kullanımı hiç kaydedilmez;
- her rakam kaynak dosya ve sayfasını taşır, agent yalnızca araçların döndürdüğü kaynakları gösterebilir;
- okunamayan her şey `NULL` kalır ve agent bilmediğini söyler.

Ayrıntı ve ölçümler: [docs/ocr-verification.md](docs/ocr-verification.md).

## Hızlı başlangıç

[uv](https://docs.astral.sh/uv/) ve **billing bağlı olmayan** bir projeden alınmış ücretsiz [Google AI Studio](https://aistudio.google.com/apikey) anahtarı gerekir.

```bash
uv sync
cp .env.example .env        # anahtarı .env'e yaz (asla .env.example'a değil)
uv run pytest
```

## Tasarım kararları

- **Agent framework'ü yok.** Döngü sade Python; her adım görünür ve anlatılabilir.
- **Provider'dan bağımsız tipler.** Google SDK'sını sadece `gemini.py` bilir; döngü, senaryolu sahte bir modelle test edilir.
- **Hatalar veridir.** Başarısız araç çağrısı modele sonuç olarak döner, model kendi SQL'ini düzeltebilir.
- **Tasarım gereği sıfır maliyet.** Sadece ücretsiz katman, istemci tarafı limiter, backoff'lu retry, disk cache'i, günlük kullanım logu.
- **Eksik, yanlıştan iyidir.** Eksik ya da toplamı tutmayan bir fon kullanımı listesi kaydedilmez.
- **Testler ağa çıkmaz.** 213 test.

## Sınırlamalar (dürüst liste)

- Dokuz şirket. 23 fon kullanımı satırının 22'si doğrulanmış (9'u iki bağımsız makine okumasıyla, 13'ü PDF'e bakılarak elle, `data/review/fund_use_manual.csv`); biri değil ve işaretli. OCR `%` işaretini yanlış okuyor: temiz sayfalarda sayıların yaklaşık %10'u ve `%` rakamlarının çoğu hatalı çıktı ([docs/ocr-verification.md](docs/ocr-verification.md)); bu yüzden serbest OCR metnindeki rakamlara ikinci bir kaynak olmadan güvenilmemeli.
- Vişne Madencilik'in fon kullanımı yok (yüzdeler toplamı tutmadı). Akfen, Çitlekçi ve Gülermak için fiyat ve büyüklük henüz yok (aracı kurum özeti yok); Kalyon'un izahnamesi yok. Aracı kurum sütunu her yerde boş.
- KAP otomatik isteklere kapalı, bu yüzden `disclosures` tablosu boş ve henüz KAP verisi kullanılmıyor.
- İzahname metninde anlamsal arama yok (Aşama 2). Risk veya iş tanımı soruları cevaplanamaz.
- Model bazen araç çağırmadan, araç açıklamasındaki satır sayılarına bakarak cevap veriyor.
- Cache'in süre sonu yok; `LLM_CACHE_ENABLED=false` ile kapatılabilir.
