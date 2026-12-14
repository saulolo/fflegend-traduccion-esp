@echo off
rem Empaqueta el parcheador en dist\MakaiToushiSaGa_Traduccion_ES_v1.0\ y dist\MakaiToushiSaGa_Traduccion_ES_v1.0.zip (SPEC 10).
rem Requisito: haber generado antes los parches con
rem   python parche\build_patch.py
setlocal
cd /d "%~dp0.."
set NOMBRE=MakaiToushiSaGa_Traduccion_ES_v1.0

if not exist "parche\bps\parches.json" (
    echo [-] Faltan los parches. Ejecuta antes: python parche\build_patch.py
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [+] Creando .venv...
    python -m venv .venv || exit /b 1
)

".venv\Scripts\python.exe" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo [+] Instalando PyInstaller en .venv...
    ".venv\Scripts\python.exe" -m pip install --upgrade pyinstaller || exit /b 1
)

".venv\Scripts\python.exe" -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo [+] Instalando Pillow en .venv...
    ".venv\Scripts\python.exe" -m pip install --upgrade pillow || exit /b 1
)
".venv\Scripts\python.exe" parche\make_icon.py || exit /b 1

rem Limpia el .zip anterior (PyInstaller --clean rehace la carpeta).
if exist "dist\%NOMBRE%.zip" del /q "dist\%NOMBRE%.zip"

rem --onedir: el --onefile lo marca Defender como Sabsik.TE.A!ml (SPEC 04 de FF2).
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed ^
    --name "%NOMBRE%" ^
    --icon "parche\icono.ico" ^
    --paths parche ^
    --add-data "parche\bps\*.bps;." ^
    --add-data "parche\bps\parches.json;." ^
    --add-data "parche\LEEME.txt;." ^
    --add-data "parche\icono.ico;." ^
    --add-data "parche\logo_saul_48.png;." ^
    --add-data "parche\paypal_18.png;." ^
    --add-data "parche\titulo_380.png;." ^
    --add-data "parche\saga_sound.mp3;." ^
    parche\gui.py || exit /b 1

rem tar (incluido en Windows 10/11) crea un .zip estándar con rutas "/".
tar -a -c -f "dist\%NOMBRE%.zip" -C dist "%NOMBRE%" || exit /b 1

echo [+] Listo: dist\%NOMBRE%\%NOMBRE%.exe
echo [+] Para publicar: dist\%NOMBRE%.zip y parche\bps\*.bps
endlocal
