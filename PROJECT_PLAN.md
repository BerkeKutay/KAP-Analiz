# KAP Analyst Agent: Proje Planı (Claude Code için)

> Bu dosya projenin tamamını tarif ediyor. Claude Code: bu dosyayı baştan sona oku, sonra **sadece mevcut aşama üzerinde çalış**. Her aşamanın sonunda dur, ne yaptığını özetle ve bir sonraki aşamaya geçmeden önce benden onay iste.

## 1. Amaç

Türk sermaye piyasası verisi (KAP açıklamaları ve halka arz izahnameleri) üzerinde çalışan bir **LLM agent'ı** ve onu gösteren **şık bir web arayüzü** geliştirmek. Agent, kullanıcının doğal dille sorduğu sorulara araç kullanarak cevap verecek: SQL sorgusu, doküman araması (RAG) ve hesaplama. Cevaplarda her zaman kaynak gösterecek.

Örnek sorular:
- "ABC şirketinin halka arzında fonun yüzde kaçı borç ödemesine gidiyor?"
- "Which companies in the dataset had the highest free-float ratio?"
- "XYZ izahnamesindeki en önemli 3 risk faktörü ne?"
- "Bu iki halka arzı fiyat, halka açıklık oranı ve fon kullanımı açısından karşılaştır."

**Asıl hedef portföy.** Bu proje GitHub'da sergilenecek ve CV'mde şu alanları kanıtlayacak: LLM agents, tool/function calling, MCP, RAG, SQL, LLM evaluation, FastAPI, Docker, MLflow, CI/CD, yeniden üretilebilir çalıştırma (deployment yerine, bkz. Aşama 7). Bu yüzden:
- Kod temiz, modüler ve okunabilir olmalı. Bir mülakatta satır satır anlatabilmeliyim.
- **Agent döngüsü LangChain/LangGraph gibi framework'ler kullanılmadan, sade Python ile yazılacak.** Mantığın görünür olması önemli.
- Repodaki her şey **İngilizce** olacak: kod, yorumlar, commit mesajları, README.
- Bana açıklamalarını **Türkçe** yap.
- Bu proje bağımsız bir proje. Başka projelerle ortak kütüphane yapma, sadece bu projenin ihtiyacına odaklan.

## 2. Geliştirme Ortamı

- **MacBook Air/Pro M1, 8 GB RAM, macOS.** Her karar buna uygun olmalı:
  - Tüm bağımlılıklar Apple Silicon (arm64) uyumlu olacak.
  - Bellek dar: aynı anda büyük modeller yükleme, embedding'i küçük batch'lerle yap, PDF'leri sayfa sayfa işle.
  - Docker Desktop for Mac kullanılacak. İmajlar `linux/arm64` üzerinde çalışmalı ve hafif olmalı (`python:3.11-slim`).
  - Embedding için PyTorch varsa Apple `mps` cihazını kullan, yoksa CPU'ya düş.
- GPU gerekmeyecek. Her şey bu laptopta çalışmalı.

## 3. Teknoloji Seçimleri

| Alan | Seçim |
|---|---|
| Dil | Python 3.11+ |
| Paket yönetimi | `uv` (yoksa `pip` + `requirements.txt`) |
| LLM | **Google Gemini API, ücretsiz katman (free tier)**, resmi `google-genai` SDK'sı ile. Model adı `.env`'den okunacak (`GEMINI_MODEL`), varsayılan olarak güncel bir Flash / Flash-Lite modeli kullanılacak. Kod yine de provider-agnostic bir `LLMClient` arayüzünün arkasında olacak. |
| Veritabanı | SQLite |
| Vektör DB | ChromaDB (lokal, persistent) |
| Embedding | **Küçük çok dilli model:** `intfloat/multilingual-e5-small` (varsayılan) veya `paraphrase-multilingual-MiniLM-L12-v2`. Türkçe ve İngilizce sorgular aynı indeksle çalışmalı. Model adı `.env`'den değiştirilebilir. |
| PDF parsing | `pymupdf` |
| MCP | Resmi `mcp` Python SDK |
| API | FastAPI |
| Arayüz | **Streamlit** (bkz. Bölüm 9) |
| Grafikler | Plotly |
| Eval takibi | MLflow (lokal) |
| Test | pytest |
| Lint/format | ruff |
| CI | GitHub Actions |
| Container | Docker + docker-compose |

API anahtarları `.env` dosyasında tutulacak. `.env` asla commit edilmeyecek, repoda sadece `.env.example` olacak.

## 4. Sıfır Maliyet Kuralları (ÖNEMLİ)

Bu projede **hiçbir şey için para ödenmeyecek**. Her tasarım kararı buna uymalı:

- **Gemini:** Sadece ücretsiz katman kullanılacak. Google AI Studio'dan alınan API anahtarı, **faturalandırma (billing) bağlanmamış** bir projeye ait olacak. Billing bağlanmadığı sürece ücret çıkmaz, limit aşılınca sadece `429 RESOURCE_EXHAUSTED` hatası döner. Kodda veya README'de billing açmayı öneren hiçbir adım olmayacak.
- **Ücretsiz katmanın sınırları var:** dakikalık istek (RPM), dakikalık token (TPM) ve günlük istek (RPD) limitleri. Kesin sayıları koda gömme, AI Studio'daki güncel limitlere göre `.env`'den ayarlanabilir yap. Kod şunları yapmalı:
  - `429` hatalarında exponential backoff ile tekrar denemek
  - basit bir istemci tarafı rate limiter
  - **yanıt cache'i** (aynı prompt + model için diske kaydedilen cevap)
  - günlük kullanılan istek ve token sayısının loglanması
- **Embedding modeli lokal çalışacak.** Embedding için Gemini kullanma, kota LLM çağrılarına kalsın.
- **Diğer servisler:** SQLite, ChromaDB, MLflow, Docker lokal ve ücretsiz. GitHub Actions public repoda ücretsiz. Canlı bir barındırma (deploy) **yapılmayacak**: sahibinin Gemini anahtarı başkalarına kullandırılmayacak (bkz. Aşama 7).
- **Ücretli hiçbir servis, kütüphane veya donanım önerme.** Bir adım ücretsiz yapılamıyorsa dur ve bana sor.

## 5. Veri Kapsamı ve Kurallar

- **Veri seti teması:** Borsa İstanbul'da **2025–2026 döneminde halka arz olmuş 8–10 şirket**. Mümkünse farklı sektörlerden seçilsin (sanayi, enerji, teknoloji, perakende, finans vb.), böylece karşılaştırma soruları anlamlı olur. README'de bu kapsam açıkça yazılacak.
- Aşama 1'in başında bana hangi şirketlerin izahnamelerini indirmem gerektiğini öneren bir liste ver. Hangi bilgileri nereden (KAP veya SPK sitesi) indirebileceğimi de söyle.
- KAP'ın resmi ve herkese açık bir API'si yok. **Agresif scraping yapma.** Veriyi ben elle indireceğim:
  - `data/raw/prospectuses/`: halka arz izahnameleri (PDF)
  - `data/raw/disclosures/`: bu şirketlerin seçilmiş KAP açıklamaları
- İleride bir scraper eklenirse `robots.txt` ve kullanım koşullarına uymalı, istekler arasında bekleme süresi olmalı ve varsayılan olarak kapalı olmalı.
- Ham veri dosyaları `.gitignore`'a eklenecek. Repoya küçük bir `data/sample/` seti konacak ki proje klonlanınca da çalışsın.

## 6. Repo Yapısı (hedef)

```
kap-analyst-agent/
├── README.md
├── README.tr.md
├── PROJECT_PLAN.md
├── pyproject.toml
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── .github/workflows/ci.yml
├── data/
│   ├── raw/            # gitignored
│   ├── sample/         # küçük, commit edilen örnek veri
│   └── processed/      # gitignored
├── src/kap_agent/
│   ├── config.py
│   ├── i18n/           # TR/EN arayüz metinleri (tr.json, en.json)
│   ├── llm/            # LLMClient arayüzü + Gemini implementasyonu, cache, rate limit
│   ├── ingestion/      # PDF/HTML parse, temizleme, DB'ye yazma
│   ├── db/             # şema, bağlantı, güvenli sorgu yardımcıları
│   ├── rag/            # chunking, embedding, retrieval
│   ├── tools/          # agent araçları (her araç: şema + fonksiyon)
│   ├── agent/          # agent döngüsü, prompt'lar, mesaj geçmişi
│   ├── mcp_server/     # araçları MCP üzerinden sunan server
│   └── api/            # FastAPI uygulaması
├── app/                # Streamlit arayüzü (çok sayfalı)
├── eval/
│   ├── questions.jsonl
│   └── run_eval.py
├── scripts/            # ingest.py, build_index.py vb.
├── docs/               # ekran görüntüleri, demo GIF, mimari diyagram
└── tests/
```

## 7. Veritabanı Şeması (başlangıç önerisi)

- `companies`: id, ticker, name, sector
- `disclosures`: id, company_id, disclosure_type, title, published_at, url, body_text
- `ipos`: id, company_id, prospectus_file, offer_price, total_shares_offered, free_float_ratio, offering_start, offering_end, intermediary, offering_size_try
- `ipo_fund_usage`: id, ipo_id, category (örn. borç ödemesi, yatırım, işletme sermayesi), percentage
- `documents`: id, source_type, source_id, file_path, page_count

İzahnamelerden yapılandırılmış alanları çıkarmak için önce kural tabanlı parsing dene. Yetmezse Gemini ile yapılandırılmış çıkarım yap (JSON schema + doğrulama). Sonuçları elle kontrol edebileceğim bir CSV'ye de yaz. Hangi alanın hangi yöntemle çıkarıldığını kodda ve README'de belirt.

## 8. Agent Araçları ve Dil Desteği

Araçlar (her biri JSON schema'sı tanımlı, test edilmiş, tek sorumluluklu):

1. `run_sql(query)`: **Sadece okuma (SELECT)**. Read-only bağlantı kullan, birden fazla statement'ı ve yazma işlemlerini reddet, satır limiti koy.
2. `search_documents(query, company=None, doc_type=None, k=5)`: RAG araması. Sonuçları chunk metni, dosya ve sayfa numarasıyla döndür.
3. `get_company_info(ticker_or_name)`: Şirket ve halka arz özet bilgisi.
4. `calculate(expression)`: Güvenli aritmetik. **`eval()` kullanma**, `ast` tabanlı güvenli bir değerlendirici yaz.

Agent döngüsü:
- Model araç çağırır, araç çalışır, sonuç modele döner. Bu, model final cevap verene kadar ya da maksimum adım sayısına (örn. 8) ulaşılana kadar devam eder.
- Araç hatalarını yakala ve hata mesajını modele geri ver, program çökmesin.
- Her adımı yapılandırılmış olarak kaydet (araç, argümanlar, süre, sonuç özeti). Arayüz bu kaydı gösterecek.
- Final cevap kaynak içermeli (tablo/satır ya da dosya + sayfa). Veri yoksa model uydurmamalı, "bilmiyorum" demeli.

**Dil desteği (TR + EN):**
- Agent, **sorunun dilinde** cevap verir (Türkçe soru → Türkçe cevap, İngilizce soru → İngilizce cevap). Kaynak dokümanlar Türkçe olsa bile.
- Arayüzde TR/EN dil seçici olacak. Seçilen dil arayüz metinlerini değiştirir, ayrıca kullanıcının dili belirsizse cevap dilini de belirler.
- Arayüz metinleri `i18n/tr.json` ve `i18n/en.json` içinde tutulacak, koda gömülmeyecek.
- Eval setinde hem Türkçe hem İngilizce sorular olacak.

## 9. Arayüz (Streamlit)

Arayüz projenin vitrini. Bir işe alımcının 1 dakikada anlayabileceği kadar net, bir mühendisin "içini" görebileceği kadar şeffaf olmalı. Çok sayfalı bir Streamlit uygulaması:

1. **Chat sayfası (ana sayfa)**
   - Sohbet arayüzü (`st.chat_message`), mesaj geçmişi
   - Her cevabın altında **kaynak kartları** (şirket, doküman, sayfa no; tıklanınca ilgili chunk metni açılır)
   - Açılır **"Agent nasıl düşündü?"** paneli: sırasıyla çağrılan araçlar, argümanları, süreleri, SQL sorgusu varsa kendisi
   - Kenar çubuğunda **hazır örnek sorular** (TR ve EN), tıklayınca soruluyor. Bunların cevapları önceden cache'lenmiş olsun.
2. **Halka arz panosu**
   - Veri setindeki şirketlerin tablosu (filtre ve sıralama)
   - Plotly grafikleri: halka arz büyüklüğü, halka açıklık oranları, fon kullanım dağılımı
   - İki şirketi yan yana karşılaştırma görünümü
3. **Hakkında / Mimari**
   - Projenin kısa açıklaması, mimari diyagram, kullanılan teknolojiler, eval sonuçları özeti, GitHub linki

Tasarım:
- Temiz ve profesyonel bir görünüm: özel tema (`.streamlit/config.toml`), tutarlı renkler, gereksiz emoji yok.
- Mobilde de okunabilir olsun.
- "Bu bir portföy projesidir, yatırım tavsiyesi değildir / This is a portfolio project, not investment advice" uyarısı her sayfada küçük olarak görünsün.
- Kota koruması: oturum başına ve günlük soru limiti. Limit dolunca kibar bir mesaj göster, örnek sorular cache'ten çalışmaya devam etsin.

## 10. Aşamalar

Her aşama ayrı commit(ler) ile bitecek. Her aşamada testler geçecek ve README güncellenecek.

### Aşama 0: İskelet
- Repo yapısı, `pyproject.toml`, ruff, pytest, `.env.example`, `.gitignore`
- `LLMClient` arayüzü + Gemini implementasyonu (function calling desteğiyle), retry/backoff, rate limiter ve disk cache
- **Kabul kriteri:** `pytest` çalışıyor (testlerde Gemini mock'lanıyor), basit bir Gemini çağrısı yapan script çalışıyor, aynı çağrı ikinci kez yapıldığında cache'ten dönüyor.

### Aşama 1: Veri + SQL + temel agent
- Önce bana indirmem gereken izahnamelerin listesini ver (Bölüm 5).
- İzahname ve açıklamaları parse edip SQLite'a yazan `scripts/ingest.py`
- `run_sql`, `get_company_info`, `calculate` araçları + birim testleri
- Sade Python agent döngüsü ve CLI: `python -m kap_agent.cli "soru"`
- **Kabul kriteri:** SQL ile cevaplanabilen 5 örnek soruya (TR ve EN) doğru cevap veriyor. `run_sql` yazma sorgularını reddediyor (testi var).

### Aşama 2: RAG
- Chunking (sayfa ve bölüm başlıklarını koruyarak), embedding, ChromaDB indeksi (`scripts/build_index.py`)
- `search_documents` aracı. Cevaplarda dosya + sayfa kaynağı gösteriliyor.
- **Kabul kriteri:** İzahnamedeki risk faktörleri ve fon kullanımı sorularına kaynaklı cevap veriyor. İngilizce soruyla Türkçe dokümanda doğru chunk bulunuyor.

### Aşama 3: Arayüz (ilk gösterilebilir versiyon)
- Bölüm 9'daki Streamlit uygulaması: chat sayfası, halka arz panosu, hakkında sayfası, TR/EN dil desteği
- `docs/` klasörüne ekran görüntüleri ve kısa bir demo GIF'i için talimat
- **Kabul kriteri:** `streamlit run app/Home.py` ile çalışıyor. Örnek sorular, kaynak kartları ve agent adımları paneli çalışıyor. Bu noktada proje GitHub'a konup CV'ye eklenebilecek durumda.

### Aşama 4: MCP Server
- Aynı araçları (aynı fonksiyonları tekrar kullanarak, kod kopyalamadan) bir MCP server olarak sun.
- README'ye Claude Desktop / Claude Code'a nasıl bağlanacağını anlatan bir bölüm ekle.
- **Kabul kriteri:** Bir MCP client'ı server'a bağlanıp araçları listeleyebiliyor ve çağırabiliyor.

### Aşama 5: Değerlendirme
- `eval/questions.jsonl`: 30–50 soru (SQL, RAG, karışık, cevapsız/tuzak sorular; TR ve EN). Her satırda beklenen cevap ve beklenen kaynak olacak.
- `eval/run_eval.py` şu metrikleri hesaplasın:
  - cevap doğruluğu (sayısal sorular için tolerans, metin sorular için LLM-as-judge)
  - kaynak isabeti
  - cevapsız sorularda doğru reddetme oranı
  - cevabın doğru dilde olup olmadığı
  - ortalama adım sayısı, gecikme, token kullanımı
- Ücretsiz kotayı korumak için: eval cache kullansın, `--limit N` ile sadece N soru çalıştırılabilsin, LLM-as-judge çağrıları da cache'lensin.
- Sonuçları MLflow'a logla. Özet sonuçlar arayüzün "Hakkında" sayfasında da görünsün.
- **Kabul kriteri:** Eval tek komutla çalışıyor, README'de sonuç tablosu var.

### Aşama 6: API + Docker + CI
- FastAPI: `POST /ask` (cevap + kaynaklar + araç adımları), `GET /health`
- Dockerfile + docker-compose (API + Streamlit), M1 üzerinde çalışıyor
- GitHub Actions: ruff + pytest (Gemini testlerde mock'lanmalı, CI'da API anahtarı gerekmesin)
- **Kabul kriteri:** `docker compose up` ile API ve arayüz ayağa kalkıyor, CI yeşil.

### Aşama 7: Yayına hazırlık (deploy YOK) — karar 2026-12-24
**Karar:** Hugging Face Spaces'e deploy edilmeyecek. Sebep: sahibin Gemini anahtarı başkalarına kullandırılmayacak; anahtarsız canlı demo ise yalnızca hazır örnek cevapları gösterir ki bunu video ve ekran görüntüleri de gösterir. Gerekirse sonra yeniden değerlendirilir.
- Anahtar `.env` içinde boş bırakılır; uygulama anahtar yokken yalnızca önceden üretilmiş örnek soruları gösterir. Kullanmak isteyen kendi anahtarını girer (README'de adımlar).
- Çalışmayı **video/GIF ve ekran görüntüleriyle** göstermek (`docs/screenshots.md`; çekimi sahibi yapar).
- README'ye "kendi anahtarınla çalıştır" ve "veriyi kendin hazırla" bölümleri. Temiz bir klonda neyin çalıştığı test edilir.
- **Veri paylaşımı (karar bekliyor):** izahname PDF'lerinin, OCR metninin ve ChromaDB indeksinin (izahname metnini birebir içerir) repoda yayınlanıp yayınlanmayacağı. Araştırmada ne açık bir lisans/yasak ne de başka sitelerin (aracı kurumlar izahnamelerini kendi sitelerinde yayınlıyor) sorun yaşadığına dair bir kayıt bulundu; bu hukuki görüş değildir. Varsayılan: yalnızca kendi çıkardığımız yapısal veri, eval setleri ve kod paylaşılır.
- **Kabul kriteri:** README'de video/ekran görüntüleri ve "kendi anahtarınla çalıştır" adımları var; temiz klonda örnek sorular ve testler çalışıyor.

## 11. README Beklentisi

İki README olacak: `README.md` (İngilizce, ana) ve `README.tr.md` (Türkçe). İkisi de birbirine link versin. İçerik:
- Tek cümlelik özet + demo GIF/video ve ekran görüntüleri (canlı demo linki yok, bkz. Aşama 7)
- Mimari diyagram (Mermaid)
- Özellikler listesi
- Kurulum ve çalıştırma (3–4 komut)
- Eval sonuçları tablosu
- Tasarım kararları: neden framework'süz agent, neden bu embedding modeli, SQL güvenliği nasıl sağlandı, ücretsiz kotayla nasıl çalışıldı
- Sınırlamalar ve gelecek çalışmalar (dürüst ol, abartma)
- Veri kaynağı notu ve "yatırım tavsiyesi değildir" uyarısı

## 12. Öğrenme Modu (ÖNEMLİ)

Bu projeyi sadece portföy için değil, **öğrenmek için** de yapıyorum. Bitirdiğimde her parçayı kendi cümlelerimle bir mülakatta anlatabilmeliyim. Bu yüzden hız değil anlaşılırlık öncelikli. Tüm açıklamaları Türkçe yap.

**Her adımdan önce:**
- Ne yapacağını ve **neden** gerektiğini 2–4 cümleyle anlat. Bu parça projede hangi sorunu çözüyor?
- Önemli bir tasarım kararı varsa alternatifleri kısaca karşılaştır. Örnek: "Neden ChromaDB, neden FAISS değil?", "Neden chunk boyutu 500 token?" Seçtiğin yolu gerekçesiyle söyle.
- Yeni bir kavram geçiyorsa (function calling, embedding, MCP, backoff, cache, read-only bağlantı vb.) önce basitçe açıkla, mümkünse küçük bir örnekle.

**Kodu yazarken:**
- Kodu tek seferde dev bloklar halinde değil, anlaşılır parçalar halinde yaz. Her parçadan sonra **nasıl çalıştığını** açıkla: kritik satırlar ne yapıyor, veri nereden gelip nereye gidiyor.
- Koddaki yorumlar İngilizce ve kısa kalsın (repo profesyonel görünmeli). Ayrıntılı açıklamaları bana sohbette Türkçe yap.
- Agent döngüsü, araç şemaları, RAG retrieval ve MCP server gibi **çekirdek parçalarda** daha yavaş git. Bunlar mülakatta en çok sorulacak yerler.

**Her aşamanın sonunda:**
- Kısa bir **"Bu aşamada ne öğrendik"** özeti yaz: kavramlar, kararlar ve nedenleri.
- Bu aşamayla ilgili mülakatta sorulabilecek **2–3 soru ve kısa cevapları**nı ver. Örnek: "Agent'ın sonsuz döngüye girmesini nasıl engelledin?"
- Kendi başıma deneyebileceğim **küçük bir alıştırma** öner. Örnek: "Yeni bir araç ekle: iki tarih arasındaki açıklamaları say." Ben istemedikçe alıştırmayı benim yerime çözme.
- Bu açıklamaları `docs/learning-notes.md` dosyasına da aşama aşama ekle (Türkçe olabilir, repoda kalabilir ya da `.gitignore`'a eklenebilir; bunu bana sor).

**Etkileşim:**
- Bir şeyi anlamadığımı söylersem farklı bir yoldan, daha basit anlat.
- Ben "hızlı geç" demedikçe açıklama adımlarını atlama.

## 13. Claude Code için Çalışma Kuralları

- Mevcut aşamanın dışına çıkma. Fikir varsa README'deki "Future work" bölümüne ya da bana not olarak yaz.
- Kod yazmadan önce o aşama için kısa bir plan göster.
- Bağımlılık eklemeden önce neden gerektiğini söyle.
- Her yeni araç ve kritik fonksiyon için test yaz.
- Gizli bilgileri (API key vb.) asla koda ya da commit'e koyma.
- Commit mesajları İngilizce ve anlamlı olsun (Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`).
- Emin olmadığın bir veri alanını uydurma. Parse edilemiyorsa `None` bırak ve logla.
- Her aşamanın sonunda bana Türkçe olarak şunları ver: ne yapıldı, nasıl test ettim, bilinen eksikler, bir sonraki aşama için önerin (Bölüm 12'deki öğrenme özeti, mülakat soruları ve alıştırmayla birlikte).

## 14. CV'ye Girecek Hali (proje bitince güncellenecek)

**KAP Analyst Agent** | Python, Gemini API, LLM Function Calling, MCP, RAG, ChromaDB, SQL, Streamlit, FastAPI, Docker, MLflow, GitHub Actions
- Built a framework-free, bilingual (TR/EN) LLM agent that answers natural-language questions on Turkish IPO prospectuses and KAP disclosures using SQL, semantic search and calculation tools, with cited sources.
- Developed a Streamlit app with chat, source citations, an agent-trace view and an interactive IPO dashboard.
- Exposed the toolset as an MCP server usable from MCP-compatible clients.
- Designed a [N]-question evaluation suite tracked in MLflow; reached [X]% answer accuracy and [Y]% source accuracy.
- Containerized with Docker, CI with GitHub Actions; runs entirely on free-tier resources.
