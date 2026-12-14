# DownloadWidget

A minimal, always-on-top floating Windows desktop widget for downloading videos, reels, posts, and audio.

## Features
- **Floating Circular Icon:** Always-on-top, borderless, draggable anywhere on screen.
- **Hover-to-Expand Input:** Hovering opens a sleek URL pill; pasting a link (`Ctrl+V` or right-click) automatically starts the download.
- **Circular Progress Ring:** Smooth anti-aliased progress ring around the icon shows live download percentage.
- **Dual Backend:**
  - **`yt-dlp` (Default):** Works locally out of the box with no server required.
  - **Cobalt API (Optional):** Supports self-hosted or custom [imputnet/cobalt](https://github.com/imputnet/cobalt) instances (`POST /` with optional `Api-Key` / `Bearer` token).

## Run from Source
```powershell
pip install -r requirements.txt
python main.py
```
Or double-click `run_widget.vbs` / `start_widget.bat` to run without a console window.

## Build Windows `.exe`
```powershell
.\build.ps1
```
This creates `dist\DownloadWidget\DownloadWidget.exe` and packages `dist\DownloadWidget-win64.zip` for distribution.

> **Tip:** Place `ffmpeg.exe` next to `DownloadWidget.exe` (or in your system `PATH`) to enable merging 1080p/4K video and audio streams.
