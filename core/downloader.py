import os
import re
import threading
from typing import Callable, Optional, Dict, Any, List
import yt_dlp

from core.utils import format_bytes, format_seconds, clean_youtube_url

class DownloaderCancelledException(Exception):
    """Raised when a download is cancelled by the user."""
    pass

class YouTubeDownloader:
    """Core YouTube video and audio downloader wrapper using yt-dlp."""

    def __init__(self):
        self._cancel_flag = False

    def cancel(self):
        """Sets the cancel flag to stop active download."""
        self._cancel_flag = True

    def fetch_info(self, url: str) -> Dict[str, Any]:
        """
        Extracts video/playlist metadata without downloading.
        Returns title, uploader, duration, thumbnail, and detailed quality/size options.
        """
        clean_url = clean_youtube_url(url)
        is_direct_video = ("v=" in clean_url or "/shorts/" in clean_url or "youtu.be/" in clean_url)

        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'noplaylist': is_direct_video,
            'nocheckcertificate': True,
            'ignoreerrors': True,
            'allow_unplayable_formats': False,
            'socket_timeout': 12,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(clean_url, download=False)
            if info is None:
                raise ValueError("Could not extract info for the provided URL.")

            if info.get('_type') == 'playlist' and 'entries' in info:
                entries = [e for e in info.get('entries', []) if e]
                if entries:
                    info = entries[0]

            title = info.get('title', 'Unknown Title')
            uploader = info.get('uploader', info.get('channel', 'Unknown Channel'))
            duration = info.get('duration', 0)
            thumbnail = info.get('thumbnail', '')
            view_count = info.get('view_count', 0)

            formats = info.get('formats', [])
            duration_sec = duration or 0

            # 1. Find best audio size
            best_audio_size = 0
            for fmt in formats:
                if fmt.get('acodec') != 'none' and fmt.get('vcodec') == 'none':
                    sz = fmt.get('filesize') or fmt.get('filesize_approx') or 0
                    if sz > best_audio_size:
                        best_audio_size = sz

            if not best_audio_size and duration_sec:
                best_audio_size = (duration_sec * 192000) / 8

            # 2. Map video resolutions with calculated size
            height_map = {}
            for fmt in formats:
                height = fmt.get('height')
                if height and height >= 144:
                    vsize = fmt.get('filesize') or fmt.get('filesize_approx') or 0
                    if not vsize and duration_sec:
                        bitrates = {
                            2160: 15000000, 1440: 8000000, 1080: 4500000,
                            720: 2500000, 480: 1200000, 360: 750000, 240: 400000, 144: 200000
                        }
                        br = bitrates.get(height, 1000000)
                        vsize = (duration_sec * br) / 8

                    total_est_size = vsize + (best_audio_size if fmt.get('acodec') == 'none' else 0)

                    if height not in height_map or total_est_size > height_map[height]['size']:
                        height_map[height] = {
                            'height': height,
                            'size': total_est_size,
                            'ext': fmt.get('ext', 'mp4')
                        }

            # 3. Build format options list
            format_options = []
            sorted_heights = sorted(height_map.keys(), reverse=True)

            for h in sorted_heights:
                item = height_map[h]
                size_str = format_bytes(item['size'])
                if h >= 2160:
                    badge = "4K Ultra HD"
                elif h >= 1440:
                    badge = "2K Quad HD"
                elif h >= 1080:
                    badge = "1080p Full HD"
                elif h >= 720:
                    badge = "720p HD"
                elif h >= 480:
                    badge = "480p SD"
                else:
                    badge = f"{h}p"

                label = f"{badge} ~ {size_str}"
                format_options.append({
                    "label": label,
                    "quality_id": f"{h}p",
                    "height": h,
                    "size_str": size_str,
                    "type": "video"
                })

            audio_size_str = format_bytes(best_audio_size) if best_audio_size else "~ 5 MB"
            format_options.append({
                "label": f"Audio MP3 (192kbps) ~ {audio_size_str}",
                "quality_id": "Audio Only (MP3)",
                "height": 0,
                "size_str": audio_size_str,
                "type": "audio"
            })
            format_options.append({
                "label": f"Audio M4A High Quality ~ {audio_size_str}",
                "quality_id": "Audio Only (M4A)",
                "height": 0,
                "size_str": audio_size_str,
                "type": "audio"
            })

            preset_qualities = [opt["label"] for opt in format_options]

            return {
                "title": title,
                "uploader": uploader,
                "duration": duration,
                "duration_formatted": format_seconds(duration),
                "thumbnail": thumbnail,
                "view_count": view_count,
                "format_options": format_options,
                "preset_qualities": preset_qualities,
            }

    def download(
        self,
        url: str,
        output_path: str,
        quality: str = "Best Quality",
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        completion_callback: Optional[Callable[[bool, str, Optional[str]], None]] = None
    ):
        """
        Downloads the video/audio stream in a thread.
        Handles progress updates and completion callbacks.
        """
        self._cancel_flag = False
        clean_url = clean_youtube_url(url)
        is_direct_video = ("v=" in clean_url or "/shorts/" in clean_url or "youtu.be/" in clean_url)

        def my_hook(d):
            if self._cancel_flag:
                raise DownloaderCancelledException("Download cancelled by user.")

            if d['status'] == 'downloading':
                total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                downloaded = d.get('downloaded_bytes', 0)
                speed = d.get('speed') or 0
                eta = d.get('eta') or 0
                percentage = (downloaded / total * 100) if total > 0 else 0

                progress_data = {
                    'status': 'downloading',
                    'percentage': round(percentage, 1),
                    'downloaded_str': format_bytes(downloaded),
                    'total_str': format_bytes(total),
                    'speed_str': f"{format_bytes(speed)}/s" if speed else "0 B/s",
                    'eta_str': format_seconds(eta) if eta else "00:00",
                    'filename': os.path.basename(d.get('filename', 'video')),
                }
                if progress_callback:
                    progress_callback(progress_data)

            elif d['status'] == 'finished':
                if progress_callback:
                    progress_callback({
                        'status': 'processing',
                        'percentage': 100.0,
                        'downloaded_str': '100%',
                        'total_str': '100%',
                        'speed_str': 'Merging...',
                        'eta_str': '00:00',
                        'filename': os.path.basename(d.get('filename', 'video')),
                        'message': 'Processing / Merging stream...'
                    })

        ydl_opts = {
            'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
            'progress_hooks': [my_hook],
            'quiet': True,
            'noprogress': True,
            'no_warnings': True,
            'noplaylist': is_direct_video,
            'nocheckcertificate': True,
            'socket_timeout': 15,
        }

        # Robust Quality & Resolution Height Parsing
        q_lower = quality.lower()
        if "mp3" in q_lower:
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            })
        elif "m4a" in q_lower:
            ydl_opts.update({
                'format': 'bestaudio[ext=m4a]/bestaudio/best',
            })
        else:
            target_height = None
            if "4k" in q_lower or "2160" in q_lower:
                target_height = 2160
            elif "2k" in q_lower or "1440" in q_lower:
                target_height = 1440
            else:
                nums = [int(s) for s in re.findall(r'\d+', quality)]
                res_nums = [n for n in nums if n in [2160, 1440, 1080, 720, 480, 360, 240, 144]]
                if res_nums:
                    target_height = res_nums[0]

            if target_height:
                ydl_opts['format'] = f'bestvideo[height<={target_height}]+bestaudio/best[height<={target_height}]/best'
            else:
                ydl_opts['format'] = 'bestvideo+bestaudio/best'

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(clean_url, download=True)
                downloaded_file = ydl.prepare_filename(info)
                if "mp3" in q_lower:
                    downloaded_file = os.path.splitext(downloaded_file)[0] + ".mp3"

                if completion_callback:
                    completion_callback(True, "Download completed successfully!", downloaded_file)
        except DownloaderCancelledException:
            if completion_callback:
                completion_callback(False, "Download was cancelled.", None)
        except Exception as e:
            if completion_callback:
                completion_callback(False, f"Download failed: {str(e)}", None)
