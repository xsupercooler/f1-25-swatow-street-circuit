@echo off
setlocal
set "ROOT=%~dp0"
set "SWOFTY_EXE=%ROOT%runtime\swofty-portable\swofty-launcher-v1.10.108-windows-x86_64\bin\swofty.exe"
set "DATA_DIR=%ROOT%.sp\joint-fixtag-20261206"
set "SWOFTY_JSON=%DATA_DIR%\addons\track.shantou_n_dev\swofty.json"
set "TRACK_VER=unknown"
if exist "%SWOFTY_JSON%" (
    for /f "usebackq delims=" %%V in (`powershell -NoProfile -Command "try { (Get-Content -Raw -Encoding UTF8 '%SWOFTY_JSON%' | ConvertFrom-Json).version } catch { 'unknown' }"`) do set "TRACK_VER=%%V"
)
title Swatow Street Circuit Launcher (%TRACK_VER%)
echo Launching F1 25 with Swatow Street Circuit (%TRACK_VER%) via Swofty...
"%SWOFTY_EXE%" --data-dir "%DATA_DIR%" run --apply
pause
