import grass.script as gs
R = r"D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli\islenmis\raster"
gs.run_command("r.in.gdal", input=R + r"\dem_30m.tif", output="dem", overwrite=True, quiet=True)
gs.run_command("g.region", raster="dem")
# r.watershed: akis yonu, akis birikimi (accumulation) ve TCI (= TWI) uretir
gs.run_command("r.watershed", elevation="dem", accumulation="acc", tci="twi", flags="a", overwrite=True, quiet=True)
gs.run_command("r.out.gdal", input="twi", output=R + r"\twi.tif", format="GTiff", createopt="COMPRESS=DEFLATE", overwrite=True, quiet=True)
gs.run_command("r.out.gdal", input="acc", output=R + r"\akis_birikimi.tif", format="GTiff", createopt="COMPRESS=DEFLATE", overwrite=True, quiet=True)
print(gs.read_command("r.univar", map="twi", flags="e", percentile=[50, 90, 99]))
