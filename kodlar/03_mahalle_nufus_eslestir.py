import os
from osgeo import ogr
ogr.UseExceptions()
R = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis"
nufus = {"Osmangazi":25199,"Manavkuyu":24299,"Mansuroğlu":19879,"R.Şevket İnce":19212,"Yamanlar":18816,
 "Adalet":18788,"Gümüşpala":15636,"Onur":15304,"Tepekule":14494,"Org.Nafiz Gürman":14003,"Cengizhan":13178,
 "Emek":12686,"Postacılar":12647,"Soğukkuyu":11894,"Fuat Edip Baksı":11193,"Çiçek":10030,"Muhittin Erener":8348,
 "Alpaslan":8200,"Çay":7974,"Bayraklı":6332,"Körfez":5929,"75. Yıl":3313,"Doğançay":2286,"Turan":219}
print("tablo toplami:", sum(nufus.values()))
def norm(s):
    return s.replace(" Mahallesi","").replace(".","").replace(" ","").upper()
nn = {norm(k): (k, v) for k, v in nufus.items()}
pds = ogr.Open(os.path.join(R, "proje.gpkg")); _ilf = pds.GetLayerByName("ilce_siniri").GetNextFeature(); ilce = _ilf.GetGeometryRef().Clone()
ds = ogr.Open(os.path.join(R, "mahalleler.gpkg"), 1); l = ds.GetLayer(0)
for ad, tip in (("ilce", ogr.OFTString), ("nufus", ogr.OFTInteger), ("alan_km2", ogr.OFTReal), ("yogunluk", ogr.OFTReal)):
    if l.FindFieldIndex(ad, True) < 0: l.CreateField(ogr.FieldDefn(ad, tip))
ds.StartTransaction()
eslesen, bayrakli, toplam = [], [], 0
for f in l:
    g = f.GetGeometryRef()
    icinde = g.PointOnSurface().Within(ilce)
    f.SetField("ilce", "Bayraklı" if icinde else "komşu")
    f.SetField("alan_km2", round(g.GetArea() / 1e6, 3))
    if icinde:
        bayrakli.append(f.GetField("name"))
        k = nn.get(norm(f.GetField("name")))
        if k:
            f.SetField("nufus", k[1]); f.SetField("yogunluk", round(k[1] / (g.GetArea() / 1e6)))
            eslesen.append(k[0]); toplam += k[1]
    l.SetFeature(f)
ds.CommitTransaction()
print("Bayrakli icindeki OSM mahalleleri:", len(bayrakli))
print("eslesen:", len(eslesen), "toplam nufus:", toplam)
print("eslesmeyen OSM:", [b for b in bayrakli if norm(b) not in nn])
print("eslesmeyen tablo:", [k for k in nufus if k not in eslesen])
for f in sorted(l, key=lambda f: -(f.GetField("yogunluk") or 0))[:5]:
    print("  yogun:", f.GetField("name"), f.GetField("nufus"), f.GetField("alan_km2"), f.GetField("yogunluk"))
