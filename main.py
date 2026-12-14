import ctypes
import math
import os
import re
import subprocess
import sys
import webbrowser
import tkinter as tk
from tkinter import filedialog, font as tkfont

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

try:
    from tkinterdnd2 import DND_ALL, TkinterDnD
    HAS_DND = True
except Exception:
    HAS_DND = False

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from downloader import DownloadManager, is_valid_url
from settings_manager import SettingsManager

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CobaltDrop.DownloadWidget")
except Exception:
    pass

ctk.set_appearance_mode("dark")

# ---- Design tokens ----
BG = "#0B0F19"
SURFACE = "#121826"
BORDER = "#1F2937"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"
ACCENT = "#38BDF8"
FETCH_CLR = "#A78BFA"
OK = "#34D399"
ERR = "#F87171"
CHROMA = "#000001"
DONATE_WALLET = "0xA70a2b6725888C201dd3a8f78f3C5f3dd01097bc"
DONATE_EXPLORER = f"https://blockscan.com/address/{DONATE_WALLET}"
FONT_PREF = "Vazirmatn"
_ACTIVE_FONT = None


def _resolve_font():
    global _ACTIVE_FONT
    if _ACTIVE_FONT is None:
        try:
            families = set(tkfont.families())
            _ACTIVE_FONT = FONT_PREF if FONT_PREF in families else "Segoe UI"
        except Exception:
            _ACTIVE_FONT = "Segoe UI"
    return _ACTIVE_FONT


def F(size, weight="normal"):
    return ctk.CTkFont(family=_resolve_font(), size=size, weight=weight)


def _apply_dark_window_chrome(win):
    try:
        res_dir = getattr(sys, "_MEIPASS", CURRENT_DIR)
        ico_path = os.path.join(res_dir, "icon.ico")
        if os.path.exists(ico_path):
            win.iconbitmap(ico_path)
    except Exception:
        pass
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


class DonateWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Support DownloadWidget")
        self.configure(bg=BG)
        self.attributes("-topmost", True)
        self.geometry("440x235")
        _apply_dark_window_chrome(self)

        wrap = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=16, border_width=1, border_color=BORDER)
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        ctk.CTkLabel(wrap, text="♥ Support DownloadWidget", font=F(15, "bold"), text_color=TEXT).pack(
            anchor="w", padx=16, pady=(14, 4)
        )
        ctk.CTkLabel(
            wrap,
            text="EVM Wallet (ETH / USDT / USDC — Ethereum, Base, Arbitrum, Polygon, BSC):",
            font=F(11),
            text_color=MUTED,
        ).pack(anchor="w", padx=16, pady=(0, 8))

        addr_entry = ctk.CTkEntry(wrap, font=F(11), fg_color=BG, border_color=BORDER, text_color=TEXT, height=34)
        addr_entry.insert(0, DONATE_WALLET)
        addr_entry.configure(state="readonly")
        addr_entry.pack(fill="x", padx=16, pady=(0, 12))

        btn_row = ctk.CTkFrame(wrap, fg_color="transparent")
        btn_row.pack(fill="x", padx=16, pady=(0, 12))

        self.copy_btn = ctk.CTkButton(
            btn_row,
            text="Copy Wallet Address",
            font=F(12, "bold"),
            fg_color=ACCENT,
            hover_color="#0EA5E9",
            text_color="#06121E",
            height=34,
            command=self._copy_wallet,
        )
        self.copy_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Explorer ↗",
            width=96,
            height=34,
            font=F(11),
            fg_color=BORDER,
            hover_color="#334155",
            text_color=TEXT,
            command=lambda: webbrowser.open(DONATE_EXPLORER),
        ).pack(side="right")

        self.resizable(False, False)
        self.lift()
        self.focus_force()

    def _copy_wallet(self):
        self.clipboard_clear()
        self.clipboard_append(DONATE_WALLET)
        self.copy_btn.configure(text="✓ Copied to Clipboard!", fg_color=OK)
        self.after(
            2000,
            lambda: self.copy_btn.configure(text="Copy Wallet Address", fg_color=ACCENT)
            if self.winfo_exists()
            else None,
        )


class SettingsWindow(tk.Toplevel):
    def __init__(self, master, settings: SettingsManager, on_save, on_donate=None):
        super().__init__(master)
        self.settings = settings
        self.on_save = on_save
        self.on_donate = on_donate

        self.title("Download Widget Settings")
        self.configure(bg=BG)
        self.attributes("-topmost", True)
        self._apply_win_chrome()

        wrap = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=16, border_width=1, border_color=BORDER)
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        ctk.CTkLabel(wrap, text="Downloader Settings", font=F(15, "bold"), text_color=TEXT).pack(
            anchor="w", padx=16, pady=(14, 10)
        )

        # Engine
        ctk.CTkLabel(wrap, text="Download Engine:", font=F(12), text_color=MUTED).pack(anchor="w", padx=16)
        self.engine_var = ctk.StringVar(value=settings.get("engine", "yt-dlp"))
        self.engine_seg = ctk.CTkSegmentedButton(
            wrap,
            values=["yt-dlp", "cobalt"],
            variable=self.engine_var,
            font=F(11, "bold"),
            selected_color=ACCENT,
            selected_hover_color="#0EA5E9",
            command=self._toggle_cobalt_fields,
        )
        self.engine_seg.pack(fill="x", padx=16, pady=(4, 10))

        # Cobalt fields frame
        self.cobalt_frame = ctk.CTkFrame(wrap, fg_color="transparent")
        ctk.CTkLabel(self.cobalt_frame, text="Cobalt Server URL:", font=F(11), text_color=MUTED).pack(anchor="w")
        self.cobalt_url_entry = ctk.CTkEntry(
            self.cobalt_frame, font=F(11), fg_color=BG, border_color=BORDER, text_color=TEXT
        )
        self.cobalt_url_entry.insert(0, settings.get("cobalt_url", "http://localhost:9000"))
        self.cobalt_url_entry.pack(fill="x", pady=(2, 6))

        ctk.CTkLabel(self.cobalt_frame, text="Api-Key (Optional):", font=F(11), text_color=MUTED).pack(anchor="w")
        self.cobalt_key_entry = ctk.CTkEntry(
            self.cobalt_frame, font=F(11), fg_color=BG, border_color=BORDER, text_color=TEXT, show="*"
        )
        self.cobalt_key_entry.insert(0, settings.get("cobalt_api_key", ""))
        self.cobalt_key_entry.pack(fill="x", pady=(2, 6))

        # Quality
        ctk.CTkLabel(wrap, text="Default Quality:", font=F(12), text_color=MUTED).pack(anchor="w", padx=16, pady=(4, 2))
        self.quality_var = ctk.StringVar(value=str(settings.get("quality", "1080")))
        quality_menu = ctk.CTkOptionMenu(
            wrap,
            values=["best", "1080", "720", "480", "audio"],
            variable=self.quality_var,
            font=F(11),
            fg_color=BG,
            button_color=BORDER,
            button_hover_color=ACCENT,
        )
        quality_menu.pack(fill="x", padx=16, pady=(0, 10))

        # Download directory
        ctk.CTkLabel(wrap, text="Download Folder:", font=F(12), text_color=MUTED).pack(anchor="w", padx=16)
        dir_row = ctk.CTkFrame(wrap, fg_color="transparent")
        dir_row.pack(fill="x", padx=16, pady=(4, 10))
        self.dir_entry = ctk.CTkEntry(dir_row, font=F(11), fg_color=BG, border_color=BORDER, text_color=TEXT)
        self.dir_entry.insert(0, settings.get("download_dir", ""))
        self.dir_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(
            dir_row, text="Browse", width=70, font=F(11), fg_color=BORDER, hover_color=ACCENT, command=self._browse
        ).pack(side="right")

        # Switches
        self.auto_paste_var = ctk.BooleanVar(value=bool(settings.get("auto_download_on_paste", True)))
        ctk.CTkSwitch(
            wrap,
            text="Auto-download immediately on paste",
            variable=self.auto_paste_var,
            font=F(11),
            progress_color=ACCENT,
        ).pack(anchor="w", padx=16, pady=4)

        self.topmost_var = ctk.BooleanVar(value=bool(settings.get("always_on_top", True)))
        ctk.CTkSwitch(
            wrap,
            text="Always on Top",
            variable=self.topmost_var,
            font=F(11),
            progress_color=ACCENT,
        ).pack(anchor="w", padx=16, pady=4)

        # Save & Donate buttons
        ctk.CTkButton(
            wrap,
            text="Save Settings",
            font=F(12, "bold"),
            fg_color=ACCENT,
            hover_color="#0EA5E9",
            text_color="#06121E",
            height=34,
            command=self._save,
        ).pack(fill="x", padx=16, pady=(12, 6))

        ctk.CTkButton(
            wrap,
            text="♥ Support / Donate",
            font=F(11),
            fg_color="transparent",
            hover_color=BORDER,
            border_width=1,
            border_color=BORDER,
            text_color="#F472B6",
            height=30,
            command=self._donate,
        ).pack(fill="x", padx=16, pady=(0, 12))

        self._toggle_cobalt_fields(self.engine_var.get())
        self.resizable(False, False)
        self.lift()
        self.focus_force()

    def _apply_win_chrome(self):
        _apply_dark_window_chrome(self)

    def _donate(self):
        if self.on_donate:
            self.on_donate()

    def _toggle_cobalt_fields(self, value):
        if value == "cobalt":
            self.cobalt_frame.pack(fill="x", padx=16, after=self.engine_seg)
            self.geometry("420x610")
        else:
            self.cobalt_frame.pack_forget()
            self.geometry("420x480")

    def _browse(self):
        chosen = filedialog.askdirectory(initialdir=self.dir_entry.get() or os.path.expanduser("~"))
        if chosen:
            self.dir_entry.delete(0, "end")
            self.dir_entry.insert(0, chosen)

    def _save(self):
        self.settings.update({
            "engine": self.engine_var.get(),
            "cobalt_url": self.cobalt_url_entry.get().strip() or "http://localhost:9000",
            "cobalt_api_key": self.cobalt_key_entry.get().strip(),
            "quality": self.quality_var.get(),
            "download_dir": self.dir_entry.get().strip() or self.settings.get("download_dir"),
            "auto_download_on_paste": self.auto_paste_var.get(),
            "always_on_top": self.topmost_var.get(),
        })
        if self.on_save:
            self.on_save()
        self.destroy()


class DownloadWidget(ctk.CTk):
    ICON_SIZE = 64
    EXPANDED_W = 340
    EXPANDED_H = 64

    def __init__(self):
        super().__init__()
        self.settings = SettingsManager(os.path.join(CURRENT_DIR, "config.json"))
        self.downloader = DownloadManager(self.settings)

        self.title("DownloadWidget")
        try:
            res_dir = getattr(sys, "_MEIPASS", CURRENT_DIR)
            ico_path = os.path.join(res_dir, "icon.ico")
            if os.path.exists(ico_path):
                self.iconbitmap(ico_path)
        except Exception:
            pass
        self.overrideredirect(True)
        self.wm_attributes("-topmost", bool(self.settings.get("always_on_top", True)))
        self.wm_attributes("-alpha", float(self.settings.get("opacity", 0.96)))
        self.wm_attributes("-transparentcolor", CHROMA)
        self.configure(fg_color=CHROMA)

        self.expanded = False
        self.expand_left = False
        self.state_mode = "idle"  # idle | fetching | downloading | done | error
        self.progress = 0.0
        self.status_msg = ""
        self._spin_angle = 0.0
        self._outside_ticks = 0
        self._dragging = False
        self._drag_moved = False
        self._dx = 0
        self._dy = 0
        self._settings_win = None
        self._donate_win = None
        self._reset_job = None

        x, y = self._initial_position()
        self.geometry(f"{self.ICON_SIZE}x{self.ICON_SIZE}+{x}+{y}")

        self._build_ui()
        self._build_menu()
        self._setup_dnd()
        self._draw_circle()
        self._hide_from_taskbar()

        self.after(60, self._animation_tick)
        self.after(140, self._hover_tick)

    def _hide_from_taskbar(self):
        # overrideredirect(True) already hides the floating icon from the taskbar.
        # Apply WS_EX_TOOLWINDOW via SetWindowPos (never withdraw/deiconify on overrideredirect).
        try:
            self.update_idletasks()
            user32 = ctypes.windll.user32
            hwnd = user32.GetParent(self.winfo_id()) or self.winfo_id()
            GWL_EXSTYLE = -20
            WS_EX_TOOLWINDOW = 0x00000080
            WS_EX_APPWINDOW = 0x00040000
            SWP_FLAGS = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020  # NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP_FLAGS)
        except Exception:
            pass

    def _initial_position(self):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        sx = self.settings.get("x")
        sy = self.settings.get("y")
        if sx is None or sy is None:
            sx = sw - self.ICON_SIZE - 28
            sy = sh - self.ICON_SIZE - 90
        return self._clamp(sx, sy, self.ICON_SIZE, self.ICON_SIZE)

    def _clamp(self, x, y, w, h):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = max(4, min(int(x), sw - w - 4))
        y = max(4, min(int(y), sh - h - 4))
        return x, y

    # -------------------- UI --------------------
    def _build_ui(self):
        self.root_frame = ctk.CTkFrame(self, fg_color=CHROMA, corner_radius=0)
        self.root_frame.pack(fill="both", expand=True)

        # Circular icon canvas (always visible)
        self.canvas = tk.Canvas(
            self.root_frame,
            width=self.ICON_SIZE,
            height=self.ICON_SIZE,
            bg=CHROMA,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.canvas.place(x=0, y=0)

        # Expandable pill for URL input
        pill_w = self.EXPANDED_W - self.ICON_SIZE - 8
        self.pill = ctk.CTkFrame(
            self.root_frame,
            width=pill_w,
            height=48,
            corner_radius=24,
            fg_color=BG,
            border_width=1,
            border_color=BORDER,
        )
        self.pill.pack_propagate(False)

        self.url_entry = ctk.CTkEntry(
            self.pill,
            placeholder_text="Paste video or reel URL...",
            font=F(11),
            height=34,
            corner_radius=17,
            fg_color=SURFACE,
            border_width=0,
            text_color=TEXT,
            placeholder_text_color=MUTED,
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(10, 6), pady=7)

        self.go_btn = ctk.CTkButton(
            self.pill,
            text="↓",
            width=34,
            height=34,
            corner_radius=17,
            font=F(15, "bold"),
            fg_color=ACCENT,
            hover_color="#0EA5E9",
            text_color="#06121E",
            command=self._submit_from_ui,
        )
        self.go_btn.pack(side="right", padx=(0, 7), pady=7)

        # Bindings
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._show_menu)
        self.root_frame.bind("<Button-3>", self._show_menu)
        self.canvas.bind("<Enter>", lambda e: self._expand())

        # Allow Ctrl+V immediately on hover while placeholder stays visible
        self.bind("<Control-KeyPress>", self._on_ctrl_keypress)
        self.bind("<Escape>", lambda e: self._collapse(force=True))

        self.url_entry.bind("<Return>", lambda e: self._submit_from_ui())
        self.url_entry.bind("<<Paste>>", self._on_paste_event)
        self.url_entry.bind("<Escape>", lambda e: self._collapse(force=True))

        # Bind directly on underlying tk.Entry so focus & Ctrl+V work on overrideredirect(True)
        # and on non-English (e.g. Persian) keyboard layouts (keycode 86 = V).
        inner = self.url_entry._entry
        inner.bind("<Button-1>", self._focus_entry, add="+")
        inner.bind("<Button-3>", self._show_entry_menu)
        inner.bind("<Return>", lambda e: self._submit_from_ui())
        inner.bind("<<Paste>>", self._on_paste_event, add="+")
        inner.bind("<Control-KeyPress>", self._on_ctrl_keypress)
        inner.bind("<Escape>", lambda e: self._collapse(force=True))

        self.entry_menu = tk.Menu(
            self,
            tearoff=0,
            bg=SURFACE,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="#06121E",
            bd=0,
            font=("Segoe UI", 9),
        )
        self.entry_menu.add_command(label="Paste & Download", command=self._paste_into_entry)

    def _setup_dnd(self):
        if not HAS_DND:
            return
        try:
            TkinterDnD._require(self)
        except Exception:
            return
        for target in (self.root_frame, self.canvas, self.pill, self.url_entry._entry):
            try:
                target.drop_target_register(DND_ALL)
                target.dnd_bind("<<DropEnter>>", self._on_drop_enter)
                target.dnd_bind("<<DropPosition>>", self._on_drop_enter)
                target.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    def _on_drop_enter(self, event):
        actions = getattr(event, "actions", ()) or ()
        if "copy" in actions:
            return "copy"
        if "link" in actions:
            return "link"
        return getattr(event, "action", "") or "copy"

    def _on_drop(self, event):
        raw = (getattr(event, "data", "") or "").replace("\x00", "").strip()
        if not raw:
            return "copy"
        # Strip braces added by tkdnd around strings/paths
        cleaned = raw.strip("{}").strip()
        match = re.search(r"https?://[^\s<>\"'{}]+", cleaned)
        if match:
            self._start_download(match.group(0))
            return "copy"
        # Handle dropped Windows .url shortcut files
        if cleaned.lower().endswith(".url") and os.path.isfile(cleaned):
            try:
                with open(cleaned, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                m = re.search(r"URL=(https?://\S+)", content, flags=re.IGNORECASE)
                if m:
                    self._start_download(m.group(1).strip())
            except Exception:
                pass
        return "copy"

    def _build_menu(self):
        self.menu = tk.Menu(
            self,
            tearoff=0,
            bg=SURFACE,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="#06121E",
            bd=0,
            font=("Segoe UI", 9),
        )
        self.menu.add_command(label="Paste & Download", command=self._paste_and_download)
        self.menu.add_command(label="Cancel Download", command=self._cancel_download)
        self.menu.add_separator()
        self.menu.add_command(label="Open Downloads Folder", command=self._open_downloads)
        self.menu.add_command(label="Settings...", command=self._open_settings)
        self.menu.add_command(label="♥ Support / Donate...", command=self._open_donate)
        self.menu.add_separator()
        self.menu.add_command(label="Exit", command=self._quit)

    def _show_menu(self, event):
        if self.downloader.is_busy:
            self.menu.entryconfig(1, state="normal")
        else:
            self.menu.entryconfig(1, state="disabled")
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    # -------------------- Expand / Collapse --------------------
    def _expand(self):
        if self.expanded or self._dragging:
            return
        if self.state_mode in ("fetching", "downloading"):
            return

        self.expanded = True
        self._outside_ticks = 0

        cur_x = self.winfo_x()
        cur_y = self.winfo_y()
        sw = self.winfo_screenwidth()

        # Decide direction: expand left if near right edge of screen
        self.expand_left = (cur_x + self.EXPANDED_W + 12) > sw

        if self.expand_left:
            new_x = max(4, cur_x - (self.EXPANDED_W - self.ICON_SIZE))
            self.geometry(f"{self.EXPANDED_W}x{self.EXPANDED_H}+{new_x}+{cur_y}")
            self.canvas.place(x=self.EXPANDED_W - self.ICON_SIZE, y=0)
            self.pill.place(x=0, y=8)
        else:
            self.geometry(f"{self.EXPANDED_W}x{self.EXPANDED_H}+{cur_x}+{cur_y}")
            self.canvas.place(x=0, y=0)
            self.pill.place(x=self.ICON_SIZE + 4, y=8)

        # Focus window (not entry) so placeholder remains visible until user clicks,
        # while Ctrl+V still works immediately.
        self.after(20, self._focus_window)

    def _focus_window(self):
        try:
            self.focus_force()
        except Exception:
            pass

    def _focus_entry(self, _event=None):
        try:
            self.focus_force()
            self.url_entry._entry.focus_set()
        except Exception:
            pass

    def _show_entry_menu(self, event):
        self._focus_entry()
        try:
            self.entry_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.entry_menu.grab_release()

    def _on_ctrl_keypress(self, event):
        # keycode 86 is physical 'V' key regardless of English/Persian keyboard layout
        if event.keycode == 86:
            self._paste_into_entry()
            return "break"
        # keycode 65 is physical 'A' key (Select All)
        if event.keycode == 65:
            self.url_entry._entry.select_range(0, "end")
            self.url_entry._entry.icursor("end")
            return "break"

    def _paste_into_entry(self):
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            return
        if not clip:
            return
        entry = self.url_entry._entry
        try:
            if entry.selection_present():
                entry.delete("sel.first", "sel.last")
        except Exception:
            pass
        entry.insert("insert", clip)
        if self.settings.get("auto_download_on_paste", True):
            self.after(40, self._check_pasted_url)

    def _collapse(self, force=False):
        if not self.expanded:
            return
        if not force and self.url_entry.get().strip():
            # Keep open briefly if user already typed/pasted something unless forced
            return

        cur_x = self.winfo_x()
        cur_y = self.winfo_y()
        if self.expand_left:
            icon_x = cur_x + (self.EXPANDED_W - self.ICON_SIZE)
        else:
            icon_x = cur_x

        self.pill.place_forget()
        self.canvas.place(x=0, y=0)
        icon_x, cur_y = self._clamp(icon_x, cur_y, self.ICON_SIZE, self.ICON_SIZE)
        self.geometry(f"{self.ICON_SIZE}x{self.ICON_SIZE}+{icon_x}+{cur_y}")
        self.expanded = False
        self._outside_ticks = 0

    def _hover_tick(self):
        if self.expanded and not self._dragging:
            px, py = self.winfo_pointerxy()
            wx, wy = self.winfo_rootx(), self.winfo_rooty()
            ww, wh = self.winfo_width(), self.winfo_height()
            inside = (wx - 8 <= px <= wx + ww + 8) and (wy - 8 <= py <= wy + wh + 8)
            if inside:
                self._outside_ticks = 0
            else:
                self._outside_ticks += 1
                has_text = bool(self.url_entry.get().strip())
                # Collapse quickly if empty, or after ~1.8s if user moved away
                if (not has_text and self._outside_ticks >= 3) or (self._outside_ticks >= 13):
                    self._collapse(force=True)
        self.after(140, self._hover_tick)

    # -------------------- Dragging --------------------
    def _on_press(self, event):
        self._dragging = True
        self._drag_moved = False
        self._dx = event.x_root - self.winfo_x()
        self._dy = event.y_root - self.winfo_y()

    def _on_drag(self, event):
        if not self._dragging:
            return
        nx = event.x_root - self._dx
        ny = event.y_root - self._dy
        if abs(nx - self.winfo_x()) > 3 or abs(ny - self.winfo_y()) > 3:
            self._drag_moved = True
        w = self.winfo_width()
        h = self.winfo_height()
        nx, ny = self._clamp(nx, ny, w, h)
        self.geometry(f"+{nx}+{ny}")

    def _on_release(self, _event):
        self._dragging = False
        if self._drag_moved:
            x = self.winfo_x()
            if self.expanded and self.expand_left:
                x += (self.EXPANDED_W - self.ICON_SIZE)
            self.settings.set("x", x)
            self.settings.set("y", self.winfo_y())
        else:
            # Click on icon toggles expand when idle
            if self.state_mode in ("idle", "done", "error"):
                if self.expanded:
                    self._collapse(force=True)
                else:
                    self._expand()

    # -------------------- Download Flow --------------------
    def _on_paste_event(self, _event=None):
        if self.settings.get("auto_download_on_paste", True):
            self.after(60, self._check_pasted_url)

    def _check_pasted_url(self):
        text = self.url_entry.get().strip()
        if is_valid_url(text):
            self._start_download(text)

    def _submit_from_ui(self):
        text = self.url_entry.get().strip()
        if not text:
            # Try clipboard if entry is empty
            self._paste_and_download()
            return
        self._start_download(text)

    def _paste_and_download(self):
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            clip = ""
        if is_valid_url(clip):
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clip)
            self._start_download(clip)
        else:
            self._expand()
            # Focus window (not entry) so placeholder remains visible until user clicks,
        # while Ctrl+V still works immediately.
        self.after(20, self._focus_window)

    def _focus_window(self):
        try:
            self.focus_force()
        except Exception:
            pass

    def _focus_entry(self, _event=None):
        try:
            self.focus_force()
            self.url_entry._entry.focus_set()
        except Exception:
            pass

    def _show_entry_menu(self, event):
        self._focus_entry()
        try:
            self.entry_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.entry_menu.grab_release()

    def _on_ctrl_keypress(self, event):
        # keycode 86 is physical 'V' key regardless of English/Persian keyboard layout
        if event.keycode == 86:
            self._paste_into_entry()
            return "break"
        # keycode 65 is physical 'A' key (Select All)
        if event.keycode == 65:
            self.url_entry._entry.select_range(0, "end")
            self.url_entry._entry.icursor("end")
            return "break"

    def _paste_into_entry(self):
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            return
        if not clip:
            return
        entry = self.url_entry._entry
        try:
            if entry.selection_present():
                entry.delete("sel.first", "sel.last")
        except Exception:
            pass
        entry.insert("insert", clip)
        if self.settings.get("auto_download_on_paste", True):
            self.after(40, self._check_pasted_url)

    def _start_download(self, url: str):
        if self.downloader.is_busy:
            return
        if self._reset_job is not None:
            self.after_cancel(self._reset_job)
            self._reset_job = None

        self.url_entry.delete(0, "end")
        self._collapse(force=True)
        self.state_mode = "fetching"
        self.progress = 0.0
        self._draw_circle()

        self.downloader.start(url, self._thread_safe_update)

    def _cancel_download(self):
        self.downloader.cancel()

    def _thread_safe_update(self, state: str, progress: float, info: str):
        self.after(0, lambda: self._apply_download_update(state, progress, info))

    def _apply_download_update(self, state: str, progress: float, info: str):
        self.state_mode = state
        self.progress = progress
        self.status_msg = info
        self._draw_circle()

        if state == "done":
            self._reset_job = self.after(2600, self._reset_to_idle)
        elif state in ("error", "cancelled"):
            self._reset_job = self.after(2800, self._reset_to_idle)

    def _reset_to_idle(self):
        self._reset_job = None
        if not self.downloader.is_busy:
            self.state_mode = "idle"
            self.progress = 0.0
            self._draw_circle()

    # -------------------- Circular Progress & Icon Drawing --------------------
    def _animation_tick(self):
        if self.state_mode == "fetching":
            self._spin_angle = (self._spin_angle - 16) % 360
            self._draw_circle()
        self.after(45, self._animation_tick)

    def _draw_circle(self):
        c = self.canvas
        c.delete("all")
        s = self.ICON_SIZE
        scale = 4
        ss = s * scale
        cx = cy = ss / 2

        # Render on BG inside circle for anti-aliased rings/icons,
        # then mask outside circle cleanly to CHROMA (#000001) with zero fringe.
        img = Image.new("RGBA", (ss, ss), (0, 0, 1, 255))
        draw = ImageDraw.Draw(img)

        pad = 4 * scale
        ring_pad = 8 * scale
        ring_w = int(3.8 * scale)

        # Outer dark badge + border
        draw.ellipse([pad, pad, ss - pad, ss - pad], fill=BG, outline=BORDER, width=int(1.6 * scale))

        # Progress track ring
        draw.ellipse([ring_pad, ring_pad, ss - ring_pad, ss - ring_pad], outline="#1E293B", width=ring_w)

        if self.state_mode == "fetching":
            # Pillow arc uses clockwise degrees from 3 o'clock; convert from Tkinter CCW
            start_deg = (-self._spin_angle - 95) % 360
            end_deg = (-self._spin_angle) % 360
            draw.arc(
                [ring_pad, ring_pad, ss - ring_pad, ss - ring_pad],
                start=start_deg, end=end_deg, fill=FETCH_CLR, width=ring_w
            )
            self._draw_arrow_pil(draw, cx, cy, scale, FETCH_CLR)

        elif self.state_mode == "downloading":
            pct = max(2.0, min(100.0, self.progress))
            sweep = (pct / 100.0) * 359.9
            draw.arc(
                [ring_pad, ring_pad, ss - ring_pad, ss - ring_pad],
                start=-90, end=-90 + sweep, fill=ACCENT, width=ring_w
            )

        elif self.state_mode == "done":
            draw.ellipse([ring_pad, ring_pad, ss - ring_pad, ss - ring_pad], outline=OK, width=ring_w)
            # Smooth checkmark
            pts = [
                (cx - 8 * scale, cy + 1 * scale),
                (cx - 2 * scale, cy + 7 * scale),
                (cx + 9 * scale, cy - 6 * scale),
            ]
            draw.line(pts, fill=OK, width=int(3.2 * scale), joint="curve")

        elif self.state_mode == "error":
            draw.ellipse([ring_pad, ring_pad, ss - ring_pad, ss - ring_pad], outline=ERR, width=ring_w)

        elif self.state_mode == "cancelled":
            draw.ellipse([ring_pad, ring_pad, ss - ring_pad, ss - ring_pad], outline=MUTED, width=ring_w)

        else:
            self._draw_arrow_pil(draw, cx, cy, scale, ACCENT)

        # Downsample with LANCZOS for silky-smooth inner anti-aliasing
        small = img.resize((s, s), Image.Resampling.LANCZOS)

        # Clean circular alpha mask against CHROMA so outer edge has zero dark fringe
        mask_hi = Image.new("L", (ss, ss), 0)
        ImageDraw.Draw(mask_hi).ellipse([pad, pad, ss - pad, ss - pad], fill=255)
        mask = mask_hi.resize((s, s), Image.Resampling.LANCZOS)

        bg_chroma = Image.new("RGBA", (s, s), (0, 0, 1, 255))
        # Threshold outer mask at 128 for crisp transparentcolor cutout
        hard_mask = mask.point(lambda p: 255 if p >= 128 else 0)
        final_img = Image.composite(small, bg_chroma, hard_mask).convert("RGB")

        self._circle_photo = ImageTk.PhotoImage(final_img)
        c.create_image(0, 0, anchor="nw", image=self._circle_photo)

        # Crisp ClearType text overlays
        if self.state_mode == "downloading":
            c.create_text(s / 2, s / 2, text=f"{int(self.progress)}%", fill=TEXT, font=(_resolve_font(), 10, "bold"))
        elif self.state_mode == "error":
            c.create_text(s / 2, s / 2, text="!", fill=ERR, font=(_resolve_font(), 15, "bold"))
        elif self.state_mode == "cancelled":
            c.create_text(s / 2, s / 2, text="×", fill=MUTED, font=(_resolve_font(), 14, "bold"))

    def _draw_arrow_pil(self, draw, cx, cy, scale, color):
        w = int(2.6 * scale)
        # Vertical shaft
        draw.line([(cx, cy - 8.5 * scale), (cx, cy + 4.5 * scale)], fill=color, width=w)
        # Arrow head
        draw.line(
            [(cx - 5.5 * scale, cy - 0.5 * scale), (cx, cy + 5 * scale), (cx + 5.5 * scale, cy - 0.5 * scale)],
            fill=color, width=w, joint="curve"
        )
        # Tray base
        draw.line([(cx - 7.5 * scale, cy + 8.5 * scale), (cx + 7.5 * scale, cy + 8.5 * scale)], fill=color, width=w)

    # -------------------- Actions --------------------
    def _open_downloads(self):
        d = self.settings.get("download_dir")
        os.makedirs(d, exist_ok=True)
        os.startfile(d)

    def _open_settings(self):
        if self._settings_win is not None and self._settings_win.winfo_exists():
            self._settings_win.lift()
            self._settings_win.focus_force()
            return
        self._settings_win = SettingsWindow(self, self.settings, self._on_settings_saved, on_donate=self._open_donate)

    def _open_donate(self):
        if self._donate_win is not None and self._donate_win.winfo_exists():
            self._donate_win.lift()
            self._donate_win.focus_force()
            return
        self._donate_win = DonateWindow(self)

    def _on_settings_saved(self):
        self.wm_attributes("-topmost", bool(self.settings.get("always_on_top", True)))

    def _quit(self):
        self.downloader.cancel()
        self.destroy()


if __name__ == "__main__":
    app = DownloadWidget()
    app.mainloop()
