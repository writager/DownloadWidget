$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
    Write-Host "Installing PyInstaller..."
    python -m pip install pyinstaller
}

if (Test-Path "build") { Remove-Item "build" -Recurse -Force }
if (Test-Path "dist") { Remove-Item "dist" -Recurse -Force }

$IconArg = @()
if (Test-Path "icon.ico") {
    $IconArg = @("--icon", "icon.ico", "--add-data", "icon.ico;.")
}

pyinstaller `
    --noconfirm `
    --onedir `
    --windowed `
    --name "DownloadWidget" `
    --collect-all customtkinter `
    --collect-all yt_dlp `
    --collect-all tkinterdnd2 `
    @IconArg `
    main.py

$ZipPath = Join-Path $PSScriptRoot "dist\DownloadWidget-win64.zip"
if (Test-Path $ZipPath) { Remove-Item $ZipPath -Force }
Compress-Archive -Path (Join-Path $PSScriptRoot "dist\DownloadWidget\*") -DestinationPath $ZipPath

Write-Host "Build complete:"
Write-Host "  EXE: $PSScriptRoot\dist\DownloadWidget\DownloadWidget.exe"
Write-Host "  ZIP: $ZipPath"
