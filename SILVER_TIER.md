# 🥈 SILVER TIER — Functional Assistant (20-30 hours)
## Goal: Multi-watcher + reasoning loop + MCP email + HITL approval + scheduling

**Prerequisite: Bronze tier complete and working.**

---

## What You'll Have When Done
- ✅ All Bronze features
- ✅ Gmail Watcher + WhatsApp Watcher both running
- ✅ Claude creates Plan.md for every task
- ✅ Email MCP server (can actually SEND emails after approval)
- ✅ Human-in-the-loop approval workflow (file-based)
- ✅ Cron/scheduler for daily 8am briefing trigger
- ✅ LinkedIn auto-post drafting (draft only, human approves)
- ✅ Agent Skills for all AI tasks

---

## Step S1: Add WhatsApp Watcher

Create `watchers/whatsapp_watcher.py`:

```python
# whatsapp_watcher.py — uses Playwright to monitor WhatsApp Web
import os
import time
import logging
from pathlib import Path
from datetime import datetime
from playwright.sync_api import sync_playwright
from base_watcher import BaseWatcher

URGENT_KEYWORDS = ["urgent", "asap", "invoice", "payment", "help", "problem",
                   "error", "broken", "critical", "emergency", "deadline"]

class WhatsAppWatcher(BaseWatcher):
    def __init__(self, vault_path: str = None):
        super().__init__(vault_path, check_interval=30)
        self.session_path = os.getenv("WHATSAPP_SESSION_PATH", "./whatsapp_session")
        self.seen_messages = self._load_seen()

    def _load_seen(self) -> set:
        cache = self.vault_path / ".whatsapp_seen.txt"
        if cache.exists():
            return set(cache.read_text().strip().splitlines())
        return set()

    def _save_seen(self):
        cache = self.vault_path / ".whatsapp_seen.txt"
        cache.write_text("\n".join(self.seen_messages))

    def check_for_updates(self) -> list:
        messages = []
        try:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(
                    self.session_path,
                    headless=True,
                    args=["--no-sandbox"]
                )
                page = context.pages[0] if context.pages else context.new_page()
                page.goto("https://web.whatsapp.com", timeout=30000)
                page.wait_for_timeout(5000)

                # Find unread chats
                unread_chats = page.query_selector_all('[data-testid="cell-frame-container"]')
                
                for chat in unread_chats:
                    try:
                        unread_badge = chat.query_selector('[data-testid="icon-unread-count"]')
                        if not unread_badge:
                            continue
                        
                        # Get chat name and preview
                        name_el = chat.query_selector('[data-testid="cell-frame-title"]')
                        preview_el = chat.query_selector('[data-testid="last-msg-status"] + span')
                        
                        name = name_el.inner_text() if name_el else "Unknown"
                        preview = preview_el.inner_text() if preview_el else ""
                        
                        msg_id = f"{name}_{preview[:20]}"
                        if msg_id in self.seen_messages:
                            continue
                        
                        # Check for urgent keywords
                        is_urgent = any(kw in preview.lower() for kw in URGENT_KEYWORDS)
                        
                        messages.append({
                            "id": msg_id,
                            "sender": name,
                            "preview": preview,
                            "urgent": is_urgent
                        })
                        self.seen_messages.add(msg_id)
                    except Exception as e:
                        self.logger.debug(f"Error parsing chat: {e}")
                
                context.close()
        except Exception as e:
            self.logger.error(f"WhatsApp error: {e}")
        
        self._save_seen()
        return messages

    def create_action_file(self, message: dict) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        priority = "urgent" if message["urgent"] else "normal"
        
        content = f"""---
type: whatsapp
sender: {message['sender']}
preview: {message['preview'][:200]}
received: {datetime.now().isoformat()}
priority: {priority}
status: pending
---

## WhatsApp Message
**From:** {message['sender']}
**Message:** {message['preview']}
**Urgent:** {'YES ⚠️' if message['urgent'] else 'No'}

## Suggested Actions
- [ ] Read full message context
- [ ] Draft WhatsApp reply using Skills/whatsapp/SKILL.md
- [ ] Create approval file before sending
{"- [ ] ⚠️ URGENT: Escalate immediately" if message['urgent'] else ""}
"""
        filepath = self.needs_action / f"WHATSAPP_{priority.upper()}_{timestamp}_{message['sender'][:20]}.md"
        filepath.write_text(content)
        return filepath


if __name__ == "__main__":
    watcher = WhatsAppWatcher()
    # First run: open browser for QR scan
    print("Starting WhatsApp watcher...")
    print("First run: A browser will open for WhatsApp QR code scan.")
    print("After scanning, close the browser and restart this script.")
    watcher.run()
```

**First-time WhatsApp setup:**
```bash
# Run once with visible browser to scan QR code
python3 -c "
from playwright.sync_api import sync_playwright
import os
session = os.getenv('WHATSAPP_SESSION_PATH', './whatsapp_session')
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(session, headless=False)
    page = ctx.new_page()
    page.goto('https://web.whatsapp.com')
    input('Scan QR code then press Enter...')
    ctx.close()
print('Session saved! Now run whatsapp_watcher.py normally.')
"
```

---

## Step S2: Build the Email MCP Server

Create `mcp_servers/email_mcp/index.js`:

```javascript
#!/usr/bin/env node
// email_mcp/index.js — MCP server for Gmail send/draft actions
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { google } from "googleapis";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const DRY_RUN = process.env.DRY_RUN !== "false";
const __dirname = path.dirname(fileURLToPath(import.meta.url));

async function getGmailClient() {
  const credentials = JSON.parse(fs.readFileSync(process.env.GMAIL_CREDENTIALS_PATH));
  const { client_id, client_secret, redirect_uris } = credentials.installed;
  const oAuth2Client = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);
  
  const token = JSON.parse(fs.readFileSync(process.env.GMAIL_TOKEN_PATH));
  oAuth2Client.setCredentials(token);
  return google.gmail({ version: "v1", auth: oAuth2Client });
}

const server = new Server(
  { name: "email-mcp", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "send_email",
      description: "Send an email. Only call after human approval.",
      inputSchema: {
        type: "object",
        properties: {
          to: { type: "string", description: "Recipient email" },
          subject: { type: "string", description: "Email subject" },
          body: { type: "string", description: "Email body (plain text)" },
          approval_file: { type: "string", description: "Path to the approval file that was moved to /Approved/" }
        },
        required: ["to", "subject", "body", "approval_file"]
      }
    },
    {
      name: "draft_email",
      description: "Create a draft email without sending",
      inputSchema: {
        type: "object",
        properties: {
          to: { type: "string" },
          subject: { type: "string" },
          body: { type: "string" }
        },
        required: ["to", "subject", "body"]
      }
    }
  ]
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  if (name === "send_email") {
    // Verify approval file exists in /Approved/
    const approvalFile = path.resolve(args.approval_file);
    if (!approvalFile.includes("/Approved/") && !approvalFile.includes("\\Approved\\")) {
      return { content: [{ type: "text", text: "ERROR: Approval file must be in /Approved/ folder. Cannot send." }] };
    }
    
    if (!fs.existsSync(approvalFile)) {
      return { content: [{ type: "text", text: "ERROR: Approval file not found. Cannot send." }] };
    }

    if (DRY_RUN) {
      return { content: [{ type: "text", text: `[DRY RUN] Would send email to ${args.to} with subject: ${args.subject}` }] };
    }

    try {
      const gmail = await getGmailClient();
      const message = [
        `To: ${args.to}`,
        `Subject: ${args.subject}`,
        "Content-Type: text/plain; charset=utf-8",
        "",
        args.body
      ].join("\n");

      const encoded = Buffer.from(message).toString("base64url");
      await gmail.users.messages.send({ userId: "me", requestBody: { raw: encoded } });
      return { content: [{ type: "text", text: `✅ Email sent to ${args.to}` }] };
    } catch (err) {
      return { content: [{ type: "text", text: `ERROR sending email: ${err.message}` }] };
    }
  }

  if (name === "draft_email") {
    if (DRY_RUN) {
      return { content: [{ type: "text", text: `[DRY RUN] Would create draft to ${args.to}` }] };
    }
    try {
      const gmail = await getGmailClient();
      const message = [
        `To: ${args.to}`,
        `Subject: ${args.subject}`,
        "Content-Type: text/plain; charset=utf-8",
        "",
        args.body
      ].join("\n");
      const encoded = Buffer.from(message).toString("base64url");
      await gmail.users.drafts.create({ userId: "me", requestBody: { message: { raw: encoded } } });
      return { content: [{ type: "text", text: `✅ Draft created for ${args.to}` }] };
    } catch (err) {
      return { content: [{ type: "text", text: `ERROR creating draft: ${err.message}` }] };
    }
  }

  return { content: [{ type: "text", text: `Unknown tool: ${name}` }] };
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

```bash
# Setup email MCP
mkdir -p ~/AI_Employee_Vault/mcp_servers/email_mcp
cd ~/AI_Employee_Vault/mcp_servers/email_mcp
npm init -y
npm install @modelcontextprotocol/sdk googleapis
```

---

## Step S3: Build the Approval Watcher

Create `watchers/approval_watcher.py`:

```python
# approval_watcher.py — watches /Approved/ and triggers MCP actions
import os
import json
import subprocess
import logging
import time
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [ApprovalWatcher] %(levelname)s: %(message)s")
logger = logging.getLogger("ApprovalWatcher")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

class ApprovalHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory or not event.src_path.endswith(".md"):
            return
        
        filepath = Path(event.src_path)
        logger.info(f"Approval file detected: {filepath.name}")
        time.sleep(1)  # Let file finish writing
        
        try:
            content = filepath.read_text()
            # Parse frontmatter
            action_type = self._extract_field(content, "action")
            logger.info(f"Processing approved action: {action_type}")
            
            if action_type == "send_email":
                self._handle_email_send(filepath, content)
            elif action_type == "social_post":
                self._handle_social_post(filepath, content)
            else:
                logger.warning(f"Unknown action type: {action_type}")
                
        except Exception as e:
            logger.error(f"Error processing approval: {e}", exc_info=True)

    def _extract_field(self, content: str, field: str) -> str:
        for line in content.split("\n"):
            if line.startswith(f"{field}:"):
                return line.split(":", 1)[1].strip()
        return ""

    def _handle_email_send(self, approval_file: Path, content: str):
        to = self._extract_field(content, "to")
        subject = self._extract_field(content, "subject")
        
        # Find the email body (between ## Body and next ##)
        body = ""
        in_body = False
        for line in content.split("\n"):
            if "## Email Body" in line or "## Body" in line:
                in_body = True
                continue
            if in_body and line.startswith("##"):
                break
            if in_body:
                body += line + "\n"

        if DRY_RUN:
            logger.info(f"[DRY RUN] Would send email to {to}: {subject}")
            self._log_action("email_send_dry_run", {"to": to, "subject": subject})
        else:
            logger.info(f"Sending email to {to}")
            # Trigger Claude Code with MCP to actually send
            prompt = f"""
Use the email MCP server to send this approved email:
- To: {to}
- Subject: {subject}
- Body: {body.strip()}
- Approval file: {approval_file}

After sending, move {approval_file} to {VAULT_PATH}/Done/ and log the action.
"""
            subprocess.run(["claude", "--cwd", str(VAULT_PATH), "--print", prompt], 
                          capture_output=True, text=True, timeout=120)
        
        # Move to Done
        done_path = VAULT_PATH / "Done" / approval_file.name
        approval_file.rename(done_path)

    def _handle_social_post(self, approval_file: Path, content: str):
        platform = self._extract_field(content, "platform")
        logger.info(f"[DRY RUN] Would post to {platform} — social MCP not yet implemented")
        done_path = VAULT_PATH / "Done" / approval_file.name
        approval_file.rename(done_path)

    def _log_action(self, action_type: str, details: dict):
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = VAULT_PATH / "Logs" / f"{today}.json"
        entry = {"timestamp": datetime.now().isoformat(), "action_type": action_type, **details}
        logs = []
        if log_file.exists():
            logs = json.loads(log_file.read_text())
        logs.append(entry)
        log_file.write_text(json.dumps(logs, indent=2))


def run():
    approved_dir = VAULT_PATH / "Approved"
    approved_dir.mkdir(exist_ok=True)
    
    handler = ApprovalHandler()
    observer = Observer()
    observer.schedule(handler, str(approved_dir), recursive=False)
    observer.start()
    logger.info(f"Watching for approvals in: {approved_dir}")
    
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    run()
```

---

## Step S4: Add Scheduling (Daily Briefing at 8 AM)

Create `scheduler.py`:

```python
# scheduler.py — daily and weekly scheduled tasks
import schedule
import time
import subprocess
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [Scheduler] %(levelname)s: %(message)s")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))

def trigger_daily_briefing():
    logging.info("Triggering daily briefing...")
    prompt = """
Generate today's daily briefing:
1. Check Dashboard.md for current metrics
2. List all items processed yesterday from /Done/
3. List all pending items in /Needs_Action/ and /Pending_Approval/
4. List upcoming deadlines from Business_Goals.md and Tasks/
5. Write a concise Daily_Briefing.md in /Briefings/ with today's date
6. Update Dashboard.md with the briefing summary
"""
    subprocess.run(["claude", "--cwd", str(VAULT_PATH), "--print", prompt],
                   capture_output=True, text=True, timeout=300)

def trigger_weekly_ceo_briefing():
    logging.info("Triggering weekly CEO briefing...")
    prompt = """
Generate the weekly Monday Morning CEO Briefing:
1. Read Business_Goals.md for targets
2. Scan /Done/ for tasks completed this week
3. Scan /Logs/ for all actions taken this week
4. Calculate revenue from Accounting/Current_Month.md
5. Identify bottlenecks (tasks that took > 2x expected time)
6. Identify subscription waste from Accounting/Subscriptions.md
7. Generate proactive suggestions
8. Write a comprehensive briefing to /Briefings/YYYY-MM-DD_Monday_Briefing.md
9. Update Dashboard.md to reflect the briefing
"""
    subprocess.run(["claude", "--cwd", str(VAULT_PATH), "--print", prompt],
                   capture_output=True, text=True, timeout=600)

def trigger_check_pending():
    """Every 15 min: if approvals have been sitting > 4h, send alert"""
    from datetime import datetime, timedelta
    pending = list((VAULT_PATH / "Pending_Approval").glob("*.md"))
    for f in pending:
        age_hours = (datetime.now().timestamp() - f.stat().st_mtime) / 3600
        if age_hours > 4:
            logging.warning(f"Approval pending > 4h: {f.name}")


# Schedule
schedule.every().day.at("08:00").do(trigger_daily_briefing)
schedule.every().monday.at("07:00").do(trigger_weekly_ceo_briefing)
schedule.every(15).minutes.do(trigger_check_pending)

logging.info("Scheduler running...")
while True:
    schedule.run_pending()
    time.sleep(60)
```

---

## Step S4b: Write WhatsApp SKILL.md

Create `Skills/whatsapp/SKILL.md`:

```markdown
# WhatsApp Agent Skill

## Purpose
Draft and queue WhatsApp replies. Never auto-send — always require approval.

## Trigger Conditions
- File in /Needs_Action/ with `type: whatsapp` in frontmatter
- Priority field is "urgent" or "normal"

## Urgent vs Normal Handling

### Urgent (keywords: urgent, asap, invoice, payment, help, problem, error)
1. Prioritize over all other tasks
2. Read sender context from Company_Handbook.md (known client? lead? unknown?)
3. Draft a clear, immediate acknowledgement reply
4. Escalate to human: create /Pending_Approval/WHATSAPP_URGENT_*.md with HIGH flag
5. Log with urgency level

### Normal
1. Draft a polite, helpful reply based on message content
2. Match tone to relationship (formal for new contacts, casual for regulars)
3. Create /Pending_Approval/WHATSAPP_*.md

## Reply Templates

### Invoice Request
"Hi [Name]! I'll have your invoice for [period] ready and sent to your email within the hour."

### Payment Question
"Hi [Name]! Let me check on that payment status for you right away."

### General Inquiry
"Hi [Name]! Thanks for reaching out. [Answer their question]. Let me know if you need anything else!"

## Approval File Format
```yaml
---
type: approval_request
action: whatsapp_reply
to: SENDER_NAME
platform: whatsapp
priority: URGENT|normal
created: TIMESTAMP
status: pending
---

## Drafted Reply
[REPLY TEXT]

## Context
[WHY THIS REPLY WAS DRAFTED]

## To Approve
Move this file to /Approved/ folder.
```

## Rules
- Max 2 sentences for urgent replies (people read WhatsApp on mobile)
- Never include financial figures unless from Accounting/Rates.md
- Always use first name only for clients
- Add "AI-assisted" note to signature if reply is complex/long
```

## Step S4c: Build Browser/Payment MCP

Create `mcp_servers/browser_mcp/index.js`:

```javascript
#!/usr/bin/env node
// browser_mcp/index.js — Playwright-based browser automation for payment portals
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { chromium } from "playwright";

const DRY_RUN = process.env.DRY_RUN !== "false";

const server = new Server(
  { name: "browser-mcp", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "navigate_and_screenshot",
      description: "Navigate to a URL and take a screenshot for review",
      inputSchema: {
        type: "object",
        properties: {
          url: { type: "string" },
          wait_for: { type: "string", description: "CSS selector to wait for" }
        },
        required: ["url"]
      }
    },
    {
      name: "fill_payment_form",
      description: "Fill a payment form on a portal — ALWAYS requires prior approval",
      inputSchema: {
        type: "object",
        properties: {
          url: { type: "string" },
          approval_file: { type: "string", description: "Must be in /Approved/ folder" },
          field_values: {
            type: "object",
            description: "Map of CSS selector to value, e.g. {'#amount': '100.00'}"
          },
          submit_selector: { type: "string", description: "CSS selector of submit button" }
        },
        required: ["url", "approval_file", "field_values"]
      }
    },
    {
      name: "click_element",
      description: "Click an element on a page — for non-payment interactions",
      inputSchema: {
        type: "object",
        properties: {
          url: { type: "string" },
          selector: { type: "string" },
          approval_file: { type: "string" }
        },
        required: ["url", "selector", "approval_file"]
      }
    }
  ]
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  // Security check for payment actions
  if (name !== "navigate_and_screenshot") {
    if (!args.approval_file?.includes("/Approved/") && !args.approval_file?.includes("\\Approved\\")) {
      return { content: [{ type: "text", text: "ERROR: Payment/click actions require approval file in /Approved/ folder." }] };
    }
  }

  if (DRY_RUN && name !== "navigate_and_screenshot") {
    return { content: [{ type: "text", text: `[DRY RUN] Would perform browser action: ${name} on ${args.url}` }] };
  }

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();

  try {
    await page.goto(args.url, { waitUntil: "networkidle", timeout: 30000 });

    if (args.wait_for) {
      await page.waitForSelector(args.wait_for, { timeout: 10000 });
    }

    if (name === "navigate_and_screenshot") {
      const screenshot = await page.screenshot({ type: "png", fullPage: false });
      const base64 = screenshot.toString("base64");
      await browser.close();
      return { content: [{ type: "text", text: `Page loaded: ${args.url}\nScreenshot captured (base64 length: ${base64.length})` }] };
    }

    if (name === "fill_payment_form") {
      for (const [selector, value] of Object.entries(args.field_values)) {
        await page.fill(selector, String(value));
      }
      if (args.submit_selector) {
        // DO NOT click submit automatically — log intent and stop
        await browser.close();
        return { content: [{ type: "text", text: `✅ Form filled. Submit button: ${args.submit_selector}\nNOTE: Auto-submit is disabled for safety. Manual confirmation required.` }] };
      }
      await browser.close();
      return { content: [{ type: "text", text: "✅ Form filled. No submit selector provided — safe stop." }] };
    }

    if (name === "click_element") {
      await page.click(args.selector);
      await page.waitForTimeout(2000);
      await browser.close();
      return { content: [{ type: "text", text: `✅ Clicked element: ${args.selector} on ${args.url}` }] };
    }

  } catch (err) {
    await browser.close();
    return { content: [{ type: "text", text: `Browser error: ${err.message}` }] };
  }
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

```bash
# Setup browser MCP
mkdir -p ~/AI_Employee_Vault/mcp_servers/browser_mcp
cd ~/AI_Employee_Vault/mcp_servers/browser_mcp
npm init -y
npm install @modelcontextprotocol/sdk playwright
```

Add to `~/.claude/mcp.json`:
```json
{
  "name": "browser",
  "command": "node",
  "args": ["/Users/YOUR_USERNAME/AI_Employee_Vault/mcp_servers/browser_mcp/index.js"],
  "env": { "DRY_RUN": "true" }
}
```

---

## Step S5: Create LinkedIn Draft Skill

Create `Skills/social/SKILL.md`:

```markdown
# Social Media Agent Skill

## Purpose
Draft social media posts for LinkedIn. Always create approval file — never auto-post.

## Supported Platforms
- LinkedIn (primary)
- Twitter/X (Silver+ only with approval)

## LinkedIn Post Template

### Structure
1. Hook (first line — must grab attention)
2. Problem or insight (2-3 lines)
3. Solution or takeaway (3-4 lines)  
4. CTA (question or call to action)
5. Hashtags (3-5 relevant, not spammy)

### Rules
- Max 1,300 characters for best reach
- No generic phrases ("Excited to share...", "Proud to announce...")
- Lead with a specific number, story, or provocative question
- One clear topic per post
- Write in first person

## Workflow
1. Receive social post request (from human or from task file)
2. Research topic using available context in vault
3. Draft 2 versions (hook A/B test)
4. Write to /Pending_Approval/SOCIAL_LINKEDIN_YYYY-MM-DD.md
5. DO NOT post directly — wait for /Approved/ file movement

## Approval File Format
```yaml
---
type: approval_request
action: social_post
platform: linkedin
created: TIMESTAMP
status: pending
---

## Post Option A
[DRAFT A]

## Post Option B
[DRAFT B]

## To Approve Option A
Rename this file to APPROVED_A_filename.md and move to /Approved/
```
```

---

## Update claude-code MCP config for Silver

Edit `~/.claude/mcp.json`:

```json
{
  "servers": [
    {
      "name": "filesystem",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", 
               "/Users/YOUR_USERNAME/AI_Employee_Vault"]
    },
    {
      "name": "email",
      "command": "node",
      "args": ["/Users/YOUR_USERNAME/AI_Employee_Vault/mcp_servers/email_mcp/index.js"],
      "env": {
        "GMAIL_CREDENTIALS_PATH": "/Users/YOUR_USERNAME/AI_Employee_Vault/gmail_credentials.json",
        "GMAIL_TOKEN_PATH": "/Users/YOUR_USERNAME/AI_Employee_Vault/gmail_token.json",
        "DRY_RUN": "false"
      }
    }
  ]
}
```

---

## Start Everything with PM2

```bash
pm2 start watchers/filesystem_watcher.py --name "fs-watcher" --interpreter python3
pm2 start watchers/gmail_watcher.py --name "gmail-watcher" --interpreter python3
pm2 start watchers/whatsapp_watcher.py --name "wa-watcher" --interpreter python3
pm2 start watchers/approval_watcher.py --name "approval-watcher" --interpreter python3
pm2 start orchestrator.py --name "orchestrator" --interpreter python3
pm2 start scheduler.py --name "scheduler" --interpreter python3
pm2 save
pm2 status
```

---

## Silver Tier Claude Code Prompt

```
I'm building Silver tier on top of Bronze. All Bronze components exist.

Please build these additional components:
1. watchers/whatsapp_watcher.py (Playwright-based, keywords: urgent/invoice/payment)
2. watchers/approval_watcher.py (watches /Approved/, triggers MCP email send)
3. mcp_servers/email_mcp/ (Node.js MCP server with send_email and draft_email tools)
4. scheduler.py (8am daily briefing, Monday 7am CEO briefing)
5. Skills/social/SKILL.md (LinkedIn post drafting skill)
6. Skills/whatsapp/SKILL.md (WhatsApp reply drafting skill)
7. Update orchestrator.py to handle WhatsApp urgent items with higher priority

All Claude actions must create approval files for external sends.
Approval watcher should verify file is in /Approved/ before calling MCP.
```

---

## Silver Completion Checklist

- [ ] WhatsApp watcher running and detecting urgent messages
- [ ] Gmail watcher detecting important emails
- [ ] Email MCP server installed and tested (dry run first)
- [ ] Approval workflow: Claude creates file → human moves → approval watcher acts
- [ ] Scheduler running (test: manually trigger daily briefing)
- [ ] LinkedIn post drafts created in /Pending_Approval/
- [ ] PM2 managing all 6 processes
- [ ] Weekly CEO briefing generated at least once
