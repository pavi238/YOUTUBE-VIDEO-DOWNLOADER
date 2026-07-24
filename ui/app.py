import os
import threading
from typing import Optional, Dict, Any
import customtkinter as ctk

from core.downloader import YouTubeDownloader
from core.history import HistoryManager
from core.utils import is_valid_youtube_url, check_ffmpeg_installed, get_default_download_dir, format_bytes
from ui.components import VideoCard, ProgressBarCard, HistoryRow

# Appearance Configuration
ctk.set_appearance_mode("System")  # Options: System, Dark, Light
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    """Main CustomTkinter YouTube Video Downloader Application Window."""

    def __init__(self):
        super().__init__()

        # Window Setup
        self.title("YouTube Video & Audio Downloader")
        self.geometry("780x680")
        self.minsize(700, 600)

        # Core Engines
        self.downloader = YouTubeDownloader()
        self.history_mgr = HistoryManager()
        self.current_info: Optional[Dict[str, Any]] = None
        self.is_downloading = False
        self.download_path = get_default_download_dir()

        # Build UI Layout
        self._create_widgets()
        self._check_ffmpeg_status()
        self._load_history_list()

    def _create_widgets(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header Frame
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=20, pady=(16, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        title_lbl = ctk.CTkLabel(
            header,
            text="YouTube Downloader",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_lbl.grid(row=0, column=0, sticky="w")

        self.ffmpeg_badge = ctk.CTkLabel(
            header,
            text="FFmpeg: Checking...",
            font=ctk.CTkFont(size=11),
            text_color="gray60"
        )
        self.ffmpeg_badge.grid(row=0, column=1, sticky="e")

        # Tabview (Downloader & History)
        self.tabview = ctk.CTkTabview(self, corner_radius=12)
        self.tabview.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")

        self.tab_download = self.tabview.add("Downloader")
        self.tab_history = self.tabview.add("History")

        self._setup_downloader_tab()
        self._setup_history_tab()

    def _setup_downloader_tab(self):
        self.tab_download.grid_columnconfigure(0, weight=1)

        # URL Input Row
        url_frame = ctk.CTkFrame(self.tab_download, fg_color="transparent")
        url_frame.grid(row=0, column=0, padx=10, pady=(10, 8), sticky="ew")
        url_frame.grid_columnconfigure(0, weight=1)

        self.url_entry = ctk.CTkEntry(
            url_frame,
            placeholder_text="Paste YouTube Video or Playlist URL here...",
            height=40,
            font=ctk.CTkFont(size=13)
        )
        self.url_entry.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        btn_paste = ctk.CTkButton(
            url_frame,
            text="Paste",
            width=70,
            height=40,
            command=self._paste_clipboard
        )
        btn_paste.grid(row=0, column=1, padx=(0, 8))

        self.btn_fetch = ctk.CTkButton(
            url_frame,
            text="Fetch Info",
            width=100,
            height=40,
            command=self._on_fetch_clicked
        )
        self.btn_fetch.grid(row=0, column=2)

        # Video Metadata Card
        self.video_card = VideoCard(self.tab_download)
        self.video_card.grid(row=1, column=0, padx=10, pady=8, sticky="ew")

        # Settings Row (Quality Selector & Folder Picker)
        settings_frame = ctk.CTkFrame(self.tab_download, fg_color="transparent")
        settings_frame.grid(row=2, column=0, padx=10, pady=8, sticky="ew")
        settings_frame.grid_columnconfigure(1, weight=1)

        lbl_quality = ctk.CTkLabel(settings_frame, text="Quality:", font=ctk.CTkFont(size=13, weight="bold"))
        lbl_quality.grid(row=0, column=0, padx=(0, 8), sticky="w")

        self.combo_quality = ctk.CTkOptionMenu(
            settings_frame,
            values=["Best Quality", "1080p", "720p", "480p", "360p", "Audio Only (MP3)"],
            height=36
        )
        self.combo_quality.grid(row=0, column=1, padx=(0, 16), sticky="ew")

        lbl_folder = ctk.CTkLabel(settings_frame, text="Save To:", font=ctk.CTkFont(size=13, weight="bold"))
        lbl_folder.grid(row=0, column=2, padx=(0, 8), sticky="w")

        self.entry_folder = ctk.CTkEntry(settings_frame, height=36)
        self.entry_folder.insert(0, self.download_path)
        self.entry_folder.grid(row=0, column=3, padx=(0, 8), sticky="ew")

        btn_browse = ctk.CTkButton(
            settings_frame,
            text="Browse",
            width=80,
            height=36,
            command=self._browse_folder
        )
        btn_browse.grid(row=0, column=4)

        # Download / Action Button
        self.btn_download = ctk.CTkButton(
            self.tab_download,
            text="Start Download",
            height=46,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#1a73e8",
            hover_color="#1557b0",
            command=self._on_download_clicked
        )
        self.btn_download.grid(row=3, column=0, padx=10, pady=(12, 8), sticky="ew")

        # Progress Bar Card
        self.progress_card = ProgressBarCard(self.tab_download)
        self.progress_card.grid(row=4, column=0, padx=10, pady=8, sticky="ew")

    def _setup_history_tab(self):
        self.tab_history.grid_columnconfigure(0, weight=1)
        self.tab_history.grid_rowconfigure(1, weight=1)

        # History Header / Toolbar
        toolbar = ctk.CTkFrame(self.tab_history, fg_color="transparent")
        toolbar.grid(row=0, column=0, padx=10, pady=(10, 6), sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1)

        lbl_hist = ctk.CTkLabel(toolbar, text="Downloaded Items History", font=ctk.CTkFont(size=14, weight="bold"))
        lbl_hist.grid(row=0, column=0, sticky="w")

        btn_refresh = ctk.CTkButton(toolbar, text="Refresh", width=80, command=self._load_history_list)
        btn_refresh.grid(row=0, column=1, padx=6)

        btn_clear = ctk.CTkButton(toolbar, text="Clear All", width=80, fg_color="firebrick", hover_color="darkred", command=self._clear_history)
        btn_clear.grid(row=0, column=2)

        # Scrollable Frame for History Items
        self.scroll_history = ctk.CTkScrollableFrame(self.tab_history, corner_radius=8)
        self.scroll_history.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")

    def _check_ffmpeg_status(self):
        has_ffmpeg = check_ffmpeg_installed()
        if has_ffmpeg:
            self.ffmpeg_badge.configure(text="FFmpeg: Installed (Full 4K Support)", text_color="green")
        else:
            self.ffmpeg_badge.configure(text="FFmpeg: Not Found (720p Max Merging)", text_color="orange")

    def _paste_clipboard(self):
        try:
            clipboard_text = self.clipboard_get().strip()
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clipboard_text)
            if is_valid_youtube_url(clipboard_text):
                self._on_fetch_clicked()
        except Exception:
            pass

    def _browse_folder(self):
        folder = ctk.filedialog.askdirectory(initialdir=self.download_path)
        if folder:
            self.download_path = folder
            self.entry_folder.delete(0, "end")
            self.entry_folder.insert(0, folder)

    def _on_fetch_clicked(self):
        url = self.url_entry.get().strip()
        if not is_valid_youtube_url(url):
            self.progress_card.reset("Error: Invalid YouTube URL")
            return

        self.btn_fetch.configure(state="disabled", text="Fetching...")
        self.progress_card.reset("Fetching video metadata...")

        def thread_target():
            try:
                info = self.downloader.fetch_info(url)
                self.current_info = info
                self.after(0, lambda: self._update_fetched_info(info))
            except Exception as e:
                self.after(0, lambda: self.progress_card.reset(f"Fetch Error: {str(e)}"))
            finally:
                self.after(0, lambda: self.btn_fetch.configure(state="normal", text="Fetch Info"))

        threading.Thread(target=thread_target, daemon=True).start()

    def _update_fetched_info(self, info: Dict[str, Any]):
        self.video_card.update_info(info)
        avail = info.get("preset_qualities", [])
        if avail:
            self.combo_quality.configure(values=avail)
            self.combo_quality.set(avail[0])
        self.progress_card.reset("Metadata loaded. Ready to download.")

    def _on_download_clicked(self):
        if self.is_downloading:
            # User wants to cancel
            self.downloader.cancel()
            self.btn_download.configure(state="disabled", text="Cancelling...")
            return

        url = self.url_entry.get().strip()
        if not is_valid_youtube_url(url):
            self.progress_card.reset("Error: Please enter a valid YouTube URL.")
            return

        save_path = self.entry_folder.get().strip()
        if not os.path.exists(save_path):
            try:
                os.makedirs(save_path, exist_ok=True)
            except Exception as e:
                self.progress_card.reset(f"Error: Invalid folder path ({e})")
                return

        quality = self.combo_quality.get()

        self.is_downloading = True
        self.btn_download.configure(text="Cancel Download", fg_color="darkred", hover_color="firebrick")
        self.btn_fetch.configure(state="disabled")

        def progress_cb(data):
            self.after(0, lambda: self.progress_card.update_progress(data))

        def completion_cb(success: bool, message: str, filepath: Optional[str]):
            self.after(0, lambda: self._on_download_finished(success, message, filepath, url, quality))

        def thread_target():
            self.downloader.download(
                url=url,
                output_path=save_path,
                quality=quality,
                progress_callback=progress_cb,
                completion_callback=completion_cb
            )

        threading.Thread(target=thread_target, daemon=True).start()

    def _on_download_finished(self, success: bool, message: str, filepath: Optional[str], url: str, quality: str):
        self.is_downloading = False
        self.btn_download.configure(text="Start Download", fg_color="#1a73e8", hover_color="#1557b0", state="normal")
        self.btn_fetch.configure(state="normal")

        if success and filepath and os.path.exists(filepath):
            self.progress_card.reset(f"Success! Saved to {os.path.basename(filepath)}")

            # Record entry in history
            title = self.current_info.get("title") if self.current_info else os.path.basename(filepath)
            size_str = format_bytes(os.path.getsize(filepath))
            self.history_mgr.add_entry(
                title=title,
                url=url,
                filepath=filepath,
                filesize=size_str,
                quality=quality
            )
            self._load_history_list()
        else:
            self.progress_card.reset(message)

    def _load_history_list(self):
        # Clear existing items
        for widget in self.scroll_history.winfo_children():
            widget.destroy()

        history = self.history_mgr.load_history()
        if not history:
            no_hist = ctk.CTkLabel(
                self.scroll_history,
                text="No download history yet.",
                font=ctk.CTkFont(size=12),
                text_color="gray60"
            )
            no_hist.pack(pady=20)
            return

        for entry in history:
            row = HistoryRow(self.scroll_history, entry=entry)
            row.pack(fill="x", padx=4, pady=4)

    def _clear_history(self):
        self.history_mgr.clear_history()
        self._load_history_list()
