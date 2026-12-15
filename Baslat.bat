@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt
if errorlevel 1 (
    echo Paket kurulumu basarisiz oldu.
    pause
    exit /b 1
)
py -3 pano_medya_color_studio.py
pause
