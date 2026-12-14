$WshShell = New-Object -ComObject WScript.Shell
$StartupDir = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $StartupDir "DownloadWidget.lnk"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "wscript.exe"
$Shortcut.Arguments = "`"$(Join-Path $PSScriptRoot 'run_widget.vbs')`""
$Shortcut.WorkingDirectory = $PSScriptRoot
$Shortcut.Description = "Floating Media Download Widget"
$Shortcut.Save()
Write-Host "Added DownloadWidget to Windows Startup: $ShortcutPath"
