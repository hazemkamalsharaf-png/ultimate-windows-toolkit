@echo off
setlocal
cd /d "%~dp0"
echo === Installing PyInstaller ===
python -m pip install --upgrade pyinstaller
if errorlevel 1 goto :fail
echo.
echo === Building dist\UltimateScripts.exe ===
python -m PyInstaller --noconfirm --clean --windowed --onefile --name "UltimateScripts" --icon "assets\icon.ico" --add-data "data;data" --add-data "assets;assets" --add-data "metadata.json;." "main.py"
if errorlevel 1 goto :fail
echo.
echo Build finished: dist\UltimateScripts.exe
pause
exit /b 0
:fail
echo.
echo Build failed. See the messages above.
pause
exit /b 1
