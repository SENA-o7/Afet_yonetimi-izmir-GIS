# -*- coding: utf-8 -*-
"""
09 - Mobil uygulama icin cevrimdisi veri paketi

Uygulama internet olmadan calisacagi icin rota grafini, hedefleri ve risk katmanini
kucuk JSON / PNG dosyalari olarak uygulama klasorune koyuyoruz.

  graf_yaya.json   dugumler [enlem, boylam] + kenarlar [a, b, ileri_dk, geri_dk, risk, uzunluk_m]
  graf_arac.json   dugumler + kenarlar [a, b, sure_dk, risk, uzunluk_m, yon, risk_sel, risk_heyelan]
                   yon: 0 cift, 1 sadece a->b;  risk = deprem (13 numarali betik heyelan rasterini uretir)
  hedefler.json    toplanma alanlari (ad, risk, guvenli) ve acil hastaneler
  mahalleler.json  Bayrakli mahalle sinirlari (sadelestirilmis GeoJSON)
  risk_deprem.png  deprem risk katmani (Web Mercator'a cevrilmis, renkli, yari saydam) + sinirlari

Kapsam: Bayrakli ilce siniri + 1 km (komsu ilcedeki yakin hedefler de dahil olsun diye).
"""
import os, json, math
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from osgeo import gdal, ogr, osr
gdal.UseExceptions(); ogr.UseExceptions()

P = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli"
R = os.path.join(P, "islenmis"); D = os.path.join(P, "uygulama_verisi", "app", "data"); os.makedirs(D, exist_ok=True)

utm = osr.SpatialReference(); utm.ImportFromEPSG(32635)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
donus = osr.CoordinateTransformation(utm, wgs)

pds = ogr.Open(os.path.join(R, "proje.gpkg")); _f = pds.GetLayerByName("ilce_siniri").GetNextFeature()
alan = _f.GetGeometryRef().Buffer(1000)


def enlem_boylam(x, y):
    lon, lat, _ = donus.TransformPoint(x, y); return [round(lat, 6), round(lon, 6)]


def graf_yaz(ad, satirlar):
    """satirlar: (x1, y1, x2, y2, *ozellikler) -> sadece alan icindeki ana bilesen"""
    kimlik, xy, kenar = {}, [], []
    def d(x, y):
        k = (round(x, 2), round(y, 2))
        if k not in kimlik: kimlik[k] = len(xy); xy.append(k)
        return kimlik[k]
    for x1, y1, x2, y2, *oz in satirlar:
        kenar.append([d(x1, y1), d(x2, y2), *oz])
    n = len(xy); e = np.array([k[:2] for k in kenar])
    _, et = connected_components(csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    ana = et == np.bincount(et).argmax()
    yeni = -np.ones(n, dtype=int); yeni[ana] = np.arange(ana.sum())
    dugum = [enlem_boylam(*xy[i]) for i in np.where(ana)[0]]
    kenar = [[int(yeni[a]), int(yeni[b]), *oz] for a, b, *oz in kenar if ana[a]]
    with open(os.path.join(D, ad), "w", encoding="utf-8") as f:
        json.dump({"dugum": dugum, "kenar": kenar}, f, separators=(",", ":"))
    print(f"{ad}: {len(dugum)} dugum, {len(kenar)} kenar, {os.path.getsize(os.path.join(D, ad)) / 1e6:.1f} MB")
    return dugum


def icinde(geo):
    return geo.Intersects(alan)


# ---------------------------------------------------------------- yaya grafi
def yaya():
    ds = ogr.Open(os.path.join(R, "ag_yaya_risk.gpkg")); l = ds.GetLayer(0); l.SetSpatialFilter(alan)
    for f in l:
        g = f.GetGeometryRef()
        if not icinde(g): continue
        p = g.GetPoints(); Lt = g.Length() or 1
        for (x1, y1, *_), (x2, y2, *_) in zip(p, p[1:]):
            u = math.hypot(x2 - x1, y2 - y1); fr = u / Lt
            yield (x1, y1, x2, y2, round(f.GetField("sure_ileri_dk") * fr, 4), round(f.GetField("sure_geri_dk") * fr, 4),
                   round(f.GetField("risk_deprem"), 2), round(u, 1))
graf_yaz("graf_yaya.json", yaya())

# ---------------------------------------------------------------- arac grafi (08 betigiyle ayni hiz kurallari)
HIZ = {"motorway": 90, "motorway_link": 60, "trunk": 60, "trunk_link": 40, "primary": 50, "primary_link": 35,
       "secondary": 40, "secondary_link": 30, "tertiary": 35, "tertiary_link": 30, "residential": 25,
       "unclassified": 25, "road": 25, "living_street": 15, "service": 15}
def raster_okuyucu(ad):
    d = gdal.Open(os.path.join(R, "raster", ad)); gt = d.GetGeoTransform(); a = d.ReadAsArray()
    def oku(x, y):
        c = int((x - gt[0]) / gt[1]); r = int((y - gt[3]) / gt[5])
        return max(float(a[min(max(r, 0), a.shape[0] - 1), min(max(c, 0), a.shape[1] - 1)]), 0.0)
    return oku
risk = raster_okuyucu("risk_deprem.tif")
risk_sel = raster_okuyucu("risk_sel.tif")          # belediye ekraninda afet turu secimi icin
risk_hey = raster_okuyucu("risk_heyelan.tif")      # 13 numarali betik uretir

def arac():
    ds = ogr.Open(os.path.join(R, "ag_arac.gpkg")); l = ds.GetLayer(0); l.SetSpatialFilter(alan)
    for f in l:
        g = f.GetGeometryRef()
        if not icinde(g): continue
        v = HIZ.get(f.GetField("highway"), 25)
        try: v = min(v, float((f.GetField("maxspeed") or "").split()[0]))
        except (ValueError, IndexError): pass
        tek = (f.GetField("oneway") or "") in ("yes", "true", "1") or (f.GetField("junction") or "") in ("roundabout", "circular")
        ters = (f.GetField("oneway") or "") == "-1"
        kopru = 0.3 if (f.GetField("bridge") or "no") != "no" else 0.0
        tunel = (f.GetField("tunnel") or "no") != "no"
        p = g.GetPoints()
        for (x1, y1, *_), (x2, y2, *_) in zip(p, p[1:]):
            if ters: x1, y1, x2, y2 = x2, y2, x1, y1
            u = math.hypot(x2 - x1, y2 - y1); xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
            # [.., deprem, .., .., sel, heyelan]: kopru depremde ve selde +0.3, tunel selde +0.3, tunel heyelandan etkilenmez
            yield (x1, y1, x2, y2, round(u / 1000 / v * 60, 4), round(min(1.0, risk(xm, ym) + kopru), 2),
                   round(u, 1), 1 if (tek or ters) else 0,
                   round(min(1.0, risk_sel(xm, ym) + kopru + (0.3 if tunel else 0)), 2),
                   0.0 if tunel else round(risk_hey(xm, ym), 2))
graf_yaz("graf_arac.json", arac())

# ---------------------------------------------------------------- hedefler
def tr_baslik(s):
    """Turkce buyuk/kucuk harf: Python'un title() fonksiyonu I/İ harflerini yanlis cevirir."""
    import re
    s = s.replace("I", "ı").replace("İ", "i").lower()
    # kelime basindaki ve noktadan sonraki harf buyuk: "r.şevket ince" -> "R.Şevket İnce"
    return re.sub(r"(^|[\s.\-])(\w)", lambda m: m.group(1) + m.group(2).replace("i", "İ").replace("ı", "I").upper(), s)


def toplanma_adi(ham):
    # "ÇAY - 1 NO LU AFET VE ACİL DURUM TOPLANMA ALANI"  ->  "Çay - 1 No'lu Toplanma Alanı"
    mah, _, kalan = ham.partition(" - ")
    no = kalan.split()[0] if kalan else ""
    return f"{tr_baslik(mah)} - {no} No'lu Toplanma Alanı" if no.isdigit() else tr_baslik(ham)


hedef = {"toplanma": [], "hastane": []}
tds = ogr.Open(os.path.join(R, "sonuclar", "toplanma_risk.gpkg"))   # veri kumesini degiskende tut
for f in tds.GetLayer(0):
    g = f.GetGeometryRef()
    if g.Within(alan):
        hedef["toplanma"].append({"k": enlem_boylam(g.GetX(), g.GetY()), "ad": toplanma_adi(f.GetField("ad")),
                                  "risk": f.GetField("risk_deprem"), "guvenli": f.GetField("guvenli")})
hds = ogr.Open(os.path.join(R, "hastaneler.gpkg")); hl = hds.GetLayer(0); hl.SetAttributeFilter("acil = 1")
for f in hl:
    g = f.GetGeometryRef()
    # ag kapsami disindaki hastane en yakin sinir dugumune yapisip "hayalet hastane" olusturur -> alinmaz
    if g.Within(alan): hedef["hastane"].append({"k": enlem_boylam(g.GetX(), g.GetY()), "ad": f.GetField("name")})
json.dump(hedef, open(os.path.join(D, "hedefler.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"hedefler.json: {len(hedef['toplanma'])} toplanma alani, {len(hedef['hastane'])} acil hastane")

# ---------------------------------------------------------------- mahalleler (sadelestirilmis)
ozellik = []
mds = ogr.Open(os.path.join(R, "mahalleler.gpkg")); ml = mds.GetLayer(0); ml.SetAttributeFilter("ilce = 'Bayraklı'")
for f in ml:
    g = f.GetGeometryRef().SimplifyPreserveTopology(8); g.Transform(donus)
    ozellik.append({"type": "Feature", "properties": {"ad": f.GetField("name").replace(" Mahallesi", ""), "nufus": f.GetField("nufus")},
                    "geometry": json.loads(g.ExportToJson(options=["COORDINATE_PRECISION=5"]))})
json.dump({"type": "FeatureCollection", "features": ozellik}, open(os.path.join(D, "mahalleler.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))

# ---------------------------------------------------------------- risk katmani: Web Mercator PNG
merc = gdal.Warp("", os.path.join(R, "raster", "risk_deprem.tif"), format="MEM", dstSRS="EPSG:3857",
                 xRes=15, yRes=15, resampleAlg="bilinear", dstNodata=-1)
a = merc.ReadAsArray(); gt = merc.GetGeoTransform()
renk = np.array([[26, 152, 80], [145, 207, 96], [255, 255, 191], [252, 141, 89], [215, 48, 39]], dtype=float)
t = np.clip(a, 0, 1) * 4; i = np.minimum(t.astype(int), 3); f = (t - i)[..., None]
rgb = renk[i] * (1 - f) + renk[i + 1] * f
alfa = np.where(a < 0, 0, 140)
png = gdal.GetDriverByName("MEM").Create("", a.shape[1], a.shape[0], 4, gdal.GDT_Byte)
for b in range(3): png.GetRasterBand(b + 1).WriteArray(rgb[..., b].astype("uint8"))
png.GetRasterBand(4).WriteArray(alfa.astype("uint8"))
gdal.GetDriverByName("PNG").CreateCopy(os.path.join(D, "risk_deprem.png"), png)
m2w = osr.CoordinateTransformation(merc.GetSpatialRef(), wgs)
x0, y1 = gt[0], gt[3]; x1, y0 = x0 + gt[1] * a.shape[1], y1 + gt[5] * a.shape[0]
(lon0, lat0, _), (lon1, lat1, _) = m2w.TransformPoint(x0, y0), m2w.TransformPoint(x1, y1)
json.dump({"sinir": [[lat0, lon0], [lat1, lon1]]}, open(os.path.join(D, "risk_deprem.json"), "w"))
print("risk_deprem.png:", a.shape, "sinir", [[round(lat0, 4), round(lon0, 4)], [round(lat1, 4), round(lon1, 4)]])
