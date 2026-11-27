# Baut kbm2pad.exe und kbm2pad-Setup.exe mit PyInstaller.
# Voraussetzung:  pip install -r requirements.txt pyinstaller
param([string]$Out = "$PSScriptRoot\dist")

$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
$work = Join-Path $env:TEMP "kbm2pad-build"

# Ordner des vgamepad-Pakets (enthaelt ViGEmClient.dll und den Treiber-Installer)
$vg = python -c "import importlib.util, os; print(os.path.dirname(importlib.util.find_spec('vgamepad').origin))"
if (-not $vg -or -not (Test-Path "$vg\win\vigem")) { throw "vgamepad nicht gefunden - bitte 'pip install vgamepad' ausfuehren" }

python -m PyInstaller --noconfirm --clean --onefile --windowed --name kbm2pad `
    --icon "$src\icon.ico" --distpath $Out --workpath $work --specpath $work `
    --add-data "$src\icon.ico;." --add-data "$src\icon.png;." `
    --add-data "$vg\win\vigem\client\x64;vgamepad\win\vigem\client\x64" `
    --add-data "$vg\win\vigem\install\x64;vgamepad\win\vigem\install\x64" `
    --hidden-import vgamepad --collect-all customtkinter "$src\kbm2pad_gui.pyw"
if ($LASTEXITCODE) { throw "Build von kbm2pad.exe fehlgeschlagen" }

python -m PyInstaller --noconfirm --clean --onefile --windowed --name kbm2pad-Setup `
    --icon "$src\icon.ico" --distpath $Out --workpath $work --specpath $work `
    --add-data "$src\icon.ico;." --add-data "$src\icon.png;." `
    --add-data "$Out\kbm2pad.exe;." `
    --add-data "$vg\win\vigem\install\x64\ViGEmBusSetup_x64.msi;." `
    --exclude-module vgamepad --collect-all customtkinter "$src\kbm2pad_setup.py"
if ($LASTEXITCODE) { throw "Build von kbm2pad-Setup.exe fehlgeschlagen" }

Get-ChildItem $Out -Filter *.exe | Select-Object Name, Length, LastWriteTime
