import os, sys
from osgeo import gdal, ogr
gdal.UseExceptions(); ogr.UseExceptions()
R = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli"
H = os.path.join(R, "ham_veri", "osm"); O = os.path.join(R, "islenmis")
gdal.SetConfigOption("OSM_USE_CUSTOM_INDEXING", "NO")
isler = [
  ("akarsular", "mahalle_akarsu.osm", "LINESTRING",
   "SELECT osm_id, name, waterway, hstore_get_value(other_tags,'tunnel') AS tunnel, geometry FROM lines WHERE waterway IS NOT NULL"),
  ("binalar", "binalar.osm", "MULTIPOLYGON",
   "SELECT osm_way_id AS osm_id, building, CAST(hstore_get_value(other_tags,'building:levels') AS INTEGER) AS kat, geometry FROM multipolygons WHERE building IS NOT NULL"),
]
for ad, kaynak, gtip, sql in isler:
    hedef = os.path.join(O, ad + ".gpkg")
    gdal.VectorTranslate(hedef, os.path.join(H, kaynak), format="GPKG", dstSRS="EPSG:32635",
                         SQLStatement=sql, SQLDialect="SQLite", layerName=ad, geometryType=gtip,
                         accessMode="overwrite")
    ds = ogr.Open(hedef); l = ds.GetLayer(0)
    print(ad, l.GetFeatureCount(), "EPSG:" + l.GetSpatialRef().GetAuthorityCode(None))
    if ad == "mahalleler":
        print("  ", sorted(f.GetField("name") for f in l))
    if ad == "akarsular":
        for x in ds.ExecuteSQL("SELECT waterway, COUNT(*), SUM(ST_Length(geometry)), SUM(tunnel='yes') FROM akarsular GROUP BY 1", dialect="SQLite"):
            print("  ", x.GetField(0), x.GetField(1), "adet,", round(x.GetField(2) or 0), "m, tunel:", x.GetField(3))
    if ad == "binalar":
        for x in ds.ExecuteSQL("SELECT COUNT(kat), AVG(kat), MAX(kat) FROM binalar", dialect="SQLite"):
            print("   kat bilgisi olan:", x.GetField(0), "ort:", x.GetField(1), "max:", x.GetField(2))
