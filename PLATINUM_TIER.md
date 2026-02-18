# 💎 PLATINUM TIER — Always-On Cloud + Local Executive (60+ hours)
## Goal: Split Cloud/Local architecture, Odoo on cloud, vault sync, 24/7 operation

**Prerequisite: Gold tier complete and working locally.**

---

## What You'll Have When Done
- ✅ All Gold features
- ✅ Cloud VM running 24/7 (email triage, social drafting)
- ✅ Local machine owns: approvals, WhatsApp, payments, final sends
- ✅ Vault sync via Git between Cloud and Local
- ✅ Odoo Community deployed on cloud with HTTPS + backups
- ✅ Claim-by-move rule prevents double-processing
- ✅ Security: secrets never leave local machine

---

## Architecture Overview

```
┌─────────────────────────────┐     ┌──────────────────────────────┐
│       CLOUD VM (24/7)       │     │      LOCAL MACHINE           │
│                             │     │                              │
│  ✅ Gmail triage            │     │  ✅ Human-in-the-loop        │
│  ✅ Email draft replies      │◄────│  ✅ WhatsApp session         │
│  ✅ LinkedIn/Twitter drafts  │────►│  ✅ Payment/banking          │
│  ✅ Odoo Community           │     │  ✅ Final send/post actions  │
│  ✅ Watchers (Gmail, Files)  │     │  ✅ Dashboard.md (writer)    │
│                             │     │                              │
│  ❌ No WhatsApp session     │     │  ❌ Not 24/7 online          │
│  ❌ No payment tokens        │     │                              │
└──────────────┬──────────────┘     └──────────────┬───────────────┘
               │                                    │
               └──────── Git Vault Sync ────────────┘
                    (markdown only, no secrets)
```

### Claim-by-Move Rule
- Items start in `/Needs_Action/`
- First agent to move to `/In_Progress/[agent_name]/` owns it
- Other agents must skip items in `/In_Progress/`
- Only local can write to `Dashboard.md`
- Cloud writes updates to `/Updates/` — local merges them

---

## Step P1: Provision Cloud VM

### Oracle Cloud Free Tier (Recommended)
```bash
# Oracle Cloud: 2 AMD VMs free forever
# Sign up: cloud.oracle.com
# Create VM: Ubuntu 22.04, 1 OCPU, 1GB RAM (free tier)

# After SSH access:
ssh ubuntu@YOUR_VM_IP

# Install all dependencies
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.12 python3-pip git nodejs npm
pip install google-auth google-auth-oauthlib google-api-python-client \
            playwright watchdog python-dotenv requests schedule anthropic
playwright install chromium --with-deps
npm install -g pm2 @anthropic/claude-code
```

### Alternative: AWS/DigitalOcean
```bash
# t2.micro (AWS Free Tier) or $6/month DigitalOcean droplet also work
# DigitalOcean: digitalocean.com (easier setup)
```

---

## Step P2b: Create git_sync.sh

```bash
cat > ~/AI_Employee_Vault/git_sync.sh << 'EOF'
#!/bin/bash
# git_sync.sh — safe pull-before-work, push-after-work helper
# Usage: ./git_sync.sh pull   OR   ./git_sync.sh push "commit message"

set -e
VAULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$VAULT_DIR"

case "$1" in
  pull)
    echo "📥 Pulling from remote..."
    git fetch origin main
    # Local wins for Dashboard.md; remote wins for everything else
    git merge origin/main --no-edit -X ours -- Dashboard.md 2>/dev/null || \
      git rebase origin/main --rebase-merges || \
      git pull --rebase origin main
    echo "✅ Vault synced from remote"
    ;;

  push)
    MSG="${2:-Agent update $(date -u +%Y-%m-%dT%H:%M:%SZ)}"
    echo "📤 Pushing to remote: $MSG"
    git add -A
    git diff --cached --quiet && echo "Nothing to commit" && exit 0
    git commit -m "$MSG"
    git push origin main
    echo "✅ Vault pushed to remote"
    ;;

  status)
    git status --short
    git log --oneline -5
    ;;

  *)
    echo "Usage: $0 [pull|push 'message'|status]"
    exit 1
    ;;
esac
EOF
chmod +x ~/AI_Employee_Vault/git_sync.sh
echo "✅ git_sync.sh created"
```

## Step P2c: Syncthing Alternative (No-Git Option)

If you prefer not to use Git, Syncthing provides real-time peer-to-peer vault sync:

```bash
# Install Syncthing on both local and cloud
# Linux/Cloud VM:
sudo apt install -y syncthing
systemctl --user enable syncthing
systemctl --user start syncthing

# Mac local:
brew install syncthing
brew services start syncthing

# Configure at http://localhost:8384 (GUI)
# Add both devices, share ~/AI_Employee_Vault/ folder between them
# IMPORTANT: In Syncthing .stignore file (auto-gitignore equivalent):
```

Create `~/AI_Employee_Vault/.stignore`:
```
# Syncthing ignore — same as .gitignore
.env
gmail_token.json
gmail_credentials.json
whatsapp_session
.venv
__pycache__
*.pyc
.gmail_processed.txt
.whatsapp_seen.txt
.finance_seen.txt
```

**Git vs Syncthing trade-offs:**
| | Git | Syncthing |
|--|-----|-----------|
| Audit trail | ✅ Full history | ❌ No history |
| Conflict handling | Manual (merge) | Auto (last-write-wins) |
| Network required | Only on push/pull | Continuous |
| Setup complexity | Medium | Low |
| Privacy | GitHub sees filenames | Fully private P2P |

**Recommendation:** Use Git for auditability. Use Syncthing if you want zero-config real-time sync and host your own infrastructure.

---

## Step P5b: Odoo Backup Strategy

```bash
# Automated daily Odoo backup on cloud VM
cat > ~/odoo-deploy/backup.sh << 'EOF'
#!/bin/bash
# backup.sh — daily Odoo database + filestore backup
BACKUP_DIR="$HOME/odoo-backups"
DATE=$(date +%Y-%m-%d)
mkdir -p "$BACKUP_DIR"

# Dump PostgreSQL
docker exec odoo-db-1 pg_dump -U odoo odoo > "$BACKUP_DIR/odoo_db_$DATE.sql"

# Compress filestore
docker run --rm -v odoo-data:/data -v "$BACKUP_DIR":/backup alpine \
  tar czf "/backup/odoo_filestore_$DATE.tar.gz" /data

# Keep only last 30 days
find "$BACKUP_DIR" -name "*.sql" -mtime +30 -delete
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +30 -delete

echo "✅ Odoo backup complete: $BACKUP_DIR"
EOF
chmod +x ~/odoo-deploy/backup.sh

# Add to cron (run daily at 3am)
(crontab -l 2>/dev/null; echo "0 3 * * * ~/odoo-deploy/backup.sh >> ~/odoo-backups/backup.log 2>&1") | crontab -
echo "✅ Odoo daily backup scheduled"
```

---

## Step P6b: A2A Upgrade Path (Phase 2 Stub)

The hackathon document mentions an optional Agent-to-Agent (A2A) upgrade to replace file handoffs with direct messages. Here is the stub/design to implement later:

```markdown
# /Vault/Plans/A2A_UPGRADE_PLAN.md

## A2A Architecture (Phase 2 — Optional)

### Current (Phase 1): File-based communication
Cloud agent → writes file to /Updates/ → Git push → Local agent reads

### Target (Phase 2): Direct A2A messaging
Cloud agent → HTTP POST to Local agent's A2A endpoint → Local agent processes immediately

### Implementation Notes
- Use Anthropic's Agent-to-Agent (A2A) protocol when available
- Local machine runs a small A2A receiver server (FastAPI on port 8765, LAN only)
- Cloud sends signed messages to local's public IP (dynamic DNS or Tailscale VPN)
- Vault still receives all messages as audit records — A2A just speeds up delivery
- Security: use shared HMAC secret for message signing

### Why Keep Vault as Audit Record
Even with A2A, always write to vault:
  vault_path / "Messages" / f"A2A_{timestamp}.md"
This preserves the full audit trail and allows fallback to Phase 1 if A2A is unavailable.

### Stub Code (implement when ready)
```python
# a2a_receiver.py — FastAPI receiver for direct agent messages
# from fastapi import FastAPI, HTTPException, Request
# import hmac, hashlib
# app = FastAPI()
# A2A_SECRET = os.getenv("A2A_SHARED_SECRET")
#
# @app.post("/a2a/message")
# async def receive_message(request: Request):
#     body = await request.body()
#     sig = request.headers.get("X-A2A-Signature")
#     expected = hmac.new(A2A_SECRET.encode(), body, hashlib.sha256).hexdigest()
#     if not hmac.compare_digest(sig or "", expected):
#         raise HTTPException(403, "Invalid signature")
#     # Process message, write to vault, trigger orchestrator
#     ...
```
```

---

## Step P2: Setup Git Vault Sync

### On Local Machine (first time):
```bash
cd ~/AI_Employee_Vault
git init
git add -A
git commit -m "Initial vault"
git branch -M main

# Create private GitHub repo (or use GitLab for extra privacy)
git remote add origin git@github.com:YOUR_USERNAME/ai-employee-vault.git
git push -u origin main
```

Create `.gitignore` (CRITICAL — secrets never sync):
```gitignore
# Never sync secrets
.env
*.json             # OAuth tokens, credentials
whatsapp_session/
.venv/
__pycache__/
*.pyc
.gmail_processed.txt
.whatsapp_seen.txt
.finance_seen.txt

# Sync only markdown and code
!*.md
!*.py
!*.js
!*.sh
```

### On Cloud VM:
```bash
git clone git@github.com:YOUR_USERNAME/ai-employee-vault.git ~/AI_Employee_Vault
cd ~/AI_Employee_Vault

# Create cloud .env (DIFFERENT from local — no WhatsApp, no payment tokens)
cat > .env << 'EOF'
VAULT_PATH=./
AGENT_ID=cloud
DRY_RUN=false
GMAIL_CREDENTIALS_PATH=./gmail_credentials.json
GMAIL_TOKEN_PATH=./gmail_token.json
LOG_LEVEL=INFO
MAX_EMAILS_PER_HOUR=10
# NO WhatsApp session path here
# NO bank API tokens here
EOF
```

---

## Step P3: Cloud-Aware Orchestrator

Create `orchestrator_cloud.py` (deploy on Cloud VM):

```python
# orchestrator_cloud.py — Cloud agent: email triage + social drafts only
import os
import subprocess
import time
import logging
import json
import fcntl
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [CloudOrchestrator] %(levelname)s: %(message)s")
logger = logging.getLogger("CloudOrchestrator")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
AGENT_ID = os.getenv("AGENT_ID", "cloud")
IN_PROGRESS = VAULT_PATH / "In_Progress" / AGENT_ID
IN_PROGRESS.mkdir(parents=True, exist_ok=True)

CLOUD_PROMPT = """
You are the CLOUD AI Employee agent. Your role is DRAFT-ONLY.

## Your Capabilities (Cloud)
- ✅ Read all vault files
- ✅ Triage and categorize incoming emails
- ✅ Draft email replies (save to /Pending_Approval/)  
- ✅ Draft social media posts (save to /Pending_Approval/)
- ✅ Create Plan.md files
- ✅ Write status updates to /Updates/

## Your Restrictions (Cloud)
- ❌ NEVER send emails (no WhatsApp, no payment actions)
- ❌ NEVER write to Dashboard.md (Local agent owns this)
- ❌ NEVER process items already claimed in /In_Progress/ by another agent

## Claim-by-Move Rule
Before processing any /Needs_Action/ item:
1. Check /In_Progress/ — if the file exists there, SKIP IT
2. If not claimed, MOVE it to /In_Progress/cloud/ before processing
3. After completing, move to /Done/

## After Each Batch
Write a summary to /Updates/cloud_update_YYYY-MM-DD_HHMM.md
Do NOT write to Dashboard.md — Local agent will merge your updates.

## Completion Signal
Output <task_complete>CLOUD_DONE</task_complete> when /Needs_Action/ is empty or all items are claimed.
"""

def sync_vault():
    """Git pull latest from remote"""
    try:
        result = subprocess.run(
            ["git", "pull", "--rebase", "origin", "main"],
            cwd=str(VAULT_PATH), capture_output=True, text=True, timeout=30
        )
        logger.info(f"Git pull: {result.stdout.strip()}")
    except Exception as e:
        logger.warning(f"Git sync failed: {e}")

def push_vault():
    """Git push cloud's work"""
    try:
        subprocess.run(["git", "add", "-A"], cwd=str(VAULT_PATH), timeout=15)
        subprocess.run(["git", "commit", "-m", f"Cloud agent update {datetime.now().isoformat()}"],
                      cwd=str(VAULT_PATH), timeout=15)
        subprocess.run(["git", "push", "origin", "main"],
                      cwd=str(VAULT_PATH), timeout=30)
        logger.info("Vault synced to remote")
    except Exception as e:
        logger.warning(f"Git push failed: {e}")

def run():
    CHECK_INTERVAL = 120  # Check every 2 minutes
    logger.info("Cloud Orchestrator started")
    
    while True:
        try:
            sync_vault()
            
            pending = list((VAULT_PATH / "Needs_Action").glob("*.md"))
            if pending:
                logger.info(f"Found {len(pending)} items, triggering Claude...")
                result = subprocess.run(
                    ["claude", "--cwd", str(VAULT_PATH), "--print", CLOUD_PROMPT],
                    capture_output=True, text=True, timeout=600
                )
                logger.info(f"Claude complete: {result.returncode}")
                push_vault()
            else:
                logger.debug("No pending items")
                
        except Exception as e:
            logger.error(f"Orchestrator error: {e}", exc_info=True)
        
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    run()
```

---

## Step P4: Local Orchestrator Updates

Update `orchestrator.py` on local machine to merge cloud updates:

```python
# Add this to your local orchestrator.py

LOCAL_MERGE_PROMPT = """
Check /Updates/ for any files written by the Cloud agent.
For each update file:
1. Read its content
2. Merge the status information into Dashboard.md
3. Move the update file to /Done/
Keep Dashboard.md as the single source of truth.
"""

def merge_cloud_updates():
    updates = list((VAULT_PATH / "Updates").glob("*.md"))
    if updates:
        logger.info(f"Merging {len(updates)} cloud updates into Dashboard")
        subprocess.run(
            ["claude", "--cwd", str(VAULT_PATH), "--print", LOCAL_MERGE_PROMPT],
            capture_output=True, text=True, timeout=120
        )

# Add to main loop:
# merge_cloud_updates()
# sync_vault_from_remote()
```

---

## Step P5: Deploy Odoo on Cloud VM

```bash
# On Cloud VM
# Using Docker (easiest)
sudo apt install -y docker.io docker-compose-v2

mkdir -p ~/odoo-deploy
cat > ~/odoo-deploy/docker-compose.yml << 'EOF'
version: '3'
services:
  db:
    image: postgres:15
    environment:
      POSTGRES_DB: odoo
      POSTGRES_USER: odoo
      POSTGRES_PASSWORD: CHANGE_ME_SECURE_PASSWORD
    volumes:
      - odoo-db:/var/lib/postgresql/data

  odoo:
    image: odoo:19
    depends_on: [db]
    environment:
      HOST: db
      USER: odoo
      PASSWORD: CHANGE_ME_SECURE_PASSWORD
    ports:
      - "8069:8069"
    volumes:
      - odoo-data:/var/lib/odoo

volumes:
  odoo-db:
  odoo-data:
EOF

cd ~/odoo-deploy
docker compose up -d
echo "Odoo running at http://$(curl -s ifconfig.me):8069"
```

### Add HTTPS with Nginx + Let's Encrypt:
```bash
sudo apt install -y nginx certbot python3-certbot-nginx

# Configure Nginx reverse proxy
sudo tee /etc/nginx/sites-available/odoo << 'EOF'
server {
    listen 80;
    server_name YOUR_DOMAIN_OR_IP;
    location / {
        proxy_pass http://localhost:8069;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF

sudo ln -s /etc/nginx/sites-available/odoo /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# If you have a domain name:
sudo certbot --nginx -d yourdomain.com
```

---

## Step P6: Cloud PM2 Config

On Cloud VM, create `ecosystem.cloud.config.js`:

```javascript
module.exports = {
  apps: [
    { name: "cloud-orchestrator", script: "orchestrator_cloud.py", interpreter: "python3",
      watch: false, restart_delay: 10000, max_restarts: 20,
      env: { AGENT_ID: "cloud", DRY_RUN: "false" }
    },
    { name: "cloud-gmail-watcher", script: "watchers/gmail_watcher.py", interpreter: "python3",
      watch: false, restart_delay: 15000,
      env: { AGENT_ID: "cloud" }
    },
    { name: "cloud-fs-watcher", script: "watchers/filesystem_watcher.py", interpreter: "python3",
      watch: false, restart_delay: 5000 }
  ]
};
```

```bash
pm2 start ecosystem.cloud.config.js
pm2 save
pm2 startup
```

---

## Step P7: Health Monitoring

Create `health_monitor.py` (run on both Cloud and Local):

```python
# health_monitor.py — sends alerts when system components fail
import os
import time
import json
import logging
import subprocess
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
AGENT_ID = os.getenv("AGENT_ID", "local")

COMPONENTS = {
    "cloud-orchestrator": "Cloud orchestrator",
    "cloud-gmail-watcher": "Gmail watcher",
    "orchestrator": "Local orchestrator",
    "approval-watcher": "Approval watcher",
    "scheduler": "Scheduler"
}

def check_pm2_status() -> dict:
    result = subprocess.run(["pm2", "jlist"], capture_output=True, text=True)
    try:
        processes = json.loads(result.stdout)
        return {p["name"]: p["pm2_env"]["status"] for p in processes}
    except:
        return {}

def check_vault_health() -> dict:
    issues = []
    
    # Check if Needs_Action has items > 6 hours old (stuck)
    for f in (VAULT_PATH / "Needs_Action").glob("*.md"):
        age_hours = (datetime.now().timestamp() - f.stat().st_mtime) / 3600
        if age_hours > 6:
            issues.append(f"Stuck task (>6h): {f.name}")
    
    # Check if Logs are being written
    today_log = VAULT_PATH / "Logs" / f"{datetime.now().strftime('%Y-%m-%d')}.json"
    if not today_log.exists():
        issues.append("No log entries today — system may be idle or broken")
    
    return {"issues": issues}

def create_health_alert(message: str):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    alert = VAULT_PATH / "Needs_Action" / f"ALERT_HEALTH_{timestamp}.md"
    alert.write_text(f"""---
type: health_alert
agent: {AGENT_ID}
severity: warning
created: {datetime.now().isoformat()}
---

## Health Alert

{message}
""")

def run():
    while True:
        try:
            pm2_status = check_pm2_status()
            vault_health = check_vault_health()
            
            for name, status in pm2_status.items():
                if status != "online":
                    create_health_alert(f"Process {name} is {status} — expected online")
            
            for issue in vault_health["issues"]:
                create_health_alert(issue)
                
        except Exception as e:
            logging.error(f"Health monitor error: {e}")
        
        time.sleep(300)  # Check every 5 minutes

if __name__ == "__main__":
    run()
```

---

## Platinum Demo: End-to-End Flow

This is the minimum required to pass Platinum tier:

```
1. Email arrives at Gmail while Local machine is OFFLINE
2. Cloud VM Gmail watcher detects email → creates EMAIL_*.md in /Needs_Action/
3. Cloud orchestrator runs Claude → claims item, drafts reply
4. Claude creates /Pending_Approval/EMAIL_reply_*.md with draft
5. Cloud pushes to Git remote
6. Local machine comes ONLINE, pulls from Git remote
7. Local orchestrator runs → merges cloud updates into Dashboard.md
8. Human sees approval file → moves to /Approved/
9. Local approval_watcher.py triggers email MCP → sends email
10. Logs action → moves files to /Done/
11. Local pushes Done state back to Git remote
```

---

## Platinum Tier Claude Code Prompt

```
I'm building Platinum tier on top of Gold. I have a Cloud VM and a Local machine.

On Cloud VM, please build:
1. orchestrator_cloud.py — claim-by-move rule, draft-only, writes to /Updates/
2. ecosystem.cloud.config.js — PM2 config for cloud processes
3. health_monitor.py — monitors PM2 + vault health, creates alerts

On Local machine, please update:
1. orchestrator.py — add merge_cloud_updates() that reads /Updates/ and merges into Dashboard.md
2. ecosystem.config.js — add health monitor to local PM2

For both:
1. .gitignore — ensure secrets, sessions, OAuth tokens never sync
2. git_sync.sh — helper script for pull-before-work, push-after-work pattern

The cloud agent must never touch WhatsApp session, bank credentials, or payment tokens.
Only markdown and Python/JS code files sync via Git.
```

---

## Platinum Completion Checklist

- [ ] Cloud VM provisioned (Oracle Free or similar)
- [ ] Odoo Community running on cloud with HTTPS
- [ ] Git sync working between cloud and local (markdown only)
- [ ] Cloud orchestrator using claim-by-move rule
- [ ] Cloud agent writing to /Updates/ not Dashboard.md
- [ ] Local orchestrator merging cloud updates into Dashboard.md
- [ ] End-to-end demo: email arrives while offline → cloud drafts → local approves → sends
- [ ] Health monitor running on both machines
- [ ] Zero secrets in Git history (verify with `git log --all --full-history -- .env`)
