from osgeo import ogr
ogr.UseExceptions()
duzelt = {
    "İzmir Bayraklı Şehir Hastanesi": 1,                     # ilcenin en buyuk hastanesi; OSM'de emergency etiketi eksik
    "Alsancak Nevvar - Salih İşgören Devlet Hastanesi": 1,  # devlet hastanesi; etiket eksik
    "Çocuk Hastanesi Acil": 1,                               # Ege Uni. Cocuk Hastanesi acil giris kapisi
    "Kaşkaloğlu Göz Hastanesi": 0,                           # brans (goz) hastanesi, genel acil degil
    "Yedigün Tıp Merkezi Çamdibi Şubesi": 0,                 # tip merkezi, tam tesekkullu hastane degil
}
ds = ogr.Open(r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis\hastaneler.gpkg", 1)
l = ds.GetLayer(0)
for f in l:
    ad = f.GetField("name")
    if ad in duzelt and f.GetField("acil") != duzelt[ad]:
        print(f"{ad}: {f.GetField('acil')} -> {duzelt[ad]}")
        f.SetField("acil", duzelt[ad]); l.SetFeature(f)
l.ResetReading()
print("acil=1 olanlar:", sorted(f.GetField("name") for f in l if f.GetField("acil") == 1))
