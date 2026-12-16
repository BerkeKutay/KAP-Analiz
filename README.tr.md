# KAP Analyst Agent

Türkçe halka arz izahnameleri ve KAP açıklamaları üzerinde SQL, anlamsal arama ve hesaplama araçlarıyla çalışan, kaynak gösteren, framework kullanmayan, iki dilli (TR/EN) bir LLM agent'ı.

[English README](README.md)

> **Durum: devam ediyor (7 aşamanın 0. aşaması).** Şu an sadece LLM katmanı var. Agent, veri hattı, arayüz, değerlendirme ve deploy [PROJECT_PLAN.md](PROJECT_PLAN.md) içinde planlandı.
>
> Bu bir portföy projesidir, yatırım tavsiyesi değildir.

## Bugün neler var

Gemini ücretsiz katmanında yaşamak üzere tasarlanmış, provider'dan bağımsız bir LLM katmanı (`src/kap_agent/llm/`):

| Modül | Görevi |
|---|---|
| `base.py` | Provider'dan bağımsız tipler ve `LLMClient` arayüzü |
| `gemini.py` | Function calling, exponential backoff ile retry ve thought-signature taşıma |
| `rate_limiter.py` | İstemci tarafı, kayan pencereli dakikalık istek limiti |
| `cache.py` | Diske yazılan yanıt cache'i |
| `usage.py` | Günlük istek ve token sayacı |

## Hızlı başlangıç

[uv](https://docs.astral.sh/uv/) ve **billing bağlı olmayan** bir projeden alınmış ücretsiz [Google AI Studio](https://aistudio.google.com/apikey) anahtarı gerekir.

```bash
uv sync
cp .env.example .env        # anahtarı .env'e yaz (asla .env.example'a değil)
uv run python scripts/hello_llm.py   # iki kez çalıştır: ikincisi cache'ten gelir
uv run pytest
```

## Tasarım kararları

- **Agent framework'ü yok.** Agent döngüsü sade Python olacak; her adım görünür ve anlatılabilir.
- **Provider'dan bağımsız tipler.** Google SDK'sını sadece `gemini.py` bilir.
- **Tasarım gereği sıfır maliyet.** Sadece ücretsiz katman, 429'u önleyen limiter, kalanı için backoff, tekrar eden çağrılar için disk cache'i ve günlük kullanım logu.
- **Testler ağa çıkmaz.** Gemini, gerçek SDK yanıt tipleriyle mock'lanır.

## Sınırlamalar

- Henüz agent, veri, arama ve arayüz yok.
- Cache'in süre sonu yok; `LLM_CACHE_ENABLED=false` ile kapatılabilir.
