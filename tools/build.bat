@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
rem ==========================================================================
rem  QR-Code-Aufsteller - Build-Tools
rem  Aufruf:  build.bat            (Menü)
rem           build.bat render     (Vorschaubilder -> images\)
rem           build.bat 3mf        (Bambu-Projekte je Vorlage + Variante -> makerworld\3mf\)
rem           build.bat all        (beides + Bilder nach makerworld\images\)
rem           build.bat local      (eigene Presets aus qr_stand.local.json -> export\, optional)
rem  Die drei Beispiele sind als Customizer-Parameter "preset" in qr_stand.scad hinterlegt.
rem  3MF: Einstellungen + Platzierung aus tools\qr_stand_template.3mf, Platte 1 Fuß, Platte 2 Karte
rem       (benötigt Python 3, nur Standardbibliothek: tools\make_3mf.py)
rem  OpenSCAD-Pfad über Umgebungsvariable OPENSCAD überschreibbar.
rem ==========================================================================

cd /d "%~dp0.."
set "SCAD=qr_stand.scad"
set "LOCAL=qr_stand.local.json"
set "TEMPLATE=tools\qr_stand_template.3mf"
set "TMPD=%TEMP%\qr_stand_build"

if not defined OPENSCAD set "OPENSCAD=C:\Program Files\OpenSCAD\openscad.exe"
if not exist "%OPENSCAD%" (
    echo [FEHLER] OpenSCAD nicht gefunden: %OPENSCAD%
    echo          Pfad per  set OPENSCAD=...\openscad.exe  setzen.
    goto :end
)

rem Python suchen (für den 3MF-Export)
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY ( where python >nul 2>&1 && set "PY=python" )

rem Anzeigename ; Wert von preset in qr_stand.scad (= Dateikürzel)
set "P1=Gäste-WLAN;wlan"
set "P2=Bewerte mich;bewertung"
set "P3=Free WiFi;freewifi"

rem Render-Einstellungen
set "IMGSIZE=1200,1000"
set "SCHEME=Tomorrow Night"

if /i "%~1"=="render" goto :render
if /i "%~1"=="3mf"    goto :threemf
if /i "%~1"=="all"    goto :all
if /i "%~1"=="local"  goto :local

:menu
echo.
echo  QR-Code-Aufsteller - Build-Tools
echo  --------------------------------
echo   1  Vorschaubilder rendern      (images\)
echo   2  3MF-Dateien exportieren     (makerworld\3mf\)
echo   3  Alles (1 + 2, Bilder auch nach makerworld\images\)
echo   4  Eigene Presets exportieren  (qr_stand.local.json -^> export\)
echo   0  Beenden
echo.
set "CH="
set /p "CH=Auswahl: "
if "%CH%"=="1" goto :render
if "%CH%"=="2" goto :threemf
if "%CH%"=="3" goto :all
if "%CH%"=="4" goto :local
if "%CH%"=="0" goto :eof
goto :menu

rem --------------------------------------------------------------------------
:all
call :do_render
call :do_3mf
if not exist "makerworld\images" mkdir "makerworld\images"
copy /y "images\preview_*.png" "makerworld\images\" >nul
echo [OK] Vorschaubilder nach makerworld\images\ kopiert.
goto :end

:render
call :do_render
goto :end

:threemf
call :do_3mf
goto :end

:local
if not exist "%LOCAL%" (
    echo [HINWEIS] %LOCAL% fehlt. In OpenSCAD im Customizer eigene Einstellungen als Preset speichern
    echo           und die entstandene qr_stand.json in %LOCAL% umbenennen.
    goto :end
)
if not exist "export" mkdir "export"
rem Alle Preset-Namen aus der lokalen Datei lesen
for /f "usebackq delims=" %%N in (`powershell -NoProfile -Command "(Get-Content -Raw -Encoding UTF8 '%LOCAL%' | ConvertFrom-Json).parameterSets.PSObject.Properties.Name"`) do (
    set "SLUG=%%N"
    set "SLUG=!SLUG: =_!"
    set DEFS=-p "%LOCAL%" -P "%%N"
    for %%V in (farbwechsel ams) do (
        set "VARIANT=%%V"
        set "OUTFILE=export\!SLUG!_%%V.3mf"
        set "TITLE=QR-Code-Aufsteller - %%N (%%V)"
        call :build_one
    )
    "%OPENSCAD%" -q -o "export\!SLUG!_vorschau.png" -p "%LOCAL%" -P "%%N" -D "part=\"vorschau\"" ^
        --imgsize=%IMGSIZE% --viewall --autocenter --colorscheme="%SCHEME%" "%SCAD%"
)
echo [OK] Fertig: export\
goto :end

rem --------------------------------------------------------------------------
:do_render
if not exist "images" mkdir "images"
for %%I in (1 2 3) do (
    for /f "tokens=1,2 delims=;" %%A in ("!P%%I!") do (
        echo [PNG] %%A
        "%OPENSCAD%" -q -o "images\preview_%%B.png" -D "preset=\"%%B\"" -D "part=\"vorschau\"" ^
            --imgsize=%IMGSIZE% --viewall --autocenter --colorscheme="%SCHEME%" "%SCAD%"
    )
)
echo [OK] Vorschaubilder in images\
exit /b

:do_3mf
if not exist "makerworld\3mf" mkdir "makerworld\3mf"
for %%I in (1 2 3) do (
    for /f "tokens=1,2 delims=;" %%A in ("!P%%I!") do (
        set DEFS=-D preset=\"%%B\"
        for %%V in (farbwechsel ams) do (
            set "VARIANT=%%V"
            set "OUTFILE=makerworld\3mf\qr_stand_%%B_%%V.3mf"
            set "TITLE=QR-Code-Aufsteller - %%A (%%V)"
            call :build_one
        )
    )
)
echo [OK] 3MF-Dateien in makerworld\3mf\
exit /b

rem --------------------------------------------------------------------------
rem  Ein Bambu-Projekt erzeugen.  Eingabe: DEFS (OpenSCAD-Parameter), VARIANT, OUTFILE, TITLE
:build_one
if not defined PY (
    echo [FEHLER] Python 3 nicht gefunden - wird für den 3MF-Export benötigt.
    exit /b 1
)
echo [3MF] !OUTFILE!
if not exist "%TMPD%" mkdir "%TMPD%"
del /q "%TMPD%\*.3mf" 2>nul
rem Je Teil Grundkörper und Motiv einzeln exportieren (leeres Motiv erzeugt keine Datei - gewollt)
for %%P in (karte fuss) do (
    for %%C in (koerper motiv) do (
        "%OPENSCAD%" -q -o "%TMPD%\%%P_%%C.3mf" !DEFS! -D "variant=\"!VARIANT!\"" ^
            -D "part=\"%%P\"" -D "color_part=\"%%C\"" "%SCAD%" 2>nul
    )
)
%PY% tools\make_3mf.py --template "%TEMPLATE%" --out "!OUTFILE!" --mode !VARIANT! --title "!TITLE!" ^
    --base-body "%TMPD%\fuss_koerper.3mf" --base-motif "%TMPD%\fuss_motiv.3mf" ^
    --card-body "%TMPD%\karte_koerper.3mf" --card-motif "%TMPD%\karte_motiv.3mf"
exit /b

:end
echo.
if "%~1"=="" pause
endlocal
