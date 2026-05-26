$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)]
        [string] $FilePath,

        [Parameter(Mandatory = $true)]
        [string[]] $Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $($Arguments -join ' ')"
    }
}

if (-not (Test-Path $VenvPython)) {
    Write-Host "Missing .venv. Create it first with Python 3.12, then run this script again." -ForegroundColor Red
    exit 1
}

Push-Location $ProjectRoot
try {
    $LocalTemp = Join-Path $ProjectRoot ".tmp"
    New-Item -ItemType Directory -Force -Path $LocalTemp | Out-Null
    $env:TEMP = $LocalTemp
    $env:TMP = $LocalTemp

    Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "pip", "install", "-e", ".[dev]")
    Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "pytest", "-q")
    Invoke-Checked -FilePath $VenvPython -Arguments @("-m", "PyInstaller", "--clean", "--noconfirm", "LiveFaceRecognition.spec")

    $KnownFacesDir = Join-Path $ProjectRoot "dist\LiveFaceRecognition\known_faces"
    New-Item -ItemType Directory -Force -Path $KnownFacesDir | Out-Null

    Write-Host ""
    Write-Host "Build complete:" -ForegroundColor Green
    Write-Host "dist\LiveFaceRecognition\LiveFaceRecognition.exe"
    Write-Host ""
    Write-Host "Add known face images to:"
    Write-Host "dist\LiveFaceRecognition\known_faces"
}
finally {
    Pop-Location
}
