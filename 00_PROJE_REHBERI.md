# Bayraklı Afet Erişim Projesi: Tam Rehber

> **Bu dosya ne için?** Projenin tamamına hakim olman için: amaç, veri, her katman, her betik, uygulamanın
> arka ve ön yüzü, sonuçlar, sınırlılıklar ve sunumda nasıl açıp anlatacağın.
> VS Code'da okunaklı görmek için dosya açıkken **Ctrl+Shift+V** (Markdown önizleme).

---

## İçindekiler

1. [Projenin özü (30 saniyede anlat)](#1-projenin-özü-30-saniyede-anlat)
2. [Problem, amaç, araştırma sorusu](#2-problem-amaç-araştırma-sorusu)
3. [Neden Bayraklı?](#3-neden-bayraklı)
4. [Klasör yapısı](#4-klasör-yapısı)
5. [Terimler sözlüğü](#5-terimler-sözlüğü)
6. [Veri kaynakları (ham veri)](#6-veri-kaynakları-ham-veri)
7. [Bütün katmanlar (vektör ve raster)](#7-bütün-katmanlar-vektör-ve-raster)
8. [İş akışı: hangi betik neyi üretir](#8-iş-akışı-hangi-betik-neyi-üretir)
9. [Betikler tek tek (01–14)](#9-betikler-tek-tek-0114)
10. [Risk modeli: formüller ve gerekçeleri](#10-risk-modeli-formüller-ve-gerekçeleri)
11. [Ağ analizi: graf, Dijkstra, senaryolar](#11-ağ-analizi-graf-dijkstra-senaryolar)
12. [Bulgular (bütün sayılar)](#12-bulgular-bütün-sayılar)
13. [Doğrulama](#13-doğrulama)
14. [Mobil uygulama: mimari, arka yüz, ön yüz](#14-mobil-uygulama-mimari-arka-yüz-ön-yüz)
15. [Android Studio projesi](#15-android-studio-projesi)
16. [Sunum: QGIS'te ve Android'de adım adım](#16-sunum-qgiste-ve-androidde-adım-adım)
17. [Sınırlılıklar](#17-sınırlılıklar)
18. [Hocanın sorabileceği sorular ve cevapları](#18-hocanın-sorabileceği-sorular-ve-cevapları)
19. [Açık işler ve veri denetimi notları](#19-açık-işler-ve-veri-denetimi-notları)
20. [Yapay zekâ kullanım beyanı](#20-yapay-zekâ-kullanım-beyanı)

---

## 1. Projenin özü (30 saniyede anlat)

> **"Afet anında en kısa yol, en güvenli yol değildir."**
>
> İzmir Bayraklı'da bir CBS analiziyle iki şeyi ölçtüm:
> 1. Vatandaşın yürüyerek **toplanma alanına**, araçla **acil hastaneye** ne kadar sürede ulaştığını,
> 2. Deprem, sel ya da heyelan sonrası riskli yollar kapanınca bu erişimin **ne kadar düştüğünü**.
>
> Normal günde nüfusun **%99,6**'sı acil hastaneye 10 dakikada ulaşıyor. Deprem sonrası riskli yollar
> kapanınca bu oran **%95,6**'ya düşüyor; yaklaşık **12.200 kişi** 10 dakikanın dışına çıkıyor.
> Bu analizi bir **mobil karar destek uygulamasına** çevirdim: vatandaş güvenli rotasını görüyor,
> belediye ise yol güçlendirme ve geçici sağlık noktası gibi müdahalelerin bu farkın ne kadarını
> kapattığını telefonda, internetsiz hesaplıyor. 3 müdahaleyle farkın **%49**'u kapanıyor.

---

## 2. Problem, amaç, araştırma sorusu

**Problem.** Klasik ağ analizi "en kısa yolu" bulur. Ama deprem sonrası:
- alüvyon zeminde yer sarsıntısı büyür (2020'de Bayraklı'da görüldü),
- yoğun ve yüksek binaların olduğu sokaklar enkazla kapanır,
- dik yamaçlarda kayma, düşük kotlarda su baskını olur.

Bu yüzden en kısa yol, afet anında en tehlikeli ya da tamamen kapalı yol olabilir.

**Amaç.**
1. Bayraklı için deprem, sel ve heyelan **tehlike/risk yüzeyleri** üretmek (raster, çok kriterli analiz).
2. Bu riski **yol ağına** aktarmak (vektör).
3. Üç senaryoda erişimi ölçmek: **normal** (en kısa), **güvenli** (riskten kaçınan), **yol kapanması**.
4. Sonucu **çevrimdışı mobil uygulamaya** dönüştürmek: vatandaş için rota, belediye için planlama.

**Araştırma soruları.**
- Bayraklı nüfusunun ne kadarı 10 dakikada toplanma alanına (yaya) ve acil hastaneye (araç) ulaşıyor?
- Afet sonrası riskli yollar kapanınca bu oran ne kadar düşüyor? En çok hangi mahalleler etkileniyor?
- Belediye hangi müdahalelerle bu farkı kapatabilir?

**Ölçüt: neden 10 dakika?** Acil sağlıkta yaygın kullanılan erişim eşiği. Raporda kaynak göstermeyi unutma
(ör. Sağlık Bakanlığı 112 hedefleri ve uluslararası literatür: kentsel alanda 10 dk).

---

## 3. Neden Bayraklı?

- **30 Ekim 2020 Sisam (Samos) depremi (Mw 6,6):** İzmir'de en büyük yıkım Bayraklı'daydı. Merkez üssü yaklaşık 70 km uzakta olmasına rağmen.
- **Sebep zemin:** körfez kıyısındaki alüvyon zemin sarsıntıyı büyüttü. AFAD istasyonları bunu ölçtü: alüvyondaki istasyonda **106 gal**, kayadaki istasyonda **39 gal** (bkz. §13).
- **Topoğrafya:** hem düz kıyı ovası hem dik yamaçlar var. İlçe alanının yaklaşık %45'i 10°'den dik. Yaya hızında yokuş etkisi önemli.
- **Veri:** İzmir BB açık verisi (toplanma alanları), OSM (yol, bina), TÜİK (nüfus) mevcut.
- **Karaman neden elendi:** düz ve deprem tehlikesi düşük; "en kısa ≠ en güvenli" farkı çıkmazdı.

---

## 4. Klasör yapısı

```
D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\
│
├── 00_PROJE_REHBERI.md        ← bu dosya
├── bayrakli.qgz               ← SENİN QGIS projen (ana proje; ben hiç üzerine yazmadım)
├── bayrakli_haritalar.qgz     ← 5 baskı düzeni (Print Layout) içeren ayrı proje (11 numaralı betik üretti)
│
├── ham_veri\                  ← indirilen, DOKUNULMAMIŞ veri
│   ├── dem\                   Copernicus GLO-30 karosu (N38 E027)
│   ├── nufus\                 WorldPop 2025 nüfus rasterı
│   ├── osm\                   OSM indirmeleri (.osm: yollar, binalar, mahalleler, akarsular)
│   ├── toplanma_izmir.xlsx    İzmir BB açık veri: afet ve acil durum toplanma alanları
│   └── yesil_alanlar_osm.json OSM park/bahçe/oyun alanı (13 numaralı betik indirdi)
│
├── islenmis\                  ← işlenmiş, analize hazır veri (hepsi EPSG:32635, her katman ayrı .gpkg)
│   ├── proje.gpkg             ilce_siniri
│   ├── calisma_alani.gpkg     calisma_alani (ilçe + 1 km)  [+ eski "output" tablosu: kullanılmıyor]
│   ├── mahalleler.gpkg        101 mahalle (Bayraklı + komşu), nüfus/alan/yoğunluk alanlı
│   ├── binalar.gpkg           88.200 bina
│   ├── yollar_ham.gpkg        OSM ham yol ağı (14.464)
│   ├── ag_yaya.gpkg           yaya ağı (14.116)
│   ├── ag_yaya_parca.gpkg     25 m'lik parçalar + eğim + Tobler süreleri (92.792)
│   ├── ag_yaya_risk.gpkg      + deprem/sel riski ve risk ağırlıklı süreler
│   ├── ag_arac.gpkg           araç ağı (11.819)
│   ├── akarsular.gpkg         225 dere/kanal
│   ├── toplanma_alanlari.gpkg 248 toplanma alanı (124'ü ilçe içinde)
│   ├── hastaneler.gpkg        28 hastane (11'i acil=1)
│   ├── yesil_alanlar.gpkg     326 yeşil alan
│   ├── raster\                12 raster (DEM, eğim, risk yüzeyleri…)
│   └── sonuclar\              analiz çıktıları (erişim, izokron, rota, 2020, mahalle özeti)
│
├── ciktilar\                  ← 5 baskı haritası (PNG 200 dpi + PDF)
│
├── kodlar\                    ← 01–14 betikleri + 00_OKU.txt
│
├── uygulama_verisi\           ← MOBİL UYGULAMA (web/PWA)
│   ├── baslat.bat             bilgisayarda yerel sunucu açar → http://localhost:8000
│   └── app\                   uygulamanın kendisi (HTML/CSS/JS + data\)
│
└── android_uygulama\          ← ANDROID STUDIO PROJESİ (app\ klasörünü APK içine paketler)
```

**Kural:** `ham_veri` hiç değişmez → `islenmis` betiklerle üretilir → `sonuclar` analiz çıktısıdır →
`uygulama_verisi\app\data` uygulama için küçültülmüş kopyadır. Her şey betiklerle **yeniden üretilebilir**.

---

## 5. Terimler sözlüğü

| Terim | Anlamı | Projede nerede |
|---|---|---|
| **CRS / EPSG:32635** | Koordinat referans sistemi. 32635 = WGS84 / UTM 35K, birim **metre** | Bütün katmanlar. Mesafe, alan ve eğim metreyle doğru hesaplanır |
| **Vektör / Raster** | Nokta-çizgi-poligon / hücre (piksel) ızgarası | Yol, bina = vektör. DEM, risk = raster |
| **DEM / DSM / DTM** | Yükseklik modeli. DSM bina ve ağaç üstünü, DTM çıplak zemini ölçer | Copernicus GLO-30 aslında **DSM**. Gürültüyü yumuşatmayla azalttık |
| **Eğim (slope)** | Yükseklik değişimi / yatay mesafe (derece ya da %) | Tobler hızı, heyelan, risk |
| **Gölgeli rölyef (hillshade)** | DEM'den yapay gölgelendirme. Sadece görsel | Altlık harita |
| **TWI** | Topografik Islaklık İndeksi = ln(a / tanβ). Suyun biriktiği yerler yüksek çıkar | Sel riski |
| **Akış birikimi (flow accumulation)** | Bir hücreye yukarıdan akan hücre sayısı | TWI'nin girdisi |
| **Alüvyon** | Akarsu ve deniz çökeli, gevşek zemin. Deprem dalgasını büyütür | Zemin vekili |
| **Vekil (proxy) değişken** | Doğrudan veri yokken onu temsil eden ölçü | MTA zemin haritası yerine "alçak + düz alan" |
| **PGA** | En büyük yer ivmesi (gal = cm/s²) | 2020 doğrulaması |
| **Çok kriterli karar analizi (MCDA) / ağırlıklı çakıştırma** | Normalleştirilmiş katmanların ağırlıklı toplamı | risk_deprem, risk_sel |
| **Normalleştirme** | Farklı birimleri 0–1 aralığına çekmek | Her risk bileşeni |
| **Odak (focal) istatistik** | Hücrenin komşuluğundaki ortalama veya en büyük değer | Eğimi yumuşatma, heyelan (3×3 max) |
| **Rasterleştirme** | Vektörü hücrelere yakmak | Bina taban alanı → enkaz |
| **Yakınlık (proximity)** | Her hücrenin en yakın nesneye uzaklığı | Dereye yakınlık |
| **Graf, düğüm, kenar** | Ağın matematiksel modeli: kavşak/köşe = düğüm, yol parçası = kenar | Rota analizi |
| **Dijkstra** | Graf üzerinde en düşük maliyetli yolu bulan algoritma | Bütün rotalar |
| **Çok kaynaklı Dijkstra** | Tüm hedeflerden aynı anda geriye arama. Her düğüm için "en yakın hedef" tek seferde bulunur | Erişim haritaları |
| **Ters (transpoze) graf** | Kenar yönleri ters çevrilmiş graf. Hedeften geriye aramak için | Tek yönlü sokaklarda doğru süre |
| **Genelleştirilmiş maliyet** | süre × (1 + K × risk) | "Güvenli" rota |
| **Yumuşak / sert kısıt** | Riskli yol pahalı ama kullanılabilir / tamamen kapalı | Güvenli / kapanma senaryosu |
| **Tobler yürüme fonksiyonu** | v = 6·e^(−3,5·\|s+0,05\|) km/sa. En hızlı hafif inişte | Yaya süreleri |
| **Anizotropik maliyet** | Yöne bağlı maliyet: yokuş yukarı ≠ yokuş aşağı | Yaya kenarlarının ileri/geri süresi |
| **Dasimetrik yöntem** | Nüfusu yardımcı veriyle (bina alanı) dağıtmak | Mahalle nüfusu → binalar |
| **İzokron** | Eşit sürede ulaşılan alanlar (0–5, 5–10…) | Erişim haritaları |
| **Kenar etkisi (edge effect)** | Çalışma alanı sınırında hedefleri kaçırma hatası | Bu yüzden ilçe + 1 km kullanıldı |
| **Duyarlılık analizi** | Varsayım değişince sonuç ne kadar değişiyor? | K = 0, 1, 3, 5 |
| **PWA** | Progressive Web App. Telefona kurulabilen, internetsiz çalışan web uygulaması | uygulama_verisi\app |
| **Service worker** | Tarayıcıda dosyaları önbelleğe alan arka plan betiği | sw.js |
| **WebView** | Android uygulamasının içinde web sayfası gösteren bileşen | MainActivity.java |
| **APK** | Android uygulama paketi | android_uygulama derlenince |

---

## 6. Veri kaynakları (ham veri)

| Veri | Kaynak | Çözünürlük / tarih | Kullanım | Not |
|---|---|---|---|---|
| Yükseklik (DEM) | **Copernicus GLO-30** (AWS açık deposu) | 30 m | Eğim, rölyef, TWI, zemin vekili, heyelan | DSM'dir (bina ve ağaç üstü). Alternatif: FABDEM |
| Yollar | **OpenStreetMap** (Overpass, QuickOSM) | 2026 | Yaya ve araç ağı | `highway`, `oneway`, `maxspeed`, `bridge`, `tunnel` |
| Binalar | **OSM** | 2026 | Enkaz yoğunluğu, nüfus dağıtımı, izokron maskesi | 88.200 bina |
| Mahalle sınırları | **OSM** (admin_level 8) | 2026 | Nüfus, özetler | 100. Yıl resmi listede yok (bkz. §19) |
| Akarsular | **OSM** waterway | 2026 | Dere yakınlığı (sel) | |
| Toplanma alanları | **İzmir BB Açık Veri Portalı** (XLSX) | | Yaya hedefi | CSV'de Türkçe karakter bozuk, XLSX kullanıldı |
| Hastaneler | **OSM** amenity=hospital + elle düzeltme | | Araç hedefi | `acil` alanı elle doğrulandı (04) |
| Mahalle nüfusu | **TÜİK ADNKS 2024** (Emlakjet tablosu üzerinden) | 2024 | Dasimetrik nüfus | Toplam 299.859 = TÜİK |
| Nüfus rasterı | **WorldPop 2025** constrained 100 m | 100 m | Karşılaştırma | Toplam TÜİK'e göre değil. Analizde TÜİK kullanıldı |
| Yeşil alanlar | **OSM** leisure=park/garden/playground/recreation_ground | 2026 | Yeşil alan erişimi | 326 alan |
| 2020 hasarlı binalar | **BTÜ 30 Ekim 2020 Deprem İnceleme Raporu, Tablo 4.1** | 2020 | Doğrulama, geçmiş analizi | Adres → sokak düzeyinde konum |
| İvmeölçer istasyonları | **Atılım Üniv. raporu Tablo 2.3** (AFAD verisi) | 2020 | Zemin vekili doğrulaması | Bayraklı-1/2 |
| Can kayıpları | **Vikipedi** "2020 Ege Denizi depremi" | | Geçmiş kartı | |

---

## 7. Bütün katmanlar (vektör ve raster)

### 7.1 Vektör katmanları (`islenmis\`)

| Katman | Geometri | Adet | Üreten | Önemli alanlar | Ne işe yarar |
|---|---|---|---|---|---|
| `ilce_siniri` (proje.gpkg) | Poligon | 1 | Sen (Ders 1) | | Çalışma alanı, kırpma |
| `calisma_alani` | Poligon | 1 | Sen | | İlçe + 1 km tampon (kenar etkisi için) |
| `mahalleler` | Poligon | 101 | OSM → 02/03 | `name`, `ilce`, `nufus`, `alan_km2`, `yogunluk` | Nüfus kaynağı, özetler |
| `binalar` | Poligon | 88.200 | OSM → 02 | `building`, `kat` | Enkaz, nüfus dağıtımı |
| `yollar_ham` | Çizgi | 14.464 | Sen (QuickOSM) | `highway`, `name`, … | Ham ağ |
| `ag_yaya` | Çizgi | 14.116 | Sen (filtre) | | Yaya yapabilen yollar |
| `ag_yaya_parca` | Çizgi | 92.792 | 05 | `egim`, `egim_yuzde`, `hiz_ileri/geri`, `sure_ileri_dk/geri_dk` | Yokuş etkili yürüme süresi |
| `ag_yaya_risk` | Çizgi | 92.792 | 07 | `r_zemin`, `r_enkaz`, `r_egim`, `r_twi`, `r_dere`, `risk_deprem`, `risk_sel`, `dep_ileri_dk`… | Risk aktarılmış yaya ağı |
| `ag_arac` | Çizgi | 11.819 | Sen (filtre) | `highway`, `oneway`, `maxspeed`, `junction`, `bridge` | Araç ağı |
| `akarsular` | Çizgi | 225 | OSM → 02 | `waterway`, `tunnel` | Dere yakınlığı |
| `toplanma_alanlari` | Nokta | 248 | Sen (XLSX → nokta) | `MAHALLE`, `ADI` | Yaya hedefi |
| `hastaneler` | Nokta | 28 | Sen (OSM) + 04 | `name`, `acil` (1/0) | Araç hedefi (acil=1 → 11 adet) |
| `yesil_alanlar` | Poligon | 326 | 13 | `ad`, `tur`, `alan_m2` | Yeşil alan erişimi |

### 7.2 Raster katmanları (`islenmis\raster\`): hepsi aynı kapsam (506700–520800 D, 4252400–4267400 K)

| Raster | Çöz. | Değer | Üreten | Açıklama |
|---|---|---|---|---|
| `dem_30m` | 30 m | −8 … 1115 m | 01 | UTM'ye dönüştürülmüş Copernicus DSM |
| `egim_derece` | 30 m | 0 … 48° | 01 | `gdaldem slope` |
| `golgeli_rolyef` | 30 m | 1 … 237 | 01 | Çok yönlü hillshade, sadece görsel |
| `nufus_worldpop_2025` | 100 m | kişi/hücre | 01 | Toplamı korumak için `-r sum` |
| `akis_birikimi` | 30 m | hücre sayısı | 06 | GRASS r.watershed |
| `twi` | 30 m | ln(a/tanβ) | 06 | GRASS r.watershed (TCI) |
| `zemin_aluvyon_vekil` | 10 m | 0 / 0,5 / 1 | 07 | DEM ≤ 30 m ve eğim ≤ 5° → 1, ≤ 60 m ve ≤ 8° → 0,5 |
| `enkaz_bina_yogunluk` | 10 m | 0 … 1 | 07 | Bina taban alanı oranı, %50 doluluk = 1 |
| `dere_yakinlik` | 10 m | 0 … 1 | 07 | 20 m içinde 1, 100 m'de 0 |
| `risk_deprem` | 10 m | 0 … 0,80 | 07 | 0,35 zemin + 0,45 enkaz + 0,20 eğim |
| `risk_sel` | 10 m | 0 … 1 | 07 | 0,5 TWI + 0,5 dere |
| `risk_heyelan` | 30 m | 0 … 1 | 13 | 3×3 komşuluktaki en dik eğim: 10° → 0, 30° → 1 |

### 7.3 Sonuç katmanları (`islenmis\sonuclar\`)

| Katman | Geometri | Adet | Üreten | İçerik |
|---|---|---|---|---|
| `bina_erisim` | Nokta | 31.610 | 08 | Her Bayraklı binası: nüfus + 6 senaryonun süreleri (yaya normal/güvenli/kapanma, araç normal/afet/kapanma) ve riskleri |
| `izokron_yaya_toplanma_normal` / `_kapanma` | Poligon | | 08 | 0–5 / 5–10 / 10–15 / 15+ dk / **Ulaşılamıyor** (50 m ızgara, sadece yerleşik alan) |
| `izokron_arac_hastane_normal` / `_deprem` / `_kapanma` | Poligon | | 08 | Aynı sınıflar, araçla hastaneye |
| `ornek_rotalar` | Çizgi | 18 | 08 | Riskli mahallelerden en kısa / en güvenli / kapanma rotaları |
| `rota_baslangic` | Nokta | 6 | 08 | Örnek rotaların başlangıç binaları |
| `toplanma_risk` | Nokta | 248 | 08 | Toplanma alanlarının kendi konum riski, `guvenli` (risk < 0,7) |
| `gecmis_2020` | Nokta | 9 | 14 | 2020 yıkılan / ağır hasarlı binalar (adres, durum, can kaybı, model riski) |
| `mahalle_ozet.csv` | Tablo | 25 | 08 | Mahalle bazında ortalama süreler, risk, 10 dk dışı yüzdeler (Excel'de açılır) |

---

## 8. İş akışı: hangi betik neyi üretir

```
 HAM VERİ                       İŞLEME                                   ANALİZ                   ÇIKTI
 ─────────                      ──────                                   ──────                   ─────
 Copernicus DEM ──► 01 ──► dem, eğim, rölyef ──┬──► 06 (GRASS) ──► twi, akış
 WorldPop ───────► 01 ──► nüfus rasterı        │
 OSM ────────────► 02 ──► mahalle, akarsu, bina│
 TÜİK tablo ─────► 03 ──► mahalle nüfusu       │
 OSM hastane ────► 04 ──► acil düzeltme        │
 Yaya ağı ───────► 05 ──► 25 m parça + Tobler ─┤
                                               ▼
                                   07 ──► zemin, enkaz, dere, risk_deprem, risk_sel, ag_yaya_risk
                                               │
                                               ▼
                                   08 ──► graf + Dijkstra ──► bina_erisim, izokronlar, rotalar, mahalle_ozet
                                               │
                    13 ──► risk_heyelan, yesil_alanlar                         10 ──► QGIS katman ve renkler
                                               │                               11 ──► 5 baskı haritası (ciktilar)
                                               ▼
                                   09 ──► uygulama veri paketi (graf JSON, hedefler, risk PNG)
                                   12 ──► belediye nüfus paketi (nufus_arac.json) + doğrulama
                                   14 ──► 2020 depremi + yeşil alan analizi (analiz.json)
                                               │
                                               ▼
                          uygulama_verisi\app  ──►  baslat.bat (tarayıcı)  /  android_uygulama (APK)
```

**Çalıştırma sırası (baştan üretmek için):** 01 → 02 → 03 → 04 → 05 → 06 → 07 → 08 → **13** → 09 → 12 → 14 → (10, 11 QGIS için).

**Nasıl çalıştırılır?**
- **01–09, 12–14:** QGIS'in kendi Python'u. `"D:\D_SenaOz\Program File\QGIS 3.44.15\bin\o4w_env.bat"` ortamını açıp `python kodlar\XX.py`.
- **06:** GRASS içinde: `grass85.bat --tmp-project EPSG:32635 --exec python 06_grass_twi.py`.
- **10:** QGIS içinde. Plugins → Python Console → Show Editor → Open Script → Run.
- **11:** QGIS dışında `python-qgis-ltr.bat 11_baski_haritalari.py`.

---

## 9. Betikler tek tek (01–14)

Her betik için: **amaç → girdi → çıktı → yöntem → QGIS arayüzündeki karşılığı**. Bu sonuncusu, hoca "bunu QGIS'te nasıl yapardın" derse cevabın.

### 01_dem_egim.bat: yükseklik, eğim, rölyef, WorldPop
- **Girdi:** Copernicus GLO-30 karosu (N38 E027), WorldPop 2025.
- **Yöntem:**
  - `gdalwarp -t_srs EPSG:32635 -tr 30 30 -r bilinear -te …`: derece → metre, 30 m, çalışma kapsamına kırp. Bilinear, çünkü yükseklik sürekli bir değer.
  - `gdaldem slope` ile eğim, `gdaldem hillshade -multidirectional` ile gölgeli rölyef.
  - WorldPop `-r sum`: nüfus bir **sayım** verisi. Hücreler birleşince toplamı korumak için ortalama değil toplam alınır.
- **QGIS karşılığı:** Raster → Projections → Warp; Raster → Analysis → Slope / Hillshade.

### 02_osm_mahalle_akarsu_bina.py: OSM'den GeoPackage'a
- **Girdi:** `ham_veri\osm\*.osm`.
- **Yöntem:** `gdal.VectorTranslate` + SQL. Sadece `waterway` olan çizgiler ve `building` olan poligonlar alınır. `building:levels` → `kat` olur. EPSG:32635'e dönüştürülür.
- **Çıktı:** `akarsular.gpkg` (225), `binalar.gpkg` (88.200).
- **QGIS karşılığı:** Katmanı sürükle → Export → Save Features As (CRS seç, filtre ile).

### 03_mahalle_nufus_eslestir.py: mahallelere ilçe ve nüfus
- **Girdi:** `mahalleler.gpkg`, TÜİK 2024 mahalle nüfusları (24 mahalle, toplam **299.859**).
- **Yöntem:**
  1. Mahallenin **point on surface** noktası ilçe sınırı içindeyse `ilce = "Bayraklı"`, değilse "komşu" olarak işaretlenir. Centroid değil, çünkü centroid hilal biçimli poligonun dışına düşebilir.
  2. İsimler **normalleştirilir** (boşluk, nokta, "Mahallesi" atılır, büyük harf) ve eşleştirilir.
  3. `alan_km2` ve `yogunluk` = nüfus / alan hesaplanır.
- **QGIS karşılığı:** Join Attributes by Field Value + Field Calculator (`$area / 1e6`).

### 04_hastane_acil_duzelt.py: acil servis doğrulaması
- OSM'de `emergency=yes` etiketi eksik ya da yanlış olan hastaneler elle düzeltildi:
  - **Acil var (1):** Şehir Hastanesi, Alsancak Nevvar Devlet, Çocuk Hastanesi Acil.
  - **Acil yok (0):** Kaşkaloğlu Göz (branş hastanesi), Yedigün Tıp Merkezi (poliklinik).
- **Sonuç:** 11 acil hastane. Gazi Hastanesi'nin acil servisi doğrulanmadı.
- **QGIS karşılığı:** Öznitelik tablosunda düzenleme modu → hücreyi değiştir → kaydet.

### 05_yaya_agi_egim_tobler.py: yokuşu hesaba katan yürüme süresi
- **Girdi:** `ag_yaya.gpkg`, `dem_30m.tif`.
- **Yöntem:**
  1. DEM'i **3×3 ortalamayla yumuşat**. Sebep: DSM'deki bina ve ağaç gürültüsü sahte eğim üretir.
  2. Yolları **25 m'lik parçalara** böl. Uzun bir yolun tek bir eğimi olmaz.
  3. Her parçanın iki ucundan **bilinear** yükseklik oku → eğim s = Δz / L. %60'tan dik değerler ölçüm hatası sayılıp kırpılır.
  4. **Tobler:** v = 6·e^(−3,5·|s+0,05|). İleri yön s, geri yön −s → **iki ayrı süre** (anizotropik).
  5. Merdivenlerde hız en fazla 3 km/sa. Köprü ve tünellerde eğim yolun iki ucundan hesaplanır, çünkü DEM köprünün altındaki vadiyi görür.
- **Çıktı:** `ag_yaya_parca.gpkg` (92.792 parça). Ağın %71,5'i %5'ten az eğimli.
- **QGIS karşılığı:** Split Lines by Maximum Length → Drape (DEM'den Z) → Field Calculator ile Tobler formülü.

### 06_grass_twi.py: su birikimi
- GRASS **r.watershed**: akış yönü + **akış birikimi** + **TCI (= TWI)**.
- TWI = ln(a / tanβ). a = yukarıdan gelen alan, β = eğim. Düz ve çok su toplayan yerler yüksek çıkar.
- **QGIS karşılığı:** Processing → GRASS → r.watershed (ya da SAGA "Topographic Wetness Index").

### 07_tehlike_ve_risk.py: risk yüzeyleri ve riskin yollara aktarılması
- **Bütün bileşenler 10 m ızgarada, 0–1 aralığına normalleştirilir:**

| Bileşen | Hesap | Gerekçe |
|---|---|---|
| **Zemin (alüvyon vekili)** | 90 m'lik ortalama eğimle: DEM ≤ 30 m ve eğim ≤ 5° → 1; ≤ 60 m ve ≤ 8° → 0,5; diğer → 0 | MTA zemin haritası yok. Kıyıdaki alçak düzlükler alüvyondur |
| **Enkaz** | Binalar 2 m'de rasterleştirilir → 10 m'de doluluk oranı → 50 m ortalama; %50 doluluk = 1 | Yoğun yapılaşma = sokağa enkaz düşme olasılığı |
| **Dik yamaç** | (eğim − 10) / 15 → 10° = 0, 25° = 1 | Deprem sırasında kayma ve düşme |
| **TWI** | (TWI − 6) / 8 → 6 = 0, 14 = 1 | Su birikimi |
| **Dere** | 1 − (mesafe − 20) / 80 → 20 m = 1, 100 m = 0 | Dere taşkını |

- **Ağırlıklı çakıştırma:**
  - `risk_deprem = 0,35·zemin + 0,45·enkaz + 0,20·eğim`
  - `risk_sel = 0,50·TWI + 0,50·dere`
  - Deniz (DEM ≤ 0,5 m) = −1 (nodata).
- **Yollara aktarma:** her 25 m'lik parçanın **başından, ortasından ve sonundan** okunan en büyük değer alınır. Bu ihtiyatlı bir yaklaşım: zincirin en zayıf halkası.
  - Köprü +0,3 (deprem), tünel +0,2 (deprem) ve +0,3 (sel).
  - Risk ağırlıklı süre: `dep_ileri_dk = süre × (1 + 3 × risk)`.
- **QGIS karşılığı:** Raster Calculator, Rasterize, Proximity, Zonal/Sample Raster Values.

### 08_rota_ve_erisim.py: ana ağ analizi (projenin kalbi)
1. **Dasimetrik nüfus:** her mahallenin nüfusu, binaların taban alanı oranında binalara dağıtılır. Toplam 299.859, kayıp yok.
2. **Graf kurma** (`Graf` sınıfı):
   - Her köşe bir düğüm, ardışık iki köşe bir kenar. Ortak köşeler kavşakları kendiliğinden bağlar.
   - Aynı iki düğüm arasında birden fazla kenar varsa en hızlısı tutulur. Sadece **en büyük bağlı bileşen** kullanılır, kopuk adacıklar atılır.
3. **Yaya grafı:** her kenarın ileri ve geri süresi ayrı (Tobler).
4. **Araç grafı:** `highway` türüne göre hız tablosu (motorway 90 … residential 25 … service 15 km/sa), `maxspeed` varsa daha düşük olanı.
   - `oneway=yes` ya da döner kavşak → tek yön, `oneway=-1` → ters yön.
   - Risk = deprem rasterı + köprü 0,3.
5. **Çok kaynaklı Dijkstra (ters graf):** hedeflerden geriye bir kez arama yapılır → her düğümün en yakın hedefe maliyeti bulunur.
   - Maliyet ile birlikte seçilen yol boyunca **gerçek süre**, **risk × uzunluk** ve **uzunluk** da biriktirilir. Rota "güvenli" maliyetle seçilir ama 10 dk ölçütü gerçek süreyle değerlendirilir.
6. **Senaryolar:**
   - **Normal:** maliyet = süre.
   - **Güvenli:** maliyet = süre × (1 + 3 × risk). Yumuşak kısıt.
   - **Kapanma:** risk ≥ 0,8 olan yollar tamamen kapalı (sert kısıt) + güvenli maliyet. Riski ≥ 0,7 olan toplanma alanları da kullanılmaz.
7. **Binalara atama:** her bina en yakın düğüme bağlanır (yaya 200 m, araç 300 m içinde). Yola kadar 5 km/sa yürüme süresi eklenir.
8. **İzokronlar:** 50 m ızgara, sadece **yerleşik alan** (bina olan hücre + 1 hücre). Boş dağlar boyanmasın diye. Ağa bağlı ama hedefe yolu olmayan hücre = **Ulaşılamıyor**.
9. **Duyarlılık:** K = 0, 1, 3, 5 için ortalama süre ve maruz kalınan risk.
10. **Örnek rotalar:** riskli mahallelerde, kapanma senaryosunda süresi en çok uzayan binadan.
11. **Çıktı:** `bina_erisim`, 5 izokron, `ornek_rotalar`, `rota_baslangic`, `toplanma_risk`, `mahalle_ozet.csv`.
- **QGIS karşılığı:** Network Analysis → Service Area / Shortest Path (Point to Layer). QNEAT3 eklentisi izokron üretir. Biz binlerce bina için tek seferde ve özel maliyetle hesap yapmak için kodu seçtik.

### 09_uygulama_verisi.py: mobil uygulama için veri paketi
- **Kapsam:** ilçe sınırı + 1 km.
- **`graf_yaya.json`:** 78.107 düğüm (enlem, boylam), 83.729 kenar `[a, b, ileri_dk, geri_dk, risk, uzunluk]` (4,8 MB).
- **`graf_arac.json`:** 31.546 düğüm, 36.296 kenar `[a, b, süre, deprem_riski, uzunluk, yön, sel_riski, heyelan_riski]`.
- **`hedefler.json`:** 175 toplanma alanı (Türkçe düzgün adlar, risk, güvenli mi) + **7 acil hastane**. Ağ kapsamı dışındaki hastaneler alınmaz, yoksa sınırda "hayalet hastane" oluşuyordu.
- **`mahalleler.json`:** sadeleştirilmiş mahalle sınırları.
- **`risk_deprem.png`:** Web Mercator'a çevrilmiş, renklendirilmiş, yarı saydam risk katmanı ve `.json` sınırı.
- `tr_baslik()`: Python'un `title()` fonksiyonu Türkçe İ/ı harflerini bozduğu için özel başlık fonksiyonu yazıldı.

### 10_qgis_katmanlar_ve_renkler.py: QGIS'te katman ve semboloji
- QGIS Python Console'da çalışır.
  - Geçici katmanları kaldırır, eksik katmanları ekler.
  - Grupları kurar (Hedefler / Ağ ve Risk / Temel Katmanlar / Rasterlar / Sonuçlar), her katmana renk verir.
  - Mahalle etiketlerini sadece Bayraklı için gösterir.
- Dosyalara dokunmaz, sadece projenin görünümünü değiştirir. Sonra **Ctrl+S**.

### 11_baski_haritalari.py: 5 baskı haritası
- Ayrı bir proje (`bayrakli_haritalar.qgz`) kurar. Her harita A4 yatay: harita penceresi, başlık, alt başlık (bulgu cümlesi), lejant, ölçek çubuğu, kuzey oku, kaynak.
- **Çıktılar:** `ciktilar\01…05` PNG (200 dpi) + PDF.
  1. Çalışma alanı ve eğim
  2. Deprem riski
  3. Yaya toplanma erişimi (normal | kapanma, yan yana)
  4. Hastane erişimi (normal | kapanma)
  5. Örnek rotalar

### 12_belediye_verisi.py: belediye ekranı için nüfus paketi
- Bina nüfusunu uygulamanın araç ağı düğümlerine bağlar (`nufus_arac.json`: 9.288 kayıt `[düğüm, mahalle, nüfus, yola_yürüme_dk]`).
- Aynı hesabı uygulamanın ağında Python ile yapıp 08 ile **karşılaştırır**: normal %99,6 ↔ %99,6, kapanma %95,8 ↔ %95,6.

### 13_heyelan_ve_yesil_alan.py
- **Heyelan vekili:** 3×3 komşuluktaki en büyük eğim (yarma ve yamaç etkisi) → (eğim − 10) / 20. Alanın %11,3'ü ≥ 0,8.
- **Yeşil alanlar:** Overpass'tan park, bahçe, oyun alanı ve rekreasyon alanı (200 m² altı atılır) → 326 alan. Sunucu meşgulse yedek sunucular denenir. Ham veri `ham_veri`'ye kaydedilir.

### 14_gecmis_2020_ve_analiz.py: geçmiş deprem ve yeşil alan analizi
- **2020 binaları:** BTÜ raporundaki adresler (mahalle + sokak + kapı no). OSM'de kapı numarası olmadığı için sokağın o mahalledeki kısmının ortasına yerleştirilir (`konum_dogrulugu = sokak`).
- **Doğrulama:**
  - Hasarlı binalardaki model riski ilçe ortalamasıyla karşılaştırılır.
  - İvmeölçer istasyonlarında zemin vekiline bakılır.
- **Yeşil alan:** her binadan en yakın yeşil alana kuş uçuşu uzaklık (STRtree), mahalle bazında 300 m içindeki nüfus yüzdesi.
- **Çıktı:** `gecmis_2020.gpkg`, `analiz.json`.

---

## 10. Risk modeli: formüller ve gerekçeleri

```
risk_deprem = 0,35 × zemin + 0,45 × enkaz + 0,20 × dik_yamaç          (yolda: + köprü 0,3, + tünel 0,2)
risk_sel    = 0,50 × TWI   + 0,50 × dere_yakınlığı                    (yolda: + tünel 0,3)
risk_heyelan= (3×3 en büyük eğim − 10°) / 20°
```

**Ağırlıklar neden böyle?**
- **Enkaz 0,45 (en yüksek):** deprem sonrası yolu kapatan doğrudan etken binalardan düşen enkazdır. Bayraklı'nın sorunu yoğun ve yüksek yapılaşma.
- **Zemin 0,35:** 2020'de yıkımı belirleyen alüvyon büyütmesi.
- **Eğim 0,20:** daha düşük, çünkü Bayraklı'da depremde yıkım dik yamaçta değil düzlükte oldu.

Bunlar **uzman varsayımı**. AHP gibi bir yöntemle türetilmediler. Bu yüzden duyarlılık analizi yapıldı (§12.5) ve raporda sınırlılık olarak yazılmalı.

**Eşikler:**
- **Yol kapanması:** risk ≥ **0,8**.
  - Formülün düz alanda (eğim 0) ulaşabileceği en büyük değer tam 0,80'dir. Yani "kapalı yol" = **alüvyon zemin + en yoğun yapılaşma**.
  - Kapanan araç yolu parçalarının 1.502/1.510'u tam bu değerde. Eşik çok hassas, bkz. §19.
- **Güvenli toplanma alanı:** risk < **0,7**.
- **Ceza katsayısı K = 3:** risk 1 olan yol 4 kat "pahalı" sayılır.

---

## 11. Ağ analizi: graf, Dijkstra, senaryolar

```
Senaryo        Maliyet                          Kısıt                          Yorum
────────────   ──────────────────────────────   ────────────────────────────   ─────────────────────────────
Normal         süre                             yok                            Klasik "en kısa (hızlı) yol"
Güvenli        süre × (1 + 3 × risk)            yok (yumuşak)                  Riskli yoldan kaçınır, gerekirse kullanır
Kapanma        süre × (1 + 3 × risk)            risk ≥ 0,8 yollar KAPALI       Enkazla kapanmış yollar
                                                riskli toplanma alanı kapalı
```

**Neden "çok kaynaklı ve ters" Dijkstra?** 31.610 binanın her biri için ayrı ayrı Dijkstra çalıştırmak çok yavaş olurdu. Bunun yerine bütün hedeflerden (hastaneler) aynı anda **geriye** doğru tek bir arama yapılır. Her düğüm, kendisine en yakın hedefin maliyetini tek seferde öğrenir. Tek yönlü yollarda doğru sonuç için arama **ters çevrilmiş** graf üzerinde yapılır: gerçekte bina → hastane yönünde gidiliyor.

**Uygulamada:** aynı algoritma JavaScript'te (`rota.js`) yazıldı ve ikili yığın (min-heap) ile çalışıyor. Telefonda bir rota 1–4 ms, bütün ilçenin erişim hesabı 12–31 ms sürüyor.

---

## 12. Bulgular (bütün sayılar)

### 12.1 Erişim (Bayraklı nüfusu 299.859, bina bazlı)

| Senaryo | 10 dk içinde | Ulaşamayan |
|---|---|---|
| Yaya → toplanma, normal | **%96,5** | %0 |
| Yaya → toplanma, güvenli | **%96,0** | %0 |
| Yaya → toplanma, yol kapanması | **%85,6** | **%9,7** |
| Araç → acil hastane, normal | **%99,6** | %0 |
| Araç → acil hastane, yol kapanması | **%95,8** | %3,5 |

### 12.2 Rota riski (yaya, nüfus ağırlıklı ortalama)

| | En kısa | En güvenli | Kapanma |
|---|---|---|---|
| Ortalama maruz kalınan risk | 0,452 | 0,433 | 0,365 |

**Yorum (önemli bulgu):**
- Yumuşak cezada (güvenli rota) en kısa yol ile en güvenli yol **çoğunlukla aynı**. Sebep: Bayraklı'da toplanma alanları çok sık, kaçınacak uzun bir alternatif yok.
- Tezi asıl gösteren **yol kapanması senaryosu**: yayaların %9,7'si toplanma alanına hiç ulaşamıyor.
- Yine de tez doğru: örneğin R. Şevket İnce'de güvenli rota 8 dk ve risk 0,31, en kısa rota 7 dk ama risk 0,41. Yani **1 dk daha uzun ama belirgin biçimde daha güvenli**.

### 12.3 En riskli ve en çok etkilenen mahalleler

| Mahalle | Ortalama deprem riski (yol ağı) | Kapanmada toplanmaya ulaşamayan | Kapanmada hastaneye 10 dk dışı |
|---|---|---|---|
| Çay | **0,73** | | |
| Tepekule | 0,62 | **%49** | **%28** |
| Adalet | 0,53 | %37 | %15 |
| Mansuroğlu | 0,51 | | |

Bu mahalleler 2020'de hasarın yoğunlaştığı alüvyon kıyı şeridiyle örtüşüyor.

### 12.4 Afet türüne göre (uygulamadaki belediye ekranı, araç → acil hastane)

| Afet | Bugün | Afet sonrası | Dışarıda kalan | Kapanan yol |
|---|---|---|---|---|
| Deprem | %99,6 | %95,6 | ≈13.300 kişi | 486 kesim |
| Sel | %99,6 | %96,3 | ≈11.200 kişi | 278 kesim |
| Heyelan | %99,6 | %99,1 | ≈2.600 kişi | 56 kesim |

### 12.5 Duyarlılık
K = 0, 1, 3, 5 denendi. Ortalama süre ve risk az değişiyor. Sonuç (en kısa ≈ en güvenli, asıl etki kapanmada) K'ya duyarlı değil.

### 12.6 Belediye planı (deprem, otomatik öneriyle)

| Adım | Müdahale | Geri kazanılan kişi | Farkın kapanan kısmı |
|---|---|---|---|
| 1 | Yol kesimi güçlendirme (≈3 km) | 3.031 | %25 |
| 2 | Yamanlar 3 No'lu Toplanma Alanı'na geçici sağlık noktası | 2.036 | %41 |
| 3 | İkinci yol kesimi (≈1,1 km) | 959 | **%49** |

### 12.7 Yeşil alan (bugün)
- Nüfusun **%69,7**'si 300 m içinde bir yeşil alana sahip. En yakın yeşil alana ortalama uzaklık **228 m**.
- Kişi başı yeşil alan **7,4 m²**. Sık kullanılan ölçüt ≥ 9 m², yani altında.

### 12.8 Topoğrafya
- Yaya ağının %71,5'i %5'ten az eğimli.
- İlçe alanının yaklaşık %45'i 10°'den dik.

---

## 13. Doğrulama

1. **İvmeölçer istasyonları (gerçek ölçüm):**

   | İstasyon | Zemin vekilimiz | 2020 PGA (K-G) |
   |---|---|---|
   | Bayraklı-1 (38.4584, 27.1671) | **1,00** (alüvyon) | **106 gal** |
   | Bayraklı-2 (38.4762, 27.1581) | **0,00** (kaya) | **39 gal** |

   Vekil, ivmenin 2,7 kat büyük olduğu yeri doğru biçimde alüvyon olarak işaretliyor.

2. **2020 hasarlı binaları (9 bina, BTÜ raporu):**
   - Hepsi modelin en riskli mahallelerinde: Mansuroğlu, Manavkuyu, Adalet.
   - Ortalama model riski 0,53, ilçe ortalaması 0,47.
   - **Bina ölçeğinde** model yıkımı tek başına açıklamıyor: yapı kalitesi (beton, etriye) modelde yok. Bu dürüstçe yazılmalı.
3. **Uygulama = Python:** JavaScript rota motoru Python sonuçlarıyla aynı.
   - Çay, kapanma: **14,9 dk ve 924 m**, iki tarafta da aynı.
   - Belediye ekranı: %99,6 / %95,6 ↔ 08: %99,6 / %95,8. Fark, uygulama ağının ilçe + 1 km ile kırpılmasından geliyor.
4. **Nüfus:** dağıtılan toplam = TÜİK toplamı (299.859).

---

## 14. Mobil uygulama: mimari, arka yüz, ön yüz

### 14.1 Genel mimari
```
┌──────────────────────── TELEFON (internet gerekmez) ────────────────────────┐
│  Android kabuğu (MainActivity.java)  ─── WebView ───►  web uygulaması        │
│                                                       ┌───────────────────┐ │
│  ÖN YÜZ (arayüz)                                      │ index.html  sayfa │ │
│   index.html · stil.css · uygulama.js · grafik.js     │ stil.css    görünüm│ │
│                                                       │ uygulama.js akış  │ │
│  ARKA YÜZ (hesap motoru, telefonda çalışır)           │ grafik.js  grafik │ │
│   rota.js  : graf, Dijkstra, erişim, kapalı kesimler  ├───────────────────┤ │
│   plan.js  : belediye planı, öneriler, ölçümler       │ rota.js    motor  │ │
│                                                       │ plan.js    plan   │ │
│  VERİ (CBS analizinden üretilmiş paket)               ├───────────────────┤ │
│   data\*.json, risk_deprem.png                        │ data\  graf,hedef │ │
│                                                       └───────────────────┘ │
│  Çevrimdışı: sw.js (tarayıcıda)  /  APK içi assets (Android'de)              │
│  Kullanıcı ve olay kayıtları: localStorage (cihazda) → ileride Firebase      │
└──────────────────────────────────────────────────────────────────────────────┘
       İnternet sadece: OpenStreetMap harita altlığı (yoksa harita gri, rota yine çalışır)
```
**Neden sunucu yok?** Afet anında internet ve elektrik kesilebilir. Bu yüzden bütün hesap telefonda yapılıyor. Klasik anlamda bir "backend" (sunucu) yok. Arka yüz, telefonda çalışan hesap motoru (`rota.js` ve `plan.js`) ile CBS'den üretilmiş veri paketinden oluşuyor. Firebase eklenince **sadece** kullanıcı girişi ve paylaşılan olay ve plan kayıtları sunucuya gidecek.

### 14.2 Dosyalar (`uygulama_verisi\app\`)

| Dosya | Katman | Görevi |
|---|---|---|
| `index.html` | Ön yüz | Ekranlar: Giriş, Bölge seçimi, Harita, 4 sekme (Rota, Plan, Analiz, Olaylar), alt menü |
| `stil.css` | Ön yüz | Kurumsal yeşil tema, açık/koyu mod, telefon düzeni, grafik stilleri. Grafik renkleri renk körlüğüne uygun doğrulanmış palet (mavi / turuncu / turkuaz) |
| `uygulama.js` | Ön yüz | Bütün akış: giriş ve rol, bölge, sayfa geçişi, harita katmanları, vatandaş rotası, belediye planı, analiz grafikleri, olay kayıtları |
| `grafik.js` | Ön yüz | Kütüphanesiz yatay çubuk grafikleri (internetsiz). Değerler çubuğun yanında, lejant, üzerine gelince ayrıntı |
| `rota.js` | Arka yüz | `grafHazirla` (JSON → CSR dizileri), `enYakinDugum`, `rotaBul` (tek kaynaklı Dijkstra, ilk hedefte durur), `erisimSuresi` (çok kaynaklı ters Dijkstra), `kapaliKesimler` (birleşim-bul ile kapalı yol kesimleri), `Yigin` (min-heap) |
| `plan.js` | Arka yüz | `Plan` sınıfı: X/Y/Z hesabı, süre dağılımı, kayıp nüfus, `yolEkle`/`noktaEkle`/`cikar`, `noktaOner` (en iyi sağlık noktası), `yolOner` (en iyi güçlendirilecek kesim) |
| `sw.js` | Altyapı | Service worker: ilk açılışta bütün dosyaları önbelleğe alır, sonra internetsiz açılır |
| `manifest.webmanifest` | Altyapı | Ana ekrana eklenebilir uygulama bilgisi (ad, ikon, renk) |
| `lib\leaflet.*` | Altyapı | Harita kütüphanesi (Leaflet 1.9.4), yerel kopya |
| `data\graf_yaya.json` | Veri | Yaya grafı (78.107 düğüm) |
| `data\graf_arac.json` | Veri | Araç grafı (31.546 düğüm) + 3 afet riski |
| `data\hedefler.json` | Veri | 175 toplanma alanı + 7 acil hastane |
| `data\nufus_arac.json` | Veri | Düğüm başına nüfus (belediye hesabı) |
| `data\analiz.json` | Veri | 2020 depremi, istasyonlar, mahalle yeşil alan ve risk özetleri |
| `data\mahalleler.json` | Veri | Mahalle sınırları |
| `data\risk_deprem.png/.json` | Veri | Haritadaki risk katmanı ve sınırı |

### 14.3 Ekranlar ve ne yaptıkları

1. **Giriş:**
   - Kullanıcı adı, şifre, **rol** (Vatandaş / Belediye yetkilisi).
   - Şimdilik demo: bilgiler cihazda tutulur. Firebase sonra bağlanacak.
2. **Bölge seçimi:**
   - 81 il ve İzmir'in 30 ilçesi listelenir. Şimdilik sadece **İzmir / Bayraklı** aktif, diğerleri "(yakında)".
   - Aynı betiklerle başka ilçe eklenebilir.
3. **🧭 Rota (vatandaş):**
   - Mod: 🚶 toplanma alanı / 🚑 acil sağlık.
   - Senaryo: Normal / Deprem: güvenli / Yol kapalı.
   - Konum: GPS ya da haritaya dokunarak.
   - **Yeşil** (kapanmada mor) çizgi önerilen rota, **gri kesikli** çizgi en kısa rota.
   - Kart: süre, mesafe, yol riski, "1 dk daha uzun ama daha güvenli" gibi bir karşılaştırma.
   - Yol yoksa: "açık alanda kalın, 112".
4. **🏛 Plan (belediye, sadece belediye rolü):**
   - **Afet türü:** Deprem / Sel / Heyelan / Kayıtlı olay.
   - **Göstergeler:** Bugün %X / Afet sonrası %Y / Plan ile %Z, "farkın %…'i kapandı" çubuğu.
   - **Harita:** kırmızı = kapanan yollar, mor nokta = 10 dk dışında kalan nüfus, yeşil = güçlendirilen yol, ⛑ = geçici sağlık noktası.
   - **Araçlar:**
     - 🛠 **Yol güçlendir:** kırmızı yola dokun, o kesim açık sayılır.
     - ⛑ **Sağlık noktası:** dokunulan yere sahra hastanesi ya da ambulans noktası kurulur.
     - ✨ **Öneri al:** bütün adayları deneyip farkı en çok kapatanı ekler.
     - ↺ **Sıfırla.**
   - **Haritaya dokununca:** o noktadan hastaneye normal yol (gri kesikli) ve **afet sonrası alternatif yol** (mor) süreleriyle gösterilir.
   - **Plan maddeleri:** her müdahalenin kaç kişi kazandırdığı listelenir, ✕ ile kaldırılır.
5. **📊 Analiz:**
   - Üç afet türünde **bugün → afet sonrası → plan ile (gelecek)** 10 dk dışında kalan nüfus.
   - Erişim süresi dağılımı (0–5, 5–10, 10–15, 15–20, 20+ dk, ulaşılamıyor).
   - En çok etkilenen mahalleler.
   - **Geçmiş: 2020 depremi** (yıkılan ve ağır hasarlı binalar, can kaybı, mahalle tablosu, PGA grafiği).
   - **Yeşil alan erişimi** (%300 m, ortalama uzaklık, kişi başı m², en kötü mahalleler).
6. **📝 Olaylar:**
   - 2020 depremi bina listesi (kaynaklı) ve haritada 🏚 ve istasyon noktaları.
   - Belediye **yeni olay kaydı** girer: 🚧 yol kapandı / 🏚 bina hasarlı / ⛰ heyelan / 🌊 su baskını, konum haritadan seçilir.
   - "Yol kapandı" kayıtları Plan'daki **Kayıtlı olay** senaryosunda kapalı yol sayılır (40 m içindeki yol parçaları). Böylece **geçmişte kapanan yollar ve alternatifleri** analiz edilir.

### 14.4 Uygulamayı bilgisayarda açmak (tarayıcı)
`uygulama_verisi\baslat.bat` dosyasına çift tıkla → `http://localhost:8000`.

Sunum kısayolları:
- `http://localhost:8000/#konum=38.46843,27.17941&mod=toplanma&sen=kapanma` → Çay'dan kapanma rotası.
- `http://localhost:8000/#demo=belediye&sayfa=plan&tehlike=deprem` → doğrudan belediye planı.

---

## 15. Android Studio projesi

```
android_uygulama\
├── settings.gradle.kts         proje adı, depolar (google, mavenCentral)
├── build.gradle.kts            Android Gradle Plugin 9.2.1
├── gradle.properties           bellek ayarı, AndroidX
├── gradlew / gradlew.bat       Gradle sarmalayıcı (Gradle 9.8.2; Android Studio'nun Java 25'i ile uyumlu)
├── local.properties            Android SDK yolu (bilgisayara özel)
└── app\
    ├── build.gradle.kts        uygulama ayarları: paket tr.bayrakli.guvenlirota, minSdk 24, targetSdk 36
    │                           ÖNEMLİ: assets = ../../uygulama_verisi  → web uygulaması APK'ya doğrudan paketlenir
    └── src\main\
        ├── AndroidManifest.xml İzinler: INTERNET (harita altlığı), ACCESS_FINE/COARSE_LOCATION (GPS)
        ├── java\tr\bayrakli\guvenlirota\MainActivity.java
        └── res\  values\strings.xml (uygulama adı "Afet Erişim"), mipmap\ic_launcher.png (ikon)
```

**MainActivity.java ne yapıyor?**
1. Bir `WebView` oluşturur, JavaScript ve yerel depolamayı açar.
2. **WebViewAssetLoader:** APK içindeki dosyaları `https://appassets.androidplatform.net/assets/app/index.html` adresinden sunar.
   - "https" olduğu için tarayıcı **GPS'e izin verir** ve `fetch()` ile JSON okunabilir. `file://` ile bu ikisi çalışmazdı.
3. **Konum izni:** sayfa GPS isteyince Android'in çalışma zamanı izin penceresi açılır.
4. **Kenar boşlukları:** Android 15+ uygulamayı tam ekrana yayar, durum çubuğu ve alt çubuk için boşluk bırakılır.
5. Dış bağlantılar (OSM atıf linki gibi) telefonun tarayıcısında açılır.
6. **Hata ayıklama:** debug sürümünde JavaScript mesajları Logcat'e düşer ("GuvenliRota" etiketi). Chrome'da `chrome://inspect` ile sayfa incelenebilir.
7. **Emülatörde yazılım çizimi:** bu bilgisayarda emülatörün ekran kartı web içeriğini çizemiyordu (siyah ekran). Emülatör algılanınca WebView yazılımla çiziliyor. Gerçek telefonda donanım çizimi kalıyor.

**Neden native (Kotlin) değil de WebView?** Aynı kod hem tarayıcıda (PWA) hem Android'de çalışıyor. Analiz motoru tek yerde (`rota.js`, `plan.js`) ve Python sonuçlarıyla doğrulanmış. İleride iOS için de aynı kod kullanılabilir.

---

## 16. Sunum: QGIS'te ve Android'de adım adım

### 16.1 QGIS'te gösterim (yaklaşık 8–10 dk)
**Hazırlık:** `bayrakli.qgz`'yi aç. Katmanlar renksizse Plugins → Python Console → Show Editor → Open Script → `kodlar\10_qgis_katmanlar_ve_renkler.py` → Run → **Ctrl+S**.

Katmanları sırayla aç ve kapat:

| # | Göster | Ne söyle |
|---|---|---|
| 1 | `ilce_siniri`, `mahalleler` (yoğunluk) | "Bayraklı: 24 mahalle, 299.859 kişi (TÜİK 2024). EPSG:32635, metre bazlı UTM." |
| 2 | `golgeli_rolyef`, `egim_derece` | "Copernicus 30 m DEM'den eğim. Alanın yaklaşık %45'i 10°'den dik. Düz kıyı ile dik yamaç bir arada." |
| 3 | `binalar` | "88.200 OSM binası. Enkaz yoğunluğu ve nüfus dağıtımı için kullandım." |
| 4 | `ag_yaya_parca` (`egim_yuzde`) | "Yolları 25 m'ye böldüm, her parçaya DEM'den eğim verdim. Tobler fonksiyonuyla yokuş yukarı ve aşağı ayrı süreler." |
| 5 | `zemin_aluvyon_vekil`, `enkaz_bina_yogunluk` | "MTA haritası olmadığı için alüvyonu alçak ve düz alan olarak vekille gösterdim. İvmeölçerle doğruladım: 106 gal ↔ 39 gal." |
| 6 | `risk_deprem` | "Ağırlıklı çakıştırma: 0,35 zemin + 0,45 enkaz + 0,20 eğim. Kıyı şeridi en riskli." |
| 7 | `ag_yaya_risk` (`risk_deprem`) | "Raster riski vektör yollara aktardım. Bu raster ile vektörün birleştiği yer." |
| 8 | `toplanma_alanlari`, `hastaneler` | "124 toplanma alanı (İzmir BB), 11 acil hastane (OSM + elle doğrulama)." |
| 9 | `izokron_yaya_toplanma_normal` → `_kapanma` | "Normalde %96,5 10 dakikada ulaşıyor. Riskli yollar kapanınca %85,6, %9,7 hiç ulaşamıyor (mor)." |
| 10 | `izokron_arac_hastane_normal` → `_kapanma` | "Hastaneye %99,6 → %95,8. En çok Tepekule ve Adalet etkileniyor." |
| 11 | `ornek_rotalar` | "En kısa yol en güvenli yol değil: kapanmada aynı binadan rota 5 dk'dan 15 dk'ya çıkıyor." |
| 12 | `gecmis_2020` (sürükle-bırak: `islenmis\sonuclar\gecmis_2020.gpkg`) | "2020'de yıkılan binalar modelin en riskli mahallelerinde." |
| 13 | Project → Layouts (`bayrakli_haritalar.qgz` açıkken) | 5 baskı haritası (`ciktilar\` PDF'leri de hazır) |

**Not:** 10 numaralı betik `risk_heyelan`, `yesil_alanlar` ve `gecmis_2020`'yi henüz otomatik eklemiyor. Bunları Browser panelinden sürükleyerek ekleyebilirsin.

### 16.2 Android'de gösterim (yaklaşık 5 dk)
1. **Android Studio** → File → Open → `bayrakli\android_uygulama`. Gradle senkronizasyonu bitsin (alttaki çubuk).
2. Üstteki cihaz kutusunda **Bayrakli_Telefon** → yeşil **▶ Run**. Emülatörü sunumdan önce açık tut, ilk açılış uzun sürer.
3. **Giriş:** isim yaz → **Belediye yetkilisi** → Giriş yap → Devam.
4. **Rota** sekmesi: haritada Çay mahallesine dokun → "Yol kapalı" → mor rota ve gri kesikli en kısa yol: "en kısa ≠ en güvenli".
5. **Plan** sekmesi: "Deprem: %99,6 → %95,6, 12.225 kişi dışarıda" → **✨ Öneri al** (2–3 kez) → %Z yükselir, plan listesi dolar. Sel ve Heyelan'a geç ve karşılaştır.
6. Haritada mor bir noktaya dokun → normal yol ve afet sonrası alternatif yol.
7. **Analiz:** bugün / afet sonrası / plan grafikleri → 2020 depremi kartı → yeşil alan.
8. **Olaylar:** 2020 listesi. Bir "Yol kapandı" kaydı ekle → Plan → **Kayıtlı olay** → o yolun etkisi.
9. "İnterneti kapatsam da çalışır" de. Emülatörde uçak modunu aç: rota yine hesaplanır.

**Emülatör açılmazsa:** C: diski dolu olabilir (sanal telefon yaklaşık 2 GB ister). Yedek plan: `baslat.bat` → tarayıcıda aynı uygulama. Chrome'da F12 → telefon görünümü.

---

## 17. Sınırlılıklar

1. **Ağırlıklar ve eşikler varsayım:** 0,35/0,45/0,20, kapanma 0,8, güvenli alan 0,7, K = 3. Duyarlılık analizi yapıldı ama ağırlıklar AHP ile türetilmedi.
2. **Zemin vekili:** MTA ya da mikrobölgeleme haritası yerine DEM'den türetildi. İki istasyonla doğrulandı. Daha fazla istasyon ya da Vs30 verisi gerekir.
3. **DEM bir DSM:** bina ve ağaç yüksekliği eğimi bozabilir. Yumuşatma yapıldı. FABDEM daha iyi olurdu.
4. **Bina kırılganlığı yok:** yapım yılı, kat, beton kalitesi modelde yok. 2020 doğrulamasında bina ölçeğinde zayıf kalmasının sebebi bu.
5. **Trafik ve kapasite yok:** araç hızları serbest akış. Toplanma alanı kapasitesi ve afet sonrası trafik sıkışıklığı modellenmedi.
6. **OSM eksikleri:** bazı yollarda `oneway` ya da `maxspeed` eksik. Hastane `emergency` etiketleri eksikti, elle düzeltildi (Gazi Hastanesi doğrulanmadı).
7. **Nüfus:** gece nüfusu (ikamet). Gündüz nüfusu (iş merkezi Bayraklı) farklıdır. 100. Yıl için TÜİK verisi yok.
8. **Kenar etkisi:** uygulama ağı ilçe + 1 km ile kırpıldı. Bu, kapanma oranında 0,2 puanlık bir farka yol açtı.
9. **Sel ve heyelan basit vekiller:** hidrolik model ya da MTA heyelan envanteri değil.
10. **2020 konumları sokak düzeyinde yaklaşık.**

---

## 18. Hocanın sorabileceği sorular ve cevapları

**S: Neden EPSG:32635?**
C: Bayraklı UTM 35. dilimde. Metre birimli, mesafe ve alan hesapları doğru olur. 4326 (derece) ile eğim ve uzaklık hesaplanamaz.

**S: Raster ve vektörü nasıl birleştirdin?**
C: Risk rasterlarını (10 m) yol parçalarının başından, ortasından ve sonundan örnekleyip en büyük değeri yola öznitelik olarak yazdım. Böylece raster analizi vektör ağ analizine girdi oldu.

**S: Ağırlıkları neye göre verdin?**
C: Literatür ve 2020 gözlemine dayanan uzman varsayımı: Bayraklı'da yıkımı alüvyon zemin ve yoğun yapılaşma belirledi. Varsayım olduğu için duyarlılık analizi yaptım. Sonuç K = 0–5 aralığında değişmiyor. Geliştirme olarak AHP önerilebilir.

**S: Neden QGIS'in Network Analysis aracı yerine kod?**
C: 31.610 bina için 6 senaryoyu yön, eğim ve risk ağırlıklı özel maliyetle tek seferde hesaplamak gerekiyordu. QGIS aracı bunu tek tek ve sabit maliyetle yapar. Aynı yöntem: Dijkstra. Her betiğin QGIS arayüz karşılığını da biliyorum (§9).

**S: Tobler fonksiyonu nedir, neden?**
C: Eğime göre yürüme hızı. En hızlı %5'lik hafif inişte (yaklaşık 6 km/sa), dik yokuşta hız düşer. Bayraklı yamaçlı olduğu için düz 5 km/sa kabulü yanlış olurdu.

**S: Güvenli rota ile en kısa rota neden çoğunlukla aynı?**
C: Toplanma alanları çok sık, kaçınacak uzun bir alternatif yok. Asıl fark yolların kapandığı senaryoda ortaya çıkıyor. Bu da bir bulgu: Bayraklı'da öncelik rota seçimi değil, **yolların açık kalması** ve **toplanma alanlarının kendi güvenliği**.

**S: Modelini nasıl doğruladın?**
C: (1) İki AFAD ivmeölçeri: alüvyon 106 gal ↔ kaya 39 gal, vekilim 1,0 ↔ 0,0. (2) 2020'de hasar gören 9 bina modelin en riskli 3 mahallesinde. (3) Uygulamadaki JavaScript motoru Python sonuçlarıyla birebir aynı. (4) Nüfus toplamı TÜİK ile aynı.

**S: Uygulama internetsiz nasıl çalışıyor?**
C: Yol ağı JSON olarak uygulamanın içinde, Dijkstra telefonda çalışıyor (milisaniyeler). Android'de dosyalar APK içinde, tarayıcıda service worker ile önbellekte. İnternet sadece harita altlığı için.

**S: Belediye "öneri al" nasıl çalışıyor?**
C:
- **Sağlık noktası adayları:** güvenli toplanma alanları. Her adaydan sınırlı bir Dijkstra çalıştırılır, şu an 10 dk dışında olup o adaydan 10 dk içine giren nüfus sayılır.
- **Yol adayları:** dışarıda kalan nüfusa 1 km'den yakın kapalı kesimler. Her biri açılmış gibi bütün erişim yeniden hesaplanır.
- En çok kişi kazandıran aday eklenir. Bu bir açgözlü (greedy) yöntem.

**S: Firebase ne işe yarayacak?**
C: Kullanıcı girişi (rol: vatandaş / belediye) ve olay ve plan kayıtlarının ekip içinde paylaşılması. Hesaplar yine telefonda kalır.

**S: Başka ilçeye uygulanabilir mi?**
C: Evet. Betikler veriden bağımsız: DEM, OSM, toplanma ve nüfus verisi değiştirilip 01–14 çalıştırılır, uygulamadaki bölge listesine eklenir.

**S: 100. Yıl Mahallesi nedir?**
C: OSM'deki idari sınır verisinden geliyor, resmi 24 mahalle listesinde yok. TÜİK nüfusu olmadığı için nüfus analizine etkisi sıfır.

---

## 19. Açık işler ve veri denetimi notları

Veri denetimi (28.10.2026):
- **Temiz:** CRS, geometri, raster hizası, nüfus ve toplanma sayıları. Sel ve TWI'deki NaN hücreler raster kenarında, yollara etkisi yok.
- **Düzeltilecek ya da açıklanacak:**
  - [ ] Mahalle adları: "Alpaslan" → **Alparslan**, "R.Şevket İnce" → **Refik Şevket İnce**.
  - [ ] **100. Yıl Mahallesi**: resmi değil, işaretle ya da çıkar.
  - [ ] `calisma_alani.gpkg` içindeki fazladan **output** tablosu.
  - [ ] Kapanma eşiği duyarlılığı (0,8 ↔ 0,75) tablosu.
  - [ ] Gazi Hastanesi acil doğrulaması.
- **Uygulama:**
  - [ ] Firebase (giriş + paylaşılan olay ve plan kayıtları).
  - [ ] 10 numaralı betiğe yeni katmanları ekle (risk_heyelan, yesil_alanlar, gecmis_2020).
- **Rapor:** Giriş (tez), Çalışma alanı, Veri, Yöntem, Bulgular, Doğrulama, Mobil uygulama, Sınırlılıklar, YZ beyanı.

---

## 20. Yapay zekâ kullanım beyanı

Bu projedeki betikler (kodlar\01–14), mobil uygulama ve Android kabuğu **Claude (Anthropic)** yardımıyla yazıldı.
- **Sen yaptın:** ilçe seçimi, proje kurgusu, QGIS'teki ilk aşamalar (ilçe sınırı, çalışma alanı, yol ağları, toplanma ve hastane katmanları), yönlendirmeler.
- **YZ destekliydi:** analizler kodla otomatikleştirildi ve her adım açıklandı.

Raporda ve sunumda belirtilmeli. Hocaya kod ve YZ kullanımının kabul edilip edilmediğini önceden sor.
