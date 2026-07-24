import os
import subprocess
import sys
import io
import urllib.request
import threading
from typing import Optional, Callable, Dict, Any
import customtkinter as ctk
from PIL import Image, ImageTk

class VideoCard(ctk.CTkFrame):
    """Component to display fetched YouTube video metadata and thumbnail."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=("gray90", "gray17"), corner_radius=12, **kwargs)

        self.grid_columnconfigure(1, weight=1)

        # Thumbnail Placeholder / Image Label
        self.thumbnail_label = ctk.CTkLabel(
            self,
            text="[No Preview]",
            width=160,
            height=90,
            fg_color=("gray80", "gray25"),
            corner_radius=8
        )
        self.thumbnail_label.grid(row=0, column=0, rowspan=3, padx=12, pady=12, sticky="n")

        # Video Title
        self.title_label = ctk.CTkLabel(
            self,
            text="Enter YouTube URL and click 'Fetch Info'",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
            wraplength=420,
            justify="left"
        )
        self.title_label.grid(row=0, column=1, padx=(0, 12), pady=(12, 4), sticky="ew")

        # Channel Name
        self.channel_label = ctk.CTkLabel(
            self,
            text="Channel: -",
            font=ctk.CTkFont(size=12),
            text_color="gray60",
            anchor="w"
        )
        self.channel_label.grid(row=1, column=1, padx=(0, 12), pady=2, sticky="ew")

        # Duration & Details
        self.info_label = ctk.CTkLabel(
            self,
            text="Duration: --:--",
            font=ctk.CTkFont(size=12),
            text_color="gray60",
            anchor="w"
        )
        self.info_label.grid(row=2, column=1, padx=(0, 12), pady=(2, 12), sticky="ew")

    def update_info(self, info: Dict[str, Any]):
        """Updates fields with video metadata and loads thumbnail asynchronously."""
        title = info.get("title", "Unknown Title")
        uploader = info.get("uploader", "Unknown Channel")
        duration = info.get("duration_formatted", "00:00")
        thumb_url = info.get("thumbnail")

        self.title_label.configure(text=title)
        self.channel_label.configure(text=f"Channel: {uploader}")
        self.info_label.configure(text=f"Duration: {duration}")

        if thumb_url:
            threading.Thread(target=self._load_thumbnail, args=(thumb_url,), daemon=True).start()

    def _load_thumbnail(self, url: str):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as resp:
                data = resp.read()
            img = Image.open(io.BytesIO(data))
            img = img.resize((160, 90), Image.Resampling.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(160, 90))
            self.after(0, lambda: self.thumbnail_label.configure(image=ctk_img, text=""))
        except Exception:
            pass


class ProgressBarCard(ctk.CTkFrame):
    """Component to render real-time download status, progress bar, speed, and ETA."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=("gray90", "gray17"), corner_radius=12, **kwargs)

        self.grid_columnconfigure(0, weight=1)

        # Status Line
        self.status_label = ctk.CTkLabel(
            self,
            text="Ready to download",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w"
        )
        self.status_label.grid(row=0, column=0, padx=16, pady=(12, 4), sticky="ew")

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self, height=12, corner_radius=6)
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=1, column=0, padx=16, pady=6, sticky="ew")

        # Metrics Container (Percentage, Speed, ETA, Size)
        self.metrics_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_frame.grid(row=2, column=0, padx=16, pady=(4, 12), sticky="ew")
        self.metrics_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.lbl_percent = ctk.CTkLabel(self.metrics_frame, text="0.0%", font=ctk.CTkFont(size=11), text_color="gray60")
        self.lbl_percent.grid(row=0, column=0, sticky="w")

        self.lbl_speed = ctk.CTkLabel(self.metrics_frame, text="Speed: --", font=ctk.CTkFont(size=11), text_color="gray60")
        self.lbl_speed.grid(row=0, column=1, sticky="w")

        self.lbl_eta = ctk.CTkLabel(self.metrics_frame, text="ETA: --:--", font=ctk.CTkFont(size=11), text_color="gray60")
        self.lbl_eta.grid(row=0, column=2, sticky="w")

        self.lbl_size = ctk.CTkLabel(self.metrics_frame, text="Size: --", font=ctk.CTkFont(size=11), text_color="gray60")
        self.lbl_size.grid(row=0, column=3, sticky="e")

    def update_progress(self, data: Dict[str, Any]):
        """Updates progress bar and metric text."""
        pct = data.get("percentage", 0.0)
        self.progress_bar.set(pct / 100.0)
        self.lbl_percent.configure(text=f"{pct:.1f}%")

        if data.get("status") == "downloading":
            filename = data.get("filename", "video")
            self.status_label.configure(text=f"Downloading: {filename}")
            self.lbl_speed.configure(text=f"Speed: {data.get('speed_str', '0 B/s')}")
            self.lbl_eta.configure(text=f"ETA: {data.get('eta_str', '00:00')}")
            self.lbl_size.configure(text=f"{data.get('downloaded_str', '0 B')} / {data.get('total_str', '0 B')}")
        elif data.get("status") == "processing":
            self.status_label.configure(text=data.get("message", "Processing video stream..."))

    def reset(self, message: str = "Ready to download"):
        self.progress_bar.set(0.0)
        self.status_label.configure(text=message)
        self.lbl_percent.configure(text="0.0%")
        self.lbl_speed.configure(text="Speed: --")
        self.lbl_eta.configure(text="ETA: --:--")
        self.lbl_size.configure(text="Size: --")


class HistoryRow(ctk.CTkFrame):
    """Component representing a single download item in the history list."""

    def __init__(self, master, entry: Dict[str, Any], **kwargs):
        super().__init__(master, fg_color=("gray85", "gray20"), corner_radius=8, **kwargs)

        self.entry = entry
        self.grid_columnconfigure(0, weight=1)

        # Title & Quality
        title_text = f"{entry.get('title', 'Unknown')} [{entry.get('quality', 'Video')}]"
        self.title_lbl = ctk.CTkLabel(
            self,
            text=title_text,
            font=ctk.CTkFont(size=12, weight="bold"),
            anchor="w"
        )
        self.title_lbl.grid(row=0, column=0, padx=12, pady=(8, 2), sticky="ew")

        # Metadata info (Timestamp & Path)
        filepath = entry.get("filepath", "")
        timestamp = entry.get("timestamp", "")
        filesize = entry.get("filesize", "")
        sub_text = f"{timestamp}  |  {filesize}  |  {filepath}"
        self.sub_lbl = ctk.CTkLabel(
            self,
            text=sub_text,
            font=ctk.CTkFont(size=10),
            text_color="gray60",
            anchor="w"
        )
        self.sub_lbl.grid(row=1, column=0, padx=12, pady=(0, 8), sticky="ew")

        # Action Buttons Frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=0, column=1, rowspan=2, padx=12, pady=8, sticky="e")

        self.btn_open = ctk.CTkButton(
            btn_frame,
            text="Open File",
            width=80,
            height=28,
            command=self._open_file
        )
        self.btn_open.pack(side="left", padx=4)

        self.btn_folder = ctk.CTkButton(
            btn_frame,
            text="Open Folder",
            width=80,
            height=28,
            fg_color="gray40",
            hover_color="gray30",
            command=self._open_folder
        )
        self.btn_folder.pack(side="left", padx=4)

    def _open_file(self):
        filepath = self.entry.get("filepath")
        if filepath and os.path.exists(filepath):
            if sys.platform == "win32":
                os.startfile(filepath)
            elif sys.platform == "darwin":
                subprocess.run(["open", filepath])
            else:
                subprocess.run(["xdg-open", filepath])

    def _open_folder(self):
        filepath = self.entry.get("filepath")
        if filepath:
            folder = os.path.dirname(filepath)
            if os.path.exists(folder):
                if sys.platform == "win32":
                    os.startfile(folder)
                elif sys.platform == "darwin":
                    subprocess.run(["open", folder])
                else:
                    subprocess.run(["xdg-open", folder])
