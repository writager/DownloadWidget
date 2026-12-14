$StartupDir = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $StartupDir "DownloadWidget.lnk"
if (Test-Path $ShortcutPath) {
    Remove-Item $ShortcutPath -Force
    Write-Host "Removed DownloadWidget from Windows Startup."
} else {
    Write-Host "DownloadWidget startup shortcut not found."
}
