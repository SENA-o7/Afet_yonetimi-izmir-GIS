import os, math
import numpy as np
from osgeo import gdal, ogr
gdal.UseExceptions(); ogr.UseExceptions()
R = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis"; RR = os.path.join(R, "raster")
X0, Y0, X1, Y1 = 506700, 4252400, 520800, 4267400
def izgara(px):
    return [X0, px, 0, Y1, 0, -px], (int((Y1 - Y0) / px), int((X1 - X0) / px))
def mem(px, tip=gdal.GDT_Float32):
    gt, (h, w) = izgara(px); d = gdal.GetDriverByName("MEM").Create("", w, h, 1, tip)
    d.SetGeoTransform(gt); d.SetProjection(gdal.Open(os.path.join(RR, "dem_30m.tif")).GetProjection()); return d
def oku10(ad, alg="bilinear"):   # 30 m rasteri 10 m izgaraya getir
    return gdal.Warp("", os.path.join(RR, ad), format="MEM", outputBounds=(X0, Y0, X1, Y1), xRes=10, yRes=10,
                     resampleAlg=alg).ReadAsArray().astype("float64")
def yaz(ad, a):
    gt, (h, w) = izgara(10)
    d = gdal.GetDriverByName("GTiff").Create(os.path.join(RR, ad), w, h, 1, gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
    d.SetGeoTransform(gt); d.SetProjection(gdal.Open(os.path.join(RR, "dem_30m.tif")).GetProjection())
    d.GetRasterBand(1).WriteArray(a.astype("float32")); d.GetRasterBand(1).SetNoDataValue(-1); d = None
def odak(a, k):   # k x k hareketli ortalama
    p = np.pad(a, k // 2, mode="edge"); h, w = a.shape
    return sum(p[i:i + h, j:j + w] for i in range(k) for j in range(k)) / (k * k)
kes = lambda a: np.clip(a, 0, 1)

dem = oku10("dem_30m.tif"); egim = oku10("egim_derece.tif"); twi = oku10("twi.tif")
deniz = dem <= 0.5

# 1) ZEMIN (aluvyon vekili): alcak + duz alanlar. MTA haritasi olmadigi icin DEM'den turetilmis vekil.
egim_s = odak(egim, 9)                                     # 90 m'lik genel egim (bina gurultusunu bastirir)
zemin = np.where((dem <= 30) & (egim_s <= 5), 1.0, np.where((dem <= 60) & (egim_s <= 8), 0.5, 0.0))
zemin[deniz] = 0; yaz("zemin_aluvyon_vekil.tif", zemin)

# 2) ENKAZ: bina taban alani orani (2 m'de rasterlastir -> 10 m ortalama -> 50 m komsuluk)
b = mem(2, gdal.GDT_Byte)
bds = ogr.Open(os.path.join(R, "binalar.gpkg"))
gdal.RasterizeLayer(b, [1], bds.GetLayer(0), burn_values=[1])
kap = gdal.Warp("", b, format="MEM", xRes=10, yRes=10, resampleAlg="average", outputType=gdal.GDT_Float32).ReadAsArray().astype("float64")
b = None; kap = odak(kap, 5)
enkaz = kes(kap / 0.5); yaz("enkaz_bina_yogunluk.tif", enkaz)          # %50 ve uzeri doluluk = 1

# 3) DERE YAKINLIGI: 20 m icinde 1, 100 m'de 0
d = mem(10, gdal.GDT_Byte); ads = ogr.Open(os.path.join(R, "akarsular.gpkg")); al = ads.GetLayer(0)
al.SetAttributeFilter("waterway IN ('stream','river','drain','ditch','canal')")
gdal.RasterizeLayer(d, [1], al, burn_values=[1], options=["ALL_TOUCHED=TRUE"])
px = mem(10); gdal.ComputeProximity(d.GetRasterBand(1), px.GetRasterBand(1), ["VALUES=1", "DISTUNITS=GEO"])
mesafe = px.ReadAsArray().astype("float64")
dere = kes(1 - (mesafe - 20) / 80); yaz("dere_yakinlik.tif", dere)

# 4) SU BIRIKIMI (TWI) 6 -> 0, 14 -> 1
twi_n = kes((twi - 6) / 8); twi_n[deniz] = 0
# 5) Dik yamac (deprem sirasinda dusme/kayma): 10 derece -> 0, 25 derece -> 1
egim_r = kes((egim - 10) / 15)

# AGIRLIKLI CAKISTIRMA
risk_dep = 0.35 * zemin + 0.45 * enkaz + 0.20 * egim_r
risk_sel = 0.50 * twi_n + 0.50 * dere
risk_dep[deniz] = -1; risk_sel[deniz] = -1
yaz("risk_deprem.tif", risk_dep); yaz("risk_sel.tif", risk_sel)

# RISKI YOL PARCALARINA AKTAR (bas, orta, son noktadan en buyuk deger)
gt, _ = izgara(10)
def ornek(a, x, y):
    c = int((x - gt[0]) / 10); r = int((y - gt[3]) / -10)
    return max(float(a[min(max(r, 0), a.shape[0]-1), min(max(c, 0), a.shape[1]-1)]), 0.0)
src_ds = ogr.Open(os.path.join(R, "ag_yaya_parca.gpkg")); src = src_ds.GetLayer(0)
hedef = os.path.join(R, "ag_yaya_risk.gpkg")
if os.path.exists(hedef): os.remove(hedef)
ods = ogr.GetDriverByName("GPKG").CreateDataSource(hedef)
lyr = ods.CreateLayer("ag_yaya_risk", src.GetSpatialRef(), ogr.wkbLineString)
sd = src.GetLayerDefn()
for i in range(sd.GetFieldCount()): lyr.CreateField(sd.GetFieldDefn(i))
yeni = ["r_zemin", "r_enkaz", "r_egim", "r_twi", "r_dere", "risk_deprem", "risk_sel",
        "dep_ileri_dk", "dep_geri_dk", "sel_ileri_dk", "sel_geri_dk"]
for a in yeni: lyr.CreateField(ogr.FieldDefn(a, ogr.OFTReal))
K = 3.0   # ceza katsayisi: risk=1 olan yol 4 kat "pahali"
ods.StartTransaction(); defn = lyr.GetLayerDefn()
katman = {"r_zemin": zemin, "r_enkaz": enkaz, "r_egim": egim_r, "r_twi": twi_n, "r_dere": dere}
for f in src:
    g = f.GetGeometryRef(); n = g.GetPointCount()
    pts = [(g.GetX(0), g.GetY(0)), g.Centroid().GetPoints()[0][:2] if False else (g.Value(g.Length()/2).GetX(), g.Value(g.Length()/2).GetY()), (g.GetX(n-1), g.GetY(n-1))]
    o = ogr.Feature(defn); o.SetFrom(f)
    v = {k: max(ornek(a, *p) for p in pts) for k, a in katman.items()}
    for k, x in v.items(): o.SetField(k, round(x, 3))
    kopru = (f.GetField("bridge") or "") not in ("", "no"); tunel = (f.GetField("tunnel") or "") not in ("", "no")
    rd = 0.35 * v["r_zemin"] + 0.45 * v["r_enkaz"] + 0.20 * v["r_egim"] + (0.3 if kopru else 0) + (0.2 if tunel else 0)
    rs = 0.50 * v["r_twi"] + 0.50 * v["r_dere"] + (0.3 if tunel else 0)
    rd, rs = min(rd, 1.0), min(rs, 1.0)
    o.SetField("risk_deprem", round(rd, 3)); o.SetField("risk_sel", round(rs, 3))
    o.SetField("dep_ileri_dk", f.GetField("sure_ileri_dk") * (1 + K * rd)); o.SetField("dep_geri_dk", f.GetField("sure_geri_dk") * (1 + K * rd))
    o.SetField("sel_ileri_dk", f.GetField("sure_ileri_dk") * (1 + K * rs)); o.SetField("sel_geri_dk", f.GetField("sure_geri_dk") * (1 + K * rs))
    lyr.CreateFeature(o)
ods.CommitTransaction(); ods = None

# OZET
d = ogr.Open(hedef)
for col in ("risk_deprem", "risk_sel"):
    q = d.ExecuteSQL(f"SELECT SUM(uzunluk), SUM(CASE WHEN {col}>=0.6 THEN uzunluk ELSE 0 END), SUM(CASE WHEN {col}<0.3 THEN uzunluk ELSE 0 END) FROM ag_yaya_risk", dialect="SQLite")
    r = q.GetNextFeature(); print(f"{col}: yuksek(>=0.6) %{100*r.GetField(1)/r.GetField(0):.1f}  dusuk(<0.3) %{100*r.GetField(2)/r.GetField(0):.1f}"); d.ReleaseResultSet(q)
d = None
# mahalle bazinda ortalama deprem riski (uzunluk agirlikli)
md = ogr.Open(os.path.join(R, "mahalleler.gpkg")); ml = md.GetLayer(0); ml.SetAttributeFilter("ilce = 'Bayraklı'")
rd = ogr.Open(hedef); rl = rd.GetLayer(0); sonuc = []
for m in ml:
    rl.SetSpatialFilter(m.GetGeometryRef()); L = sd_ = ss = 0.0
    for f in rl:
        u = f.GetField("uzunluk"); L += u; sd_ += u * f.GetField("risk_deprem"); ss += u * f.GetField("risk_sel")
    if L: sonuc.append((m.GetField("name").replace(" Mahallesi", ""), m.GetField("nufus"), sd_ / L, ss / L))
print("En yuksek deprem riskli mahalleler (yol agi ortalamasi):")
for s in sorted(sonuc, key=lambda s: -s[2])[:6]: print(f"   {s[0]:<20} nufus {s[1]}  deprem {s[2]:.2f}  sel {s[3]:.2f}")
print("En yuksek sel riskli mahalleler:")
for s in sorted(sonuc, key=lambda s: -s[3])[:5]: print(f"   {s[0]:<20} sel {s[3]:.2f}")
