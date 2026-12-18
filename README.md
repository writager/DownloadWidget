# DownloadWidget

![DownloadWidget Demo](assets/demo.gif)


A minimal, always-on-top floating Windows desktop widget for downloading videos from YouTube, Instagram reels, X (Twitter), TikTok, and 1000+ other sites supported by yt-dlp. Just drag a link onto the floating button — or hover and paste — and the download starts by itself.

## Features
- **YouTube, Instagram, X & TikTok Downloads:** Paste or drop a link from YouTube, Instagram (reels/posts), X (Twitter), TikTok, or any of the 1000+ sites yt-dlp supports; no browser extensions, no ad-filled downloader websites.
- **Floating Circular Icon:** Always-on-top, borderless, draggable anywhere on screen.
- **Hover-to-Expand & Instant Paste:** Hovering opens a sleek URL pill; pasting a link (`Ctrl+V` or right-click → Paste) starts downloading instantly.
- **Drag & Drop:** Drag any link or `.url` shortcut directly from your browser onto the icon to start downloading.
- **Circular Progress Ring:** Smooth anti-aliased progress ring around the icon shows live download percentage.
- **Dual Backend:**
  - **`yt-dlp` (Default):** Works locally out of the box with no server required.
  - **Cobalt API (Optional):** Supports self-hosted or custom [imputnet/cobalt](https://github.com/imputnet/cobalt) instances for faster downloads.

## Download (Windows — Recommended)
1. Go to the **Releases** tab.
2. Download `DownloadWidget.zip`.
3. Extract it somewhere (e.g. Desktop).
4. Run `DownloadWidget.exe`.
5. Done — the floating icon appears. Drag a link onto it or hover + paste to download.

> **Note:** Windows SmartScreen may show a warning for unsigned apps. Click **More info → Run anyway**.

## Run from Source
Requires Python 3.10+.

```bash
pip install -r requirements.txt
python main.py
```

> `yt-dlp` and `ffmpeg` are downloaded automatically on first run if missing.

## Build (Windows .exe)
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name DownloadWidget main.py
```

## Donate / Support
If this tool saves you time, consider supporting development:

- **Bitcoin (BTC):** `bc1qxy2kgdygjrsqtzq2n0yrf2493p83kkfjhx0wlh`
- **Ethereum (ETH):** `0xde0B295669a9FD93d5F28D9Ec85E40f4cb697BAe`

---

*Built for speed, simplicity, and zero friction.*
