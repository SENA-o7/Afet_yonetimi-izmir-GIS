# -*- coding: utf-8 -*-
"""
10 - Katmanlari projeye ekle, gruplara ayir ve renklendir (PyQGIS)

NASIL CALISTIRILIR
  QGIS > Plugins > Python Console > (konsolun ustundeki) "Show Editor" simgesi
  > "Open Script..." ile bu dosyayi ac > yesil "Run Script" dugmesine bas.

NE YAPAR
  1) Gecici (memory) katmanlari ve XLSX tablosunu projeden kaldirir.
  2) Eksik katmanlari diskten ekler (zaten ekli olanlari tekrar eklemez).
  3) Katmanlari 4 gruba toplar: Hedefler / Ag ve Risk / Temel Katmanlar / Rasterlar.
  4) Her katmana uygun sembolojiyi verir (arayuzdeki Symbology sekmesinin kod karsiligi).
  Dosyalara dokunmaz; sadece projenin gorunumunu degistirir. Sonra Ctrl+S ile kaydet.
"""
import os
from qgis.core import (
    QgsProject, QgsRasterLayer, QgsVectorLayer,
    QgsColorRampShader, QgsRasterShader, QgsSingleBandPseudoColorRenderer,
    QgsGraduatedSymbolRenderer, QgsRendererRange,
    QgsCategorizedSymbolRenderer, QgsRendererCategory,
    QgsLineSymbol, QgsMarkerSymbol, QgsFillSymbol, QgsSingleSymbolRenderer,
    QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings, QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtGui import QColor, QPainter, QFont

KOK = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis"
proje = QgsProject.instance()
agac = proje.layerTreeRoot()          # Layers panelindeki agac yapisi

# Kirmizi-Sari-Yesil rampasinin TERS hali: 0 = yesil (iyi), 1 = kirmizi (kotu)
YESIL_KIRMIZI = ["#1a9850", "#91cf60", "#ffffbf", "#fc8d59", "#d73027"]


# ---------------------------------------------------------------- yardimcilar
def bul(ad):
    """Projede adi 'ad' olan (ya da adi 'ad' ile biten) ilk katmani dondurur."""
    for k in proje.mapLayers().values():
        if k.name() == ad or k.name().endswith(ad):
            return k
    return None


def grup(ad):
    """Layers panelinde grup yoksa olusturur."""
    return agac.findGroup(ad) or agac.insertGroup(0, ad)


def gruba_tasi(katman, g, gorunur=True):
    """Katmani gruba tasir. Arayuzde surukle-birak yapmanin kod karsiligi."""
    dugum = agac.findLayer(katman.id())
    if dugum.parent() != g:
        kopya = dugum.clone()
        g.addChildNode(kopya)
        dugum.parent().removeChildNode(dugum)
        dugum = kopya
    dugum.setItemVisibilityChecked(gorunur)


def vektor(dosya, ad, g, gorunur=True):
    k = bul(ad)
    if k is None:
        k = QgsVectorLayer(os.path.join(KOK, dosya), ad, "ogr")
        if not k.isValid():
            print("ACILAMADI:", dosya); return None
        proje.addMapLayer(k, False); g.addLayer(k)
    gruba_tasi(k, g, gorunur)
    return k


def raster(dosya, ad, g, gorunur=False):
    k = bul(ad)
    if k is None:
        k = QgsRasterLayer(os.path.join(KOK, "raster", dosya), ad)
        if not k.isValid():
            print("ACILAMADI:", dosya); return None
        proje.addMapLayer(k, False); g.addLayer(k)
    gruba_tasi(k, g, gorunur)
    return k


def renk_rampasi(k, renkler, en_az, en_cok, saydamlik=1.0):
    """Singleband pseudocolor: piksel degerini renk rampasina esler."""
    sh = QgsColorRampShader(en_az, en_cok)
    sh.setColorRampType(QgsColorRampShader.Interpolated)
    adim = (en_cok - en_az) / (len(renkler) - 1)
    sh.setColorRampItemList([
        QgsColorRampShader.ColorRampItem(en_az + i * adim, QColor(r), f"{en_az + i * adim:g}")
        for i, r in enumerate(renkler)])
    rs = QgsRasterShader(); rs.setRasterShaderFunction(sh)
    rnd = QgsSingleBandPseudoColorRenderer(k.dataProvider(), 1, rs)
    rnd.setClassificationMin(en_az); rnd.setClassificationMax(en_cok)
    rnd.setOpacity(saydamlik)
    k.setRenderer(rnd); k.triggerRepaint()


def kademeli_cizgi(k, alan, siniflar, kalinlik="0.6"):
    """Graduated: sayisal alani araliklara bolup her araliga renk verir."""
    araliklar = [QgsRendererRange(a, b, QgsLineSymbol.createSimple({"color": r, "width": kalinlik}), etiket)
                 for a, b, r, etiket in siniflar]
    k.setRenderer(QgsGraduatedSymbolRenderer(alan, araliklar)); k.triggerRepaint()


# ---------------------------------------------------------------- 1) temizlik
for k in list(proje.mapLayers().values()):
    if k.providerType() == "memory" or "Sheet1" in k.name():
        print("kaldirildi:", k.name())
        proje.removeMapLayer(k.id())

# ---------------------------------------------------------------- 2-3) ekle + grupla
g_ras = grup("Rasterlar")
g_tem = grup("Temel Katmanlar")
g_ag = grup("Ag ve Risk")
g_hed = grup("Hedefler")           # en son eklenen en ustte durur

hastaneler = vektor("hastaneler.gpkg", "hastaneler", g_hed)
toplanma = vektor("toplanma_alanlari.gpkg", "toplanma_alanlari", g_hed)

ag_risk = vektor("ag_yaya_risk.gpkg", "ag_yaya_risk", g_ag)
ag_parca = vektor("ag_yaya_parca.gpkg", "ag_yaya_parca", g_ag, gorunur=False)
vektor("ag_yaya.gpkg", "ag_yaya", g_ag, gorunur=False)
vektor("ag_arac.gpkg", "ag_arac", g_ag, gorunur=False)
yollar = bul("yollar_ham")
if yollar: gruba_tasi(yollar, g_ag, False)

mahalleler = vektor("mahalleler.gpkg", "mahalleler", g_tem)
akarsular = vektor("akarsular.gpkg", "akarsular", g_tem)
binalar = vektor("binalar.gpkg", "binalar", g_tem, gorunur=False)
for ad in ("ilce_siniri", "calisma_alani"):
    k = bul(ad)
    if k: gruba_tasi(k, g_tem, False)

r_dep = raster("risk_deprem.tif", "risk_deprem", g_ras, gorunur=True)
r_sel = raster("risk_sel.tif", "risk_sel", g_ras)
r_enk = raster("enkaz_bina_yogunluk.tif", "enkaz_bina_yogunluk", g_ras)
r_der = raster("dere_yakinlik.tif", "dere_yakinlik", g_ras)
r_zem = raster("zemin_aluvyon_vekil.tif", "zemin_aluvyon_vekil", g_ras)
r_twi = raster("twi.tif", "twi", g_ras)
r_egi = raster("egim_derece.tif", "egim_derece", g_ras)
r_nuf = raster("nufus_worldpop_2025.tif", "nufus_worldpop_2025", g_ras)
r_gol = raster("golgeli_rolyef.tif", "golgeli_rolyef", g_ras, gorunur=True)
for ad in ("akis_birikimi", "dem_30m"):
    k = bul(ad)
    if k: gruba_tasi(k, g_ras, False)

# ---------------------------------------------------------------- 4) semboloji
# Risk ve tehlike rasterlari: 0 yesil -> 1 kirmizi, %60 opak (alttaki rolyef gorunsun)
for k in (r_dep, r_sel, r_enk, r_der, r_zem):
    if k: renk_rampasi(k, YESIL_KIRMIZI, 0, 1, saydamlik=0.6)
if r_twi: renk_rampasi(r_twi, ["#f7fbff", "#6baed6", "#08306b"], 4, 16)        # beyaz -> koyu mavi
if r_nuf: renk_rampasi(r_nuf, ["#fff5eb", "#fd8d3c", "#7f2704"], 0, 400)       # kisi / hucre (100 m)
if r_egi:
    renk_rampasi(r_egi, ["#ffffff", "#fcbba1", "#ef3b2c", "#67000d"], 0, 35)   # derece
    r_egi.setBlendMode(QPainter.CompositionMode_Multiply)                     # "Multiply" karisim modu

# Yaya agi: deprem riskine gore 5 sinif
SINIF_RISK = [(0.0, 0.2, YESIL_KIRMIZI[0], "Cok dusuk (0-0.2)"),
              (0.2, 0.4, YESIL_KIRMIZI[1], "Dusuk (0.2-0.4)"),
              (0.4, 0.6, YESIL_KIRMIZI[2], "Orta (0.4-0.6)"),
              (0.6, 0.8, YESIL_KIRMIZI[3], "Yuksek (0.6-0.8)"),
              (0.8, 1.001, YESIL_KIRMIZI[4], "Cok yuksek (0.8-1)")]
if ag_risk: kademeli_cizgi(ag_risk, "risk_deprem", SINIF_RISK)

# Yaya agi: egime gore (onceki dersteki ters renkleri duzeltir)
if ag_parca:
    kademeli_cizgi(ag_parca, "egim_yuzde", [
        (0, 5, YESIL_KIRMIZI[0], "%0-5"), (5, 10, YESIL_KIRMIZI[1], "%5-10"),
        (10, 15, YESIL_KIRMIZI[2], "%10-15"), (15, 25, YESIL_KIRMIZI[3], "%15-25"),
        (25, 100, YESIL_KIRMIZI[4], "%25+")])

# Hastaneler: acil=1 kirmizi arti, acil=0 kucuk gri nokta
if hastaneler:
    acil = QgsMarkerSymbol.createSimple({"name": "cross_fill", "color": "#e31a1c",
                                         "outline_color": "#ffffff", "outline_width": "0.4", "size": "5"})
    diger = QgsMarkerSymbol.createSimple({"name": "circle", "color": "#9e9e9e",
                                          "outline_color": "#ffffff", "size": "2"})
    hastaneler.setRenderer(QgsCategorizedSymbolRenderer("acil", [
        QgsRendererCategory(1, acil, "Acil servisli hastane"),
        QgsRendererCategory(0, diger, "Diger saglik tesisi")]))
    hastaneler.triggerRepaint()

# Toplanma alanlari: yesil kare; Ders 3'ten kalan secimi kaldir
if toplanma:
    toplanma.removeSelection()
    toplanma.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "square", "color": "#33a02c", "outline_color": "#ffffff", "size": "3"})))
    toplanma.triggerRepaint()

# Mahalleler: ici bos, siyah sinir + mahalle adi etiketi ("Mahallesi" eki atilarak)
if mahalleler:
    mahalleler.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
        {"style": "no", "outline_color": "#222222", "outline_width": "0.5"})))
    ayar = QgsPalLayerSettings()
    # sadece Bayrakli mahalleleri etiketlensin; komsu ilce mahalleleri bos kalir
    ayar.fieldName = "CASE WHEN \"ilce\" = 'Bayraklı' THEN replace(\"name\", ' Mahallesi', '') END"
    ayar.isExpression = True
    yazi = QgsTextFormat(); yazi.setFont(QFont("Arial")); yazi.setSize(9)
    hale = QgsTextBufferSettings(); hale.setEnabled(True); hale.setSize(1); hale.setColor(QColor("white"))
    yazi.setBuffer(hale); ayar.setFormat(yazi)
    mahalleler.setLabeling(QgsVectorLayerSimpleLabeling(ayar)); mahalleler.setLabelsEnabled(True)
    mahalleler.triggerRepaint()

if akarsular:
    akarsular.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "#1f78b4", "width": "0.8"})))
if binalar:
    binalar.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
        {"color": "#d0d0d0", "outline_style": "no"})))

# ---------------------------------------------------------------- 5) SONUC KATMANLARI (08 betiginin ciktilari)
g_son = grup("Sonuclar")                       # en uste eklenir


def sonuc(dosya, ad, gorunur=False):
    return vektor(os.path.join("sonuclar", dosya), ad, g_son, gorunur)


def kategorik(k, alan, kategoriler):
    """Categorized: [(deger, sembol, etiket), ...]"""
    k.setRenderer(QgsCategorizedSymbolRenderer(alan, [QgsRendererCategory(d, s, e) for d, s, e in kategoriler]))
    k.triggerRepaint()


rotalar = sonuc("ornek_rotalar.gpkg", "ornek_rotalar", True)
if rotalar:
    kategorik(rotalar, "tip", [
        ("en_kisa", QgsLineSymbol.createSimple({"color": "#555555", "width": "1.2", "line_style": "dash"}), "En kisa rota"),
        ("en_guvenli", QgsLineSymbol.createSimple({"color": "#1a9850", "width": "1.6"}), "En guvenli rota"),
        ("kapanma", QgsLineSymbol.createSimple({"color": "#7b3294", "width": "1.6"}), "Yol kapanmasi senaryosu")])
bas = sonuc("rota_baslangic.gpkg", "rota_baslangic", True)
if bas:
    bas.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
        {"name": "star", "color": "#ffd700", "outline_color": "#000000", "size": "6"})))

t_risk = sonuc("toplanma_risk.gpkg", "toplanma_risk")
if t_risk:
    kategorik(t_risk, "guvenli", [
        (1, QgsMarkerSymbol.createSimple({"name": "square", "color": "#33a02c", "outline_color": "#ffffff", "size": "3"}), "Guvenli alan (risk < 0.7)"),
        (0, QgsMarkerSymbol.createSimple({"name": "square", "color": "#e31a1c", "outline_color": "#000000", "size": "4"}), "Riskli alan (risk >= 0.7)")])

IZO = [(1, "#1a9850", "0-5 dk"), (2, "#fee08b", "5-10 dk"), (3, "#fc8d59", "10-15 dk"), (4, "#d73027", "15 dk ustu"),
       (5, "#3f007d", "Ulasilamiyor")]
for dosya in ("izokron_arac_hastane_normal", "izokron_arac_hastane_deprem", "izokron_arac_hastane_kapanma",
              "izokron_yaya_toplanma_normal", "izokron_yaya_toplanma_kapanma"):
    k = sonuc(dosya + ".gpkg", dosya)
    if k:
        kategorik(k, "sinif", [(d, QgsFillSymbol.createSimple({"color": r, "outline_style": "no"}), e) for d, r, e in IZO])
        k.setOpacity(0.55)

bina = sonuc("bina_erisim.gpkg", "bina_erisim")
if bina:
    araliklar = [QgsRendererRange(a, b, QgsMarkerSymbol.createSimple({"color": r, "size": "1.2", "outline_style": "no"}), e)
                 for a, b, r, e in [(0, 5, "#1a9850", "0-5 dk"), (5, 10, "#fee08b", "5-10 dk"),
                                    (10, 15, "#fc8d59", "10-15 dk"), (15, 999, "#d73027", "15+ dk")]]
    bina.setRenderer(QgsGraduatedSymbolRenderer("yaya_kapanma_dk", araliklar)); bina.triggerRepaint()

print("Bitti. Katmanlar gruplandi ve renklendirildi. Ctrl+S ile projeyi kaydetmeyi unutma.")
