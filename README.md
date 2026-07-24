# 🎬 YouTube Video & Audio Downloader

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![yt-dlp](https://img.shields.io/badge/yt--dlp-Latest-red)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-GUI-green)
![Rich](https://img.shields.io/badge/Rich-CLI-purple)
![License](https://img.shields.io/badge/License-MIT-brightgreen)

A modern desktop application for downloading YouTube videos and audio with an intuitive graphical interface and an interactive command-line mode. Built using **Python**, **yt-dlp**, **CustomTkinter**, and **Rich**, the application provides high-speed downloads, real-time progress tracking, metadata preview, and download history management.

---

# ✨ Key Features

### 🎥 Video Downloader
- Download videos in multiple resolutions (4K, 2K, 1080p, 720p, 480p & 360p)
- Automatic video and audio stream merging
- High-speed downloads using **yt-dlp**

### 🎵 Audio Downloader
- Extract audio from YouTube videos
- Supports MP3, M4A, and WAV formats
- Custom audio quality selection

### 📊 Download Monitoring
- Live progress bar
- Download speed indicator
- ETA countdown
- File size tracking

### 🖼 Video Preview
- Fetch video title
- Channel information
- Duration
- Thumbnail preview before download

### 📂 Download History
- View previously downloaded files
- Open downloaded files directly
- Quick access to download folder

### 🎨 User Interface
- Modern desktop GUI using CustomTkinter
- Dark & Light theme support
- Interactive terminal interface powered by Rich

---

# 🛠 Technology Stack

| Category | Technologies |
|-----------|--------------|
| **Programming Language** | Python 3.11 |
| **Downloader Engine** | yt-dlp |
| **GUI Framework** | CustomTkinter |
| **CLI Framework** | Rich |
| **Media Processing** | FFmpeg |
| **Data Storage** | JSON |
| **Version Control** | Git & GitHub |

---

# 📂 Project Structure

```text
YouTube-Downloader/
│
├── core/
│   ├── downloader.py
│   ├── history.py
│   └── utils.py
│
├── ui/
│   ├── app.py
│   └── components.py
│
├── cli.py
├── main.py
├── requirements.txt
├── README.md
└── assets/
```

---

# 🚀 Installation

## Clone the Repository

```bash
git clone https://github.com/yourusername/YouTube-Downloader.git

cd YouTube-Downloader
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

# ▶️ Running the Application

### Launch Desktop GUI

```bash
python main.py
```

### Launch CLI Version

```bash
python main.py --cli
```

---

# 🔧 FFmpeg Support

For high-resolution downloads (1080p and above), **FFmpeg** is required to merge separate video and audio streams.

- Automatically detected if installed.
- Enables seamless 1080p, 2K, and 4K downloads.
- Downloads up to 720p are supported without FFmpeg.

---

# 📌 Core Functionalities

- YouTube Video Downloader
- Audio Extraction
- HD & 4K Downloads
- Metadata Preview
- Thumbnail Viewer
- Download History
- GUI & CLI Support
- Live Progress Tracking
- FFmpeg Integration

---

# 🎓 Internship Details

This project was developed as part of my **Python Programming Internship** at **Codtech IT Solutions Private Limited**. During this internship, I gained practical experience in developing desktop applications, integrating third-party libraries, handling multimedia downloads, designing user-friendly interfaces, and building efficient Python applications.

| Field | Details |
|--------|---------|
| **Organization** | Codtech IT Solutions Private Limited |
| **Internship Domain** | Python Programming |
| **Duration** | 4 Weeks |
| **Internship Period** | 04 July 2026 – 01 August 2026 |
| **Intern ID** | CITS6495 |

### Technologies & Skills Applied

- Python 3
- yt-dlp
- CustomTkinter
- Rich
- FFmpeg
- JSON Data Handling
- Desktop GUI Development
- Command-Line Interface (CLI)
- File Management
- Third-Party Library Integration
- Multimedia Processing
- Git & GitHub

---

# 📄 License

This project is licensed under the **MIT License** and is intended for educational and learning purposes.
