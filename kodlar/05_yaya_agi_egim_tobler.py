import math, os
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions(); ogr.UseExceptions()
R = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis"
PARCA = 25.0

# 1) DEM'i oku ve 3x3 hareketli ortalamayla yumusat (DSM gurultusunu azaltmak icin)
dem = gdal.Open(os.path.join(R, "raster", "dem_30m.tif"))
gt = dem.GetGeoTransform(); z = dem.ReadAsArray().astype("float64")
p = np.pad(z, 1, mode="edge")
zs = sum(p[i:i + z.shape[0], j:j + z.shape[1]] for i in range(3) for j in range(3)) / 9.0

def yukseklik(x, y):
    # bilinear ornekleme: noktanin cevresindeki 4 piksel merkezinin agirlikli ortalamasi
    c = (x - gt[0]) / gt[1] - 0.5; r = (y - gt[3]) / gt[5] - 0.5
    c0, r0 = int(math.floor(c)), int(math.floor(r)); dc, dr = c - c0, r - r0
    c0 = min(max(c0, 0), zs.shape[1] - 2); r0 = min(max(r0, 0), zs.shape[0] - 2)
    a = zs[r0:r0 + 2, c0:c0 + 2]
    return (a[0, 0] * (1 - dc) * (1 - dr) + a[0, 1] * dc * (1 - dr) + a[1, 0] * (1 - dc) * dr + a[1, 1] * dc * dr)

def tobler(s):
    return 6.0 * math.exp(-3.5 * abs(s + 0.05))   # km/sa; s = egim (tan)

def parcala(pts):
    # cizgiyi en fazla PARCA metrelik parcalara bol; ara koseleri koru
    out, cur, kalan = [], [pts[0]], PARCA
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        d = math.hypot(x2 - x1, y2 - y1); t0 = 0.0
        while d - t0 > kalan + 1e-9:
            t0 += kalan; f = t0 / d
            q = (x1 + (x2 - x1) * f, y1 + (y2 - y1) * f)
            cur.append(q); out.append(cur); cur = [q]; kalan = PARCA
        kalan -= (d - t0); cur.append((x2, y2))
    if len(cur) > 1: out.append(cur)
    # cok kisa son parcayi oncekine ekle
    if len(out) > 1 and sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(out[-1], out[-1][1:])) < 5:
        out[-2] = out[-2] + out[-1][1:]; out.pop()
    return out

src_ds = ogr.Open(os.path.join(R, "ag_yaya.gpkg")); src = src_ds.GetLayer(0)
hedef = os.path.join(R, "ag_yaya_parca.gpkg")
if os.path.exists(hedef): os.remove(hedef)
drv = ogr.GetDriverByName("GPKG"); ods = drv.CreateDataSource(hedef)
lyr = ods.CreateLayer("ag_yaya_parca", src.GetSpatialRef(), ogr.wkbLineString)
alanlar = [("osm_id", ogr.OFTString), ("highway", ogr.OFTString), ("name", ogr.OFTString),
           ("bridge", ogr.OFTString), ("tunnel", ogr.OFTString),
           ("uzunluk", ogr.OFTReal), ("z_bas", ogr.OFTReal), ("z_son", ogr.OFTReal),
           ("egim", ogr.OFTReal), ("egim_yuzde", ogr.OFTReal),
           ("hiz_ileri", ogr.OFTReal), ("hiz_geri", ogr.OFTReal),
           ("sure_ileri_dk", ogr.OFTReal), ("sure_geri_dk", ogr.OFTReal), ("sure_duz_dk", ogr.OFTReal)]
for a, t in alanlar: lyr.CreateField(ogr.FieldDefn(a, t))
defn = lyr.GetLayerDefn(); ods.StartTransaction()
n = 0; egimler = []
for f in src:
    g = f.GetGeometryRef()
    parts = [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())] if g.GetGeometryCount() else [g]
    kopru = (f.GetField("bridge") or "") not in ("", "no") or (f.GetField("tunnel") or "") not in ("", "no")
    for part in parts:
        pts = [(part.GetX(i), part.GetY(i)) for i in range(part.GetPointCount())]
        if len(pts) < 2: continue
        if kopru:   # kopru/tunel: egim tum yolun iki ucu arasindaki duz cizgiden
            toplam = sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:])) or 1
            s_sabit = (yukseklik(*pts[-1]) - yukseklik(*pts[0])) / toplam
        for seg in parcala(pts):
            L = sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(seg, seg[1:]))
            if L < 0.01: continue
            z1, z2 = yukseklik(*seg[0]), yukseklik(*seg[-1])
            s = s_sabit if kopru else (z2 - z1) / L
            s = max(min(s, 0.6), -0.6)            # %60'tan dik degerler olcum hatasi kabul edilir
            v1, v2 = tobler(s), tobler(-s)
            if f.GetField("highway") == "steps": v1, v2 = min(v1, 3.0), min(v2, 3.0)
            o = ogr.Feature(defn)
            for a in ("osm_id", "highway", "name", "bridge", "tunnel"): o.SetField(a, f.GetField(a))
            o.SetField("uzunluk", round(L, 2)); o.SetField("z_bas", round(z1, 1)); o.SetField("z_son", round(z2, 1))
            o.SetField("egim", round(s, 4)); o.SetField("egim_yuzde", round(abs(s) * 100, 1))
            o.SetField("hiz_ileri", round(v1, 2)); o.SetField("hiz_geri", round(v2, 2))
            o.SetField("sure_ileri_dk", L / 1000 / v1 * 60); o.SetField("sure_geri_dk", L / 1000 / v2 * 60)
            o.SetField("sure_duz_dk", L / 1000 / 5.0 * 60)
            ln = ogr.Geometry(ogr.wkbLineString)
            for x, y in seg: ln.AddPoint_2D(x, y)
            o.SetGeometry(ln); lyr.CreateFeature(o); n += 1; egimler.append((abs(s), L))
ods.CommitTransaction()
e = np.array(egimler); L = e[:, 1].sum()
print("parca sayisi:", n, " toplam ag uzunlugu km:", round(L / 1000, 1))
for a, b in [(0, .05), (.05, .10), (.10, .15), (.15, .25), (.25, 1)]:
    m = (e[:, 0] >= a) & (e[:, 0] < b); print(f"  egim %{int(a*100)}-%{int(b*100)}: ag uzunlugunun %{100*e[m,1].sum()/L:.1f}")
ods = None
d = ogr.Open(hedef)
for r in d.ExecuteSQL("SELECT SUM(sure_duz_dk), SUM(sure_ileri_dk), SUM(sure_geri_dk), AVG(hiz_ileri) FROM ag_yaya_parca", dialect="SQLite"):
    print("toplam sure (dk) duz 5km/sa:", round(r.GetField(0)), " ileri:", round(r.GetField(1)), " geri:", round(r.GetField(2)), " ort hiz:", round(r.GetField(3), 2))
for r in d.ExecuteSQL("SELECT name, AVG(egim_yuzde), SUM(uzunluk) FROM ag_yaya_parca WHERE name IS NOT NULL GROUP BY name HAVING SUM(uzunluk) > 300 ORDER BY 2 DESC LIMIT 6", dialect="SQLite"):
    print("  dik sokak:", r.GetField(0), "ort egim %", round(r.GetField(1), 1), "uzunluk", round(r.GetField(2)))
