@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo Gerekli paketler yuklenemedi.
    pause
    exit /b 1
)
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name "PanoMedyaColorStudio" pano_medya_color_studio.py
if errorlevel 1 (
    echo EXE olusturma islemi basarisiz.
    pause
    exit /b 1
)
echo EXE hazir: dist\PanoMedyaColorStudio.exe
pause
