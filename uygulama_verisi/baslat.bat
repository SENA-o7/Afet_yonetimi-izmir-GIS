@echo off
REM Guvenli Rota uygulamasini bilgisayarda baslatir: http://localhost:8000
REM Ayni Wi-Fi'daki telefondan acmak icin asagida yazan "Telefon icin" adresini kullanin.
cd /d "%~dp0app"
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do set IP=%%a
echo.
echo  Bilgisayar icin : http://localhost:8000
echo  Telefon icin    : http://%IP: =%:8000   (ayni Wi-Fi agi; konum icin haritaya dokunun)
echo  Kapatmak icin bu pencereyi kapatin.
echo.
start "" http://localhost:8000
call "D:\D_SenaOz\Program File\QGIS 3.44.15\bin\o4w_env.bat"
python -m http.server 8000 --bind 0.0.0.0
