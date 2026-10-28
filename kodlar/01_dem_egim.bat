@echo off
REM 01 - DEM indirme, projeksiyon, egim ve golgeli rolyef
REM QGIS arayuzundeki karsiligi: Raster > Projections > Warp ve Raster > Analysis > Slope / Hillshade
call "D:\D_SenaOz\Program File\QGIS 3.44.15\bin\o4w_env.bat"
set P=D:\D_SenaOz\4.SINIF\GIS\Gis_projesi\bayrakli
REM Copernicus GLO-30, N38 E027 karosu (Amazon acik veri deposu, anahtar gerektirmez)
curl -o %P%\ham_veri\dem\copdem_N38_E027.tif https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N38_00_E027_00_DEM/Copernicus_DSM_COG_10_N38_00_E027_00_DEM.tif
REM Derece -> UTM 35N (metre), 30 m, bilinear; calisma alaninin 1 km fazlasiyla kirp
gdalwarp -overwrite -t_srs EPSG:32635 -te 506700 4252400 520800 4267400 -tr 30 30 -r bilinear -co COMPRESS=DEFLATE %P%\ham_veri\dem\copdem_N38_E027.tif %P%\islenmis\raster\dem_30m.tif
gdaldem slope %P%\islenmis\raster\dem_30m.tif %P%\islenmis\raster\egim_derece.tif -compute_edges -co COMPRESS=DEFLATE
gdaldem hillshade %P%\islenmis\raster\dem_30m.tif %P%\islenmis\raster\golgeli_rolyef.tif -z 1.5 -multidirectional -compute_edges -co COMPRESS=DEFLATE
REM WorldPop 2025 nufus (sayim verisi oldugu icin -r sum: toplam korunur)
gdal_translate -projwin 27.07 38.56 27.25 38.42 -co COMPRESS=DEFLATE %P%\ham_veri\nufus\tur_pop_2025_CN_100m.tif %P%\ham_veri\nufus\worldpop_2025_kesit.tif
gdalwarp -overwrite -t_srs EPSG:32635 -te 506700 4252400 520800 4267400 -tr 100 100 -r sum -co COMPRESS=DEFLATE %P%\ham_veri\nufus\worldpop_2025_kesit.tif %P%\islenmis\raster\nufus_worldpop_2025.tif
