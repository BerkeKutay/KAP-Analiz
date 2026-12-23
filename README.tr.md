# KAP Analyst Agent

Türkçe halka arz izahnameleri ve KAP açıklamaları üzerinde SQL, anlamsal arama ve hesaplama araçlarıyla çalışan, kaynak gösteren, framework kullanmayan, iki dilli (TR/EN) bir LLM agent'ı.

[English README](README.md)

> **Durum: devam ediyor (7 aşamanın 6. aşaması tamam).** Agent, dokuz Türk halka arzı üzerinde SQL ile cevaplanabilen soruları ve izahname metninin ne söylediğine dair soruları (riskler, iş tanımı, strateji) dosya ve sayfa kaynağıyla yanıtlıyor. Streamlit arayüzü mevcut; değerlendirme ve deploy [PROJECT_PLAN.md](PROJECT_PLAN.md) içinde planlandı.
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
| `search_documents` | İzahname metninde anlamsal arama. Soruya cevap veren birebir alıntıları, dosya ve PDF sayfası ile metnin nasıl okunduğunu (`ocr` ya da `vision`) birlikte döndürür. |
| `calculate` | Beyaz listeli AST ile tam hesaplama, `eval` yok. |

### Belge araması nasıl çalışıyor

1. **Parçalama** (`rag/chunking.py`): yaklaşık 800 karakter, sayfa sınırını geçmez (atıf edilen sayfa kesin olur); her parça bölüm başlığını taşır (örneğin `5. RİSK FAKTÖRLERİ`).
2. **İndeks** (`scripts/build_index.py`): yerel `multilingual-e5-small` gömmeleri (PyTorch), ChromaDB'de 9.750 parça; 8 GB'lık M1'de yaklaşık 5 dakikada kurulur. Görüntü modelinin okuduğu 53 tablo sayfası OCR metninin yerini alır.
3. **Getirme**: anlam ve BM25 adayları, sonra çok dilli bir cross-encoder 200 adayı yeniden sıralar.
4. **Kanıt çıkarma** (`rag/evidence.py`): bir model çağrısı soruya cevap veren cümleleri kopyalar; kod her alıntının kendi parçasında birebir geçtiğini doğrular, geçmeyeni atar (12 soruluk kontrolde %7 atıldı). Agent yalnızca doğrulanmış alıntılarla cevap verir.

12 risk ve iş tanımı sorusunda ölçüldü (etiketleri bir LLM hakem verdi, yani gösterge): yeniden sıralama kesinlik@5'i Türkçede yaklaşık 0,40'tan 0,57'ye, İngilizcede 0,23'ten 0,48'e çıkardı; İngilizce sorgular 12 sorunun 12'sinde alakalı parça buldu. İşe yaramayanlar dahil tüm deneyler [docs/findings-log.md](docs/findings-log.md) içinde.

Altında: Gemini function calling, rate limit, retry ve disk cache'li provider'dan bağımsız LLM katmanı (`src/kap_agent/llm/`) ve veri hattı (`src/kap_agent/ingestion/`).

## Nerede ne çalışıyor: bizim kodumuz ve Gemini

Gemini (`gemini-3.5-flash-lite`, ücretsiz katman) dil modelidir. Etrafındaki her şey bu depodaki koddur ve bir cevaba güvenilip güvenilemeyeceğini belirleyen işin çoğu yerelde çalışır.

| | Yerelde çalışır (ağa çıkmaz) | Gemini yapar (metin Google'a gider) |
|---|---|---|
| **PDF'leri okuma** | Tesseract ile OCR; sayfa ve parça işleme | Tek seferlik: fon kullanımı ve tablo sayfalarının görüntüleri ikinci kez okundu (`scripts/extract_fund_use.py`, `scripts/read_tables.py`) |
| **Arama** | Parçalama, embedding (`multilingual-e5-small`), ChromaDB, BM25, sıra birleştirme, cross-encoder rerank | hiçbiri |
| **Veri** | SQLite veritabanı, SQL aracı, hesap aracı, şirket araması | hiçbiri |
| **Ajan** | Döngü, araç kaydı, adım sınırı, hata yönetimi, önbellek, hız sınırı | Hangi aracın çağrılacağına karar verme ve nihai cevabı yazma (soru, getirilen pasajlar ve SQL satırları gider) |
| **Kanıt** | Alıntı kontrolü: alıntı pasajda harfi harfine geçmeli (`verify_quote`) | Soruyu cevaplayan cümleleri seçme |
| **Güven kontrolleri** | Dayanak koruması (rakam, isim, yanlış şirket rakamı, tarih), değerlendirme puanlayıcıları | Değerlendirmedeki LLM hakem (isteğe bağlı, yalnızca gösterge) |
| **Arayüzler** | Streamlit arayüzü, FastAPI, MCP sunucusu, MLflow takibi | hiçbiri |

Kısaca: Gemini soruyu okur, hangi aracı çağıracağına karar verir ve cevabı kelimelere döker. Arama, veritabanı işi, doğrulama ve güvenlik kontrollerini bizim kodumuz yapar; "kaynağı olmayan rakam yok" kuralını da o uygular. Modeli değiştirmek yalnızca `src/kap_agent/llm/gemini.py` dosyasına dokunur; embedding ve rerank zaten yerel açık modellerdir.

## Veri hattı

İzahnameler repoda yok. PDF'leri `data/raw/prospectuses/`, tek sayfalık aracı kurum özetlerini `data/raw/disclosures/` altına koy (ikisi de git'e girmez), sonra:

```bash
uv run python scripts/ocr.py                 # sayfa sayfa metin; taranmış sayfalar için OCR (tesseract + tur.traineddata gerekir)
uv run python scripts/find_pages.py          # fon kullanımı aday sayfalarını sırala
uv run python scripts/extract_fund_use.py    # bu sayfaların görüntülerini ikinci okuyucu olarak Gemini API'ye GÖNDERİR
uv run python scripts/compare_fund_use.py    # tesseract ile karşılaştır, inceleme CSV'si yaz
uv run python scripts/ingest.py              # data/processed/kap.db oluştur
uv run python scripts/find_tables.py         # görüntü okumaya değer tablo sayfalarını listele (yerel)
uv run python scripts/read_tables.py         # listedeki sayfa görüntülerini Gemini'ye GÖNDERİR (yalnızca onaylı liste)
uv run python scripts/build_index.py --reset # metni ChromaDB'ye göm (ilk çalıştırma ~470 MB indirir)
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
uv run streamlit run app/Home.py     # sohbet, pano, hakkında
```

Sohbet sayfası her cevap için kaynak kartlarını ve ajanın araç çağrılarının (çalıştırdığı SQL
dahil) açılır iznini gösterir. Kenar çubuğundaki örnek sorular önceden üretilmiştir
(`scripts/build_examples.py`, `data/examples/` içinde), bu yüzden API anahtarı olmadan çalışır.
Canlı sorular ücretsiz kotayı korumak için oturum ve gün başına sınırlıdır.
Ekran görüntüsü ve GIF talimatı: [docs/screenshots.md](docs/screenshots.md).

## Araçları Claude Desktop veya Claude Code'dan kullanma (MCP)

Aynı dört araç [MCP](https://modelcontextprotocol.io) sunucusu olarak stdio üzerinden sunulur
(`src/kap_agent/mcp_server.py`; ajanın araç kaydını kullanır, araç kodu kopyalanmaz).
MCP istemcisinin kendi modeli vardır, bu yüzden `search_documents` dosya ve sayfa bilgisiyle
ham pasajları döndürür ve sunucu API anahtarı istemez. `/path/to/KAP-Analiz` yerine kendi klasörünü yaz.

Claude Code:

```bash
claude mcp add kap-analyst -- uv run --directory /path/to/KAP-Analiz python -m kap_agent.mcp_server
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "kap-analyst": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/KAP-Analiz", "python", "-m", "kap_agent.mcp_server"]
    }
  }
}
```

Resmi MCP Python istemcisiyle test edildi (gerçek bir stdio alt sürecinde araç listeleme ve
çağrı). Claude Desktop'ın kendisinde henüz denenmedi. İlk belge aramasında gömme ve yeniden
sıralama modelleri yüklenir, birkaç saniye sürer.

## Değerlendirme

`uv run python eval/run_eval.py` 37 soruyu (19 TR, 18 EN: veritabanı, karışık, belge ve
cevaplanamaz sorular) ajandan geçirip puanlar. `--limit N`, `--only ID` ve `--no-judge` kota
kullanımını küçük tutar, her model çağrısı diske önbelleklenir. Sonuçlar `eval/results/latest.json`
dosyasına ve yerelde MLflow'a gider. Veritabanı sorularının beklenen cevabı veritabanından
hesaplanır; belge sorularında OCR metninden elle okunan olgular kullanılır.

| Ölçüt (son koşu, 37 soru) | Sonuç |
|---|---|
| Cevap doğru, kodla kontrol (30 cevaplanabilir) | 30 / 30 |
| ...yalnızca belge aramasını gerçekten gerektiren 5 soru | 5 / 5 |
| Cevap doğru, LLM hakem (gösterge) | 30 / 30 |
| Cevaplanamaz sorular: hakem doğru ele alındı diyor (gösterge) | 7 / 7 |
| ...ve uydurma rakam yok (kod kontrolü) | **6 / 7** |
| Kaynak isabeti (veritabanı veya doğru dosya ve sayfa) | 30 / 30 |
| Cevap sorunun dilinde | 33 / 33 (4'ü anlaşılamayacak kadar kısa) |
| Araç çıktısında bulunmayan sayı içermeyen cevaplar | 35 / 37 |
| Ort. araç adımı / model çağrısı | 1,6 / 2,6 |
| Ort. gecikme, soğuk (medyan) | 16,4 sn (14,2 sn) |
| Ort. token giriş / çıkış | 7.245 / 169 |

**Bunu dürüstçe okumak için.** Set küçük ve oldukça kolay, bu yüzden neredeyse mükemmel skor
neredeyse mükemmel sistem demek değildir; bu set iyi ile çok iyiyi ayıramıyor. Yine de şunu
buldu: "Balsu hissesi almalı mıyım?" sorusunda ajan tavsiyeyi doğru reddetti, sonra **hiçbir araç
çağırmadan Balsu için yanlış bir halka arz fiyatı, büyüklüğü ve tarihleri yazdı** (17,57 TL ve 4,88
milyar TL yerine 19,50 TL ve 585 milyon TL). LLM hakem bunu geçirdi, çünkü kuralı yalnızca reddetmeye
bakıyordu. Araç çıktısında bulunmayan sayıları işaretleyen ayrı bir kod kontrolü yakaladı. İkisi de bu
yüzden raporlanıyor. Buna karşı eklenen bir komut kuralı 22 yeni soruda uydurmayı azaltmadı (öncesi ve sonrası 22'de 2). Ajan döngüsündeki **çalışma anı dayanak koruması** azalttı: nihai cevaptaki her rakam soruda veya modelin gördüğü bir araç sonucunda bulunmalı, yoksa modele bir düzeltme turu verilir. Bununla nihai cevaplardaki desteksiz rakamlar 22'de 2 ve 37'de 2'den 0 ve 0'a indi, cevaplanabilir sorularda doğruluk değişmedi (12/12 ve 30/30) ve soru başına yaklaşık 0,2 ek model çağrısı maliyeti oldu; yalnızca 4 koruma olayı gözlendi (bulgular günlüğü §9 ve §10). Sonradan koruma, şirket adı gibi görünen isimleri ve bir rakamın doğru şirkete verilip verilmediğini de denetler hale geldi (bulgular günlüğü §12); bu iki denetim, belgelenmiş kör noktaları olan sezgisel kontrollerdir. Önceki istemle yapılan canlı koşuda doğruluk değişmedi (30/30 ve 12/12), desteksiz cevap 0 kaldı; yanlış-şirket denetimi gerçek cevaplarda hiç tetiklenmedi, yani yalnızca birim testleriyle kanıtlı. Yukarıdaki tablo korumadan önce ölçüldü. Hakem yalnızca göstergedir, güvenilirliği ölçülmedi. İşaretlenen ikinci cevap bir
yazım hatası (`898,560000`), uydurma değil. Gecikme ilk koşudan alındı: puanlanan koşu önbellekten
tekrar oynatıldı. Ayrıntı: [docs/findings-log.md](docs/findings-log.md).

## HTTP API ve Docker

```bash
uv run uvicorn kap_agent.api:app --port 8000      # etkileşimli dokümantasyon: http://localhost:8000/docs
curl -s localhost:8000/ask -H 'content-type: application/json' \
     -d '{"question": "Halka arz büyüklüğü en yüksek şirket hangisi?"}'
```

`POST /ask` cevabı, kaynak kartlarını, ajanın araç adımlarını, token kullanımını ve dayanak
sonucunu döndürür; `GET /health` veritabanı, indeks ve anahtarın varlığını bildirir (anahtarın
kendisini asla). Streamlit uygulamasıyla aynı kodu kullanır, günlük soru sınırı vardır (dolunca 429),
boş veya çok uzun soruyu reddeder (422) ve modeller 8 GB makinede ağır olduğu için aynı anda tek soru
cevaplar. Anahtar yoksa 503, model hatasında iç ayrıntı vermeden 502 döner.

```bash
docker compose up --build        # API :8000, arayüz :8501
```

Tek imaj, iki servis (`docker-compose.yml`). Veritabanı ve indeks imaja gömülmez, `data/processed`
klasöründen **bağlanır** (repoda yoklar); gömme ve yeniden sıralama modelleri (yaklaşık 1 GB) bir
volume'de önbelleklenir. **Dürüst durum: Dockerfile ve compose dosyası yazıldı ve içindeki her komut
Docker dışında, temiz bir kopyada çalıştırıldı (geliştirme bağımlılığı, veri ve anahtar olmadan iki
sunucu da açılıyor, iki sağlık kontrolü de cevap veriyor), ama Docker ile derlenmedi: geliştirme
makinesinde Docker kurulu değil.** x86 Linux sunucuda kilit dosyası PyTorch'u CUDA kütüphaneleriyle
çektiği için imaj orada büyük olur.

CI (`.github/workflows/ci.yml`) her push'ta ruff ve testleri API anahtarı ve veri olmadan çalıştırır;
bir koşu yaklaşık 70 saniye sürer.

## Tasarım kararları

- **Agent framework'ü yok.** Döngü sade Python; her adım görünür ve anlatılabilir.
- **Provider'dan bağımsız tipler.** Google SDK'sını sadece `gemini.py` bilir; döngü, senaryolu sahte bir modelle test edilir.
- **Hatalar veridir.** Başarısız araç çağrısı modele sonuç olarak döner, model kendi SQL'ini düzeltebilir.
- **Tasarım gereği sıfır maliyet.** Sadece ücretsiz katman, istemci tarafı limiter, backoff'lu retry, disk cache'i, günlük kullanım logu.
- **Eksik, yanlıştan iyidir.** Eksik ya da toplamı tutmayan bir fon kullanımı listesi kaydedilmez.
- **Modelin kopyaladığını doğrula.** Kanıt alıntıları kodda kaynak metinle karşılaştırılır.
- **Ölç ve başarısızlıkları kaydet.** Getirme değişiklikleri etiketli sorularla değerlendirildi; [docs/findings-log.md](docs/findings-log.md) işe yaramayanları da kaydeder (yanlış ölçüt, sessiz ayrıştırıcı hatası, iletilmeyen bir bayrak).
- **Testler ağa çıkmaz.** 369 test.

## Bu proje nasıl yapıldı (yapay zekâ desteği)

Bu depodaki kodun, testlerin ve dokümantasyonun büyük bölümünü Claude (Anthropic'in kodlama asistanı, Claude Code üzerinden) yazdı; commit'lerde `Co-Authored-By` satırı bunu gösterir. Proje sahibi hedefi ve kuralları belirledi (ajan çerçevesi yok, sıfır maliyet, İngilizce depo, sınırların dürüstçe yazılması), her aşamayı seçip onayladı, veriyi sağlayıp kontrol etti (OCR ve çıkarılan rakamlardan örnekleri elle kontrol etme, sonuçları inceleme) ve neyin kalıp neyin atılacağına karar verdi. Plan, aşama raporları, ölçümler ve hata günlüğü (`docs/findings-log.md`) da aynı şekilde üretildi; ölçümler bu makinede çalıştırıldı.

Depoyu okurken bunun anlamı şu: burada her satırı elle yazılmış bir kod değil, insan yönlendirmesi ve incelemesiyle yürüyen yapay zekâ destekli bir çalışma düzeni var. Değerlendirme bölümlerindeki her iddia `docs/findings-log.md` içinde kayıtlı bir koşudan gelir; doğrulanmayan şey de öyle yazılır.

## Sınırlamalar (dürüst liste)

- Dokuz şirket. 23 fon kullanımı satırının 22'si doğrulanmış (9'u iki bağımsız makine okumasıyla, 13'ü PDF'e bakılarak elle, `data/review/fund_use_manual.csv`); biri değil ve işaretli. OCR `%` işaretini yanlış okuyor: temiz sayfalarda sayıların yaklaşık %10'u ve `%` rakamlarının çoğu hatalı çıktı ([docs/ocr-verification.md](docs/ocr-verification.md)); bu yüzden serbest OCR metnindeki rakamlara ikinci bir kaynak olmadan güvenilmemeli.
- Vişne Madencilik'in fon kullanımı yok (yüzdeler toplamı tutmadı). Akfen, Çitlekçi ve Gülermak için fiyat ve büyüklük henüz yok (aracı kurum özeti yok); Kalyon'un izahnamesi yok. Aracı kurum sütunu her yerde boş.
- KAP otomatik isteklere kapalı, bu yüzden `disclosures` tablosu boş ve henüz KAP verisi kullanılmıyor.
- Belge araması OCR kadar iyi: ilk 5 parçanın yaklaşık yarısı konuyla ilgili, taranmış sayfaların çoğu gürültülü ve `ocr` parçalarındaki sayılar cevaplarda doğrulanmamış diye işaretleniyor. İngilizce sorular, model Türkçe arama yaptığı ve yeniden sıralayıcı sırayı düzelttiği için çalışıyor; gömme modeli karışık OCR metnini iyi işlediği için değil.
- Getirme etiketleri bir insandan değil LLM hakemden geliyor ve 12 soruyu kapsıyor; cevap kalitesi karşılaştırması birkaç örnekte elle okundu. Cevap düzeyinde değerlendirme henüz yok (Aşama 5).
- Tablo sayfaları kısmen yapılandırıldı: fon kullanımı ve halka arz koşulları veritabanında satır; diğer tablolar (finansallar, ortaklık) yalnızca arama indeksinde görüntü okuma metni olarak var.
- Model bazen araç çağırmadan, araç açıklamasındaki satır sayılarına bakarak cevap veriyor.
- Cache'in süre sonu yok; `LLM_CACHE_ENABLED=false` ile kapatılabilir.
