# gmail_watcher.py — monitors Gmail for unread important emails
import os
import pickle
from pathlib import Path
from datetime import datetime
from base64 import urlsafe_b64decode
from dotenv import load_dotenv

load_dotenv()

# These imports require: pip install google-auth google-auth-oauthlib google-api-python-client
try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    GMAIL_AVAILABLE = True
except ImportError:
    GMAIL_AVAILABLE = False

from base_watcher import BaseWatcher

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


class GmailWatcher(BaseWatcher):
    def __init__(self, vault_path: str = None):
        super().__init__(vault_path, check_interval=120)
        if not GMAIL_AVAILABLE:
            raise ImportError(
                "Gmail dependencies not installed. Run: "
                "pip install google-auth google-auth-oauthlib google-api-python-client"
            )
        self.credentials_path = os.getenv("GMAIL_CREDENTIALS_PATH", "./gmail_credentials.json")
        self.token_path = os.getenv("GMAIL_TOKEN_PATH", "./gmail_token.pickle")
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
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)
            with open(token, "wb") as f:
                pickle.dump(creds, f)
        return build("gmail", "v1", credentials=creds)

    def _load_processed_ids(self) -> set:
        cache = self.vault_path / ".gmail_processed.txt"
        if cache.exists():
            return set(cache.read_text(encoding="utf-8").strip().splitlines())
        return set()

    def _save_processed_ids(self):
        cache = self.vault_path / ".gmail_processed.txt"
        cache.write_text("\n".join(self.processed_ids), encoding="utf-8")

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

        # Try to get plain text body
        body = snippet
        payload = msg["payload"]
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part["body"].get("data", "")
                    if data:
                        body = urlsafe_b64decode(data + "==").decode("utf-8", errors="replace")[:500]
                        break

        priority = "high" if "IMPORTANT" in str(msg.get("labelIds", [])) else "normal"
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
- [ ] Draft reply using skills/email-summary/SKILL.md
- [ ] Create approval file in /Pending_Approval/ before sending
"""
        filepath = self.needs_action / f"EMAIL_{timestamp}_{message['id'][:8]}.md"
        filepath.write_text(content, encoding="utf-8")

        self.processed_ids.add(message["id"])
        self._save_processed_ids()
        return filepath


if __name__ == "__main__":
    watcher = GmailWatcher()
    watcher.run()
