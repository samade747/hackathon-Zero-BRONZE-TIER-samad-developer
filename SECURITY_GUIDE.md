# 🔐 SECURITY GUIDE — Credential Management + Audit Logging

## The Golden Rules
1. **Secrets never touch Git** — ever, under any circumstance
2. **Dry run first** — test every new action in dry-run mode before going live
3. **You are responsible** — this agent acts in your name with your credentials

---

## Credential Storage by Platform

### macOS
```bash
# Store secrets in macOS Keychain
security add-generic-password -a "$USER" -s "gmail_client_secret" -w "YOUR_SECRET"

# Retrieve in Python
import subprocess
def get_secret(service: str) -> str:
    result = subprocess.run(
        ["security", "find-generic-password", "-a", os.getenv("USER"), "-s", service, "-w"],
        capture_output=True, text=True
    )
    return result.stdout.strip()
```

### Linux (Cloud VM)
```bash
# Install pass (GPG-based password manager)
sudo apt install -y pass gnupg
gpg --gen-key
pass init YOUR_GPG_EMAIL

# Store secrets
pass insert ai-employee/gmail_client_secret
pass insert ai-employee/bank_token

# Retrieve in Python
import subprocess
def get_secret(path: str) -> str:
    result = subprocess.run(["pass", path], capture_output=True, text=True)
    return result.stdout.strip()
```

### Windows
```powershell
# Store in Windows Credential Manager
cmdkey /add:ai-employee-gmail /user:client_id /pass:YOUR_SECRET

# Retrieve in Python using keyring library
pip install keyring
import keyring
keyring.set_password("ai-employee-gmail", "client_secret", "YOUR_SECRET")
secret = keyring.get_password("ai-employee-gmail", "client_secret")
```

---

## .env File Management

### Development .env (local only)
```bash
# .env — NEVER COMMIT
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_CLIENT_ID=...
GMAIL_CLIENT_SECRET=...
BANK_API_TOKEN=...
WHATSAPP_SESSION_PATH=./whatsapp_session
DRY_RUN=true        # Always start true
```

### Verify .env is gitignored
```bash
# These should all return empty (not tracked)
git status .env
git log --all --full-history -- .env
git grep -r "sk-ant" --cached   # Should return nothing
```

### Credential rotation schedule
```markdown
# /Vault/Security/Rotation_Schedule.md
| Credential | Last Rotated | Rotate Every | Next Due |
|-----------|-------------|-------------|---------|
| Gmail OAuth | 2026-01-01 | 90 days | 2026-04-01 |
| Bank API | 2026-01-01 | 30 days | 2026-02-01 |
| Anthropic API | 2026-01-01 | 90 days | 2026-04-01 |
```

---

## Permission Boundaries

```python
# permission_guard.py — enforce boundaries before any external action
from pathlib import Path
import os

class PermissionGuard:
    DAILY_LIMITS = {
        "email_send": int(os.getenv("MAX_EMAILS_PER_HOUR", "10")),
        "payment": int(os.getenv("MAX_PAYMENTS_PER_HOUR", "3")),
        "social_post": 5
    }
    
    PAYMENT_AUTO_APPROVE_MAX = float(os.getenv("PAYMENT_AUTO_APPROVE_MAX", "50"))
    KNOWN_CONTACTS_FILE = Path(os.getenv("VAULT_PATH", "./")) / "Security" / "known_contacts.txt"
    
    def __init__(self):
        self.action_counts = {}
    
    def can_auto_approve(self, action_type: str, details: dict) -> tuple[bool, str]:
        """Returns (can_approve, reason)"""
        
        if action_type == "email_send":
            recipient = details.get("to", "")
            if not self._is_known_contact(recipient):
                return False, f"Unknown contact: {recipient}"
            if self._over_hourly_limit("email_send"):
                return False, "Hourly email limit reached"
            return True, "Known contact, within limits"
        
        if action_type == "payment":
            amount = float(details.get("amount", 999999))
            if amount > self.PAYMENT_AUTO_APPROVE_MAX:
                return False, f"Amount ${amount} exceeds auto-approve threshold of ${self.PAYMENT_AUTO_APPROVE_MAX}"
            recipient = details.get("payee", "")
            if not self._is_known_payee(recipient):
                return False, f"Unknown payee: {recipient} — always requires approval"
            return False, "Payments always require approval for safety"  # Belt and suspenders
        
        if action_type == "social_post":
            return False, "Social posts always require human review"
        
        return False, "Unknown action type — defaulting to require approval"
    
    def _is_known_contact(self, email: str) -> bool:
        if not self.KNOWN_CONTACTS_FILE.exists():
            return False
        return email.lower() in self.KNOWN_CONTACTS_FILE.read_text().lower()
    
    def _is_known_payee(self, payee: str) -> bool:
        # Never auto-approve payments to unknown payees
        return False
    
    def _over_hourly_limit(self, action_type: str) -> bool:
        import time
        current_hour = int(time.time() // 3600)
        key = f"{action_type}_{current_hour}"
        count = self.action_counts.get(key, 0)
        limit = self.DAILY_LIMITS.get(action_type, 0)
        return count >= limit
    
    def record_action(self, action_type: str):
        import time
        current_hour = int(time.time() // 3600)
        key = f"{action_type}_{current_hour}"
        self.action_counts[key] = self.action_counts.get(key, 0) + 1
```

---

## Audit Logging Standard

Every action must be logged in this format:

```python
# audit_logger.py
import json
import logging
from pathlib import Path
from datetime import datetime
import os

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
LOG_RETENTION_DAYS = 90

class AuditLogger:
    def __init__(self):
        self.log_dir = VAULT_PATH / "Logs"
        self.log_dir.mkdir(exist_ok=True)
    
    def log(self, action_type: str, actor: str, details: dict,
            approval_status: str = "auto", result: str = "success"):
        entry = {
            "timestamp": datetime.now().isoformat(),
            "action_type": action_type,
            "actor": actor,
            "details": details,
            "approval_status": approval_status,
            "result": result
        }
        
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.log_dir / f"{today}.json"
        
        logs = []
        if log_file.exists():
            try:
                logs = json.loads(log_file.read_text())
            except:
                pass
        
        logs.append(entry)
        log_file.write_text(json.dumps(logs, indent=2))
        
        # Prune old logs
        self._prune_old_logs()
    
    def _prune_old_logs(self):
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(days=LOG_RETENTION_DAYS)
        for log_file in self.log_dir.glob("*.json"):
            try:
                file_date = datetime.strptime(log_file.stem, "%Y-%m-%d")
                if file_date < cutoff:
                    log_file.unlink()
                    logging.info(f"Pruned old log: {log_file.name}")
            except ValueError:
                pass  # Not a date-named file, skip

# Usage in any script:
# audit = AuditLogger()
# audit.log("email_send", "claude_code", {"to": "client@x.com", "subject": "Invoice"}, 
#            approval_status="human_approved", result="success")
```

---

## Security Checklist (Run Before Going Live)

```bash
# 1. Verify no secrets in git history
git log --all --full-history --oneline -- .env
git log --all --full-history --oneline -- "*.json"
# Should return NOTHING for .env, and nothing OAuth-related for json

# 2. Verify DRY_RUN mode
grep "DRY_RUN" .env   # Should say DRY_RUN=true during testing

# 3. Verify .gitignore coverage
git check-ignore -v .env gmail_token.json whatsapp_session/
# All should be listed as ignored

# 4. Audit current log to verify actions look right
cat Logs/$(date +%Y-%m-%d).json | python3 -m json.tool | head -50

# 5. Verify PM2 processes are running as your user, not root
pm2 list   # None should show as root

# 6. Check file permissions on vault
ls -la ~/AI_Employee_Vault/.env   # Should be -rw------- (600)
chmod 600 ~/AI_Employee_Vault/.env
```
