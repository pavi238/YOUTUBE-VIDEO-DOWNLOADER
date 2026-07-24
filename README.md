# YouTube Video & Audio Downloader 🚀

A modern, high-performance YouTube Video & Audio Downloader built with **Python 3.11+**, **`yt-dlp`**, **`CustomTkinter`**, and **`Rich`**.

Features a sleek Desktop GUI and an interactive Terminal CLI interface.

---

## ✨ Features

- 🎥 **High Definition Downloads**: Supports 4K, 2K, 1080p, 720p, 480p, and 360p resolutions.
- 🎵 **Audio Extraction**: Extract audio into MP3, M4A, or WAV format with custom bitrates.
- ⚡ **Real-Time Progress Tracking**: Live percentage progress bar, download speed (MB/s), ETA countdown, and file size metrics.
- 🖼️ **Thumbnail & Metadata Fetcher**: View video title, channel name, duration, and thumbnail preview before downloading.
- 📁 **Download History**: Keep track of downloaded videos with direct "Open File" and "Open Folder" actions.
- 🎨 **Modern GUI**: Built with `CustomTkinter` featuring dark/light theme support.
- 💻 **Interactive CLI**: Rich terminal mode with colorful progress bars and spinners.

---

## 📁 Project Structure

```
TEST 7 YOUTUBE/
│
├── core/
│   ├── __init__.py
│   ├── downloader.py       # yt-dlp wrapper with progress callbacks
│   ├── history.py          # JSON download history manager
│   └── utils.py            # Formatting helpers & FFmpeg check
│
├── ui/
│   ├── __init__.py
│   ├── app.py              # Main CustomTkinter Application UI
│   └── components.py       # VideoCard, ProgressBarCard, HistoryRow
│
├── cli.py                  # Terminal interactive CLI
├── main.py                 # Main entry point launcher (GUI / CLI)
├── requirements.txt        # Python dependencies
└── README.md               # Documentation & manual
```

---

## 🛠️ Installation & Setup

### 1. Clone / Navigate to Directory
```bash
cd "C:\Users\ASUS\Downloads\TEST 7 YOUTUBE"
```

### 2. Install Required Packages
```bash
pip install -r requirements.txt
```

---

## 🎬 How to Run

### Option A: Launch Desktop GUI
```bash
python main.py
```

### Option B: Launch Terminal CLI Mode
```bash
python main.py --cli
```

---

## 🔊 FFmpeg Recommendation

For resolutions above 720p (where YouTube splits video and audio streams into separate channels), `yt-dlp` uses **FFmpeg** to merge the video and audio streams seamlessly.

- If FFmpeg is installed in your system PATH, the app will automatically detect it and enable full 4K stream merging.
- If FFmpeg is not installed, downloads will still work up to 720p format.
