import os
import re
import shutil
from pathlib import Path

def format_bytes(bytes_count: float) -> str:
    """Formats bytes into human readable format (KB, MB, GB)."""
    if not bytes_count or bytes_count <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    unit_idx = 0
    size = float(bytes_count)
    while size >= 1024 and unit_idx < len(units) - 1:
        size /= 1024
        unit_idx += 1
    return f"{size:.2f} {units[unit_idx]}"

def format_seconds(seconds: float) -> str:
    """Formats seconds into MM:SS or HH:MM:SS format."""
    if not seconds or seconds < 0:
        return "00:00"
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"

def is_valid_youtube_url(url: str) -> bool:
    """Validates YouTube URL (videos, shorts, playlists, mobile links)."""
    if not url:
        return False
    clean_url = url.strip()
    domains = ["youtube.com", "youtu.be", "m.youtube.com", "music.youtube.com"]
    return any(domain in clean_url.lower() for domain in domains) or clean_url.startswith("http")

def clean_youtube_url(url: str) -> str:
    """Normalizes and cleans YouTube URL for reliable yt-dlp parsing."""
    if not url:
        return ""
    clean = url.strip()
    # Remove leading/trailing spaces and quotes
    clean = clean.strip("\"'")
    return clean

def check_ffmpeg_installed() -> bool:
    """Checks if FFmpeg executable is available in system PATH."""
    return shutil.which("ffmpeg") is not None

def get_default_download_dir() -> str:
    """Returns the default user Downloads directory."""
    downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.exists(downloads_path):
        os.makedirs(downloads_path, exist_ok=True)
    return downloads_path
