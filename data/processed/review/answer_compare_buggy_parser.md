# Answer comparison: raw passages (A) vs. verified evidence (B)

## How many stores does Mopaş have and in which regions, according to its prospectus?
### A raw passages (2 model calls, 6550 in-tokens, 30s, finished=True)

According to Mopaş's prospectus, as of the prospectus date, the company operates **127 retail stores** (OCR, unverified) located in the **İstanbul** and **Kocaeli** provinces within the Marmara region (*MOPAS_prospectus.pdf, p. 113*). 

More specifically, within İstanbul, the stores are distributed across districts such as Kadıköy, Maltepe, Kartal, Pendik, Tuzla, Üsküdar, Ataşehir, Çekmeköy, Beykoz, Sultanbeyli, and Şişli; while in Kocaeli, they are located in Gebze, Darıca, Çayırova, İzmit, Derince, and Karamürsel (*MOPAS_prospectus.pdf, pp. 102–103*).
### B verified evidence (3 model calls, 8587 in-tokens, 35s, finished=True)

According to Mopaş's prospectus (`MOPAS_prospectus.pdf`, p. 93, 113; OCR, unverified):

* **Number of stores:** The company has **127** retail stores (featuring 4 different store concepts with physical sizes ranging from 250 m² to 2,000 m²) as of the prospectus date.
* **Regions:** These stores are located in **Istanbul** and **Kocaeli**, operating as a local retail chain within the **Marmara region**.

*(Note: Passages come from OCR text, so numbers and percentages are unverified.)*

## Gülermak izahnamesine göre döviz kuru riski şirketi nasıl etkiliyor?
### A raw passages (2 model calls, 6386 in-tokens, 15s, finished=True)

Gülermak Ağır Sanayi İnşaat ve Taahhüt A.Ş. izahnamesine göre döviz kuru riski şirketi şu şekillerde etkilemektedir:

* **Çevrim ve Kur Farkı Riskleri:** Grup, yabancı para cinsinden varlık ve yükümlülüklerinin Türk Lirası'na çevriminden kaynaklanan kur riskine maruz kalmaktadır (*GLRMK_prospectus.pdf, p. 160* – OCR okuması, doğrulanmadı). Ayrıca, hesaplarını Türk Lirası dışında tutan bağlı ortaklık ve iş birliklerinin konsolide mali tablolarına katkısı raporlama kurundan etkilenmekte, döviz kurlarındaki değişiklikler Türk Lirası cinsinden varlık/yükümlülük değerlerini ve finansal işlemleri potansiyel olarak etkilemektedir (*GLRMK_prospectus.pdf, p. 46* – OCR okuması, doğrulanmadı).
* **Maliyetler ve Kar Marjları:** Grup gelirlerinin bir kısmı yerel para birimi cinsinden olmasına rağmen, faaliyetlerinde kullandığı malzeme ve ekipman maliyetlerinin önemli bir kısmı dünya genelinde döviz cinsinden fiyatlandırılmaktadır. Kur dalgalanmaları ve ithal edilen malzeme maliyetlerindeki artışlar projelerin bütçelerini etkilemekte, maliyetleri artırarak kar marjlarını doğrudan baskılayabilmekte ve nakit akışı sıkıntılarına yol açabilmektedir (*GLRMK_prospectus.pdf, p. 127* – OCR okuması, doğrulanmadı).
* **Uluslararası Faaliyetler:** Grup'un uluslararası çapta faaliyet göstermesi, faaliyet gösterilen ülkelerin para birimlerinin döviz karşısındaki dalgalanmalarını ve genel ekonomik koşulların getirdiği riskleri beraberinde getirmekte; bu durum gelirleri, maliyet yapılarını ve genel finansal performansını etkileyebilmektedir (*GLRMK_prospectus.pdf, p. 46, 57* – OCR okuması, doğrulanmadı).

*(Not: Bu bölümdeki metinler optik karakter tanıma [OCR] ile taranmış belgelerden elde edilmiştir.)*
### B verified evidence (3 model calls, 8352 in-tokens, 37s, finished=True)

Gülermak Ağır Sanayi İnşaat ve Taahhüt A.Ş. izahnamesine göre döviz kuru riski şirketi şu şekillerde etkilemektedir:

* **Varlık ve Yükümlülüklerin Çevrimi:** Grup, yabancı para cinsinden varlık ve yükümlülüklerinin Türk Lirası’na çevrilmesinden kaynaklanan kur riskine maruz kalmaktadır; döviz cinsinden borçlu veya alacaklı olunan meblağların TL'ye çevrilmesi kur değişikliklerinden doğan riski tetiklemektedir (*GLRMK_prospectus.pdf, s. 160* - OCR okuması, doğrulanmadı).
* **Bağlı Ortaklıklar ve Çevrim Riski:** Hesaplarını Türk Lirası dışındaki para birimlerinde tutan bazı bağlı ortaklıklar veya iş birlikleri bulunduğundan, Grup ayrıca döviz kuru çevrim riskine de maruz kalmaktadır. Bu bağlı ortaklıkların konsolide mali tablolara katkısı, raporlama para birimi ile Türk Lirası arasındaki döviz kurundan etkilenmektedir (*GLRMK_prospectus.pdf, s. 46* - OCR okuması, doğrulanmadı).
* **Finansal Sağlık ve Operasyonlar:** Özellikle döviz kuru hareketlilikleri, şirketin finansal sağlamlığı ve operasyonel faaliyetleri üzerinde belirgin bir etkiye sahip olabilmektedir (*GLRMK_prospectus.pdf, s. 127* - OCR okuması, doğrulanmadı).
* **Risk Yönetimi ve Olası Etkiler:** Şirket döviz kuru risklerini yönetmek için sözleşmelere koruma endeksi hükmü koyma ve çift para birimli sözleşmeler hazırlama gibi politikalar benimsemiştir; ancak kurlardaki öngörülemeyen dalgalanmalar yabancı varlıkların ve gelirlerin değerini düşürebilmekte ve TL'ye çevrildiğinde/raporlandığında olumsuz etkiler doğurabilmektedir (*GLRMK_prospectus.pdf, s. 47* - OCR okuması, doğrulanmadı).

*(Not: Belirtilen kaynak sayfalarından alınan metinler OCR ile taranmış olup sayısal veya metinsel detaylar taranan görüntüden elde edilmiştir.)*

## What supply and raw material price risks does Balsu face with hazelnuts?
### A raw passages (2 model calls, 6469 in-tokens, 16s, finished=True)

According to Balsu’s prospectus, the company faces several supply and raw material price risks related to hazelnuts (*BALSU_prospectus.pdf, pp. 70, 138, 144, 145* – OCR texts, unverified):

* **Climate and Weather Conditions:** Unexpected changes in climate and weather patterns—such as extreme rainfall, droughts, floods, or water scarcity in agricultural areas—can lead to lower yields or affect the maturity, size, taste, and quality of the harvested hazelnuts (*BALSU_prospectus.pdf, p. 70*).
* **Pests and Diseases:** Infestations by insects or other harmful pests, alongside harvesting and storage risks, can negatively impact commercial activities and financial performance (*BALSU_prospectus.pdf, p. 70*).
* **Yield (Rekolte) Volatility and Price Fluctuations:** While demand from the chocolate industry is relatively stable, hazelnut supply and production volumes fluctuate due to various factors. Because Turkey accounts for a significant portion of global production, Turkish hazelnut yields directly dictate price formation, and changes in rekolte translate directly into price volatility (*BALSU_prospectus.pdf, p. 138*).
* **Exchange Rate Fluctuations:** Export prices are determined in relation to foreign currencies against the Turkish Lira, meaning foreign exchange volatility during the hazelnut season directly affects export pricing (*BALSU_prospectus.pdf, p. 138*).
* **Input Costs and Market Regulations:** Rising input costs (such as fertilizer and diesel fuel), inflation, and policies implemented by the Turkish Grain Board (TMO) also influence price movements and market dynamics (*BALSU_prospectus.pdf, pp. 144, 145*).
### B verified evidence (2 model calls, 5508 in-tokens, 14s, finished=True)

Balsu's prospectus (section 5. Risk Factors and section 7) highlights several supply and raw material price risks regarding hazelnuts:

* **Climate and Weather Conditions:** Unexpected changes in climate and weather conditions can cause fluctuations in hazelnut supply and prices, which may adversely affect the company's operations and financial condition (BALSU_prospectus.pdf, p. 70, OCR, unverified).
* **Yield (Rekolte) Volatility and Harvest Quality:** Hazelnut yields are volatile and influenced by many factors. Any decrease in hazelnut yield or harvest quality for any reason can negatively impact the company's operations (BALSU_prospectus.pdf, p. 70, OCR, unverified). Changes in yield directly reflect on prices (BALSU_prospectus.pdf, p. 138, OCR, unverified).
* **Producer Input Costs:** Increases in the costs of agricultural inputs such as seeds, fertilizers, pesticides, labor, fuel, energy, and logistics can raise producers' costs and negatively affect the yield of these agricultural products (BALSU_prospectus.pdf, p. 61, OCR, unverified).

## Vişne Madencilik'in ruhsat ve izinlerle ilgili riskleri nelerdir?
### A raw passages (3 model calls, 12121 in-tokens, 37s, finished=True)

Vişne Madencilik'in (`VSNMD`) izahnamesinde (5. Bölüm: Risk Faktörleri) yer alan ruhsat ve izinlerle ilgili temel riskler ve hususlar şunlardır:

* **İzin ve Ruhsat Temin Süreçleri:** Şirket, faaliyetlerini sürdürebilmek için Maden ve Petrol İşleri Genel Müdürlüğü (MAPEG), Çevre, Şehircilik ve İklim Değişikliği Bakanlığı ve Tarım ve Orman Bakanlığı başta olmak üzere yetkili kurumlardan arama ruhsatı, işletme ruhsatı, işletme izni, ÇED raporu, çevre izni, atık kullanımı ve işyeri açma/çalışma ruhsatı gibi birçok belgeyi temin etmekle yükümlüdür. Bu izin ve ruhsatların alınması sürecinde veya sonrasında yaşanabilecek aksaklıklar ya da gecikmeler, şirkette üretimin gecikmesine ve siparişlerin zamanında karşılanamamasına neden olabilmektedir (*VSNMD_prospectus.pdf, p. 47 (OCR, unverified)*).
* **Ruhsat Süreleri ve Yenileme:** Şirket, hammaddesini sahip olduğu 3 aktif maden sahasından karşılamaktadır. Maden ruhsatlarının kullanım süreleri alınış tarihlerinden itibaren her 10 yılda bir yenilenmektedir. 40. yıldan sonra ise yeni bir 40 yıllık kullanım hakkı verme yetkisi T.C. Enerji ve Tabii Kaynaklar Bakanlığı'na aittir (*VSNMD_prospectus.pdf, p. 46 (OCR, unverified)*).
* **Adana/Merkez Sahasındaki Durum:** Şirket'in Adana/Merkez'de bulunan II-A grubu kalker ocağı için MAPEG'den 16.06.2031 geçerlilik süreli işletme ruhsatı bulunmakta olup, 29.11.2024 tarihinde "ÇED Gerekli Değildir" kararı alınmıştır. Ancak, Maden Kanunu'nun 7. maddesi kapsamındaki izinler (mülkiyet ve GSM izinleri vb.) henüz tamamlanmadığı için ruhsat tarihinden (16.06.2021) itibaren 3 yıl içinde işletme izni alınamamıştır (*VSNMD_prospectus.pdf, p. 46 (OCR, unverified)*). 
  *(Not: İzahname metinleri OCR okumasıyla taranmıştır; sayfa numaraları dışındaki rakam ve tarihler unverified / tekil okuma uyarısına tabidir.)*
### B verified evidence (2 model calls, 5737 in-tokens, 19s, finished=True)

Vişne Madencilik'in halka arz izahnamesinde (Risk Faktörleri bölümünde) ruhsat ve izinlerle ilgili yer alan temel riskler şunlardır:

* **İzin ve Ruhsatların Alınamaması veya Kaldırılması:** Şirketin faaliyetlerini yürütebilmesi için arama ruhsatı, işletme ruhsatı, işletme izni, ÇED raporu, çevre izni, atık kullanım ve işyeri açma ve çalışma ruhsatı gibi birçok belgeye sahip olması gerekmektedir. Bu izin ve ruhsatların alınamaması, gecikmesi veya mevcut izinlerin kaldırılması şirketin faaliyetlerini ve finansal durumunu olumsuz etkileyebilir (*VSNMD_prospectus.pdf, s. 29, 47, 65* - OCR okuması, doğrulanmadı).
* **Üretim ve Teslimat Aksamaları:** Süreçlerde yaşanabilecek aksaklıklar veya gecikmeler; üretimde gecikmelere ve siparişlerin zamanında ya da hiç karşılanamamasına yol açabilir (*VSNMD_prospectus.pdf, s. 47* - OCR okuması, doğrulanmadı).
* **Ruhsat Sürelerinin Yenilenmesi:** Şirketin sahip olduğu maden ruhsatlarının kullanım süreleri, ruhsatların alınma tarihlerinden itibaren her 10 yılın sonunda yenilenmektedir. Süresi dolan ruhsatların yenilenememesi, süresi içinde başvuruda bulunulmaması veya gerekli lisans/sertifikaların zamanında yenilenmemesi şirketin faaliyetlerini ve finansal durumunu olumsuz etkileyebilir (*VSNMD_prospectus.pdf, s. 46* - OCR okuması, doğrulanmadı).

*(Not: Bu metinler OCR ile taranmış belgelerden elde edilmiştir; sözcükler genel olarak güvenilir olmakla birlikte sayı ve tarihler hata içerebilir.)*

## What are the main credit risks of Destek Finans Faktoring's receivables?
### A raw passages (2 model calls, 6451 in-tokens, 20s, finished=True)

According to Destek Finans Faktoring’s prospectus, the main credit and receivable risks discussed include:

* **Counterparty and Sectoral Concentration Risk:** Credit risk is defined as the risk of financial loss arising from a party's failure to meet its contractual obligations. The company attempts to mitigate this by trading only with creditworthy parties, obtaining sufficient collateral where possible, and continuously monitoring customer trade receivable balances across a diversified base of various sectors and numerous clients within set limits (*DSTKF_prospectus.pdf, p. 99 [OCR, unverified]*).
* **Bounced/Unpaid Checks (Karşılıksız Çekler):** Adverse economic conditions can negatively impact the financial status of check drawers whose checks are taken from customers, increasing the likelihood of payment defaults. The inability to collect on bounced checks or delays in doing through legal proceedings can significantly and adversely affect the company's financial condition and operating results (*DSTKF_prospectus.pdf, pp. 28, 40 [OCR, unverified]*).
* **Liquidity Risk from Delayed Collections:** The company’s inability to timely collect its factoring receivables—which constitute the large majority of its assets—can create liquidity risk, impairing its ability to meet net financing needs (*DSTKF_prospectus.pdf, p. 40 [OCR, unverified]*).
* **Provisioning:** The company sets aside allowances for receivables that are uncollectible or have a high probability of not being collected (*DSTKF_prospectus.pdf, p. 99 [OCR, unverified]*).
### B verified evidence (5 model calls, 14967 in-tokens, 74s, finished=True)

Destek Finans Faktoring's prospectus notes the following regarding credit and collection risks related to its receivables (*DSTKF_prospectus.pdf, p. 40, 98-99 [OCR texts]*):

* **Definition of Credit Risk:** Credit risk is defined as the risk of the Company suffering a financial loss due to one of the parties to a financial instrument failing to fulfill its contractual obligations (*DSTKF_prospectus.pdf, p. 99*).
* **Collection and Liquidity Risk:** The Company states that failing to collect its factoring receivables—which make up a large portion of its assets—on time can create liquidity risk (*DSTKF_prospectus.pdf, p. 40*).
* **Provisions:** The Company sets aside provisions for receivables that cannot be collected or have a high (or increasing) probability of not being collected (*DSTKF_prospectus.pdf, p. 98–99*).

## Çitlekçi'nin mağaza kira sözleşmeleriyle ilgili riskleri neler?
### A raw passages (4 model calls, 14802 in-tokens, 36s, finished=True)

Çitlekçi Mağazacılık (Çitas) izahnamesine göre, şirket faaliyetlerini büyük ölçüde kiralık şubelerinde sürdürmekte olup, mağaza kira sözleşmeleriyle ilgili başlıca riskler şunlardır:

* **Sözleşmelerin Yenilenmemesi veya Feshedilmesi:** Şirketin hasılatı ve kârlılığı kiralanan şubelere bağlıdır; ilgili kira sözleşmelerinin yenilenmemesi veya feshedilmesi, faaliyetlerin sürekliliğinde ve finansal durumda beklenmedik aksamalara yol açabilir (CITAS_part1.pdf, s. 53, OCR metni).
* **Maliyet Artışları ve Tedarik Edilen Hammaddenin Bozulması Riski:** Kira sözleşmelerinin yenilenememesi veya feshedilmesi, yeni şube yatırımları için gerekli izin/ruhsatların alınamaması (not: izahname tarihi itibarıyla 43 şubeden 36'sının işyeri açma ve çalışma ruhsatı bulunduğu belirtilmiştir); bütçelenenden yüksek maliyetlere, planlanan satış hacmine ulaşılamamasına ve şubeler için tedarik edilen hammaddenin değerlendirilemeyerek bozulması gibi beklenmedik ek masraflara neden olabilir (CITAS_part1.pdf, s. 53, OCR metni).
* **Sözleşme Koşulları ve Süreleri:** Şubeler için akdedilen kira sözleşmelerinin süreleri devam etmekte olup, yenilenme koşulları her sözleşmede kendi içinde (örneğin tarafların belirli süreler önceden yazılı bildirimde bulunması veya Türk Borçlar Kanunu hükümleri uyarınca) düzenlenmiştir (CITAS_part1.pdf, s. 52-53; CITAS_part2.pdf, s. 42, 44, OCR metni).

*(Not: Bu bölümdeki metinler taranmış belgeden OCR okumasıyla elde edilmiştir.)*
### B verified evidence (6 model calls, 18486 in-tokens, 82s, finished=True)

Çitlekçi Mağazacılık Gıda A.Ş. (CITAS) izahnamesinde mağaza kira sözleşmeleriyle ilgili belirtilen temel risk faktörleri şunlardır:

* **Şubelerin Önemli Bir Kısmının Kiralık Olması:** Şirket şubelerinin önemli bir yüzdesi kiralıktır (CITAS_part1.pdf, s. 52 - OCR okuması, doğrulanmadı). İlgili kira sözleşmelerinin yenilenmemesi veya feshedilmesi, Şirket’in mevcut faaliyetlerinin devamlılığı ile finansal sağlığında beklenmedik aksamalara neden olabilir (CITAS_part1.pdf, s. 53 - OCR okuması, doğrulanmadı).
* **Yenileme ve Fesih Riskleri:** Sözleşmelerin bir şekilde yenilenememesi veya feshedilmesi, yahut yeni şube yatırımları kapsamında yeni kiralanacak/açılacak şubeler için gerekli izin ve ruhsatların temin edilememesi; Şirket’in bütçelenenden fazla maliyetle karşılaşmasına veya planlanan mali durum ile satış hacminden sapmasına yol açabilir (CITAS_part1.pdf, s. 53 - OCR okuması, doğrulanmadı).

*(Not: Bu yanıt, taranmış izahname metinlerinin OCR okumalarından elde edilen bilgilere dayanmaktadır.)*

## Which countries does Balsu export to and who are its main customers?
### A raw passages (4 model calls, 23585 in-tokens, 46s, finished=True)

According to Balsu's prospectus (*BALSU_prospectus.pdf*, p. 128):

* **Export Destinations / Key Countries:** Balsu's primary export market is Western Europe. The strongest countries listed are **Germany, Italy, France, Belgium, Switzerland, Spain, Poland, Austria, the USA, and Canada**. The prospectus notes that country rankings correlate with where its global customers open production plants.
* **Main Customers:** The prospectus lists its top 10 customers by volume (e.g., describing them generally as part of the world's largest confectionery and supermarket companies served directly or via subsidiaries like Balsu Europe and Balsu USA), but **individual customer names are not disclosed** and are designated anonymously as "1. Müşteri", "2. Müşteri", etc. (p. 130).
### B verified evidence (4 model calls, 11793 in-tokens, 64s, finished=True)

Balsu's export destinations and customer concentration according to its prospectus (`BALSU_prospectus.pdf`):

### Export Destinations
* Balsu exports to **24 countries across 5 continents** (`BALSU_prospectus.pdf`, p. 150 - OCR, unverified).
* Its strongest markets include **Germany, Italy, France, Belgium, Switzerland, Spain, Poland, Austria, the USA, and Canada**, with Germany, Italy, Austria, France, and Switzerland specifically highlighted as primary export destinations (`BALSU_prospectus.pdf`, p. 128 & p. 150 - OCR, unverified).

### Main Customers
* The prospectus provides concentration figures for top customers (showing high reliance on the top 10 customers, which accounted for around 70% to 95% of revenues across the presented periods) (`BALSU_prospectus.pdf`, p. 130 - OCR, unverified). However, **specific names and titles of individual customers are not disclosed** in the prospectus text found.

## Mopaş'ın rekabet avantajları ve güçlü yönleri nelerdir?
### A raw passages (3 model calls, 11126 in-tokens, 33s, finished=True)

Mopaş'ın izahnamesinde yer alan bilgilere göre şirket'in rekabet avantajları, güçlü yönleri ve stratejik odak noktaları şunlardır:

* **Yenilenebilir Enerji ve Maliyet Avantajı:** Şirket, operasyonel enerji ihtiyaçlarının %45-50'lik kısmını kendi yenilenebilir enerji kaynaklarından karşılamayı hedeflemektedir; bu durum rakiplere kıyasla önemli bir maliyet avantajı ve fiyatlamada rekabet üstünlüğü sağlamaktadır (*MOPAS_prospectus.pdf, p. 126, 127* - OCR okuması, doğrulanmadı).
* **Üretim Entegrasyonu ve Kalite Kontrol:** Hayrabolu'daki kapalı alanda faaliyet gösteren ve günlük 45 ton pastörizasyon kapasitesine sahip peynir fabrikası sayesinde, peynir çeşitlerinin üretim süreçleri kontrol edilerek tutarlı bir kalite standardı sağlanmakta ve rakiplerden farklılaşma imkanı elde edilmektedir (*MOPAS_prospectus.pdf, p. 126* - OCR okuması, doğrulanmadı).
* **Stratejik Lokasyon ve Mağaza Konumlandırma:** Yoğun rekabetin olduğu lokasyonlar yerine, rekabet avantajını artırabilecek, gayrimenkul maliyetleri açısından sürdürülebilir ve orta/üst gelir düzeyine sahip stratejik lokasyonlar tercih edilmektedir; bu sayede müşteri tabanı genişletilmekte ve marka sadakati pekiştirilmektedir (*MOPAS_prospectus.pdf, p. 103, 104* - OCR okuması, doğrulanmadı).
* **Müşteri Deneyimi ve Teknolojik Yatırımlar:** Çeşitlendirilmiş satış kanalları, kişiselleştirilmiş hizmet sunumu ve e-ticaret/teknoloji yatırımları ile müşteri memnuniyetinin artırılması ve erişilebilirliğin güçlendirilmesi hedeflenmektedir (*MOPAS_prospectus.pdf, p. 105* - OCR okuması, doğrulanmadı).
### B verified evidence (2 model calls, 5596 in-tokens, 21s, finished=True)

Mopaş'ın (Mopaş Marketçilik Gıda San. ve Tic. A.Ş.) halka arz izahnamesinde yer alan bilgilere göre öne çıkan rekabet avantajları ve güçlü yönleri şunlardır:

* **Stratejik Mağaza Konumlandırma:** Mağazalar yoğun rekabetin olduğu alanlar yerine, rekabet avantajı sağlayabilecek ve müşteri tabanını genişletecek stratejik lokasyonlarda açılmakta; gayrimenkul maliyetleri ile ticari sürdürülebilirlik yakından takip edilmektedir (*MOPAS_prospectus.pdf, s. 103, 104 - OCR okuması, doğrulanmadı*).
* **Müşteri Odaklı Hizmet ve Çeşitlendirme:** Müşteri ihtiyaç ve beklentilerine hızla yanıt verebilme, kişiselleştirilmiş hizmet sunumu ve çeşitlendirilmiş satış kanalları ile pazardaki konumun güçlendirilmesi hedeflenmektedir (*MOPAS_prospectus.pdf, s. 105 - OCR okuması, doğrulanmadı*).
* **Enerji Maliyet Avantajı:** Şirket, operasyonel enerji ihtiyaçlarının bir kısmını kendi yenilenebilir enerji kaynaklarından karşılayarak rakiplerine kıyasla önemli bir maliyet avantajı elde etmeyi ve bunu rekabetçi pazardaavantaja dönüştürmeyi amaçlamaktadır (*MOPAS_prospectus.pdf, s. 127 - OCR okuması, doğrulanmadı*).
* **Detaylı Performans Takibi:** Sadece genel finansal performansın değil, mağaza bazında müşteri, ciro ve mali verilerin de yakından takip edilmesi operasyonel yönetimi güçlü kılmaktadır (*MOPAS_prospectus.pdf, s. 104 - OCR okuması, doğrulanmadı*).

*(Not: Bu metinler izahnamenin OCR taranmış kısımlarından elde edilmiştir.)*

## What are Gülermak's ongoing projects and its order backlog?
### A raw passages (4 model calls, 20544 in-tokens, 46s, finished=True)

Gülermak'ın halka arz izahnamesine göre devam eden projeleri ve iş stoku (backlog) durumu şu şekildedir:

### Toplam İş Stoku (Backlog)
* **Toplam Backlog:** Gülermak'ın 30 Eylül 2024 tarihi itibarıyla toplam backlogu **187.278.867.143 TL** (yaklaşık 187,28 milyar TL) olup, bu projelerin 2032 yılına kadar sürmesi planlanmaktadır (`GLRMK_prospectus.pdf, p. 15, 79` - OCR okuması, doğrulanmadı).

### Coğrafi Dağılım
30 Eylül 2024 tarihi itibarıyla backlogun coğrafi gruplara göre dağılımı:
* **Doğu Grubu (Romanya, Kuzey Makedonya, Filipinler, B.A.E., Hindistan vb.):** 96.282.994.254 TL (Toplam backlogun yaklaşık %51,41'i; 10 devam eden proje) (`GLRMK_prospectus.pdf, p. 80` - OCR okuması, doğrulanmadı).
* **Türkiye Grubu:** 56.227.130.925 TL (Toplam backlogun yaklaşık %30,02'si; 13 devam eden proje) (`GLRMK_prospectus.pdf, p. 80` - OCR okuması, doğrulanmadı).
* **Batı Grubu (Polonya, İsveç):** 34.768.741.963 TL (Toplam backlogun yaklaşık %18,57'si; 8 devam eden proje) (`GLRMK_prospectus.pdf, p. 80` - OCR okuması, doğrulanmadı).

### Sektörel Dağılım ve Proje Türleri
* **Metro, Hafif Raylı Sistemler ve Tramvay Projeleri:** 143.904.525.047 TL (Toplam backlogun %76,84'ü) (`GLRMK_prospectus.pdf, p. 83` - OCR okuması, doğrulanmadı). Örnekler arasında İzmir Fahrettin Altay-Narlıdere Metro Projesi, İzmir Buca Metro Projesi ve Hindistan'daki Kanpur Metro projeleri yer almaktadır (`GLRMK_prospectus.pdf, p. 102, 104` - OCR okuması, doğrulanmadı).
* **Otoyol Projeleri:** 15.407.610.152 TL (`GLRMK_prospectus.pdf, p. 79` - OCR okuması, doğrulanmadı).
* **Diğer Projeler / Endüstriyel Tesisler:** 6.330.452.990 TL (`GLRMK_prospectus.pdf, p. 79, 86` - OCR okuması, doğrulanmadı).

*(Not: Yukarıdaki rakamlar izahnamenin ilgili sayfalarındaki OCR metinlerinden alınmıştır.)*
### B verified evidence (6 model calls, 21019 in-tokens, 99s, finished=True)

According to Gülermak's prospectus (*GLRMK_prospectus.pdf*, p. 78, 102):

* **Ongoing Projects:** As of September 30, 2024, Gülermak has a total of **31 ongoing projects** (including 13 projects under its Turkey group). Mentioned past/ongoing milestone projects include the İzmir Fahrettin Altay–Narlıdere Metro Project and the Ümraniye–Ataşehir–Göztepe Metro Project (pp. 20, 146).
* **Order Backlog:** The prospectus text found does not report an aggregate order backlog or total contract value figure for the projects.

## Vişne'nin üretim kapasitesi ve fabrikaları hakkında izahname ne diyor?
### A raw passages (3 model calls, 12248 in-tokens, 39s, finished=True)

Vişne Madencilik (`VSNMD`) izahnamesine göre Şirket'in üretim kapasitesi ve fabrikaları ile ilgili öne çıkan hususlar şunlardır (not: aşağıdaki rakamlar taranmış metinlerden/OCR okumalarından elde edilmiş olup teyit edilmemiştir):

* **Toplam Üretim Kapasitesi:** 2023 yılında faaliyete alınan yeni fırınlarla birlikte Şirket'in toplam üretim kapasitesinin **810.000 tona** ulaştığı belirtilmektedir (*VSNMD_prospectus.pdf, p. 113*).
* **Fabrikalar ve Üretim Tesisleri:**
  * **Çelemli Fabrikası (Adana):** Kireç üretimi gerçekleştirmekte olup, 2017 yılındaki kapasite raporuyla günlük üretim kapasitesi 1.250 ton/güne çıkarılmış (*VSNMD_prospectus.pdf, p. 80*), yatırımlar ve dikey fırın ilaveleriyle geliştirilmiştir. Ayrıca tesis bünyesinde hammadde hazırlama tesisi kurulması ve öğütülmüş kalsiyum oksit tesisine yönelik iyileştirme yatırımları yapılmaktadır (*VSNMD_prospectus.pdf, p. 54*).
  * **Narlı Fabrikası:** 2019 yılında arsa ve kırma-eleme tesisi satın alınarak kireç fabrikası yatırlığına başlanmıştır (*VSNMD_prospectus.pdf, p. 80*). Bu tesiste mikronize kalsiyum karbonat üretim tesisi yatırımı ve kapasite artırımı planlanmaktadır (*VSNMD_prospectus.pdf, p. 54, 114*).
  * **Çukurova Fabrikası / Tesisi:** Agrega grubu faaliyetleri kapsamında anılmaktadır (*VSNMD_prospectus.pdf, p. 92*).
* **Rekabet Alanı:** Şirket; Akdeniz, Orta Anadolu ve Güneydoğu Anadolu bölgelerini rekabet alanı olarak değerlendirmekte; bu üç bölgede piyasaya yönelik üretim yapan diğer tesislerin toplam üretim hacmi yıllık 745.000 ton iken, Şirket tek başına 810.000 tonluk kapasiteye sahip bulunmaktadır (*VSNMD_prospectus.pdf, p. 113*).

*Bu yanıt, taranmış belgelerden tek bir okumayla elde edilen ve doğrulanmamış (OCR) veriler içermektedir.*
### B verified evidence (5 model calls, 14931 in-tokens, 77s, finished=True)

Vişne Madencilik (VSNMD) izahnamesinde şirketin üretim kapasitesi ve fabrikalarına ilişkin yer alan bilgiler şu şekildedir:

* **Üretim Kapasitesi:** 2023 yılında faaliyete alınan yeni fırınlarla birlikte Şirket'in toplam üretim kapasitesi yıllık **810.000 ton**u bulmaktadır (aynı bölgedeki diğer şirketler hariç piyasaya yönelik üretim yapan tesislerin toplam üretim hacmi ise yıllık 745.000 tondur) *(Kaynak: VSNMD_prospectus.pdf, s. 113 — OCR okuması, doğrulanmadı)*.
* **Fabrikalar ve Tesisler:** Şirket bünyesinde entegre tesisleri bulunan fabrikalar yer almaktadır. Özellikle **Çelemli Fabrikası** bünyesinde taş ocağı, kırma eleme tesisi, yakıt hazırlama tesisi, fırınlar (sönmemiş kireç üretimi), öğütülmüş kalsiyum oksit üretim tesisi ve vikalo üretim tesisi gibi birimler bulunmaktadır *(Kaynak: VSNMD_prospectus.pdf, s. 15, 85 — OCR okuması, doğrulanmadı)*. Ayrıca **Narlı Fabrikası** da şirketin faaliyet gösterdiği diğer üretim tesisleri arasındadır *(Kaynak: VSNMD_prospectus.pdf, s. 114 — OCR okuması, doğrulanmadı)*.
* **Gelecek Planları:** Şirketin mevcut fabrikalarında, özellikle Narlı Fabrikası'nda kapasite artırımı gerçekleştirilmesi ve ihracat faaliyetlerinin artırılması hedeflenmektedir *(Kaynak: VSNMD_prospectus.pdf, s. 114 — OCR okuması, doğrulanmadı)*.

*(Not: Bu yanıt, taranmış belge metinlerinin optik karakter tanıma (OCR) çıktılarına dayandığından, sayılar ve metinler tek bir okuma ile elde edilmiş olup ayrıca doğrulanmamıştır.)*

## What risks does Akfen İnşaat describe around customer concentration in construction?
### A raw passages (3 model calls, 12002 in-tokens, 34s, finished=True)

Akfen İnşaat'ın (AKFIS) izahnamesinde inşaat ve gayrimenkul faaliyetlerine özgü riskler ve genel risk faktörleri ele alınmakta olup, müşteri yoğunlaşmasına (tek bir müşteriye veya dar bir müşteri grubuna yüksek oranda bağımlılığa) özel ve ayrıntılı bir başlık altında değinilmemektedir. 

Bununla birlikte, inşaat ve gayrimenkul sektörüne ilişkin olarak izahnamede belirtilen başlıca riskler şunlardır:
* **Makroekonomik Etkenler ve Maliyetler:** Döviz kuru, enflasyon ve faiz oranlarındaki artışların hammadde ile inşaat maliyetlerini artırabileceği ve satışların azalmasına yol açabileceği belirtilmektedir (Kaynak: `AKFIS_prospectus.pdf`, p. 81 - OCR okuması, doğrulanmadı).
* **Proje Tamamlama ve Gecikme Riskleri:** Yapım aşamasında olan veya taahhüt edilen projelerin çeşitli sebeplerle gecikebileceği, hedeflenen zaman ve kapsamda tamamlanamayabileceği ifade edilmektedir (Kaynak: `AKFIS_prospectus.pdf`, p. 61 - OCR okuması, doğrulanmadı).
* **Satış ve Kiralama Riskleri:** Gayrimenkullerin öngörülen fiyat veya hızda satılamaması, müşterilerin alımdan cayması ve ödemelerin iadesini talep etmesi gibi risklerin mevcut olduğu vurgulanmaktadır (Kaynak: `AKFIS_prospectus.pdf`, p. 65 - OCR okuması, doğrulanmadı).
### B verified evidence (6 model calls, 16389 in-tokens, 69s, finished=True)

Akfen İnşaat'ın (AKFIS) izahnamesinde yapılan aramalarda müşteri yoğunlaşması veya müşteri riski ile ilgili doğrudan bu konuyu ele alan bir risk faktörüne rastlanmamıştır. Bulunan izahname metinleri bu soruya yanıt vermemektedir.

## Egeyapı Avrupa GYO için kira geliri ve değerleme riskleri nelerdir?
### A raw passages (3 model calls, 11559 in-tokens, 29s, finished=True)

Egeyapı Avrupa GYO (EGEGY) izahnamesindeki risk faktörlerine göre kira geliri ve değerleme riskleri başlıca şunlardır (not: bu bölümler OCR taramasından elde edilmiştir):

* **Değerlemenin Sübjektifliği ve Varsayımlara Dayanması:** Gayrimenkul değerlemesi, her gayrimenkulün farklı niteliğe sahip olması ve tahmin/varsayımlarda bulunma gereği nedeniyle doğası gereği öznel (sübjektif) bir işlemdir. Değerlemelerin fiili piyasa rayiçlerini ya da satış/kiralama fiyatlarını birebir yansıtacağına dair bir garanti bulunmamaktadır; gayrimenkullerin fiilen devri halinde bulunan değerlerde değişiklik olabilir (*EGEGY_prospectus.pdf, s. 32, 53, 54*).
* **Kira ve Gayrimenkul Değerlerinin Düşmesi (Rekabet ve Arz Fazlalığı):** Gayrimenkul sektöründeki yoğun rekabet ve arz fazlalığı, gayrimenkul değerlerinin yanı sıra **kira ve işletme bedellerinin düşmesine** sebep olabilir (*EGEGY_prospectus.pdf, s. 56*).
* **Talep ve Ekonomik Etkenler:** Gayrimenkullerin değerleri ve kiralar; gayrimenkule olan talebe, küresel ve yerel ekonomik etkenlere, eğilimlere ve belirli bölgelerdeki rekabete bağlı olarak artan veya azalan yatırım imkanlarına göre değişkenlik göstermektedir (*EGEGY_prospectus.pdf, s. 54*).
* **Ekspertiz Değerleri ve İşlem Koşulları:** GYO mevzuatı gereği portföydeki gayrimenkul alım, satım ve kiralama işlemlerinin ekspertiz değerleri dikkate alınarak yapılması öngörülmektedir. Piyasa veya ödeme koşulları çerçevesinde alımların ekspertiz değerinden yüksek, satım ve kiralama işlemlerinin ise ekspertiz değerinin %95'inden düşük gerçekleştirilmesi durumunda özel durum açıklaması ve genel kurulda ortaklara bilgilendirme zorunluluğu bulunmaktadır (*EGEGY_prospectus.pdf, s. 54*).
### B verified evidence (4 model calls, 11310 in-tokens, 52s, finished=True)

Egeyapı Avrupa GYO (`EGEGY`) izahnamesindeki risk faktörleri bölümünde (`EGEGY_prospectus.pdf`, s. 48-54, OCR okuması, doğrulanmadı) kira geliri ve gayrimenkul değerlemesine ilişkin belirtilen başlıca riskler şunlardır:

* **Kira Gelirleri ve Tahsilat Riskleri:** Projelerin kiralama safhasında başarılı olamayabileceği, kira gelirlerinin beklenenden düşük gerçekleşebileceği ya da kiraya verilmesi planlanan yapıların hiç kiraya verilemeyebileceği belirtilmektedir. Ayrıca kiralanmış yapılarda tahsilat problemleri yaşanabileceği ve tüm bunların Şirket'in faaliyetleri ile finansal sonuçlarını olumsuz yönde etkileyebileceği ifade edilmektedir (`EGEGY_prospectus.pdf`, s. 49, OCR okuması, doğrulanmadı).
* **Değerleme Riskleri:** Gayrimenkul değerlemesinin her gayrimenkulün farklı niteliği ve tahmin/varsayım gerekliliği nedeniyle doğası gereği öznel (sübjektif) bir işlem olduğu vurgulanmaktadır. Değerlemelerin varsayımlara tabi olması nedeniyle gayrimenkul değerlemesinde ya da gelir potansiyelinde yaşanabilecek olumsuzlukların Şirket'in faaliyetlerini ve finansal sonuçlarını olumsuz etkileyebileceği belirtilmektedir (`EGEGY_prospectus.pdf`, s. 48, 54, OCR okuması, doğrulanmadı).

## Totals
- A raw passages: 35 model calls, 143843 input tokens, 382s
- B verified evidence: 48 model calls, 142675 input tokens, 642s
