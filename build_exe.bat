@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=py -3"
where py >nul 2>nul
if errorlevel 1 set "PY=python"
echo Running event and config tests...
%PY% -B -m unittest test_events test_stability || goto fail
%PY% -m PyInstaller --version >nul 2>nul
if not errorlevel 1 goto build
%PY% -m pip install pyinstaller || goto fail
:build
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --add-data "assets;assets" ^
  --icon "assets\angeltune_icon.ico" ^
  --name AngelTune AngelTune.pyw
if errorlevel 1 goto fail
if not exist "dist\AngelTune.exe" goto fail
echo Checking the packaged app with temporary data...
"dist\AngelTune.exe" --check-ui
if errorlevel 1 goto fail
echo Built dist\AngelTune.exe
if /I not "%~1"=="release" pause
exit /b 0
:fail
echo Build failed. Check Python 3, Tkinter, pip and PyInstaller.
if /I not "%~1"=="release" pause
exit /b 1
