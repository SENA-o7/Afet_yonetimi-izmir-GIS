# -*- coding: utf-8 -*-
"""
12 - Belediye planlama ekrani icin nufus paketi (09'dan sonra calisir)

Problem: "Bayrakli nufusunun %X'i acil hastaneye 10 dk icinde ulasiyor; riskli yollar kapaninca %Y'ye dusuyor."
Uygulamanin belediye ekrani bu farki (X - Y) kapatacak mudahaleleri (yol guclendirme, gecici saglik noktasi)
telefonda yeniden hesaplar. Bunun icin her araç agi dugumune o dugumu kullanan bina nufusunu bagliyoruz.

  nufus_arac.json   mahalle: [adlar]
                    kayit:   [dugum, mahalle_no, nufus, yola_yurume_dk]   (ayni dugum + mahalle birlesik)
                    referans: 08 betiginin (tam ag) %X ve %Y degerleri - uygulama sonucuyla karsilastirma icin

Ayrica ayni hesabi uygulamanin (kirpilmis) grafinda Python ile yapip 08 sonucuyla karsilastiriyoruz.
"""
import os, json
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from osgeo import ogr, osr
ogr.UseExceptions()

P = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli"
D = os.path.join(P, "uygulama_verisi", "app", "data")
K, KAPANMA, YURUME_DK_M = 3, 0.8, 60 / 5000

utm = osr.SpatialReference(); utm.ImportFromEPSG(32635)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
w2u = osr.CoordinateTransformation(wgs, utm)

g = json.load(open(os.path.join(D, "graf_arac.json")))
xy = np.array([w2u.TransformPoint(lon, lat)[:2] for lat, lon in g["dugum"]])
agac = cKDTree(xy)

# ---------------------------------------------------------------- binalar -> dugum
bds = ogr.Open(os.path.join(P, "islenmis", "sonuclar", "bina_erisim.gpkg")); bl = bds.GetLayer(0)
bina = [(f.GetGeometryRef().GetX(), f.GetGeometryRef().GetY(), f.GetField("mahalle"), f.GetField("nufus") or 0,
         f.GetField("arac_normal_dk"), f.GetField("arac_kapanma_dk")) for f in bl]
bina = [b for b in bina if b[3] > 0]
w = np.array([b[3] for b in bina])
uzak, dugum = agac.query(np.array([b[:2] for b in bina]), distance_upper_bound=300)
ok = np.isfinite(uzak)
ek = np.where(ok, uzak, 0) * YURUME_DK_M

ref = lambda i: 100 * w[np.array([b[i] is not None and b[i] <= 10 for b in bina])].sum() / w.sum()
referans = {"normal": round(ref(4), 1), "kapanma": round(ref(5), 1), "nufus": round(w.sum())}
print(f"08 (tam ag):  normal %{referans['normal']}  kapanma %{referans['kapanma']}  nufus {referans['nufus']:,}")

mahalle = sorted({b[2] for b in bina})
mno = {m: i for i, m in enumerate(mahalle)}
grup = {}
for (x, y, m, n, *_), d, e, o in zip(bina, dugum, ek, ok):
    if not o: continue                                     # yola 300 m'den uzak bina (agin disi)
    k = (int(d), mno[m]); s = grup.setdefault(k, [0.0, 0.0]); s[0] += n; s[1] += n * e
kayit = [[d, m, round(n, 1), round(se / n, 2)] for (d, m), (n, se) in grup.items()]
json.dump({"mahalle": mahalle, "kayit": kayit, "referans": referans},
          open(os.path.join(D, "nufus_arac.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"nufus_arac.json: {len(kayit)} kayit, {len(mahalle)} mahalle, agin disinda kalan nufus %{100 * w[~ok].sum() / w.sum():.2f}")

# ---------------------------------------------------------------- dogrulama: ayni hesap uygulama grafinda
h = json.load(open(os.path.join(D, "hedefler.json"), encoding="utf-8"))["hastane"]
hd = np.unique(agac.query(np.array([w2u.TransformPoint(lon, lat)[:2] for lat, lon in (t["k"] for t in h)]))[1])
a, b, sure, risk = [], [], [], []
for e in g["kenar"]:
    a.append(e[0]); b.append(e[1]); sure.append(e[2]); risk.append(e[3])
    if e[5] == 0: a.append(e[1]); b.append(e[0]); sure.append(e[2]); risk.append(e[3])
a, b, sure, risk = map(np.array, (a, b, sure, risk)); n = len(xy)

def erisim(kapanma):
    m = (risk < KAPANMA) if kapanma else np.ones(len(a), bool)
    c = sure * (1 + K * risk) if kapanma else sure
    # scipy ayni iki dugum arasindaki kenarlari toplar -> once en ucuzu sec
    sira = np.lexsort((c[m], b[m], a[m])); aa, bb, cc, ss = a[m][sira], b[m][sira], c[m][sira], sure[m][sira]
    ilk = np.r_[True, (aa[1:] != aa[:-1]) | (bb[1:] != bb[:-1])]
    aa, bb, cc, ss = aa[ilk], bb[ilk], cc[ilk], ss[ilk]
    dist, onceki = dijkstra(csr_matrix((cc, (bb, aa)), shape=(n, n)), indices=hd, min_only=True, return_predecessors=True)[:2]
    idx = {(u, v): i for i, (u, v) in enumerate(zip(aa, bb))}
    t = np.full(n, np.inf)
    for v in np.argsort(dist):
        if not np.isfinite(dist[v]): break
        t[v] = 0.0 if onceki[v] < 0 else t[onceki[v]] + ss[idx[(v, onceki[v])]]
    nn = np.array([k[2] for k in kayit]); tt = t[[k[0] for k in kayit]] + np.array([k[3] for k in kayit])
    return 100 * nn[tt <= 10].sum() / referans["nufus"]

print(f"uygulama grafi: normal %{erisim(False):.1f}  kapanma %{erisim(True):.1f}  ({len(hd)} hastane dugumu)")
