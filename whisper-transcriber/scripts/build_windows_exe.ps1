# Сборка Transkribaciya.exe с иконкой (PyInstaller). Запускать на Windows.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

python -m pip install --upgrade pip | Out-Null
python -m pip install "Pillow>=10.0.0" "pyinstaller>=6.0.0" | Out-Null

python resources\generate_icon.py
$Ico = Join-Path $Root "resources\AppIcon.ico"
if (-not (Test-Path $Ico)) { throw "AppIcon.ico not found" }

$Dist = Join-Path $Root "dist"
New-Item -ItemType Directory -Force -Path $Dist | Out-Null

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --windowed `
  --name "Transkribaciya" `
  --icon $Ico `
  --distpath $Dist `
  --workpath (Join-Path $Dist "pyi-work") `
  --specpath (Join-Path $Dist "pyi-spec") `
  (Join-Path $Root "windows\native_launcher.py")

$Exe = Join-Path $Dist "Transkribaciya.exe"
if (-not (Test-Path $Exe)) { throw "Transkribaciya.exe was not built" }
Write-Host "Готово: $Exe"
Get-Item $Exe | Format-List Name, Length, FullName
