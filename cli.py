import sys
import os
import time
import threading
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, DownloadColumn, TransferSpeedColumn, TimeRemainingColumn
from rich.table import Table

from core.downloader import YouTubeDownloader
from core.history import HistoryManager
from core.utils import is_valid_youtube_url, get_default_download_dir, format_bytes

console = Console()

def run_cli():
    console.print(Panel.fit(
        "[bold red]YouTube Video & Audio Downloader[/bold red]\n"
        "[dim]Powered by yt-dlp & Rich Terminal UI[/dim]",
        border_style="red"
    ))

    # 1. URL Input
    while True:
        url = Prompt.ask("\n[bold yellow]Enter YouTube URL[/bold yellow]").strip()
        if is_valid_youtube_url(url):
            break
        console.print("[bold red]Invalid YouTube URL. Please try again.[/bold red]")

    downloader = YouTubeDownloader()

    # 2. Fetch Metadata
    with console.status("[bold green]Fetching video metadata...[/bold green]", spinner="dots"):
        try:
            info = downloader.fetch_info(url)
        except Exception as e:
            console.print(f"[bold red]Error fetching info: {e}[/bold red]")
            sys.exit(1)

    # 3. Print Metadata Table
    table = Table(title="Video Details", show_header=True, header_style="bold magenta")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Title", info.get("title", "N/A"))
    table.add_row("Channel", info.get("uploader", "N/A"))
    table.add_row("Duration", info.get("duration_formatted", "N/A"))
    console.print(table)

    # 4. Select Quality
    qualities = info.get("preset_qualities", ["Best Quality", "1080p", "720p", "480p", "Audio Only (MP3)"])
    console.print("\n[bold yellow]Select Quality:[/bold yellow]")
    for idx, q in enumerate(qualities, 1):
        console.print(f"  [bold cyan]{idx}[/bold cyan]. {q}")

    q_choice = Prompt.ask("Enter choice number", default="1")
    try:
        q_idx = int(q_choice) - 1
        quality = qualities[q_idx] if 0 <= q_idx < len(qualities) else qualities[0]
    except ValueError:
        quality = qualities[0]

    # 5. Output Directory
    default_dir = get_default_download_dir()
    save_path = Prompt.ask("[bold yellow]Download Folder[/bold yellow]", default=default_dir)

    console.print(f"\n[bold green]Starting download [{quality}]...[/bold green]")

    # 6. Perform Download with Rich Progress
    completed_event = threading.Event()
    result_data = {"success": False, "message": "", "filepath": None}

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:

        task_id = progress.add_task("[cyan]Downloading...", total=100)

        def progress_cb(data):
            if data.get("status") == "downloading":
                pct = data.get("percentage", 0.0)
                progress.update(task_id, completed=pct, description=f"[cyan]{data.get('filename', 'video')}")
            elif data.get("status") == "processing":
                progress.update(task_id, description="[yellow]Processing / Merging stream...")

        def completion_cb(success: bool, message: str, filepath: str):
            result_data["success"] = success
            result_data["message"] = message
            result_data["filepath"] = filepath
            completed_event.set()

        threading.Thread(
            target=downloader.download,
            kwargs={
                "url": url,
                "output_path": save_path,
                "quality": quality,
                "progress_callback": progress_cb,
                "completion_callback": completion_cb
            },
            daemon=True
        ).start()

        completed_event.wait()

    if result_data["success"] and result_data["filepath"]:
        console.print(f"\n[bold green]✔ Download Successful![/bold green]")
        console.print(f"File saved to: [underline]{result_data['filepath']}[/underline]")

        # Save to history
        hist = HistoryManager()
        hist.add_entry(
            title=info.get("title", "Video"),
            url=url,
            filepath=result_data["filepath"],
            filesize=format_bytes(os.path.getsize(result_data["filepath"])),
            quality=quality
        )
    else:
        console.print(f"\n[bold red]❌ Download Failed: {result_data['message']}[/bold red]")

if __name__ == "__main__":
    run_cli()
