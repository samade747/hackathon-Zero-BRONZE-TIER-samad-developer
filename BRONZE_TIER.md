# 🥉 BRONZE TIER — Foundation (8-12 hours)
## Goal: Vault + 1 Watcher + Claude reads/writes vault

---

## What You'll Have When Done
- ✅ Obsidian vault with Dashboard + Handbook templates
- ✅ One working Watcher (Gmail OR filesystem)
- ✅ Claude Code reads Needs_Action, creates Plans, moves to Done
- ✅ All AI logic wrapped in Agent Skills (SKILL.md files)
- ✅ Basic folder state machine working

---

## Step B1: Create All Template Files

**Claude Code prompt to run:**
```
Read VAULT_STRUCTURE.md in this vault, then create ALL template files listed there:
- Dashboard.md
- Company_Handbook.md
- Business_Goals.md
- Accounting/Rates.md
- Accounting/Current_Month.md
- Skills/email/SKILL.md

Fill in placeholder values with sensible defaults. Ask me for any business-specific info you need.
```

---

## Step B2: Build the Base Watcher Class

Create `/home/claude/AI_Employee_Vault/watchers/base_watcher.py`:

```python
# base_watcher.py
import time
import logging
import json
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s"
)

class BaseWatcher(ABC):
    def __init__(self, vault_path: str = None, check_interval: int = 60):
        self.vault_path = Path(vault_path or os.getenv("VAULT_PATH", "./"))
        self.needs_action = self.vault_path / "Needs_Action"
        self.logs_dir = self.vault_path / "Logs"
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)
        self.needs_action.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)

    @abstractmethod
    def check_for_updates(self) -> list:
        """Return list of new items to process"""
        pass

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create .md file in Needs_Action folder"""
        pass

    def log_event(self, action_type: str, details: dict):
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.logs_dir / f"{today}.json"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": action_type,
            "actor": self.__class__.__name__,
            **details
        }
        logs = []
        if log_file.exists():
            logs = json.loads(log_file.read_text())
        logs.append(entry)
        log_file.write_text(json.dumps(logs, indent=2))

    def run(self):
        self.logger.info(f"Starting {self.__class__.__name__}")
        while True:
            try:
                items = self.check_for_updates()
                for item in items:
                    filepath = self.create_action_file(item)
                    self.logger.info(f"Created action file: {filepath.name}")
                    self.log_event("action_file_created", {"file": str(filepath.name)})
            except KeyboardInterrupt:
                self.logger.info("Watcher stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Error in watcher loop: {e}", exc_info=True)
            time.sleep(self.check_interval)
```

---

## Step B3: Build the Filesystem Watcher (Easiest First)

Create `watchers/filesystem_watcher.py`:

```python
# filesystem_watcher.py — watches a /drop folder for new files
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path
from datetime import datetime
import shutil
import time
import logging
import os
from dotenv import load_dotenv

load_dotenv()

class DropFolderHandler(FileSystemEventHandler):
    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / "Needs_Action"
        self.needs_action.mkdir(exist_ok=True)
        self.logger = logging.getLogger("FilesystemWatcher")

    def on_created(self, event):
        if event.is_directory:
            return
        source = Path(event.src_path)
        # Skip hidden files and already-processed files
        if source.name.startswith(".") or source.name.startswith("FILE_"):
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = self.needs_action / f"FILE_{timestamp}_{source.name}"
        shutil.copy2(source, dest)

        # Create companion metadata .md file
        meta_path = self.needs_action / f"FILE_{timestamp}_{source.stem}.md"
        meta_path.write_text(f"""---
type: file_drop
original_name: {source.name}
file_path: {dest}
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
""")
        self.logger.info(f"New file detected: {source.name}")


def run_filesystem_watcher():
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [FilesystemWatcher] %(levelname)s: %(message)s")
    logger = logging.getLogger("FilesystemWatcher")

    vault_path = os.getenv("VAULT_PATH", "./")
    drop_folder = Path(vault_path) / "Drop"
    drop_folder.mkdir(exist_ok=True)

    logger.info(f"Watching drop folder: {drop_folder}")
    handler = DropFolderHandler(vault_path)
    observer = Observer()
    observer.schedule(handler, str(drop_folder), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    run_filesystem_watcher()
```

---

## Step B4: Build the Gmail Watcher

**First: Set up Gmail API**
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create project → Enable Gmail API
3. Create OAuth 2.0 credentials → Download as `gmail_credentials.json`
4. Place in vault root

Create `watchers/gmail_watcher.py`:

```python
# gmail_watcher.py
import os
import pickle
from pathlib import Path
from datetime import datetime
from base64 import urlsafe_b64decode
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from base_watcher import BaseWatcher

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]

class GmailWatcher(BaseWatcher):
    def __init__(self, vault_path: str = None):
        super().__init__(vault_path, check_interval=120)
        self.credentials_path = os.getenv("GMAIL_CREDENTIALS_PATH", "./gmail_credentials.json")
        self.token_path = os.getenv("GMAIL_TOKEN_PATH", "./gmail_token.json")
        self.service = self._authenticate()
        self.processed_ids = self._load_processed_ids()

    def _authenticate(self):
        creds = None
        token = Path(self.token_path)
        if token.exists():
            with open(token, "rb") as f:
                creds = pickle.load(f)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(token, "wb") as f:
                pickle.dump(creds, f)
        return build("gmail", "v1", credentials=creds)

    def _load_processed_ids(self) -> set:
        cache = self.vault_path / ".gmail_processed.txt"
        if cache.exists():
            return set(cache.read_text().strip().splitlines())
        return set()

    def _save_processed_ids(self):
        cache = self.vault_path / ".gmail_processed.txt"
        cache.write_text("\n".join(self.processed_ids))

    def check_for_updates(self) -> list:
        results = self.service.users().messages().list(
            userId="me", q="is:unread is:important", maxResults=20
        ).execute()
        messages = results.get("messages", [])
        return [m for m in messages if m["id"] not in self.processed_ids]

    def create_action_file(self, message) -> Path:
        msg = self.service.users().messages().get(
            userId="me", id=message["id"], format="full"
        ).execute()

        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        snippet = msg.get("snippet", "")
        
        # Try to get body
        body = snippet
        if "parts" in msg["payload"]:
            for part in msg["payload"]["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part["body"].get("data", "")
                    if data:
                        body = urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")[:500]
                        break

        priority = "high" if "important" in str(msg.get("labelIds", [])) else "normal"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        content = f"""---
type: email
id: {message['id']}
from: {headers.get('From', 'Unknown')}
to: {headers.get('To', '')}
subject: {headers.get('Subject', 'No Subject')}
received: {datetime.now().isoformat()}
priority: {priority}
status: pending
---

## Email Content
{body}

## Suggested Actions
- [ ] Read Company_Handbook.md for tone guidelines
- [ ] Draft reply using Skills/email/SKILL.md
- [ ] Create approval file in /Pending_Approval/ before sending
"""
        filepath = self.needs_action / f"EMAIL_{timestamp}_{message['id'][:8]}.md"
        filepath.write_text(content)
        
        self.processed_ids.add(message["id"])
        self._save_processed_ids()
        return filepath


if __name__ == "__main__":
    watcher = GmailWatcher()
    watcher.run()
```

---

## Step B5: Create the Orchestrator (Bronze version)

Create `orchestrator.py`:

```python
# orchestrator.py — Bronze version: triggers Claude when Needs_Action has files
import os
import subprocess
import time
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [Orchestrator] %(levelname)s: %(message)s")
logger = logging.getLogger("Orchestrator")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))

CLAUDE_PROMPT = """
You are the AI Employee. A new task has appeared in /Needs_Action.

1. Read CLAUDE.md for your operating rules
2. Read Company_Handbook.md for business rules
3. List all files in /Needs_Action/
4. For each file, create a Plan in /Plans/
5. Execute the plan (draft replies, create approval files as needed)
6. Move completed items to /Done/
7. Update Dashboard.md with what you did
8. Output <task_complete>ALL_DONE</task_complete> when finished

Do not send emails or make payments without creating an approval file first.
"""

def trigger_claude():
    logger.info("Triggering Claude Code to process Needs_Action...")
    try:
        result = subprocess.run(
            ["claude", "--cwd", str(VAULT_PATH), "--print", CLAUDE_PROMPT],
            capture_output=True, text=True, timeout=300
        )
        logger.info(f"Claude completed. Exit: {result.returncode}")
        if result.stdout:
            logger.info(f"Output: {result.stdout[:500]}")
        if result.stderr:
            logger.warning(f"Stderr: {result.stderr[:200]}")
    except subprocess.TimeoutExpired:
        logger.error("Claude timed out after 5 minutes")
    except FileNotFoundError:
        logger.error("claude command not found — is Claude Code installed?")

def main():
    logger.info(f"Orchestrator started. Watching: {NEEDS_ACTION}")
    NEEDS_ACTION.mkdir(exist_ok=True)
    
    while True:
        pending = list(NEEDS_ACTION.glob("*.md"))
        if pending:
            logger.info(f"Found {len(pending)} pending items")
            trigger_claude()
        else:
            logger.debug("No pending items")
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
```

---

## Step B6: Test the Full Bronze Loop

```bash
cd ~/AI_Employee_Vault
source .venv/bin/activate

# Terminal 1: Run filesystem watcher
python watchers/filesystem_watcher.py &

# Terminal 2: Run orchestrator
python orchestrator.py &

# Test: Drop a file into the Drop folder
echo "Test file for AI Employee" > Drop/test_document.txt

# Watch Needs_Action for new .md file
ls -la Needs_Action/

# Watch Claude process it (check logs)
tail -f Logs/$(date +%Y-%m-%d).json
```

---

## Step B7: Start Watchers with PM2

```bash
npm install -g pm2

pm2 start watchers/filesystem_watcher.py --name "fs-watcher" --interpreter python3
pm2 start orchestrator.py --name "orchestrator" --interpreter python3
pm2 save
pm2 startup   # Follow the printed command to enable on reboot
pm2 status    # Verify both are running
```

---

## Bronze Tier Claude Code Prompt (Build Everything)

```
I'm building a Bronze tier Personal AI Employee. My vault is at ~/AI_Employee_Vault.

Please do the following in order:
1. Create all template files from VAULT_STRUCTURE.md
2. Create watchers/base_watcher.py with the BaseWatcher class
3. Create watchers/filesystem_watcher.py 
4. Create orchestrator.py
5. Create a requirements.txt with all needed packages
6. Create a run.sh script that starts everything
7. Test by creating a dummy file in Needs_Action/ and verifying you can read and process it

Follow CLAUDE.md rules at all times. Put approval-required actions in /Pending_Approval/.
```

---

## Bronze Completion Checklist

- [ ] Vault folder structure created
- [ ] Dashboard.md and Company_Handbook.md populated
- [ ] At least 1 watcher running (filesystem OR Gmail)
- [ ] Orchestrator triggers Claude when files appear
- [ ] Claude reads files, creates Plans, moves to Done
- [ ] Logs are being written to /Logs/
- [ ] PM2 keeps everything alive
- [ ] Skills/email/SKILL.md created as Agent Skill
