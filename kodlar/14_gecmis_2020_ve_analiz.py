# -*- coding: utf-8 -*-
r"""
14 - Gecmis (30 Ekim 2020 depremi) ve analiz paketi (12'den sonra calisir)

A) 2020 depreminde Bayrakli'da yikilan / agir hasar alan binalar
   Kaynak: Bursa Teknik Universitesi, "30 Ekim 2020 Ege Denizi Depremi Inceleme Raporu", Tablo 4.1
           (mahalle, cadde/sokak, kapi no, durum). Can kayiplari: Vikipedi "2020 Ege Denizi depremi".
   Konum: raporda kapi numarasi var ama OSM'de bu binalarin kapi numarasi yok. Bu yuzden her bina,
   rapordaki sokagin o mahalle icinde kalan kisminin ORTASINA konur -> konum_dogrulugu = "sokak".
   Egemen Apt. icin sokak verilmemis -> mahalle icinde temsili nokta (konum_dogrulugu = "mahalle").

B) Model dogrulamasi: hasarli binalarin konumundaki deprem riski, Bayrakli'daki tum binalarla karsilastirilir.
   Ivmeolcer istasyonlari (AFAD; Atilim Univ. raporu Tablo 2.3): Bayrakli-1 alüvyonda PGA 106 gal,
   Bayrakli-2 kayada 39 gal -> zemin vekilimiz bu iki noktada ne diyor?

C) Yesil alan erisimi: her binadan en yakin yesil alana kus ucusu uzaklik (DSO: 300 m icinde yesil alan).

Ciktilar: islenmis\sonuclar\gecmis_2020.gpkg, uygulama_verisi\app\data\analiz.json
"""
import os, json
import numpy as np
from osgeo import gdal, ogr, osr
from shapely import wkb as swkb
from shapely.strtree import STRtree
from shapely.ops import unary_union
gdal.UseExceptions(); ogr.UseExceptions()

P = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli"
R = os.path.join(P, "islenmis"); D = os.path.join(P, "uygulama_verisi", "app", "data")
utm = osr.SpatialReference(); utm.ImportFromEPSG(32635)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
u2w = osr.CoordinateTransformation(utm, wgs); w2u = osr.CoordinateTransformation(wgs, utm)

KAYNAK = "BTÜ 30 Ekim 2020 Ege Denizi Depremi Raporu, Tablo 4.1"
# (ad, mahalle, sokak (OSM adi), kapi, durum, can kaybi (Vikipedi) )
BINALAR = [
    ("Rızabey Apartmanı",        "Mansuroğlu", "Sakarya Caddesi", "75",   "Yıkıldı",     36),
    ("Doğanlar Apartmanı A Blok", "Mansuroğlu", "258. Sokak",      "17",   "Yıkıldı",     15),
    ("Emrah Apartmanı",          "Mansuroğlu", "283/1. Sokak",    "40",   "Yıkıldı",     32),
    ("Yağcıoğlu Sitesi B Blok",  "Manavkuyu",  "275/16. Sokak",   "6",    "Yıkıldı",     11),
    ("Karagül Apartmanı A Blok", "Manavkuyu",  "275/8. Sokak",    "11",   "Yıkıldı",     None),
    ("Yılmaz Erbek Apartmanı A Blok", "Manavkuyu", "275/8. Sokak", "12/2", "Ağır hasarlı", 11),
    ("Egemen Apartmanı",         "Mansuroğlu", None,              None,   "Ağır hasarlı", None),
    ("Barış Sitesi B-C-D Blok",  "Adalet",     "1593/14. Sokak",  "12",   "Ağır hasarlı (kısmi göçme)", 11),
    ("Cumhuriyet Sitesi B-C Blok", "Adalet",   "1593/5. Sokak",   "30-32", "Ağır hasarlı", None),
]
ISTASYON = [("Bayraklı-1 (3513)", 38.4584, 27.1671, 106.3, 94.7), ("Bayraklı-2 (3514)", 38.4762, 27.1581, 39.4, 56.0)]

# ---------------------------------------------------------------- mahalle ve sokak geometrileri
md = ogr.Open(os.path.join(R, "mahalleler.gpkg")); ml = md.GetLayer(0); ml.SetAttributeFilter("ilce = 'Bayraklı'")
mahalle = {m.GetField("name").replace(" Mahallesi", ""): swkb.loads(bytes(m.GetGeometryRef().ExportToWkb())) for m in ml}
yd = ogr.Open(os.path.join(R, "yollar_ham.gpkg")); yl = yd.GetLayer(0)
sokak = {}
for f in yl:
    n = f.GetField("name")
    if n: sokak.setdefault(n, []).append(swkb.loads(bytes(f.GetGeometryRef().ExportToWkb())))

def konumla(mah, sk):
    m = mahalle[mah]
    if sk:
        parca = unary_union([g for g in sokak.get(sk, []) if g.intersects(m)]).intersection(m)
        if not parca.is_empty:
            return parca.interpolate(0.5, normalized=True) if parca.geom_type == "LineString" else \
                   max(getattr(parca, "geoms", [parca]), key=lambda g: g.length).interpolate(0.5, normalized=True), "sokak"
    return m.representative_point(), "mahalle"

def raster(ad):
    d = gdal.Open(os.path.join(R, "raster", ad)); gt = d.GetGeoTransform(); a = d.ReadAsArray()
    return lambda x, y: float(a[int((y - gt[3]) / gt[5]), int((x - gt[0]) / gt[1])])
r_dep, r_zem = raster("risk_deprem.tif"), raster("zemin_aluvyon_vekil.tif")

# ---------------------------------------------------------------- A) gecmis_2020.gpkg
ds = ogr.GetDriverByName("GPKG").CreateDataSource(os.path.join(R, "sonuclar", "gecmis_2020.gpkg"))
ly = ds.CreateLayer("gecmis_2020", utm, ogr.wkbPoint)
for ad, tip in (("ad", ogr.OFTString), ("mahalle", ogr.OFTString), ("adres", ogr.OFTString), ("durum", ogr.OFTString),
                ("can_kaybi", ogr.OFTInteger), ("konum_dogrulugu", ogr.OFTString), ("model_risk", ogr.OFTReal),
                ("kaynak", ogr.OFTString)):
    ly.CreateField(ogr.FieldDefn(ad, tip))
olay = []
for ad, mah, sk, kapi, durum, can in BINALAR:
    p, dog = konumla(mah, sk)
    rk = r_dep(p.x, p.y)
    f = ogr.Feature(ly.GetLayerDefn()); f.SetGeometry(ogr.CreateGeometryFromWkb(p.wkb))
    adres = f"{mah} Mah. {sk} No:{kapi}" if sk else f"{mah} Mah."
    for k, v in (("ad", ad), ("mahalle", mah), ("adres", adres), ("durum", durum), ("konum_dogrulugu", dog),
                 ("model_risk", round(rk, 2)), ("kaynak", KAYNAK)):
        f.SetField(k, v)
    if can is not None: f.SetField("can_kaybi", can)
    ly.CreateFeature(f)
    lon, lat, _ = u2w.TransformPoint(p.x, p.y)
    olay.append({"k": [round(lat, 6), round(lon, 6)], "ad": ad, "mahalle": mah, "adres": adres, "durum": durum,
                 "can": can, "dogruluk": dog, "risk": round(rk, 2)})
ds = None
print(f"gecmis_2020.gpkg: {len(olay)} bina")

# ---------------------------------------------------------------- B) dogrulama
bd = ogr.Open(os.path.join(R, "sonuclar", "bina_erisim.gpkg")); bl = bd.GetLayer(0)
bina = [(f.GetGeometryRef().GetX(), f.GetGeometryRef().GetY(), f.GetField("mahalle"), f.GetField("nufus") or 0,
         f.GetField("arac_normal_dk"), f.GetField("arac_kapanma_dk")) for f in bl]
bxy = np.array([b[:2] for b in bina]); bw = np.array([b[3] for b in bina])
brisk = np.array([r_dep(x, y) for x, y in bxy])
hr = np.array([o["risk"] for o in olay])
yuzdelik = [round(100 * (brisk < r).mean()) for r in hr]       # hasarli bina, tum binalarin yuzde kacindan riskli?
print(f"model riski: hasarli binalar ort {hr.mean():.2f} | tum binalar ort {brisk.mean():.2f} | "
      f"hasarli binalarin yuzdelik sirasi {yuzdelik}")
ist = []
for ad, lat, lon, kg, db in ISTASYON:
    x, y, _ = w2u.TransformPoint(lon, lat)
    ist.append({"ad": ad, "k": [lat, lon], "pga_kg": kg, "pga_db": db, "zemin": round(r_zem(x, y), 2), "risk": round(r_dep(x, y), 2)})
    print(f"  {ad}: PGA {kg} gal, zemin vekili {r_zem(x, y):.2f}, deprem riski {r_dep(x, y):.2f}")

# ---------------------------------------------------------------- C) yesil alan erisimi
yd2 = ogr.Open(os.path.join(R, "yesil_alanlar.gpkg")); gl = yd2.GetLayer(0)
yesil = [swkb.loads(bytes(f.GetGeometryRef().ExportToWkb())) for f in gl]
agac = STRtree(yesil)
from shapely import points
nokta = points(bxy)
_, uzak = agac.query_nearest(nokta, return_distance=True, all_matches=False)
yesil_m = np.asarray(uzak)

# ---------------------------------------------------------------- analiz.json (mahalle bazinda)
mah_ad = sorted({b[2] for b in bina})
satir = []
for m in mah_ad:
    s = np.array([b[2] == m for b in bina]); w = bw[s]; n = w.sum() or 1
    an = np.array([b[4] if b[4] is not None else np.inf for b in np.array(bina, dtype=object)[s]], float)
    satir.append({"ad": m, "nufus": round(n), "risk": round(float((brisk[s] * w).sum() / n), 2),
                  "yesil_300": round(float(100 * w[yesil_m[s] <= 300].sum() / n), 1),
                  "yesil_ort_m": round(float((yesil_m[s] * w).sum() / n)),
                  "hastane_ort_dk": round(float((np.where(np.isfinite(an), an, 0) * w).sum() / n), 1),
                  "hasar_2020": sum(1 for o in olay if o["mahalle"] == m)})
toplam = bw.sum()
ozet = {"yesil_300": round(float(100 * bw[yesil_m <= 300].sum() / toplam), 1),
        "yesil_ort_m": round(float((yesil_m * bw).sum() / toplam)),
        "yesil_sayi": len(yesil), "yesil_alan_ha": round(sum(g.area for g in yesil) / 1e4, 1),
        "kisi_basi_yesil_m2": round(sum(g.intersection(unary_union(list(mahalle.values()))).area for g in yesil) / toplam, 1)}
json.dump({"gecmis": {"olay": olay, "istasyon": ist, "kaynak": KAYNAK,
                      "dogrulama": {"hasarli_ort_risk": round(float(hr.mean()), 2), "tum_ort_risk": round(float(brisk.mean()), 2),
                                    "yuzdelik": yuzdelik}},
           "mahalle": satir, "ozet": ozet},
          open(os.path.join(D, "analiz.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"yesil alan: nufusun %{ozet['yesil_300']}'i 300 m icinde, ortalama {ozet['yesil_ort_m']} m, "
      f"kisi basi {ozet['kisi_basi_yesil_m2']} m2 (ilce icinde)")
print(f"analiz.json: {len(satir)} mahalle")
