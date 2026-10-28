# -*- coding: utf-8 -*-
r"""
11 - Baski haritalari (QGIS Print Layout) - PyQGIS

Ne yapar
  * Ayri bir proje (bayrakli_haritalar.qgz) olusturur; 10 numarali betikle katmanlari yukler ve renklendirir.
  * 5 baski duzeni (layout) kurar: harita penceresi, baslik, lejant, olcek cubugu, kuzey oku, kaynak metni.
  * Her duzeni ciktilar\ klasorune PNG (200 dpi) ve PDF olarak aktarir.
  Arayuzdeki karsiligi: Project > New Print Layout > Add Map / Add Legend / Add Scale Bar / Add North Arrow ...

Calistirma (QGIS disinda):  python-qgis-ltr.bat 11_baski_haritalari.py
QGIS icinde de calisir (Python Console > Open Script), ama o zaman ACIK projeye duzen ekler.
"""
import os
from qgis.core import (
    QgsApplication, QgsProject, QgsVectorLayer, QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLabel,
    QgsLayoutItemLegend, QgsLayoutItemScaleBar, QgsLayoutItemPicture, QgsLayoutPoint, QgsLayoutSize,
    QgsUnitTypes, QgsLayoutExporter, QgsRectangle, QgsLayerTree, QgsLegendStyle, QgsTextFormat,
    QgsFillSymbol, QgsSingleSymbolRenderer, QgsLayoutItemPage)
from qgis.PyQt.QtGui import QFont, QColor

P = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli"
CIKTI = os.path.join(P, "ciktilar"); os.makedirs(CIKTI, exist_ok=True)

bagimsiz = QgsApplication.instance() is None
if bagimsiz:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")   # ekransiz modda yazi tiplerini bulsun
    app = QgsApplication([], True); app.initQgis()

proje = QgsProject.instance()
if bagimsiz:
    proje.clear()
    proje.setCrs(__import__("qgis.core", fromlist=["QgsCoordinateReferenceSystem"]).QgsCoordinateReferenceSystem("EPSG:32635"))
    # 10 numarali betik: katmanlari ekler + renklendirir
    exec(compile(open(os.path.join(P, "kodlar", "10_qgis_katmanlar_ve_renkler.py"), encoding="utf-8").read(), "10", "exec"))

def k(ad):
    l = proje.mapLayersByName(ad); return l[0] if l else None

# ilce siniri (kalin siyah cerceve)
ilce = k("ilce_siniri")
if ilce is None:
    ilce = QgsVectorLayer(os.path.join(P, "islenmis", "proje.gpkg") + "|layername=ilce_siniri", "ilce_siniri", "ogr")
    proje.addMapLayer(ilce)
ilce.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
    {"style": "no", "outline_color": "#000000", "outline_width": "0.9"})))

# lejantta gorunecek Turkce adlar
ADLAR = {"hastaneler": "Hastaneler", "toplanma_alanlari": "Toplanma alanlari", "mahalleler": "Mahalle sinirlari",
         "akarsular": "Akarsular", "ag_yaya_risk": "Yaya yollari - deprem riski", "risk_deprem": "Deprem riski (0-1)",
         "egim_derece": "Egim (derece)", "golgeli_rolyef": "Golgeli rolyef", "ilce_siniri": "Bayrakli ilce siniri",
         "ornek_rotalar": "Ornek rotalar", "rota_baslangic": "Rota baslangici", "toplanma_risk": "Toplanma alani riski",
         "izokron_yaya_toplanma_normal": "Yaya erisim suresi", "izokron_yaya_toplanma_kapanma": "Yaya erisim suresi (kapanma)",
         "izokron_arac_hastane_normal": "Arac erisim suresi", "izokron_arac_hastane_kapanma": "Arac erisim suresi (kapanma)",
         "risk_sel": "Sel riski (0-1)", "zemin_aluvyon_vekil": "Aluvyon zemin (vekil)"}
for eski, yeni in ADLAR.items():
    if k(eski): k(eski).setName(yeni)

ext = ilce.extent(); ext.grow(600)
KAYNAK = ("Veri: OpenStreetMap katkicilari; Copernicus DEM GLO-30 (ESA); TUIK ADNKS 2024; "
          "Izmir BB Acik Veri (toplanma alanlari); WorldPop 2025.  Projeksiyon: WGS 84 / UTM 35N (EPSG:32635)")


KORU = []   # lejant agaclari icin referans deposu


def yazi(layout, metin, x, y, w, h, boy=10, kalin=False):
    l = QgsLayoutItemLabel(layout); l.setText(metin)
    f = QgsTextFormat(); fn = QFont("Arial"); fn.setBold(kalin); f.setFont(fn); f.setSize(boy); l.setTextFormat(f)
    l.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    l.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters)); layout.addLayoutItem(l); return l


def harita_ogesi(layout, katmanlar, x, y, w, h, kapsam):
    m = QgsLayoutItemMap(layout); m.setRect(0, 0, w, h)
    m.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    m.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    m.setLayers([l for l in katmanlar if l]); m.setKeepLayerSet(True)
    layout.addLayoutItem(m)
    m.zoomToExtent(kapsam)          # zoomToExtent cerceve boyutunu korur (setExtent boyu degistirir)
    m.setFrameEnabled(True)
    return m


def arial(boy, kalin=False):
    f = QgsTextFormat(); fn = QFont("Arial"); fn.setBold(kalin); f.setFont(fn); f.setSize(boy); return f


def lejant(layout, harita, katmanlar, x, y, baslik="Lejant"):
    lg = QgsLayoutItemLegend(layout); lg.setTitle(baslik); lg.setLinkedMap(harita)
    lg.setAutoUpdateModel(False); kok = QgsLayerTree()
    for l in katmanlar:
        if l: kok.addLayer(l)
    lg.model().setRootGroup(kok)
    KORU.append(kok)            # Python bu agaci silmesin (silinirse QGIS cokuyor)
    for stil, boy, kalin in ((QgsLegendStyle.Title, 12, True), (QgsLegendStyle.Group, 9, True),
                             (QgsLegendStyle.Subgroup, 9, True), (QgsLegendStyle.SymbolLabel, 8, False)):
        lg.rstyle(stil).setTextFormat(arial(boy, kalin))
    lg.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters)); layout.addLayoutItem(lg); return lg


def olcek_ve_kuzey(layout, harita, x, y):
    s = QgsLayoutItemScaleBar(layout); s.setStyle("Single Box"); s.setLinkedMap(harita)
    s.setUnits(QgsUnitTypes.DistanceKilometers); s.setUnitLabel("km"); s.setNumberOfSegments(2)
    s.setNumberOfSegmentsLeft(0); s.setUnitsPerSegment(1.0); s.setTextFormat(arial(8))
    s.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters)); layout.addLayoutItem(s)
    n = QgsLayoutItemPicture(layout)
    n.setPicturePath(os.path.join(QgsApplication.svgPaths()[0], "arrows", "NorthArrow_02.svg"))
    n.attemptMove(QgsLayoutPoint(x + 55, y - 32, QgsUnitTypes.LayoutMillimeters))   # olcek cubugunun ustunde
    n.attemptResize(QgsLayoutSize(12, 16, QgsUnitTypes.LayoutMillimeters)); layout.addLayoutItem(n)


def duzen(ad, baslik, alt_baslik, paneller, lejant_katman, yatay=True):
    """paneller: [(alt_baslik, katman_listesi, kapsam), ...]  1 ya da 2 harita."""
    mgr = proje.layoutManager()
    eski = mgr.layoutByName(ad)
    if eski: mgr.removeLayout(eski)
    lay = QgsPrintLayout(proje); lay.initializeDefaults(); lay.setName(ad)
    sayfa = lay.pageCollection().page(0)
    sayfa.setPageSize("A4", QgsLayoutItemPage.Landscape if yatay else QgsLayoutItemPage.Portrait)
    W, H = (297, 210) if yatay else (210, 297)
    yazi(lay, baslik, 10, 6, W - 20, 10, 16, True)
    yazi(lay, alt_baslik, 10, 15, W - 20, 8, 9)
    harita_w = 205 if yatay else W - 20
    if len(paneller) == 1:
        h = harita_ogesi(lay, paneller[0][1], 10, 25, harita_w, H - 45, paneller[0][2]); ana = h
    else:
        pw = (harita_w - 5) / 2
        for i, (alt, kat, kap) in enumerate(paneller):
            yazi(lay, alt, 10 + i * (pw + 5), 24, pw, 6, 10, True)
            h = harita_ogesi(lay, kat, 10 + i * (pw + 5), 31, pw, H - 51, kap)
            if i == 0: ana = h
    lejant(lay, ana, lejant_katman, 220, 25)
    olcek_ve_kuzey(lay, ana, 220, H - 40)
    yazi(lay, KAYNAK, 10, H - 13, W - 20, 10, 6.5)
    mgr.addLayout(lay)
    ex = QgsLayoutExporter(lay)
    ayar = QgsLayoutExporter.ImageExportSettings(); ayar.dpi = 200
    ex.exportToImage(os.path.join(CIKTI, ad + ".png"), ayar)
    ex.exportToPdf(os.path.join(CIKTI, ad + ".pdf"), QgsLayoutExporter.PdfExportSettings())
    print("aktarildi:", ad)


rolyef = k("Golgeli rolyef")
temel = [k("Hastaneler"), k("Toplanma alanlari"), ilce, k("Mahalle sinirlari"), k("Akarsular")]

# 1) Calisma alani: egim
duzen("01_calisma_alani_egim", "Bayrakli - Calisma Alani ve Egim",
      "Ilce alaninin yaklasik %45'i 10 dereceden dik; hastaneler ve 124 toplanma alani",
      [("", temel + [k("Egim (derece)"), rolyef], ext)],
      [k("Hastaneler"), k("Toplanma alanlari"), ilce, k("Akarsular"), k("Egim (derece)")])

# 2) Deprem riski
duzen("02_deprem_riski", "Deprem Senaryosu - Bilesik Risk ve Yaya Agi",
      "risk = 0.35 x aluvyon zemin (vekil) + 0.45 x bina yogunlugu (enkaz) + 0.20 x dik yamac",
      [("", [k("Hastaneler"), k("Toplanma alanlari"), ilce, k("Mahalle sinirlari"),
             k("Yaya yollari - deprem riski"), k("Deprem riski (0-1)"), rolyef], ext)],
      [k("Yaya yollari - deprem riski"), k("Deprem riski (0-1)"), k("Hastaneler"), k("Toplanma alanlari"), ilce])

# 3) Yaya erisim: normal vs yol kapanmasi
iy_n = [k("Yaya erisim suresi"), k("Yaya erisim suresi (kapanma)")]
duzen("03_yaya_toplanma_erisim", "En Yakin Toplanma Alanina Yuruyerek Erisim",
      "Sol: normal kosullar.  Sag: deprem sonrasi riski >= 0.8 olan yollar enkazla kapali, riskli toplanma alanlari devre disi",
      [("Normal", [k("Toplanma alanlari"), ilce, k("Mahalle sinirlari"), iy_n[0], rolyef], ext),
       ("Yol kapanmasi senaryosu", [k("Toplanma alanlari"), ilce, k("Mahalle sinirlari"), iy_n[1], rolyef], ext)],
      [iy_n[0], k("Toplanma alanlari"), ilce])

# 4) Hastane erisim: normal vs yol kapanmasi
ia = [k("Arac erisim suresi"), k("Arac erisim suresi (kapanma)")]
duzen("04_hastane_erisim", "Acil Servisli Hastaneye Aracla Erisim",
      "Normal: nufusun %99.6'si 10 dk icinde.  Yol kapanmasi: %95.8 - en cok Tepekule (%28) ve Adalet (%15) etkileniyor",
      [("Normal", [k("Hastaneler"), ilce, k("Mahalle sinirlari"), ia[0], rolyef], ext),
       ("Yol kapanmasi senaryosu", [k("Hastaneler"), ilce, k("Mahalle sinirlari"), ia[-1], rolyef], ext)],
      [ia[0], k("Hastaneler"), ilce])

# 5) Ornek rotalar (rota baslangiclarini kapsayan alan)
rb = k("Rota baslangici"); rx = rb.extent(); rx.grow(900)
duzen("05_ornek_rotalar", "En Kisa Yol, En Guvenli Yol Degildir - Ornek Rotalar",
      "Riskli mahallelerden secilen noktalar: en kisa, en guvenli ve yol kapanmasi rotalari",
      [("", [rb, k("Ornek rotalar"), k("Toplanma alanlari"), k("Mahalle sinirlari"),
             k("Yaya yollari - deprem riski"), rolyef], rx)],
      [k("Ornek rotalar"), rb, k("Toplanma alanlari"), k("Yaya yollari - deprem riski")])

proje.write(os.path.join(P, "bayrakli_haritalar.qgz"))
print("Proje kaydedildi: bayrakli_haritalar.qgz")
if bagimsiz: app.exitQgis()
