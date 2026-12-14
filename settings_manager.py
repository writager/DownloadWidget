import json
import os
from pathlib import Path


def _default_download_dir() -> str:
    downloads = Path.home() / "Downloads"
    if downloads.exists():
        return str(downloads)
    return str(Path.home())


DEFAULTS = {
    "engine": "yt-dlp",          # "yt-dlp" or "cobalt"
    "cobalt_url": "http://localhost:9000",
    "cobalt_api_key": "",
    "download_dir": _default_download_dir(),
    "quality": "1080",           # "best", "1080", "720", "480", "audio"
    "auto_download_on_paste": True,
    "always_on_top": True,
    "opacity": 0.96,
    "x": None,
    "y": None,
}


class SettingsManager:
    def __init__(self, path: str):
        self.path = path
        self.data = dict(DEFAULTS)
        self.load()

    def load(self):
        if not os.path.exists(self.path):
            self.save()
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                self.data.update(loaded)
        except Exception:
            self.data = dict(DEFAULTS)

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def get(self, key, default=None):
        return self.data.get(key, DEFAULTS.get(key, default))

    def set(self, key, value, persist=True):
        self.data[key] = value
        if persist:
            self.save()

    def update(self, values: dict):
        self.data.update(values)
        self.save()
