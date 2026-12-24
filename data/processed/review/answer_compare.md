# Answer comparison: raw passages (A) vs. verified evidence (B)

## How many stores does Mopaş have and in which regions, according to its prospectus?
### A raw passages (2 model calls, 6550 in-tokens, 16s, finished=True)

According to Mopaş's prospectus, as of the prospectus date, the company operates **127 retail stores** (OCR, unverified) located in the **İstanbul** and **Kocaeli** provinces within the Marmara region (*MOPAS_prospectus.pdf, p. 113*). 

More specifically, within İstanbul, the stores are distributed across districts such as Kadıköy, Maltepe, Kartal, Pendik, Tuzla, Üsküdar, Ataşehir, Çekmeköy, Beykoz, Sultanbeyli, and Şişli; while in Kocaeli, they are located in Gebze, Darıca, Çayırova, İzmit, Derince, and Karamürsel (*MOPAS_prospectus.pdf, pp. 102–103*).
### B verified evidence (2 model calls, 5680 in-tokens, 18s, finished=True)

According to its prospectus, Mopaş operates in the **Marmara region**, specifically in the provinces of **İstanbul and Kocaeli** (`MOPAS_prospectus.pdf`, p. 113). 

As of the date of the prospectus, the company has a total of **127 retail stores** (`MOPAS_prospectus.pdf`, p. 113 – *Note: This figure comes from OCR text and is unverified*). 

The distribution across districts includes:
* **İstanbul:** Kadıköy (22), Pendik (12), Kartal (10), Ümraniye (10), Maltepe (10), Sancaktepe (10), Tuzla (8), Üsküdar (8), Ataşehir (6), Çekmeköy (3), Beykoz (2), Sultanbeyli (2), and Şişli (1) (`MOPAS_prospectus.pdf`, p. 103 – *OCR text, unverified*).
* **Kocaeli:** Gebze (8), Darıca (7), Çayırova (3), İzmit (2), Derince (2), and Karamürsel (1) (`MOPAS_prospectus.pdf`, p. 103 – *OCR text, unverified*).

## Gülermak izahnamesine göre döviz kuru riski şirketi nasıl etkiliyor?
### A raw passages (2 model calls, 6386 in-tokens, 5s, finished=True)

Gülermak Ağır Sanayi İnşaat ve Taahhüt A.Ş. izahnamesine göre döviz kuru riski şirketi şu şekillerde etkilemektedir:

* **Çevrim ve Kur Farkı Riskleri:** Grup, yabancı para cinsinden varlık ve yükümlülüklerinin Türk Lirası'na çevriminden kaynaklanan kur riskine maruz kalmaktadır (*GLRMK_prospectus.pdf, p. 160* – OCR okuması, doğrulanmadı). Ayrıca, hesaplarını Türk Lirası dışında tutan bağlı ortaklık ve iş birliklerinin konsolide mali tablolarına katkısı raporlama kurundan etkilenmekte, döviz kurlarındaki değişiklikler Türk Lirası cinsinden varlık/yükümlülük değerlerini ve finansal işlemleri potansiyel olarak etkilemektedir (*GLRMK_prospectus.pdf, p. 46* – OCR okuması, doğrulanmadı).
* **Maliyetler ve Kar Marjları:** Grup gelirlerinin bir kısmı yerel para birimi cinsinden olmasına rağmen, faaliyetlerinde kullandığı malzeme ve ekipman maliyetlerinin önemli bir kısmı dünya genelinde döviz cinsinden fiyatlandırılmaktadır. Kur dalgalanmaları ve ithal edilen malzeme maliyetlerindeki artışlar projelerin bütçelerini etkilemekte, maliyetleri artırarak kar marjlarını doğrudan baskılayabilmekte ve nakit akışı sıkıntılarına yol açabilmektedir (*GLRMK_prospectus.pdf, p. 127* – OCR okuması, doğrulanmadı).
* **Uluslararası Faaliyetler:** Grup'un uluslararası çapta faaliyet göstermesi, faaliyet gösterilen ülkelerin para birimlerinin döviz karşısındaki dalgalanmalarını ve genel ekonomik koşulların getirdiği riskleri beraberinde getirmekte; bu durum gelirleri, maliyet yapılarını ve genel finansal performansını etkileyebilmektedir (*GLRMK_prospectus.pdf, p. 46, 57* – OCR okuması, doğrulanmadı).

*(Not: Bu bölümdeki metinler optik karakter tanıma [OCR] ile taranmış belgelerden elde edilmiştir.)*
### B verified evidence (2 model calls, 5942 in-tokens, 12s, finished=True)

Gülermak Ağır Sanayi İnşaat ve Taahhüt A.Ş. izahnamesine göre döviz kuru riski şirketi şu şekillerde etkilemektedir (Gülermak izahnamesi, *GLRMK_prospectus.pdf*):

* **Varlık ve Yükümlülüklerin Çevrimi:** Grup, yabancı para cinsinden varlık ve yükümlülüklerin Türk Lirası'na çevrilmesinden kaynaklanan kur riskine maruz kalmaktadır (s. 46, 160; OCR okumaları, doğrulanmadı). Ayrıca bağlı ortaklık ve iş birliklerinin konsolide mali tablolarına katkısı, raporlama para birimi ile TL arasındaki döviz kurundan etkilenmektedir (s. 46; OCR okuması, doğrulanmadı).
* **Maliyetler ve Kar Marjları:** Grup, faaliyet gösterdiği ülkelerin yerel para biriminde gelir elde etmesine karşın, faaliyetlerinde kullandığı malzeme ve ekipman maliyetlerinin önemli bir kısmı döviz cinsinden fiyatlandırılmaktadır (s. 46; OCR okuması, doğrulanmadı). İthal edilen malzemelerin maliyetlerinde kur artışına bağlı olarak yaşanan yükselişler proje bütçelerini etkilemekte, maliyetleri artırmakta ve kar marjları ile nakit akışı üzerinde sıkıntılara sebep olabilmektedir (s. 127; OCR okuması, doğrulanmadı).
* **Finansal Sağlık ve Operasyonlar:** Döviz kuru hareketlilikleri, grubun finansal sağlamlığı ve operasyonel faaliyetleri üzerinde belirgin bir etkiye sahip olabilmektedir (s. 127; OCR okuması, doğrulanmadı). Öngörülemeyen dalgalanmalar, yabancı varlık ve gelirlerin değerini düşürebilmektedir (s. 47; OCR okuması, doğrulanmadı).
* **Risk Yönetimi Politikaları:** Şirket bu riskleri yönetmek amacıyla sözleşmelere koruma endeksi hükmü koymak ve çift para birimli sözleşmeler hazırlamak gibi politikalar benimsemiştir (s. 47; OCR okuması, doğrulanmadı).

## What supply and raw material price risks does Balsu face with hazelnuts?
### A raw passages (2 model calls, 6469 in-tokens, 5s, finished=True)

According to Balsu’s prospectus, the company faces several supply and raw material price risks related to hazelnuts (*BALSU_prospectus.pdf, pp. 70, 138, 144, 145* – OCR texts, unverified):

* **Climate and Weather Conditions:** Unexpected changes in climate and weather patterns—such as extreme rainfall, droughts, floods, or water scarcity in agricultural areas—can lead to lower yields or affect the maturity, size, taste, and quality of the harvested hazelnuts (*BALSU_prospectus.pdf, p. 70*).
* **Pests and Diseases:** Infestations by insects or other harmful pests, alongside harvesting and storage risks, can negatively impact commercial activities and financial performance (*BALSU_prospectus.pdf, p. 70*).
* **Yield (Rekolte) Volatility and Price Fluctuations:** While demand from the chocolate industry is relatively stable, hazelnut supply and production volumes fluctuate due to various factors. Because Turkey accounts for a significant portion of global production, Turkish hazelnut yields directly dictate price formation, and changes in rekolte translate directly into price volatility (*BALSU_prospectus.pdf, p. 138*).
* **Exchange Rate Fluctuations:** Export prices are determined in relation to foreign currencies against the Turkish Lira, meaning foreign exchange volatility during the hazelnut season directly affects export pricing (*BALSU_prospectus.pdf, p. 138*).
* **Input Costs and Market Regulations:** Rising input costs (such as fertilizer and diesel fuel), inflation, and policies implemented by the Turkish Grain Board (TMO) also influence price movements and market dynamics (*BALSU_prospectus.pdf, pp. 144, 145*).
### B verified evidence (2 model calls, 5508 in-tokens, 5s, finished=True)

Balsu's prospectus (section 5. Risk Factors and section 7) highlights several supply and raw material price risks regarding hazelnuts:

* **Climate and Weather Conditions:** Unexpected changes in climate and weather conditions can cause fluctuations in hazelnut supply and prices, which may adversely affect the company's operations and financial condition (BALSU_prospectus.pdf, p. 70, OCR, unverified).
* **Yield (Rekolte) Volatility and Harvest Quality:** Hazelnut yields are volatile and influenced by many factors. Any decrease in hazelnut yield or harvest quality for any reason can negatively impact the company's operations (BALSU_prospectus.pdf, p. 70, OCR, unverified). Changes in yield directly reflect on prices (BALSU_prospectus.pdf, p. 138, OCR, unverified).
* **Producer Input Costs:** Increases in the costs of agricultural inputs such as seeds, fertilizers, pesticides, labor, fuel, energy, and logistics can raise producers' costs and negatively affect the yield of these agricultural products (BALSU_prospectus.pdf, p. 61, OCR, unverified).

## Vişne Madencilik'in ruhsat ve izinlerle ilgili riskleri nelerdir?
### A raw passages (3 model calls, 12121 in-tokens, 10s, finished=True)

Vişne Madencilik'in (`VSNMD`) izahnamesinde (5. Bölüm: Risk Faktörleri) yer alan ruhsat ve izinlerle ilgili temel riskler ve hususlar şunlardır:

* **İzin ve Ruhsat Temin Süreçleri:** Şirket, faaliyetlerini sürdürebilmek için Maden ve Petrol İşleri Genel Müdürlüğü (MAPEG), Çevre, Şehircilik ve İklim Değişikliği Bakanlığı ve Tarım ve Orman Bakanlığı başta olmak üzere yetkili kurumlardan arama ruhsatı, işletme ruhsatı, işletme izni, ÇED raporu, çevre izni, atık kullanımı ve işyeri açma/çalışma ruhsatı gibi birçok belgeyi temin etmekle yükümlüdür. Bu izin ve ruhsatların alınması sürecinde veya sonrasında yaşanabilecek aksaklıklar ya da gecikmeler, şirkette üretimin gecikmesine ve siparişlerin zamanında karşılanamamasına neden olabilmektedir (*VSNMD_prospectus.pdf, p. 47 (OCR, unverified)*).
* **Ruhsat Süreleri ve Yenileme:** Şirket, hammaddesini sahip olduğu 3 aktif maden sahasından karşılamaktadır. Maden ruhsatlarının kullanım süreleri alınış tarihlerinden itibaren her 10 yılda bir yenilenmektedir. 40. yıldan sonra ise yeni bir 40 yıllık kullanım hakkı verme yetkisi T.C. Enerji ve Tabii Kaynaklar Bakanlığı'na aittir (*VSNMD_prospectus.pdf, p. 46 (OCR, unverified)*).
* **Adana/Merkez Sahasındaki Durum:** Şirket'in Adana/Merkez'de bulunan II-A grubu kalker ocağı için MAPEG'den 16.06.2031 geçerlilik süreli işletme ruhsatı bulunmakta olup, 29.11.2024 tarihinde "ÇED Gerekli Değildir" kararı alınmıştır. Ancak, Maden Kanunu'nun 7. maddesi kapsamındaki izinler (mülkiyet ve GSM izinleri vb.) henüz tamamlanmadığı için ruhsat tarihinden (16.06.2021) itibaren 3 yıl içinde işletme izni alınamamıştır (*VSNMD_prospectus.pdf, p. 46 (OCR, unverified)*). 
  *(Not: İzahname metinleri OCR okumasıyla taranmıştır; sayfa numaraları dışındaki rakam ve tarihler unverified / tekil okuma uyarısına tabidir.)*
### B verified evidence (2 model calls, 5737 in-tokens, 5s, finished=True)

Vişne Madencilik'in halka arz izahnamesinde (Risk Faktörleri bölümünde) ruhsat ve izinlerle ilgili yer alan temel riskler şunlardır:

* **İzin ve Ruhsatların Alınamaması veya Kaldırılması:** Şirketin faaliyetlerini yürütebilmesi için arama ruhsatı, işletme ruhsatı, işletme izni, ÇED raporu, çevre izni, atık kullanım ve işyeri açma ve çalışma ruhsatı gibi birçok belgeye sahip olması gerekmektedir. Bu izin ve ruhsatların alınamaması, gecikmesi veya mevcut izinlerin kaldırılması şirketin faaliyetlerini ve finansal durumunu olumsuz etkileyebilir (*VSNMD_prospectus.pdf, s. 29, 47, 65* - OCR okuması, doğrulanmadı).
* **Üretim ve Teslimat Aksamaları:** Süreçlerde yaşanabilecek aksaklıklar veya gecikmeler; üretimde gecikmelere ve siparişlerin zamanında ya da hiç karşılanamamasına yol açabilir (*VSNMD_prospectus.pdf, s. 47* - OCR okuması, doğrulanmadı).
* **Ruhsat Sürelerinin Yenilenmesi:** Şirketin sahip olduğu maden ruhsatlarının kullanım süreleri, ruhsatların alınma tarihlerinden itibaren her 10 yılın sonunda yenilenmektedir. Süresi dolan ruhsatların yenilenememesi, süresi içinde başvuruda bulunulmaması veya gerekli lisans/sertifikaların zamanında yenilenmemesi şirketin faaliyetlerini ve finansal durumunu olumsuz etkileyebilir (*VSNMD_prospectus.pdf, s. 46* - OCR okuması, doğrulanmadı).

*(Not: Bu metinler OCR ile taranmış belgelerden elde edilmiştir; sözcükler genel olarak güvenilir olmakla birlikte sayı ve tarihler hata içerebilir.)*

## What are the main credit risks of Destek Finans Faktoring's receivables?
### A raw passages (2 model calls, 6451 in-tokens, 5s, finished=True)

According to Destek Finans Faktoring’s prospectus, the main credit and receivable risks discussed include:

* **Counterparty and Sectoral Concentration Risk:** Credit risk is defined as the risk of financial loss arising from a party's failure to meet its contractual obligations. The company attempts to mitigate this by trading only with creditworthy parties, obtaining sufficient collateral where possible, and continuously monitoring customer trade receivable balances across a diversified base of various sectors and numerous clients within set limits (*DSTKF_prospectus.pdf, p. 99 [OCR, unverified]*).
* **Bounced/Unpaid Checks (Karşılıksız Çekler):** Adverse economic conditions can negatively impact the financial status of check drawers whose checks are taken from customers, increasing the likelihood of payment defaults. The inability to collect on bounced checks or delays in doing through legal proceedings can significantly and adversely affect the company's financial condition and operating results (*DSTKF_prospectus.pdf, pp. 28, 40 [OCR, unverified]*).
* **Liquidity Risk from Delayed Collections:** The company’s inability to timely collect its factoring receivables—which constitute the large majority of its assets—can create liquidity risk, impairing its ability to meet net financing needs (*DSTKF_prospectus.pdf, p. 40 [OCR, unverified]*).
* **Provisioning:** The company sets aside allowances for receivables that are uncollectible or have a high probability of not being collected (*DSTKF_prospectus.pdf, p. 99 [OCR, unverified]*).
### B verified evidence (4 model calls, 12320 in-tokens, 39s, finished=True)

Destek Finans Faktoring's prospectus (`DSTKF_prospectus.pdf`) identifies the following main credit and collection risks regarding its receivables (note: these passages are from OCR text and are unverified):

* **Counterparty Non-Performance (Credit Risk):** Credit risk is defined as the risk of financial loss arising from one of the parties to a financial instrument failing to fulfill its contractual obligations (`DSTKF_prospectus.pdf`, p. 99, OCR). Factoring receivables span a large number of customers distributed across various sectors (`DSTKF_prospectus.pdf`, p. 99, OCR).
* **Deterioration of Customer/Drawer Financial Standing:** The financial standing of customers or cheque drawers may deteriorate due to individual reasons, or sectoral/general economic recessions, causing them to lose their payment ability (`DSTKF_prospectus.pdf`, p. 40, OCR).
* **Bounced Cheques and Legal Delays:** The company faces risks if it cannot collect on bounced cheques or if the legal collection process takes a long time, which could negatively impact its financial condition, operating results, or outlook (`DSTKF_prospectus.pdf`, p. 40, OCR).
* **Liquidity Risk from Delayed Collections:** Inability to collect factoring receivables—which make up the major portion of the company's assets—on time can create liquidity risk (`DSTKF_prospectus.pdf`, p. 40, OCR).
* **Provisioning Policy:** The company sets aside provisions for receivables that are uncollectible or have a high probability of not being collected (`DSTKF_prospectus.pdf`, p. 98-99, OCR).

*(Note: Information provided is for informational purposes and does not constitute investment advice.)*

## Çitlekçi'nin mağaza kira sözleşmeleriyle ilgili riskleri neler?
### A raw passages (4 model calls, 14802 in-tokens, 9s, finished=True)

Çitlekçi Mağazacılık (Çitas) izahnamesine göre, şirket faaliyetlerini büyük ölçüde kiralık şubelerinde sürdürmekte olup, mağaza kira sözleşmeleriyle ilgili başlıca riskler şunlardır:

* **Sözleşmelerin Yenilenmemesi veya Feshedilmesi:** Şirketin hasılatı ve kârlılığı kiralanan şubelere bağlıdır; ilgili kira sözleşmelerinin yenilenmemesi veya feshedilmesi, faaliyetlerin sürekliliğinde ve finansal durumda beklenmedik aksamalara yol açabilir (CITAS_part1.pdf, s. 53, OCR metni).
* **Maliyet Artışları ve Tedarik Edilen Hammaddenin Bozulması Riski:** Kira sözleşmelerinin yenilenememesi veya feshedilmesi, yeni şube yatırımları için gerekli izin/ruhsatların alınamaması (not: izahname tarihi itibarıyla 43 şubeden 36'sının işyeri açma ve çalışma ruhsatı bulunduğu belirtilmiştir); bütçelenenden yüksek maliyetlere, planlanan satış hacmine ulaşılamamasına ve şubeler için tedarik edilen hammaddenin değerlendirilemeyerek bozulması gibi beklenmedik ek masraflara neden olabilir (CITAS_part1.pdf, s. 53, OCR metni).
* **Sözleşme Koşulları ve Süreleri:** Şubeler için akdedilen kira sözleşmelerinin süreleri devam etmekte olup, yenilenme koşulları her sözleşmede kendi içinde (örneğin tarafların belirli süreler önceden yazılı bildirimde bulunması veya Türk Borçlar Kanunu hükümleri uyarınca) düzenlenmiştir (CITAS_part1.pdf, s. 52-53; CITAS_part2.pdf, s. 42, 44, OCR metni).

*(Not: Bu bölümdeki metinler taranmış belgeden OCR okumasıyla elde edilmiştir.)*
### B verified evidence (5 model calls, 15130 in-tokens, 37s, finished=True)

Çitlekçi Mağazacılık (ÇİTAŞ) izahnamesinde (Risk Faktörleri bölümü) mağazaların kira sözleşmeleriyle ilgili belirtilen temel riskler şunlardır:

* **Kiralık Şube Oranı ve Sözleşme Yenileme:** Şirketin satış faaliyetlerinin tamamı mevcut şubelerinden sağlanmakta olup, bu şubelerin önemli bir yüzdesi kiralıktır. Kira sözleşmelerinin herhangi bir nedenle yenilenememesi veya feshedilmesi risk unsuru olarak belirtilmektedir (Kaynak: `CITAS_part1.pdf`, s. 52-53 - OCR okuması, doğrulanmadı).
* **Maliyet Artışları ve Yatırımlar:** Yeni kiralanacak veya açılacak şubeler için gerekli izin ve ruhsatların temin edilememesi ya da kira/şube yatırımlarının bütçelenenden fazla maliyetle karşılaşılması planlanan mali durumu ve satış hacmini olumsuz etkileyebilir (Kaynak: `CITAS_part1.pdf`, s. 53 - OCR okuması, doğrulanmadı).
* **Büyüme ve Kiralama Giderleri:** Şirketin büyüme ve genişleme politikası çerçevesinde yeni açılan şubelerle birlikte TFRS 16 kapsamındaki kiralama giderleri artış göstermektedir (Kaynak: `CITAS_part2.pdf`, s. 5 ve `CITAS_part1.pdf`, s. 27 - OCR okuması, doğrulanmadı).

*(Not: Belirtilen pasajlar OCR ile taranmış metinlerden elde edilmiştir; sayfa numaraları ve metinler izahname kaynaklıdır.)*

## Which countries does Balsu export to and who are its main customers?
### A raw passages (4 model calls, 23585 in-tokens, 19s, finished=True)

According to Balsu's prospectus (*BALSU_prospectus.pdf*, p. 128):

* **Export Destinations / Key Countries:** Balsu's primary export market is Western Europe. The strongest countries listed are **Germany, Italy, France, Belgium, Switzerland, Spain, Poland, Austria, the USA, and Canada**. The prospectus notes that country rankings correlate with where its global customers open production plants.
* **Main Customers:** The prospectus lists its top 10 customers by volume (e.g., describing them generally as part of the world's largest confectionery and supermarket companies served directly or via subsidiaries like Balsu Europe and Balsu USA), but **individual customer names are not disclosed** and are designated anonymously as "1. Müşteri", "2. Müşteri", etc. (p. 130).
### B verified evidence (4 model calls, 11793 in-tokens, 24s, finished=True)

Balsu's export destinations and customer concentration according to its prospectus (`BALSU_prospectus.pdf`):

### Export Destinations
* Balsu exports to **24 countries across 5 continents** (`BALSU_prospectus.pdf`, p. 150 - OCR, unverified).
* Its strongest markets include **Germany, Italy, France, Belgium, Switzerland, Spain, Poland, Austria, the USA, and Canada**, with Germany, Italy, Austria, France, and Switzerland specifically highlighted as primary export destinations (`BALSU_prospectus.pdf`, p. 128 & p. 150 - OCR, unverified).

### Main Customers
* The prospectus provides concentration figures for top customers (showing high reliance on the top 10 customers, which accounted for around 70% to 95% of revenues across the presented periods) (`BALSU_prospectus.pdf`, p. 130 - OCR, unverified). However, **specific names and titles of individual customers are not disclosed** in the prospectus text found.

## Mopaş'ın rekabet avantajları ve güçlü yönleri nelerdir?
### A raw passages (3 model calls, 11126 in-tokens, 13s, finished=True)

Mopaş'ın izahnamesinde yer alan bilgilere göre şirket'in rekabet avantajları, güçlü yönleri ve stratejik odak noktaları şunlardır:

* **Yenilenebilir Enerji ve Maliyet Avantajı:** Şirket, operasyonel enerji ihtiyaçlarının %45-50'lik kısmını kendi yenilenebilir enerji kaynaklarından karşılamayı hedeflemektedir; bu durum rakiplere kıyasla önemli bir maliyet avantajı ve fiyatlamada rekabet üstünlüğü sağlamaktadır (*MOPAS_prospectus.pdf, p. 126, 127* - OCR okuması, doğrulanmadı).
* **Üretim Entegrasyonu ve Kalite Kontrol:** Hayrabolu'daki kapalı alanda faaliyet gösteren ve günlük 45 ton pastörizasyon kapasitesine sahip peynir fabrikası sayesinde, peynir çeşitlerinin üretim süreçleri kontrol edilerek tutarlı bir kalite standardı sağlanmakta ve rakiplerden farklılaşma imkanı elde edilmektedir (*MOPAS_prospectus.pdf, p. 126* - OCR okuması, doğrulanmadı).
* **Stratejik Lokasyon ve Mağaza Konumlandırma:** Yoğun rekabetin olduğu lokasyonlar yerine, rekabet avantajını artırabilecek, gayrimenkul maliyetleri açısından sürdürülebilir ve orta/üst gelir düzeyine sahip stratejik lokasyonlar tercih edilmektedir; bu sayede müşteri tabanı genişletilmekte ve marka sadakati pekiştirilmektedir (*MOPAS_prospectus.pdf, p. 103, 104* - OCR okuması, doğrulanmadı).
* **Müşteri Deneyimi ve Teknolojik Yatırımlar:** Çeşitlendirilmiş satış kanalları, kişiselleştirilmiş hizmet sunumu ve e-ticaret/teknoloji yatırımları ile müşteri memnuniyetinin artırılması ve erişilebilirliğin güçlendirilmesi hedeflenmektedir (*MOPAS_prospectus.pdf, p. 105* - OCR okuması, doğrulanmadı).
### B verified evidence (2 model calls, 5596 in-tokens, 5s, finished=True)

Mopaş'ın (Mopaş Marketçilik Gıda San. ve Tic. A.Ş.) halka arz izahnamesinde yer alan bilgilere göre öne çıkan rekabet avantajları ve güçlü yönleri şunlardır:

* **Stratejik Mağaza Konumlandırma:** Mağazalar yoğun rekabetin olduğu alanlar yerine, rekabet avantajı sağlayabilecek ve müşteri tabanını genişletecek stratejik lokasyonlarda açılmakta; gayrimenkul maliyetleri ile ticari sürdürülebilirlik yakından takip edilmektedir (*MOPAS_prospectus.pdf, s. 103, 104 - OCR okuması, doğrulanmadı*).
* **Müşteri Odaklı Hizmet ve Çeşitlendirme:** Müşteri ihtiyaç ve beklentilerine hızla yanıt verebilme, kişiselleştirilmiş hizmet sunumu ve çeşitlendirilmiş satış kanalları ile pazardaki konumun güçlendirilmesi hedeflenmektedir (*MOPAS_prospectus.pdf, s. 105 - OCR okuması, doğrulanmadı*).
* **Enerji Maliyet Avantajı:** Şirket, operasyonel enerji ihtiyaçlarının bir kısmını kendi yenilenebilir enerji kaynaklarından karşılayarak rakiplerine kıyasla önemli bir maliyet avantajı elde etmeyi ve bunu rekabetçi pazardaavantaja dönüştürmeyi amaçlamaktadır (*MOPAS_prospectus.pdf, s. 127 - OCR okuması, doğrulanmadı*).
* **Detaylı Performans Takibi:** Sadece genel finansal performansın değil, mağaza bazında müşteri, ciro ve mali verilerin de yakından takip edilmesi operasyonel yönetimi güçlü kılmaktadır (*MOPAS_prospectus.pdf, s. 104 - OCR okuması, doğrulanmadı*).

*(Not: Bu metinler izahnamenin OCR taranmış kısımlarından elde edilmiştir.)*

## What are Gülermak's ongoing projects and its order backlog?
### A raw passages (4 model calls, 20544 in-tokens, 17s, finished=True)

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
### B verified evidence (3 model calls, 9674 in-tokens, 35s, finished=True)

According to Gülermak's prospectus (`GLRMK_prospectus.pdf`), as of September 30, 2024, the company's order backlog and ongoing projects are as follows (note: figures in this section are from OCR text and are unverified):

* **Total Order Backlog:** Approximately **187,278,867,143 TL** (OCR, unverified), with projects planned to run until around 2032 (`GLRMK_prospectus.pdf`, p. 15, 79-80).
* **Geographical Breakdown of Backlog (as of September 30, 2024):**
  * **Turkey Group:** 13 ongoing projects representing **56,227,130,925 TL** (approx. 30.02% of the total backlog) (`GLRMK_prospectus.pdf`, p. 80).
  * **West Contracting Group (Poland and Sweden):** **34,768,741,963 TL** (approx. 18.57% of the total backlog) (`GLRMK_prospectus.pdf`, p. 80).
  * **East Contracting Group (Romania, North Macedonia, Philippines, UAE, India, and other international markets outside the West group):** **96,282,994,254 TL** (approx. 51.41% of the total backlog) (`GLRMK_prospectus.pdf`, p. 80).
* **Ongoing Projects:** The prospectus lists detailed descriptions and share-of-group backlog values for numerous ongoing domestic and international transport and infrastructure projects as of September 30, 2024, spanning pages 102 through 108 (`GLRMK_prospectus.pdf`, pp. 102–108).

## Vişne'nin üretim kapasitesi ve fabrikaları hakkında izahname ne diyor?
### A raw passages (3 model calls, 12248 in-tokens, 10s, finished=True)

Vişne Madencilik (`VSNMD`) izahnamesine göre Şirket'in üretim kapasitesi ve fabrikaları ile ilgili öne çıkan hususlar şunlardır (not: aşağıdaki rakamlar taranmış metinlerden/OCR okumalarından elde edilmiş olup teyit edilmemiştir):

* **Toplam Üretim Kapasitesi:** 2023 yılında faaliyete alınan yeni fırınlarla birlikte Şirket'in toplam üretim kapasitesinin **810.000 tona** ulaştığı belirtilmektedir (*VSNMD_prospectus.pdf, p. 113*).
* **Fabrikalar ve Üretim Tesisleri:**
  * **Çelemli Fabrikası (Adana):** Kireç üretimi gerçekleştirmekte olup, 2017 yılındaki kapasite raporuyla günlük üretim kapasitesi 1.250 ton/güne çıkarılmış (*VSNMD_prospectus.pdf, p. 80*), yatırımlar ve dikey fırın ilaveleriyle geliştirilmiştir. Ayrıca tesis bünyesinde hammadde hazırlama tesisi kurulması ve öğütülmüş kalsiyum oksit tesisine yönelik iyileştirme yatırımları yapılmaktadır (*VSNMD_prospectus.pdf, p. 54*).
  * **Narlı Fabrikası:** 2019 yılında arsa ve kırma-eleme tesisi satın alınarak kireç fabrikası yatırlığına başlanmıştır (*VSNMD_prospectus.pdf, p. 80*). Bu tesiste mikronize kalsiyum karbonat üretim tesisi yatırımı ve kapasite artırımı planlanmaktadır (*VSNMD_prospectus.pdf, p. 54, 114*).
  * **Çukurova Fabrikası / Tesisi:** Agrega grubu faaliyetleri kapsamında anılmaktadır (*VSNMD_prospectus.pdf, p. 92*).
* **Rekabet Alanı:** Şirket; Akdeniz, Orta Anadolu ve Güneydoğu Anadolu bölgelerini rekabet alanı olarak değerlendirmekte; bu üç bölgede piyasaya yönelik üretim yapan diğer tesislerin toplam üretim hacmi yıllık 745.000 ton iken, Şirket tek başına 810.000 tonluk kapasiteye sahip bulunmaktadır (*VSNMD_prospectus.pdf, p. 113*).

*Bu yanıt, taranmış belgelerden tek bir okumayla elde edilen ve doğrulanmamış (OCR) veriler içermektedir.*
### B verified evidence (3 model calls, 8810 in-tokens, 18s, finished=True)

Vişne Madencilik (VSNMD) izahnamesinde üretim kapasitesi ve fabrikalarla ilgili olarak yer alan bilgiler şu şekildedir:

* **Toplam Üretim Kapasitesi:** Şirket'in 2023 yılında faaliyete alınan yeni fırınları ile birlikte toplam üretim kapasitesinin yıllık **810.000 tona** ulaştığı belirtilmektedir *(VSNMD_prospectus.pdf, s. 113 – OCR okuması, doğrulanmadı)*.
* **Narlı Fabrikası:** 2019 yılında kurulmuş olup 2021 yılında işletmeye alınmıştır *(VSNMD_prospectus.pdf, s. 90 – OCR okuması, doğrulanmadı)*. 31 Aralık 2023 tarihi itibarıyla Narlı Fabrikası'nın kapasitesinin **1.000 ton/gün** olduğu ifade edilmektedir *(VSNMD_prospectus.pdf, s. 90 – OCR okuması, doğrulanmadı)*. Ayrıca Narlı Fabrikası'nda kapasite artırımı gerçekleştirilmesinin ve bu kapsamda ihracat faaliyetlerinin artırılmasının hedeflendiği belirtilmektedir *(VSNMD_prospectus.pdf, s. 114 – OCR okuması, doğrulanmadı)*.
* **Çelemli Fabrikası:** Çelemli Fabrikası bünyesinde öğütülmüş kalsiyum oksit tesisine yönelik kapasite artırımı için iyileştirme yatırımları yapılmaktadır *(VSNMD_prospectus.pdf, s. 54 – OCR okuması, doğrulanmadı)*.

## What risks does Akfen İnşaat describe around customer concentration in construction?
### A raw passages (3 model calls, 12002 in-tokens, 10s, finished=True)

Akfen İnşaat'ın (AKFIS) izahnamesinde inşaat ve gayrimenkul faaliyetlerine özgü riskler ve genel risk faktörleri ele alınmakta olup, müşteri yoğunlaşmasına (tek bir müşteriye veya dar bir müşteri grubuna yüksek oranda bağımlılığa) özel ve ayrıntılı bir başlık altında değinilmemektedir. 

Bununla birlikte, inşaat ve gayrimenkul sektörüne ilişkin olarak izahnamede belirtilen başlıca riskler şunlardır:
* **Makroekonomik Etkenler ve Maliyetler:** Döviz kuru, enflasyon ve faiz oranlarındaki artışların hammadde ile inşaat maliyetlerini artırabileceği ve satışların azalmasına yol açabileceği belirtilmektedir (Kaynak: `AKFIS_prospectus.pdf`, p. 81 - OCR okuması, doğrulanmadı).
* **Proje Tamamlama ve Gecikme Riskleri:** Yapım aşamasında olan veya taahhüt edilen projelerin çeşitli sebeplerle gecikebileceği, hedeflenen zaman ve kapsamda tamamlanamayabileceği ifade edilmektedir (Kaynak: `AKFIS_prospectus.pdf`, p. 61 - OCR okuması, doğrulanmadı).
* **Satış ve Kiralama Riskleri:** Gayrimenkullerin öngörülen fiyat veya hızda satılamaması, müşterilerin alımdan cayması ve ödemelerin iadesini talep etmesi gibi risklerin mevcut olduğu vurgulanmaktadır (Kaynak: `AKFIS_prospectus.pdf`, p. 65 - OCR okuması, doğrulanmadı).
### B verified evidence (5 model calls, 14030 in-tokens, 31s, finished=True)

Akfen İnşaat'ın (AKFIS) izahnamesinde yapılan aramalarda müşteri yoğunlaşması veya belirli müşterilere bağımlılık riskine özel olarak değinilen bir risk faktörü bulunamamıştır. İzahname metninde şirketin devam eden taahhüt işlerine ve bu işlerin seyrine yönelik bazı genel taahhüt riskleri yer almaktadır (örneğin: `AKFIS_prospectus.pdf`, s. 37, 61, 67 - OCR).

## Egeyapı Avrupa GYO için kira geliri ve değerleme riskleri nelerdir?
### A raw passages (3 model calls, 11559 in-tokens, 13s, finished=True)

Egeyapı Avrupa GYO (EGEGY) izahnamesindeki risk faktörlerine göre kira geliri ve değerleme riskleri başlıca şunlardır (not: bu bölümler OCR taramasından elde edilmiştir):

* **Değerlemenin Sübjektifliği ve Varsayımlara Dayanması:** Gayrimenkul değerlemesi, her gayrimenkulün farklı niteliğe sahip olması ve tahmin/varsayımlarda bulunma gereği nedeniyle doğası gereği öznel (sübjektif) bir işlemdir. Değerlemelerin fiili piyasa rayiçlerini ya da satış/kiralama fiyatlarını birebir yansıtacağına dair bir garanti bulunmamaktadır; gayrimenkullerin fiilen devri halinde bulunan değerlerde değişiklik olabilir (*EGEGY_prospectus.pdf, s. 32, 53, 54*).
* **Kira ve Gayrimenkul Değerlerinin Düşmesi (Rekabet ve Arz Fazlalığı):** Gayrimenkul sektöründeki yoğun rekabet ve arz fazlalığı, gayrimenkul değerlerinin yanı sıra **kira ve işletme bedellerinin düşmesine** sebep olabilir (*EGEGY_prospectus.pdf, s. 56*).
* **Talep ve Ekonomik Etkenler:** Gayrimenkullerin değerleri ve kiralar; gayrimenkule olan talebe, küresel ve yerel ekonomik etkenlere, eğilimlere ve belirli bölgelerdeki rekabete bağlı olarak artan veya azalan yatırım imkanlarına göre değişkenlik göstermektedir (*EGEGY_prospectus.pdf, s. 54*).
* **Ekspertiz Değerleri ve İşlem Koşulları:** GYO mevzuatı gereği portföydeki gayrimenkul alım, satım ve kiralama işlemlerinin ekspertiz değerleri dikkate alınarak yapılması öngörülmektedir. Piyasa veya ödeme koşulları çerçevesinde alımların ekspertiz değerinden yüksek, satım ve kiralama işlemlerinin ise ekspertiz değerinin %95'inden düşük gerçekleştirilmesi durumunda özel durum açıklaması ve genel kurulda ortaklara bilgilendirme zorunluluğu bulunmaktadır (*EGEGY_prospectus.pdf, s. 54*).
### B verified evidence (3 model calls, 8954 in-tokens, 39s, finished=True)

Egeyapı Avrupa GYO (EGEGY) izahnamesinde yer alan risk faktörlerine göre kira gelirleri ve gayrimenkul değerlemelerine ilişkin temel riskler şunlardır:

* **Gayrimenkul Değerlemelerinin Öznel (Sübjektif) Yapısı:** Gayrimenkul değerlemesi yapılırken her bir gayrimenkulün farklı niteliğe sahip olması ve tahmin ile varsayımlarda bulunma zorunluluğu nedeniyle bu süreç doğası gereği özneldir (sübjektif bir işlemdir). Değerlemeler varsayımlara tabidir ve gayrimenkullerle ilgili yapılan değerlemelerin fiili durumu yansıtmasının garantisi bulunmamaktadır (*EGEGY_prospectus.pdf, s. 54* - OCR okuması, doğrulanmadı).
* **Rekabet ve Arz Fazlalığı:** Gayrimenkul sektöründeki yoğun rekabet ve arz fazlalığı, gayrimenkul değerlerinin yanı sıra **kira ve işletme bedellerinin düşmesine** sebep olabilir (*EGEGY_prospectus.pdf, s. 56* - OCR okuması, doğrulanmadı).
* **Finansal Sonuçlara Etkisi:** Bu tür olumsuz durumlarda Şirket portföyündeki gayrimenkullerin değerlemesi ya da gelir potansiyeli etkilenebilir, bunun sonucunda Şirket'in faaliyetleri ve finansal sonuçları olumsuz yönde etkilenebilir (*EGEGY_prospectus.pdf, s. 48* - OCR okuması, doğrulanmadı).

*(Not: Yukarıdaki ifadeler izahnamenin risk faktörleri bölümünden taranan OCR metinlerinden alınmıştır; bu metinlerdeki ifadeler hukuki/finansal bilgilendirme amaçlı olup yatırım tavsiyesi niteliği taşımaz.)*

## Totals
- A raw passages: 35 model calls, 143843 input tokens, 133s
- B verified evidence: 37 model calls, 109174 input tokens, 269s
