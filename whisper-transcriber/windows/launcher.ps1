# Лаунчер «Транскрибация» для Windows.
# venv и данные: %LOCALAPPDATA%\Transkribaciya
# Исходники: рядом (app_src) или родительский каталог пакета whisper-transcriber.
$ErrorActionPreference = "Stop"

$AppName = "Транскрибация"
$SupportName = "Transkribaciya"
$Support = Join-Path $env:LOCALAPPDATA $SupportName
$Venv = Join-Path $Support "venv"
$LogDir = Join-Path $Support "logs"
New-Item -ItemType Directory -Force -Path $Support, $LogDir | Out-Null

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$AppSrcCandidates = @(
    (Join-Path $Root "app_src"),
    (Join-Path $Root "..")
)
$AppSrc = $null
foreach ($c in $AppSrcCandidates) {
    $main = Join-Path $c "main.py"
    if (Test-Path $main) {
        $AppSrc = (Resolve-Path $c).Path
        break
    }
}
function Show-UserMessage([string]$Message) {
    try {
        Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
        [System.Windows.Forms.MessageBox]::Show($Message, $AppName) | Out-Null
    } catch {
        Write-Host $Message
    }
}

if (-not $AppSrc) {
    Show-UserMessage "Не найден main.py рядом с лаунчером. Переустановите пакет transcription-windows.zip."
    exit 1
}

function Write-LauncherLog([string]$Message) {
    $line = "{0} {1}" -f ([DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ")), $Message
    Add-Content -Path (Join-Path $LogDir "launcher.log") -Value $line -Encoding UTF8
}

function Test-PythonSupported([string]$Bin) {
    if (-not (Test-Path $Bin)) { return $false }
    & $Bin -c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)" 2>$null
    return ($LASTEXITCODE -eq 0)
}

function Find-Python {
    if ($env:TRANSKRIBACIYA_PYTHON -and (Test-PythonSupported $env:TRANSKRIBACIYA_PYTHON)) {
        return $env:TRANSKRIBACIYA_PYTHON
    }
    $candidates = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe",
        "C:\Python312\python.exe",
        "C:\Python311\python.exe",
        "C:\Python313\python.exe",
        "C:\Python310\python.exe"
    )
    foreach ($c in $candidates) {
        if (Test-PythonSupported $c) { return $c }
    }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd -and (Test-PythonSupported $cmd.Source)) { return $cmd.Source }
    $cmd3 = Get-Command python3 -ErrorAction SilentlyContinue
    if ($cmd3 -and (Test-PythonSupported $cmd3.Source)) { return $cmd3.Source }
    return $null
}

$PythonBin = Find-Python
if (-not $PythonBin) {
    $msg = @"
Для «Транскрибация» нужен Python 3.10–3.13 (лучше 3.12).

1) Скачайте Python 3.12 с https://www.python.org/downloads/windows/
2) В установщике отметьте «Add python.exe to PATH»
3) Снова запустите Transkribaciya.cmd

Python 3.14 пока не подходит (нет onnxruntime).
"@
    Show-UserMessage $msg
    exit 1
}

$VenvPython = Join-Path $Venv "Scripts\python.exe"
$NeedVenv = $true
if (Test-Path $VenvPython) {
    if (Test-PythonSupported $VenvPython) { $NeedVenv = $false }
}

if ($NeedVenv) {
    Write-LauncherLog "recreating venv with $PythonBin"
    if (Test-Path $Venv) { Remove-Item -Recurse -Force $Venv }
    & $PythonBin -m venv $Venv
}

$PipLog = Join-Path $LogDir "pip.log"
& $VenvPython -m pip install --upgrade pip *>> $PipLog
& $VenvPython -m pip install `
    "customtkinter>=5.2.2" "Pillow>=10.0.0" "fpdf2>=2.7.0,<3" "tkinterdnd2>=0.4.0" *>> $PipLog

Set-Location $AppSrc
$env:PYTHONUTF8 = "1"
$AppLog = Join-Path $LogDir "app.log"
$argList = @("main.py") + $args
try {
    & $VenvPython @argList *>> $AppLog
    exit $LASTEXITCODE
} catch {
    Write-LauncherLog $_.Exception.Message
    exit 1
}
