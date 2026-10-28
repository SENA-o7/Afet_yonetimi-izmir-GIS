# -*- coding: utf-8 -*-
r"""
13 - Heyelan duyarlilik vekili ve yesil alanlar (09'dan ONCE calisir; 09 bu ciktilari kullanir)

Heyelan: yol cogu zaman kendi egiminden degil, ustundeki yarmadan/yamactan gelen malzemeyle kapanir.
Bu yuzden her hucre icin 3x3 komsulukta (yaklasik 30 m) EN DIK egime bakiyoruz:
    risk_heyelan = (egim_max - 10) / (30 - 10)   ->  10 derecenin alti 0, 30 derece ve ustu 1
Bu bir VEKILDIR (MTA heyelan envanteri ve litoloji yerine); raporda sinirlilik olarak yazilir.

Yesil alanlar: OSM leisure = park | garden | playground | recreation_ground (Bayrakli + 1 km)
    -> islenmis\yesil_alanlar.gpkg  (afet sonrasi acik alan ve gunluk yesil alan erisimi analizi icin)
"""
import os, json, urllib.request, urllib.parse
import numpy as np
from scipy.ndimage import maximum_filter
from osgeo import gdal, ogr, osr
gdal.UseExceptions(); ogr.UseExceptions()

P = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli"
R = os.path.join(P, "islenmis")

# ---------------------------------------------------------------- heyelan
e = gdal.Open(os.path.join(R, "raster", "egim_derece.tif")); a = e.ReadAsArray().astype("float32")
nd = e.GetRasterBand(1).GetNoDataValue()
gecersiz = (a == nd) if nd is not None else np.zeros(a.shape, bool)
emax = maximum_filter(np.where(gecersiz, 0, a), size=3)
h = np.clip((emax - 10) / 20, 0, 1).astype("float32"); h[gecersiz] = -1
c = gdal.GetDriverByName("GTiff").Create(os.path.join(R, "raster", "risk_heyelan.tif"), a.shape[1], a.shape[0], 1,
                                         gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
c.SetGeoTransform(e.GetGeoTransform()); c.SetProjection(e.GetProjection())
c.GetRasterBand(1).WriteArray(h); c.GetRasterBand(1).SetNoDataValue(-1); c = None
print(f"risk_heyelan.tif: alanin %{100 * (h >= 0.8).sum() / (h >= 0).sum():.1f}'i yuksek (>= 0.8)")

# ---------------------------------------------------------------- yesil alanlar (Overpass)
utm = osr.SpatialReference(); utm.ImportFromEPSG(32635)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
pds = ogr.Open(os.path.join(R, "proje.gpkg")); _f = pds.GetLayerByName("ilce_siniri").GetNextFeature()   # nesneyi degiskende tut
alan = _f.GetGeometryRef().Buffer(1000)
k = alan.Clone(); k.Transform(osr.CoordinateTransformation(utm, wgs)); x0, x1, y0, y1 = k.GetEnvelope()
sorgu = f"""[out:json][timeout:90];
(way["leisure"~"^(park|garden|playground|recreation_ground)$"]({y0},{x0},{y1},{x1});
 relation["leisure"~"^(park|garden|playground|recreation_ground)$"]({y0},{x0},{y1},{x1}););
out geom;"""
ham = os.path.join(P, "ham_veri", "yesil_alanlar_osm.json")       # indirilen ham veri saklanir; tekrar indirmez
if not os.path.exists(ham):
    for sunucu in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
                   "https://maps.mail.ru/osm/tools/overpass/api/interpreter"):   # biri mesgulse (502/504) digeri
        try:
            istek = urllib.request.Request(sunucu + "?data=" + urllib.parse.quote(sorgu),
                                           headers={"User-Agent": "bayrakli-ogrenci-projesi/1.0"})
            open(ham, "wb").write(urllib.request.urlopen(istek, timeout=120).read()); break
        except Exception as hata:
            print("  ", sunucu, "->", hata)
veri = json.load(open(ham, encoding="utf-8"))

w2u = osr.CoordinateTransformation(wgs, utm)
ds = ogr.GetDriverByName("GPKG").CreateDataSource(os.path.join(R, "yesil_alanlar.gpkg"))
ly = ds.CreateLayer("yesil_alanlar", utm, ogr.wkbMultiPolygon)
for ad, tip in (("ad", ogr.OFTString), ("tur", ogr.OFTString), ("alan_m2", ogr.OFTReal)):
    ly.CreateField(ogr.FieldDefn(ad, tip))
say = 0
for el in veri["elements"]:
    halkalar = [el["geometry"]] if el["type"] == "way" else [m["geometry"] for m in el.get("members", []) if m.get("role") == "outer" and "geometry" in m]
    for hk in halkalar:
        if len(hk) < 4 or hk[0] != hk[-1]: continue          # kapali olmayan cizgi -> poligon degil
        r = ogr.Geometry(ogr.wkbLinearRing)
        for p in hk: r.AddPoint_2D(p["lon"], p["lat"])
        pg = ogr.Geometry(ogr.wkbPolygon); pg.AddGeometry(r); pg.Transform(w2u)
        if not pg.IsValid(): pg = pg.Buffer(0)
        if not pg.Intersects(alan) or pg.GetArea() < 200: continue   # cok kucuk (200 m2 alti) alanlari alma
        f = ogr.Feature(ly.GetLayerDefn()); f.SetGeometry(ogr.ForceToMultiPolygon(pg))
        f.SetField("ad", el.get("tags", {}).get("name", "")); f.SetField("tur", el.get("tags", {}).get("leisure", ""))
        f.SetField("alan_m2", round(pg.GetArea())); ly.CreateFeature(f); say += 1
ds = None
print(f"yesil_alanlar.gpkg: {say} alan")
