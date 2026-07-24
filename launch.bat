@echo off
title YouTube Downloader
echo Starting YouTube Downloader...
cd /d "%~dp0"
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error starting application. Please check Python installation and dependencies.
    pause
)
