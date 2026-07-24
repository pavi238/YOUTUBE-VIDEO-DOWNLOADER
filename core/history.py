import json
import os
from datetime import datetime
from typing import List, Dict, Any

HISTORY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "history.json")

class HistoryManager:
    """Manages reading and writing download history stored in JSON format."""

    def __init__(self, filepath: str = HISTORY_FILE):
        self.filepath = filepath
        self._ensure_file_exists()

    def _ensure_file_exists(self) -> None:
        if not os.path.exists(self.filepath):
            self.save_history([])

    def load_history(self) -> List[Dict[str, Any]]:
        """Loads download records from JSON file."""
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_history(self, history: List[Dict[str, Any]]) -> None:
        """Saves list of download records to JSON file."""
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving history: {e}")

    def add_entry(
        self,
        title: str,
        url: str,
        filepath: str,
        filesize: str,
        quality: str,
    ) -> Dict[str, Any]:
        """Appends a new download entry to history."""
        entry = {
            "id": datetime.now().strftime("%Y%m%d_%H%M%S"),
            "title": title,
            "url": url,
            "filepath": filepath,
            "filesize": filesize,
            "quality": quality,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        history = self.load_history()
        history.insert(0, entry)  # Most recent first
        self.save_history(history)
        return entry

    def clear_history(self) -> None:
        """Clears all history records."""
        self.save_history([])
