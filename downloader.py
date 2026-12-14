import os
import re
import shutil
import threading
import time
from urllib.parse import urlparse, unquote

import requests


class DownloadCancelled(Exception):
    pass


def is_valid_url(text: str) -> bool:
    if not text:
        return False
    text = text.strip()
    try:
        parsed = urlparse(text)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _sanitize_filename(name: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name[:160] or f"download_{int(time.time())}"


def _unique_path(directory: str, filename: str) -> str:
    base, ext = os.path.splitext(filename)
    candidate = os.path.join(directory, filename)
    idx = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{base} ({idx}){ext}")
        idx += 1
    return candidate


def _filename_from_headers(resp: requests.Response, fallback_url: str, default_ext: str = ".mp4") -> str:
    cd = resp.headers.get("content-disposition", "")
    if cd:
        # RFC 5987 filename*=UTF-8''...
        m = re.search(r"filename\*\s*=\s*UTF-8''([^;]+)", cd, flags=re.IGNORECASE)
        if m:
            return _sanitize_filename(unquote(m.group(1)))
        m = re.search(r'filename\s*=\s*"?([^";]+)"?', cd, flags=re.IGNORECASE)
        if m:
            return _sanitize_filename(m.group(1))

    path_name = os.path.basename(urlparse(fallback_url).path)
    if path_name and "." in path_name:
        return _sanitize_filename(unquote(path_name))

    ctype = (resp.headers.get("content-type") or "").lower()
    ext = default_ext
    if "audio/mpeg" in ctype or "mp3" in ctype:
        ext = ".mp3"
    elif "audio/mp4" in ctype or "m4a" in ctype:
        ext = ".m4a"
    elif "image/jpeg" in ctype:
        ext = ".jpg"
    elif "image/png" in ctype:
        ext = ".png"
    elif "image/webp" in ctype:
        ext = ".webp"
    elif "video/webm" in ctype:
        ext = ".webm"
    elif "video/mp4" in ctype:
        ext = ".mp4"
    return f"media_{int(time.time())}{ext}"


class DownloadManager:
    """
    Unified downloader supporting:
      1) yt-dlp (local, no server needed — default)
      2) Cobalt API (imputnet/cobalt v10+ POST / JSON endpoint)
    Callback signature: on_update(state, progress, info)
      state: "fetching" | "downloading" | "done" | "error" | "cancelled"
      progress: float in [0.0, 100.0]
      info: str (status text, filepath on done, or error message)
    """

    def __init__(self, settings):
        self.settings = settings
        self._cancel_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self._active = False

    @property
    def is_busy(self) -> bool:
        with self._lock:
            return self._active

    def cancel(self):
        self._cancel_event.set()

    def start(self, url: str, on_update):
        url = url.strip()
        if not is_valid_url(url):
            on_update("error", 0.0, "Invalid URL")
            return False

        with self._lock:
            if self._active:
                return False
            self._active = True
            self._cancel_event.clear()

        self._thread = threading.Thread(
            target=self._run,
            args=(url, on_update),
            daemon=True,
        )
        self._thread.start()
        return True

    def _run(self, url: str, on_update):
        try:
            download_dir = self.settings.get("download_dir")
            os.makedirs(download_dir, exist_ok=True)
            engine = self.settings.get("engine", "yt-dlp")

            on_update("fetching", 0.0, "Fetching info...")

            if engine == "cobalt":
                saved_path = self._download_cobalt(url, download_dir, on_update)
            else:
                saved_path = self._download_ytdlp(url, download_dir, on_update)

            if self._cancel_event.is_set():
                on_update("cancelled", 0.0, "Download cancelled")
            else:
                on_update("done", 100.0, saved_path)
        except DownloadCancelled:
            on_update("cancelled", 0.0, "Download cancelled")
        except Exception as exc:
            msg = str(exc).strip().splitlines()[0] if str(exc) else "Download failed"
            if len(msg) > 120:
                msg = msg[:117] + "..."
            on_update("error", 0.0, msg)
        finally:
            with self._lock:
                self._active = False

    # -------------------- yt-dlp backend --------------------
    def _download_ytdlp(self, url: str, download_dir: str, on_update) -> str:
        import yt_dlp

        quality = self.settings.get("quality", "1080")
        has_ffmpeg = shutil.which("ffmpeg") is not None

        if quality == "audio":
            fmt = "bestaudio[ext=m4a]/bestaudio/best"
        elif quality == "best":
            fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" if has_ffmpeg else "best[ext=mp4]/best"
        else:
            # Numeric height cap (e.g. 1080, 720, 480)
            h = quality if str(quality).isdigit() else "1080"
            if has_ffmpeg:
                fmt = (
                    f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
                    f"best[height<={h}][ext=mp4]/best[height<={h}]/best"
                )
            else:
                fmt = f"best[height<={h}][ext=mp4]/best[height<={h}]/best[ext=mp4]/best"

        saved_files = []

        def progress_hook(d):
            if self._cancel_event.is_set():
                raise DownloadCancelled()

            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                if total > 0:
                    pct = max(0.0, min(99.5, (downloaded / total) * 100.0))
                else:
                    pct_str = re.sub(r"[^0-9.]", "", str(d.get("_percent_str", "")))
                    pct = float(pct_str) if pct_str else 0.0
                on_update("downloading", pct, f"{int(pct)}%")
            elif status == "finished":
                fname = d.get("filename")
                if fname:
                    saved_files.append(fname)
                on_update("downloading", 99.0, "Finalizing...")

        js_runtimes = {}
        for rt in ("deno", "node", "bun"):
            if shutil.which(rt):
                js_runtimes[rt] = {}

        ydl_opts = {
            "format": fmt,
            "outtmpl": os.path.join(download_dir, "%(title).120s [%(id)s].%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "progress_hooks": [progress_hook],
            "retries": 3,
            "fragment_retries": 3,
            "socket_timeout": 20,
            "remote_components": ["ejs:github"],
        }
        if js_runtimes:
            ydl_opts["js_runtimes"] = js_runtimes
        if has_ffmpeg and quality != "audio":
            ydl_opts["merge_output_format"] = "mp4"

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if saved_files:
                return saved_files[-1]
            if info:
                return ydl.prepare_filename(info)
        return download_dir

    # -------------------- Cobalt API backend --------------------
    def _download_cobalt(self, url: str, download_dir: str, on_update) -> str:
        base_url = (self.settings.get("cobalt_url") or "http://localhost:9000").strip().rstrip("/")
        api_key = (self.settings.get("cobalt_api_key") or "").strip()
        quality = self.settings.get("quality", "1080")

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if api_key:
            if api_key.lower().startswith(("api-key ", "bearer ")):
                headers["Authorization"] = api_key
            else:
                headers["Authorization"] = f"Api-Key {api_key}"

        payload = {
            "url": url,
            "downloadMode": "audio" if quality == "audio" else "auto",
            "videoQuality": "max" if quality == "best" else (quality if str(quality).isdigit() else "1080"),
            "filenameStyle": "pretty",
        }

        try:
            resp = requests.post(f"{base_url}/", json=payload, headers=headers, timeout=25)
        except requests.RequestException as exc:
            raise RuntimeError(f"Cobalt connection error: {exc}")

        try:
            data = resp.json()
        except Exception:
            raise RuntimeError(f"Invalid response from Cobalt (HTTP {resp.status_code})")

        status = data.get("status")
        if status == "error":
            err = data.get("error", {})
            code = err.get("code", "unknown") if isinstance(err, dict) else str(err)
            raise RuntimeError(f"Cobalt error: {code}")

        if status in ("tunnel", "redirect"):
            media_url = data.get("url")
            filename = data.get("filename")
            if not media_url:
                raise RuntimeError("No media URL returned by Cobalt")
            return self._stream_download(media_url, download_dir, on_update, preferred_name=filename)

        if status == "picker":
            items = data.get("picker") or []
            if not items:
                raise RuntimeError("No downloadable items found")
            last_path = download_dir
            total_items = len(items)
            for idx, item in enumerate(items):
                if self._cancel_event.is_set():
                    raise DownloadCancelled()
                item_url = item.get("url")
                if not item_url:
                    continue

                def item_progress(st, pct, info, i=idx, n=total_items):
                    overall = ((i + (pct / 100.0)) / n) * 100.0
                    on_update("downloading", overall, f"{i + 1}/{n}")

                last_path = self._stream_download(item_url, download_dir, item_progress)
            return last_path

        raise RuntimeError(f"Unknown Cobalt status: {status}")

    def _stream_download(self, media_url: str, download_dir: str, on_update, preferred_name=None) -> str:
        with requests.get(media_url, stream=True, timeout=30) as r:
            r.raise_for_status()
            filename = _sanitize_filename(preferred_name) if preferred_name else _filename_from_headers(r, media_url)
            target_path = _unique_path(download_dir, filename)
            total = int(r.headers.get("content-length") or 0)
            downloaded = 0

            try:
                with open(target_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=65536):
                        if self._cancel_event.is_set():
                            raise DownloadCancelled()
                        if not chunk:
                            continue
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            pct = min(99.5, (downloaded / total) * 100.0)
                            on_update("downloading", pct, f"{int(pct)}%")
                        else:
                            on_update("downloading", 50.0, f"{downloaded // 1024} KB")
            except Exception:
                if os.path.exists(target_path):
                    try:
                        os.remove(target_path)
                    except Exception:
                        pass
                raise

        return target_path
