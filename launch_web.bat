@echo off
title YouTube Downloader Web App
echo Starting YouTube Downloader Full-Stack Web Server...
cd /d "%~dp0"

start http://127.0.0.1:8000
python server.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Server error encountered. Please ensure Python dependencies are installed.
    pause
)
