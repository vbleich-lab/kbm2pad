# Builds kbm2pad.exe and kbm2pad-Setup.exe with PyInstaller.
# Requires:  pip install -r requirements.txt pyinstaller
param([string]$Out = "$PSScriptRoot\dist")

$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
$work = Join-Path $env:TEMP "kbm2pad-build"

# Folder of the vgamepad package (contains ViGEmClient.dll and the driver installer)
$vg = python -c "import importlib.util, os; print(os.path.dirname(importlib.util.find_spec('vgamepad').origin))"
if (-not $vg -or -not (Test-Path "$vg\win\vigem")) { throw "vgamepad not found - please run 'pip install vgamepad'" }

python -m PyInstaller --noconfirm --clean --onefile --windowed --name kbm2pad `
    --icon "$src\icon.ico" --distpath $Out --workpath $work --specpath $work `
    --add-data "$src\icon.ico;." --add-data "$src\icon.png;." `
    --add-data "$vg\win\vigem\client\x64;vgamepad\win\vigem\client\x64" `
    --add-data "$vg\win\vigem\install\x64;vgamepad\win\vigem\install\x64" `
    --hidden-import vgamepad --collect-all customtkinter "$src\kbm2pad_gui.pyw"
if ($LASTEXITCODE) { throw "Building kbm2pad.exe failed" }

python -m PyInstaller --noconfirm --clean --onefile --windowed --name kbm2pad-Setup `
    --icon "$src\icon.ico" --distpath $Out --workpath $work --specpath $work `
    --add-data "$src\icon.ico;." --add-data "$src\icon.png;." `
    --add-data "$Out\kbm2pad.exe;." `
    --add-data "$vg\win\vigem\install\x64\ViGEmBusSetup_x64.msi;." `
    --exclude-module vgamepad --collect-all customtkinter "$src\kbm2pad_setup.py"
if ($LASTEXITCODE) { throw "Building kbm2pad-Setup.exe failed" }

Get-ChildItem $Out -Filter *.exe | Select-Object Name, Length, LastWriteTime
