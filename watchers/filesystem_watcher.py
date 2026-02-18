# filesystem_watcher.py — watches a /Drop folder for new files
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path
from datetime import datetime
import shutil
import time
import logging
import json
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [FilesystemWatcher] %(levelname)s: %(message)s"
)
logger = logging.getLogger("FilesystemWatcher")


class DropFolderHandler(FileSystemEventHandler):
    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / "Needs_Action"
        self.logs_dir = self.vault_path / "Logs"
        self.needs_action.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)

    def on_created(self, event):
        if event.is_directory:
            return
        source = Path(event.src_path)
        # Skip hidden files, temp files, and already-processed files
        if source.name.startswith(".") or source.name.startswith("FILE_") or source.name.startswith("~"):
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = self.needs_action / f"FILE_{timestamp}_{source.name}"
        try:
            shutil.copy2(source, dest)
        except Exception as e:
            logger.error(f"Failed to copy {source.name}: {e}")
            return

        # Create companion metadata .md file
        meta_path = self.needs_action / f"FILE_{timestamp}_{source.stem}.md"
        meta_content = f"""---
type: file_drop
original_name: {source.name}
file_path: {dest.name}
size_bytes: {source.stat().st_size}
received: {datetime.now().isoformat()}
status: pending
---

## File Dropped for Processing

A new file **{source.name}** was dropped into the watch folder.

## Suggested Actions
- [ ] Review file contents
- [ ] Determine action required
- [ ] Move to /Done when handled
"""
        meta_path.write_text(meta_content, encoding="utf-8")
        logger.info(f"New file detected: {source.name} -> {meta_path.name}")

        # Log the event
        self._log_event(source.name, meta_path.name)

    def _log_event(self, original_name: str, action_file: str):
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.logs_dir / f"{today}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": "file_drop_detected",
            "actor": "FilesystemWatcher",
            "target": original_name,
            "result": "success",
            "details": {"action_file": action_file}
        }
        logs = []
        if log_file.exists():
            try:
                logs = json.loads(log_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                logs = []
        logs.append(entry)
        log_file.write_text(json.dumps(logs, indent=2), encoding="utf-8")


def run_filesystem_watcher():
    vault_path = os.getenv("VAULT_PATH", ".")
    drop_folder = Path(vault_path) / "Drop"
    drop_folder.mkdir(exist_ok=True)

    logger.info(f"Watching drop folder: {drop_folder.resolve()}")
    handler = DropFolderHandler(vault_path)
    observer = Observer()
    observer.schedule(handler, str(drop_folder), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        logger.info("Filesystem watcher stopped by user")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    run_filesystem_watcher()
