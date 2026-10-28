# -*- coding: utf-8 -*-
"""
08 - Ag analizi: en kisa / en guvenli rota, hastane ve toplanma alani erisimi, izokronlar

Mantik
  * Yol agini bir GRAF'a ceviriyoruz: her koseden (vertex) bir DUGUM, ardisik iki kose arasi bir KENAR.
    (Yollarin kesistigi koseler ortak oldugu icin kavsaklar kendiliginden baglanir.)
  * Her kenarin iki yonu ayri: ileri / geri (yaya: Tobler yokus etkisi, arac: tek yon kurali).
  * Maliyet:  normal  = sure (dk)
              guvenli = sure x (1 + k x risk)       -> "genellestirilmis maliyet"
  * Dijkstra'yi HEDEFLERDEN (toplanma alani / acil hastane) geriye dogru tek seferde calistiriyoruz
    (cok kaynakli Dijkstra). Boylece her dugum icin "en yakin hedefe" maliyet tek turda bulunur.
  * Nufus: mahalle nufusu bina taban alanina gore binalara dagitilir (dasimetrik yontem).
"""
import os, math
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
from osgeo import gdal, ogr, osr
gdal.UseExceptions(); ogr.UseExceptions()

R = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis"
SONUC = os.path.join(R, "sonuclar"); os.makedirs(SONUC, exist_ok=True)
K = 3.0                      # ceza katsayisi
YURUME_DK_M = 60 / 5000      # yola ulasana kadar yurume: 5 km/sa -> dakika/metre
ESIKLER = (5, 10, 15)
SRS = osr.SpatialReference(); SRS.ImportFromEPSG(32635)


# ============================================================ 1) GRAF KURMA
class Graf:
    def __init__(self):
        self.kimlik = {}; self.xy = []; self.kenar = []     # kenar: (a, b, sure, risk, uzunluk)

    def dugum(self, x, y):
        k = (round(x, 2), round(y, 2))
        if k not in self.kimlik:
            self.kimlik[k] = len(self.xy); self.xy.append(k)
        return self.kimlik[k]

    def tamamla(self):
        self.xy = np.array(self.xy)
        e = pd.DataFrame(self.kenar, columns=["a", "b", "sure", "risk", "uzunluk"])
        e = e[e.a != e.b]
        # ayni iki dugum arasinda birden fazla kenar varsa en hizlisini tut
        self.e = e.loc[e.groupby(["a", "b"]).sure.idxmin()].reset_index(drop=True)
        n = len(self.xy)
        # en buyuk bagli bilesen (ana ag); kopuk adaciklara noktalari yapistirmiyoruz
        g = csr_matrix((np.ones(len(self.e)), (self.e.a, self.e.b)), shape=(n, n))
        _, etiket = connected_components(g, directed=True, connection="weak")
        self.ana = etiket == np.bincount(etiket).argmax()
        self.agac = cKDTree(self.xy[self.ana]); self.ana_id = np.where(self.ana)[0]
        print(f"   dugum {n}, kenar {len(self.e)}, ana bilesen %{100 * self.ana.mean():.1f}")

    def yakin(self, xy, en_fazla=200):
        d, i = self.agac.query(np.asarray(xy), distance_upper_bound=en_fazla)
        ok = np.isfinite(d)
        return np.where(ok, self.ana_id[np.minimum(i, len(self.ana_id) - 1)], -1), d

    def hedeften(self, hedefler, maliyet, acik=None):
        """Cok kaynakli Dijkstra (ters graf uzerinde): her dugumden en yakin hedefe.
        Ayrica secilen yol boyunca GERCEK sure, risk x uzunluk ve uzunluk toplanir.
        acik: kenar maskesi; False olan kenarlar KAPALI sayilir (sert kisit, ornegin enkaz)."""
        n = len(self.xy); e = self.e if acik is None else self.e[acik].reset_index(drop=True)
        maliyet = maliyet if acik is None else maliyet[acik]
        gt = csr_matrix((maliyet, (e.b, e.a)), shape=(n, n))        # ters yonlu graf
        dist, onceki, kaynak = dijkstra(gt, directed=True, indices=np.unique(hedefler),
                                        min_only=True, return_predecessors=True)
        # aux degerleri: once dugum siralamasi (yakindan uzaga), sonra onceki dugumden birikim
        idx = {(a, b): i for i, (a, b) in enumerate(zip(e.a.values, e.b.values))}
        sure = np.full(n, np.nan); rl = np.full(n, np.nan); L = np.full(n, np.nan)
        hedef_set = set(np.unique(hedefler).tolist())
        for v in np.argsort(dist):
            if not np.isfinite(dist[v]): break
            if v in hedef_set or onceki[v] < 0:
                sure[v] = rl[v] = L[v] = 0.0; continue
            u = onceki[v]; j = idx[(v, u)]                         # orijinal yon: v -> u
            sure[v] = sure[u] + e.sure.values[j]
            rl[v] = rl[u] + e.risk.values[j] * e.uzunluk.values[j]
            L[v] = L[u] + e.uzunluk.values[j]
        return dict(maliyet=dist, onceki=onceki, kaynak=kaynak, sure=sure,
                    risk=np.where(L > 0, rl / np.where(L > 0, L, 1), 0.0), uzunluk=L)

    def rota(self, v, sonuc):
        yol = [v]
        while sonuc["onceki"][yol[-1]] >= 0: yol.append(sonuc["onceki"][yol[-1]])
        return [tuple(self.xy[i]) for i in yol]


def yaya_grafi():
    g = Graf(); ds = ogr.Open(os.path.join(R, "ag_yaya_risk.gpkg"))
    for f in ds.GetLayer(0):
        geo = f.GetGeometryRef(); p = geo.GetPoints(); Ltop = geo.Length() or 1
        for (x1, y1, *_), (x2, y2, *_) in zip(p, p[1:]):
            a, b = g.dugum(x1, y1), g.dugum(x2, y2); u = math.hypot(x2 - x1, y2 - y1); fr = u / Ltop
            g.kenar.append((a, b, f.GetField("sure_ileri_dk") * fr, f.GetField("risk_deprem"), u))
            g.kenar.append((b, a, f.GetField("sure_geri_dk") * fr, f.GetField("risk_deprem"), u))
    g.tamamla(); return g


HIZ = {"motorway": 90, "motorway_link": 60, "trunk": 60, "trunk_link": 40, "primary": 50, "primary_link": 35,
       "secondary": 40, "secondary_link": 30, "tertiary": 35, "tertiary_link": 30, "residential": 25,
       "unclassified": 25, "road": 25, "living_street": 15, "service": 15}


def arac_grafi():
    g = Graf(); ds = ogr.Open(os.path.join(R, "ag_arac.gpkg"))
    rd = gdal.Open(os.path.join(R, "raster", "risk_deprem.tif")); rgt = rd.GetGeoTransform(); ra = rd.ReadAsArray()
    def risk(x, y):
        c = int((x - rgt[0]) / rgt[1]); r = int((y - rgt[3]) / rgt[5])
        return max(float(ra[min(max(r, 0), ra.shape[0] - 1), min(max(c, 0), ra.shape[1] - 1)]), 0.0)
    for f in ds.GetLayer(0):
        hw = f.GetField("highway"); v = HIZ.get(hw, 25)
        try: v = min(v, float((f.GetField("maxspeed") or "").split()[0]))
        except (ValueError, IndexError): pass         # maxspeed bos ya da sayi degil -> tablo hizi
        tek = (f.GetField("oneway") or "") in ("yes", "true", "1") or (f.GetField("junction") or "") in ("roundabout", "circular")
        ters = (f.GetField("oneway") or "") == "-1"
        kopru = 0.3 if (f.GetField("bridge") or "no") != "no" else 0.0
        geo = f.GetGeometryRef(); p = geo.GetPoints()
        for (x1, y1, *_), (x2, y2, *_) in zip(p, p[1:]):
            a, b = g.dugum(x1, y1), g.dugum(x2, y2); u = math.hypot(x2 - x1, y2 - y1)
            t = u / 1000 / v * 60; rk = min(1.0, risk((x1 + x2) / 2, (y1 + y2) / 2) + kopru)
            if not ters: g.kenar.append((a, b, t, rk, u))
            if not tek: g.kenar.append((b, a, t, rk, u))
    g.tamamla(); return g


# ============================================================ 2) BINALAR VE NUFUS (dasimetrik)
print("1) Binalara nufus dagitiliyor ...")
mds = ogr.Open(os.path.join(R, "mahalleler.gpkg")); ml = mds.GetLayer(0); ml.SetAttributeFilter("ilce = 'Bayraklı'")
mahalle = [(m.GetField("name").replace(" Mahallesi", ""), m.GetField("nufus"), m.GetGeometryRef().Clone()) for m in ml]
bds = ogr.Open(os.path.join(R, "binalar.gpkg")); bl = bds.GetLayer(0)
bina = []
for ad, nuf, geo in mahalle:
    bl.SetSpatialFilter(geo); kayit = []
    for b in bl:
        g = b.GetGeometryRef(); c = g.PointOnSurface()
        if c.Within(geo): kayit.append((ad, c.GetX(), c.GetY(), g.GetArea()))
    alan = sum(k[3] for k in kayit) or 1
    for k in kayit: bina.append((*k, (nuf or 0) * k[3] / alan))
B = pd.DataFrame(bina, columns=["mahalle", "x", "y", "alan", "nufus"])
print(f"   Bayrakli'da {len(B)} bina, dagitilan nufus {B.nufus.sum():,.0f}")


def kapsam(dk, agirlik):
    ok = np.isfinite(dk)
    return {e: 100 * agirlik[ok & (dk <= e)].sum() / agirlik.sum() for e in ESIKLER}


# ============================================================ 3) YAYA -> TOPLANMA ALANI
print("2) Yaya agi kuruluyor ...")
Y = yaya_grafi()
tds = ogr.Open(os.path.join(R, "toplanma_alanlari.gpkg")); tl = tds.GetLayer(0)
T = [(f.GetGeometryRef().GetX(), f.GetGeometryRef().GetY(), f"{f.GetField('MAHALLE')} - {f.GetField('ADI')}") for f in tl]
t_dugum, _ = Y.yakin([(x, y) for x, y, _ in T]); t_ad = {d: a for d, (_, _, a) in zip(t_dugum, T) if d >= 0}
hedef = t_dugum[t_dugum >= 0]
print(f"   {len(hedef)}/{len(T)} toplanma alani aga baglandi")
sure = Y.e.sure.values; rsk = Y.e.risk.values
yn = Y.hedeften(hedef, sure)                           # en kisa (en hizli)
yg = Y.hedeften(hedef, sure * (1 + K * rsk))           # en guvenli (deprem)
# Toplanma alaninin KENDI riski: alanin bulundugu yerdeki deprem riski (zemin + cevredeki bina yogunlugu)
rd = gdal.Open(os.path.join(R, "raster", "risk_deprem.tif")); rgt = rd.GetGeoTransform(); ra = rd.ReadAsArray()
def risk_noktada(x, y):
    c = int((x - rgt[0]) / rgt[1]); r = int((y - rgt[3]) / rgt[5]); return max(float(ra[r, c]), 0.0)
T_risk = np.array([risk_noktada(x, y) for x, y, _ in T])
katman_satir = [(x, y, a, rk) for (x, y, a), rk in zip(T, T_risk)]
guvenli_alan = t_dugum[(t_dugum >= 0) & (T_risk < 0.7)]
print(f"   toplanma alanlarinin %{100 * (T_risk >= 0.7).mean():.0f}'i yuksek riskli zeminde/yogun yapilasmada (risk>=0.7)")

# Senaryo C - KAPANMA: deprem riski >= 0.8 olan yollar enkazla kapanir (sert kisit)
#                      ve sadece riski < 0.7 olan toplanma alanlari kabul edilir
acik_y = rsk < 0.8
yk = Y.hedeften(guvenli_alan, sure * (1 + K * rsk), acik=acik_y)
print(f"   kapanma senaryosu: yaya aginin %{100 * (1 - acik_y.mean()):.1f}'i kapali")

b_d, b_m = Y.yakin(B[["x", "y"]].values)
ok = b_d >= 0; erisim = b_m * YURUME_DK_M
for ad, s in (("yaya_normal", yn), ("yaya_guvenli", yg), ("yaya_kapanma", yk)):
    B[ad + "_dk"] = np.where(ok, s["sure"][np.maximum(b_d, 0)] + erisim, np.nan)
    B[ad + "_risk"] = np.where(ok, s["risk"][np.maximum(b_d, 0)], np.nan)

# duyarlilik: k = 1, 3, 5
print("   duyarlilik analizi ...")
duyarlilik = []
for k in (0, 1, 3, 5):
    s = yn if k == 0 else (yg if k == K else Y.hedeften(hedef, sure * (1 + k * rsk)))
    t = s["sure"][np.maximum(b_d, 0)] + erisim; r = s["risk"][np.maximum(b_d, 0)]; w = B.nufus.values * ok
    duyarlilik.append((k, np.nansum(t * w) / w.sum(), np.nansum(r * w) / w.sum()))

# ============================================================ 4) ARAC -> ACIL HASTANE
print("3) Arac agi kuruluyor ...")
A = arac_grafi()
hds = ogr.Open(os.path.join(R, "hastaneler.gpkg")); hl = hds.GetLayer(0); hl.SetAttributeFilter("acil = 1")
H = [(f.GetGeometryRef().GetX(), f.GetGeometryRef().GetY(), f.GetField("name")) for f in hl]
h_dugum, _ = A.yakin([(x, y) for x, y, _ in H]); hedef_h = h_dugum[h_dugum >= 0]
print(f"   {len(hedef_h)}/{len(H)} acil hastane aga baglandi")
an = A.hedeften(hedef_h, A.e.sure.values)
aa = A.hedeften(hedef_h, A.e.sure.values * (1 + K * A.e.risk.values))
acik_a = A.e.risk.values < 0.8                                   # enkazla kapanan yollar
ak = A.hedeften(hedef_h, A.e.sure.values * (1 + K * A.e.risk.values), acik=acik_a)
print(f"   kapanma senaryosu: arac aginin %{100 * (1 - acik_a.mean()):.1f}'i kapali")
a_d, a_m = A.yakin(B[["x", "y"]].values, en_fazla=300); oka = a_d >= 0
for ad, s in (("arac_normal", an), ("arac_afet", aa), ("arac_kapanma", ak)):
    B[ad + "_dk"] = np.where(oka, s["sure"][np.maximum(a_d, 0)] + a_m * YURUME_DK_M, np.nan)

# ============================================================ 5) CIKTILAR
def katman_yaz(dosya, ad, gtip, alanlar, satirlar):
    yol = os.path.join(SONUC, dosya)
    if os.path.exists(yol): os.remove(yol)
    ds = ogr.GetDriverByName("GPKG").CreateDataSource(yol); l = ds.CreateLayer(ad, SRS, gtip)
    for a, t in alanlar: l.CreateField(ogr.FieldDefn(a, t))
    ds.StartTransaction()
    for geo, deger in satirlar:
        f = ogr.Feature(l.GetLayerDefn()); f.SetGeometry(geo)
        for (a, _), v in zip(alanlar, deger):
            if v is not None and not (isinstance(v, float) and math.isnan(v)): f.SetField(a, v)
        l.CreateFeature(f)
    ds.CommitTransaction(); ds = None

def nokta(x, y):
    p = ogr.Geometry(ogr.wkbPoint); p.AddPoint_2D(float(x), float(y)); return p

def cizgi(pts):
    l = ogr.Geometry(ogr.wkbLineString)
    for x, y in pts: l.AddPoint_2D(float(x), float(y))
    return l

# 5a) bina bazli erisim (nokta)
alan_b = [("mahalle", ogr.OFTString), ("nufus", ogr.OFTReal), ("yaya_normal_dk", ogr.OFTReal),
          ("yaya_guvenli_dk", ogr.OFTReal), ("yaya_kapanma_dk", ogr.OFTReal), ("yaya_normal_risk", ogr.OFTReal),
          ("yaya_guvenli_risk", ogr.OFTReal), ("yaya_kapanma_risk", ogr.OFTReal),
          ("arac_normal_dk", ogr.OFTReal), ("arac_afet_dk", ogr.OFTReal), ("arac_kapanma_dk", ogr.OFTReal)]
katman_yaz("bina_erisim.gpkg", "bina_erisim", ogr.wkbPoint, alan_b,
           ((nokta(r.x, r.y), [r.mahalle, round(r.nufus, 2)] + [float(getattr(r, a)) for a, _ in alan_b[2:]])
            for r in B.itertuples()))

# toplanma alanlari + kendi riskleri
katman_yaz("toplanma_risk.gpkg", "toplanma_risk", ogr.wkbPoint,
           [("ad", ogr.OFTString), ("risk_deprem", ogr.OFTReal), ("guvenli", ogr.OFTInteger)],
           ((nokta(x, y), [a, round(rk, 2), int(rk < 0.7)]) for x, y, a, rk in katman_satir))

# 5b) ornek rotalar: riskli mahallelerde, kapanma senaryosunda rotanin EN COK degistigi binadan
ORNEK = ["Çay", "Tepekule", "Adalet", "Mansuroğlu", "Osmangazi", "R.Şevket İnce"]
rota_satir, bas_satir, tablo = [], [], []
for ad, _, geo in mahalle:
    if ad not in ORNEK: continue
    g = B[(B.mahalle == ad) & (B.nufus > 0) & B.yaya_kapanma_dk.notna() & (B.yaya_normal_dk > 1)]
    if g.empty: continue
    v = int(b_d[(g.yaya_kapanma_dk - g.yaya_normal_dk).idxmax()])
    for tip, s in (("en_kisa", yn), ("en_guvenli", yg), ("kapanma", yk)):
        pts = Y.rota(v, s); hedef_ad = t_ad.get(int(s["kaynak"][v]), "?")
        rota_satir.append((cizgi(pts), [ad, tip, round(s["sure"][v], 1), round(s["uzunluk"][v]), round(s["risk"][v], 2), hedef_ad]))
        tablo.append((ad, tip, s["sure"][v], s["uzunluk"][v], s["risk"][v], hedef_ad))
    bas_satir.append((nokta(*Y.xy[v]), [ad]))
katman_yaz("ornek_rotalar.gpkg", "ornek_rotalar", ogr.wkbLineString,
           [("mahalle", ogr.OFTString), ("tip", ogr.OFTString), ("sure_dk", ogr.OFTReal), ("uzunluk_m", ogr.OFTReal),
            ("ort_risk", ogr.OFTReal), ("hedef", ogr.OFTString)], rota_satir)
katman_yaz("rota_baslangic.gpkg", "rota_baslangic", ogr.wkbPoint, [("mahalle", ogr.OFTString)], bas_satir)

# 5c) izokronlar: 50 m izgara, her hucre en yakin dugumun suresi + yola yurume
#     Yerlesim maskesi: 50 m hucrede bina varsa (+1 hucre genisletme) -> bos dag/orman boyanmaz
_m = gdal.GetDriverByName("MEM").Create("", 282, 300, 1, gdal.GDT_Byte)
_m.SetGeoTransform([506700, 50, 0, 4267400, 0, -50]); _m.SetProjection(SRS.ExportToWkt())
bl.SetSpatialFilter(None)
gdal.RasterizeLayer(_m, [1], bds.GetLayer(0), burn_values=[1], options=["ALL_TOUCHED=TRUE"])
_y = np.pad(_m.ReadAsArray() > 0, 1)
YERLESIM = sum(_y[i:i + 300, j:j + 282] for i in range(3) for j in range(3)) > 0


def izokron(graf, sonuc, dosya, en_fazla):
    x0, y0, x1, y1, px = 506700, 4252400, 520800, 4267400, 50
    xs = np.arange(x0 + px / 2, x1, px); ys = np.arange(y1 - px / 2, y0, -px)
    gx, gy = np.meshgrid(xs, ys)
    d, m = graf.yakin(np.c_[gx.ravel(), gy.ravel()], en_fazla=en_fazla)
    t = np.where(d >= 0, sonuc["sure"][np.maximum(d, 0)] + m * YURUME_DK_M, np.nan)
    # aga bagli ama hicbir hedefe yol bulunamayan hucre = "ulasilamiyor" (5)
    sinif = np.select([t <= 5, t <= 10, t <= 15, t > 15, (d >= 0) & np.isnan(t)], [1, 2, 3, 4, 5], 0)
    sinif = np.where(YERLESIM.ravel(), sinif, 0).reshape(gx.shape).astype("uint8")   # sadece yerlesik alan
    mem = gdal.GetDriverByName("MEM").Create("", len(xs), len(ys), 1, gdal.GDT_Byte)
    mem.SetGeoTransform([x0, px, 0, y1, 0, -px]); mem.SetProjection(SRS.ExportToWkt())
    mem.GetRasterBand(1).WriteArray(sinif); mem.GetRasterBand(1).SetNoDataValue(0)
    yol = os.path.join(SONUC, dosya)
    if os.path.exists(yol): os.remove(yol)
    ds = ogr.GetDriverByName("GPKG").CreateDataSource(yol); l = ds.CreateLayer(dosya[:-5], SRS, ogr.wkbPolygon)
    l.CreateField(ogr.FieldDefn("sinif", ogr.OFTInteger)); l.CreateField(ogr.FieldDefn("etiket", ogr.OFTString))
    gdal.Polygonize(mem.GetRasterBand(1), mem.GetRasterBand(1), l, 0)
    etiket = {1: "0-5 dk", 2: "5-10 dk", 3: "10-15 dk", 4: "15 dk ustu", 5: "Ulasilamiyor"}
    for f in l: f.SetField("etiket", etiket[f.GetField("sinif")]); l.SetFeature(f)
    ds = None

izokron(A, an, "izokron_arac_hastane_normal.gpkg", 300)
izokron(A, aa, "izokron_arac_hastane_deprem.gpkg", 300)
izokron(Y, yn, "izokron_yaya_toplanma_normal.gpkg", 150)
izokron(Y, yk, "izokron_yaya_toplanma_kapanma.gpkg", 150)
izokron(A, ak, "izokron_arac_hastane_kapanma.gpkg", 300)

# 5d) mahalle ozet tablosu
satirlar = []
for ad, g in B.groupby("mahalle"):
    w = g.nufus.values; n = w.sum() or 1
    satirlar.append(dict(mahalle=ad, nufus=round(n),
        yaya_ort_dk=np.nansum(g.yaya_normal_dk * w) / n, yaya_guvenli_ort_dk=np.nansum(g.yaya_guvenli_dk * w) / n,
        risk_en_kisa=np.nansum(g.yaya_normal_risk * w) / n, risk_en_guvenli=np.nansum(g.yaya_guvenli_risk * w) / n,
        yaya_kapanma_ort_dk=np.nansum(g.yaya_kapanma_dk * w) / n,
        toplanmaya_ulasamayan_kapanma_yuzde=100 * w[g.yaya_kapanma_dk.isna().values].sum() / n,
        arac_ort_dk=np.nansum(g.arac_normal_dk * w) / n, arac_kapanma_ort_dk=np.nansum(g.arac_kapanma_dk * w) / n,
        hastane_10dk_disi_yuzde=100 * w[~(g.arac_normal_dk <= 10)].sum() / n,
        hastane_10dk_disi_kapanma_yuzde=100 * w[~(g.arac_kapanma_dk <= 10)].sum() / n))
M = pd.DataFrame(satirlar).round(2).sort_values("risk_en_kisa", ascending=False)
M.to_csv(os.path.join(SONUC, "mahalle_ozet.csv"), index=False, encoding="utf-8-sig", sep=";", decimal=",")

# ============================================================ 6) RAPOR OZETI
w = B.nufus.values; print("\n================ SONUCLAR (Bayrakli nufusu, bina bazli) ================")
for ad in ("yaya_normal", "yaya_guvenli", "yaya_kapanma", "arac_normal", "arac_afet", "arac_kapanma"):
    k = kapsam(B[ad + "_dk"].values, w); ulasamaz = 100 * w[B[ad + "_dk"].isna().values].sum() / w.sum()
    print(f"{ad:<14} 5dk %{k[5]:5.1f} | 10dk %{k[10]:5.1f} | 15dk %{k[15]:5.1f} | ort {np.nansum(B[ad + '_dk'] * w) / w.sum():.1f} dk | ulasamayan %{ulasamaz:.1f}")
print(f"\nYaya ort. risk  en kisa: {np.nansum(B.yaya_normal_risk * w) / w.sum():.3f}   en guvenli: {np.nansum(B.yaya_guvenli_risk * w) / w.sum():.3f}"
      f"   kapanma: {np.nansum(B.yaya_kapanma_risk * w) / w.sum():.3f}")
print("\nDuyarlilik (k -> ort. yurume dk, ort. maruz kalinan risk):")
for k, t, r in duyarlilik: print(f"   k={k}: {t:.2f} dk, risk {r:.3f}")
print("\nOrnek rotalar:")
for r in tablo: print(f"   {r[0]:<14} {r[1]:<11} {r[2]:5.1f} dk {r[3]:6.0f} m  risk {r[4]:.2f}  -> {r[5]}")
print("\nMahalle ozeti (ilk 8):"); print(M.head(8).to_string(index=False))
