# DownloadWidget

![DownloadWidget Demo](assets/demo.gif)

A minimal, always-on-top floating Windows desktop widget for downloading videos, reels, posts, and audio.

## Features
- **Floating Circular Icon:** Always-on-top, borderless, draggable anywhere on screen.
- **Hover-to-Expand & Instant Paste:** Hovering opens a sleek URL pill; pasting a link (`Ctrl+V` or right-click) automatically starts the download.
- **Drag & Drop:** Drag any link or `.url` shortcut directly from your browser onto the icon to start downloading immediately.
- **Circular Progress Ring:** Smooth anti-aliased progress ring around the icon shows live download percentage.
- **Dual Backend:**
  - **`yt-dlp` (Default):** Works locally out of the box with no server required.
  - **Cobalt API (Optional):** Supports self-hosted or custom [imputnet/cobalt](https://github.com/imputnet/cobalt) instances (`POST /` with optional `Api-Key` / `Bearer` token).

## Download (Windows — Recommended)
> **Recommended Stable Version:** [**DownloadWidget Latest (`DownloadWidget-win64.zip`)**](https://github.com/writager/DownloadWidget/releases/latest/download/DownloadWidget-win64.zip)
>
> Or browse [Releases](https://github.com/writager/DownloadWidget/releases/latest) — extract the ZIP and run `DownloadWidget.exe` (no Python installation required).

> **Tip:** Place `ffmpeg.exe` next to `DownloadWidget.exe` (or in your system `PATH`) to enable merging 1080p/4K video and audio streams.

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

## Donate / Support
If you find **DownloadWidget** useful and would like to support its development, you can donate via any EVM-compatible network (**Ethereum, Base, Arbitrum, Polygon, Optimism, BNB Smart Chain — ETH / USDT / USDC**):

```text
0xA70a2b6725888C201dd3a8f78f3C5f3dd01097bc
```
