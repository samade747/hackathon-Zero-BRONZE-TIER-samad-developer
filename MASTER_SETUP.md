# 🛠️ MASTER SETUP — Run Before Any Tier

## Step 1: Create Obsidian Vault Structure

```bash
# Run this entire block in terminal
VAULT="$HOME/AI_Employee_Vault"

mkdir -p "$VAULT"/{Inbox,Needs_Action,In_Progress,Plans,Done,Drop,Logs,Briefings}
mkdir -p "$VAULT"/{Pending_Approval,Approved,Rejected,Updates,Retry_Queue}
mkdir -p "$VAULT"/{Accounting,Invoices,Tasks,Skills,Security}
mkdir -p "$VAULT"/Skills/{email,whatsapp,finance,social}
mkdir -p "$VAULT"/In_Progress/{cloud,local}

echo "✅ Vault structure created at $VAULT"

# Note: /Inbox is where external items land (email clients, integrations)
# /Drop is for manual file drops from your desktop
# /Needs_Action is where Watchers write processed task files
# /In_Progress/<agent>/ implements the claim-by-move locking rule
```

## Step 2: Create the Python Project

```bash
cd ~/AI_Employee_Vault
python3 -m venv .venv
source .venv/bin/activate     # Mac/Linux
# .venv\Scripts\activate      # Windows

pip install google-auth google-auth-oauthlib google-auth-httplib2 \
            google-api-python-client playwright watchdog \
            python-dotenv requests schedule anthropic
playwright install chromium
```

## Step 3: Create .env File (NEVER COMMIT THIS)

```bash
cat > ~/AI_Employee_Vault/.env << 'EOF'
# Claude
ANTHROPIC_API_KEY=your_key_here

# Gmail
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
GMAIL_CREDENTIALS_PATH=./gmail_credentials.json
GMAIL_TOKEN_PATH=./gmail_token.json

# WhatsApp (Playwright session)
WHATSAPP_SESSION_PATH=./whatsapp_session

# Banking (add your bank's API details)
BANK_API_TOKEN=your_token
BANK_API_BASE_URL=https://api.yourbank.com

# Social Media
LINKEDIN_EMAIL=your@email.com
LINKEDIN_PASSWORD=your_password

# App Settings
DRY_RUN=true           # Set to false when confident
VAULT_PATH=./
LOG_LEVEL=INFO
MAX_EMAILS_PER_HOUR=10
MAX_PAYMENTS_PER_HOUR=3
EOF

echo "✅ .env created — fill in your real values"

# Immediately add to .gitignore
echo ".env" >> .gitignore
echo "*.json" >> .gitignore
echo "whatsapp_session/" >> .gitignore
echo ".venv/" >> .gitignore
```

## Step 4: Create claude.md (CLAUDE.md — Claude Code's System Prompt)

```bash
cat > ~/AI_Employee_Vault/CLAUDE.md << 'EOF'
# AI Employee — Claude Code Instructions

You are an autonomous AI employee managing this Obsidian vault. Your job is to:

1. **Check /Needs_Action** for new tasks every time you are triggered
2. **Read Company_Handbook.md** for rules before acting
3. **Create Plan.md files in /Plans/** before doing anything
4. **Never act on payments or new external contacts without creating an approval file**
5. **Move files to /Done/** when tasks are complete
6. **Update Dashboard.md** after every action batch
7. **Log every action** to /Logs/YYYY-MM-DD.json

## Rules of Engagement
- Auto-approve: Drafting content, moving files, reading data, generating reports
- REQUIRE APPROVAL: Sending emails, posting social media, any payment action
- NEVER AUTO-ACT: Payments > $50, new payees, deleting files, contacting new people

## Completion Signal
When all Needs_Action items are processed, output: <task_complete>ALL_DONE</task_complete>
EOF
```

## Step 5: Initialize Git

```bash
cd ~/AI_Employee_Vault
git init
git add .gitignore CLAUDE.md
git commit -m "Initial vault setup"
```

## Step 5b: Create requirements.txt

```bash
cat > ~/AI_Employee_Vault/requirements.txt << 'EOF'
# Core
python-dotenv>=1.0.0
requests>=2.31.0
schedule>=1.2.0

# Gmail API
google-auth>=2.23.0
google-auth-oauthlib>=1.1.0
google-auth-httplib2>=0.1.1
google-api-python-client>=2.100.0

# WhatsApp / Browser automation
playwright>=1.40.0

# Filesystem watching
watchdog>=3.0.0

# Anthropic (for direct API calls if needed)
anthropic>=0.25.0
EOF
pip install -r requirements.txt
playwright install chromium
echo "✅ All Python dependencies installed"
```

## Step 5c: Create run.sh

```bash
cat > ~/AI_Employee_Vault/run.sh << 'RUNEOF'
#!/bin/bash
# run.sh — start all AI Employee processes with PM2
set -e
VAULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$VAULT_DIR"
source .venv/bin/activate 2>/dev/null || true
command -v pm2 &>/dev/null || npm install -g pm2
pm2 delete all 2>/dev/null || true

if [ -f "ecosystem.config.js" ]; then
    pm2 start ecosystem.config.js
else
    pm2 start watchers/filesystem_watcher.py --name "fs-watcher" --interpreter python3
    pm2 start orchestrator.py --name "orchestrator" --interpreter python3
    [ -f "watchers/gmail_watcher.py" ] && pm2 start watchers/gmail_watcher.py --name "gmail-watcher" --interpreter python3
    [ -f "watchers/whatsapp_watcher.py" ] && pm2 start watchers/whatsapp_watcher.py --name "wa-watcher" --interpreter python3
    [ -f "watchers/approval_watcher.py" ] && pm2 start watchers/approval_watcher.py --name "approval-watcher" --interpreter python3
    [ -f "scheduler.py" ] && pm2 start scheduler.py --name "scheduler" --interpreter python3
fi
pm2 save
echo "✅ AI Employee running! pm2 status / pm2 logs / pm2 delete all"
RUNEOF
chmod +x ~/AI_Employee_Vault/run.sh
echo "✅ run.sh created"
```

---

## Step 6: Configure Claude Code MCP

Create `~/.claude/mcp.json` (or edit existing):

```json
{
  "servers": [
    {
      "name": "filesystem",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/Users/YOUR_USERNAME/AI_Employee_Vault"]
    }
  ]
}
```

Replace `YOUR_USERNAME` with your actual username.

---

## Verify Everything Works

```bash
# Should print vault path and file count
claude --cwd ~/AI_Employee_Vault \
  "List all files and folders in this vault and confirm you can read CLAUDE.md"
```

If Claude Code responds with the vault structure, you're ready for Bronze tier. ✅
