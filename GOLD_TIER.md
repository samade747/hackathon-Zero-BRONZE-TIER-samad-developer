# 🥇 GOLD TIER — Autonomous Employee (40+ hours)
## Goal: Full cross-domain integration + Odoo ERP + Ralph Wiggum loop + multi-platform social

**Prerequisite: Silver tier complete and working.**

---

## What You'll Have When Done
- ✅ All Silver features
- ✅ Ralph Wiggum autonomous loop (Claude iterates until all tasks done)
- ✅ Finance watcher (bank transaction monitoring)
- ✅ Odoo Community (self-hosted) with MCP integration
- ✅ Facebook, Instagram, Twitter/X social posting (draft → approve → post)
- ✅ Weekly Business + Accounting Audit auto-generated
- ✅ Error recovery and graceful degradation
- ✅ Comprehensive audit logging with 90-day retention

---

## Step G1: Ralph Wiggum Loop (Autonomous Iteration)

The "Ralph Wiggum" pattern: Claude runs → finishes a pass → checks if all tasks done → if not, reruns itself.

Create `ralph_loop.py`:

```python
# ralph_loop.py — keeps Claude iterating until all Needs_Action files are in /Done
import os
import subprocess
import logging
import time
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [RalphLoop] %(levelname)s: %(message)s")
logger = logging.getLogger("RalphLoop")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
MAX_ITERATIONS = int(os.getenv("RALPH_MAX_ITERATIONS", "10"))
COMPLETION_SIGNAL = "ALL_DONE"

MAIN_PROMPT = """
You are an autonomous AI employee. Work through ALL items in /Needs_Action/ until none remain.

## Your Loop
1. List all files in /Needs_Action/ — if empty, output <task_complete>ALL_DONE</task_complete> and stop
2. For each file:
   a. Move it to /In_Progress/ to claim ownership (prevents double-processing)
   b. Read CLAUDE.md for rules
   c. Check Company_Handbook.md for context
   d. Create /Plans/PLAN_[filename].md with step-by-step approach
   e. Execute each step:
      - Draft content? → Do it directly
      - External action needed? → Create /Pending_Approval/APPROVAL_*.md instead
      - Info gathering? → Read relevant vault files
   f. Update /Plans/PLAN_[filename].md checkboxes as you go
   g. Move original file from /In_Progress/ to /Done/
3. Update Dashboard.md with summary of what you did
4. Output <task_complete>ALL_DONE</task_complete> when /Needs_Action/ is empty

## Rules
- NEVER send emails or payments without creating an approval file first
- If a task fails twice, create ALERT_*.md in /Needs_Action/ for human review
- Log every action to /Logs/YYYY-MM-DD.json
"""

def run_claude_pass(iteration: int) -> tuple[bool, str]:
    """Run one Claude pass. Returns (completed, output)"""
    logger.info(f"Starting iteration {iteration}/{MAX_ITERATIONS}")
    
    result = subprocess.run(
        ["claude", "--cwd", str(VAULT_PATH), "--print", MAIN_PROMPT],
        capture_output=True, text=True, timeout=600
    )
    
    output = result.stdout + result.stderr
    completed = COMPLETION_SIGNAL in output
    
    logger.info(f"Iteration {iteration} complete. Finished: {completed}")
    return completed, output

def check_needs_action() -> int:
    return len(list((VAULT_PATH / "Needs_Action").glob("*.md")))

def log_iteration(iteration: int, completed: bool, item_count: int):
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = VAULT_PATH / "Logs" / f"{today}.json"
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action_type": "ralph_loop_iteration",
        "iteration": iteration,
        "completed": completed,
        "items_processed": item_count
    }
    logs = []
    if log_file.exists():
        try:
            logs = json.loads(log_file.read_text())
        except:
            pass
    logs.append(entry)
    log_file.write_text(json.dumps(logs, indent=2))

def run_ralph_loop():
    logger.info("Ralph Wiggum loop starting...")
    
    for iteration in range(1, MAX_ITERATIONS + 1):
        pending = check_needs_action()
        
        if pending == 0:
            logger.info("✅ No items in Needs_Action — loop complete!")
            break
        
        logger.info(f"Found {pending} items. Running Claude pass {iteration}...")
        completed, output = run_claude_pass(iteration)
        log_iteration(iteration, completed, pending)
        
        if completed:
            logger.info("✅ Claude signaled completion!")
            break
        
        if iteration < MAX_ITERATIONS:
            logger.info(f"Not complete yet. Waiting 10s before iteration {iteration+1}...")
            time.sleep(10)
    else:
        logger.warning(f"⚠️ Reached max iterations ({MAX_ITERATIONS}). Creating alert.")
        alert = VAULT_PATH / "Needs_Action" / f"ALERT_ralph_loop_exhausted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        alert.write_text(f"""---
type: alert
severity: warning
created: {datetime.now().isoformat()}
---

## Ralph Loop Exhausted

Claude ran {MAX_ITERATIONS} iterations without completing all tasks.

## Pending Items
{check_needs_action()} items still in /Needs_Action/

## Action Required
Manual review needed.
""")

if __name__ == "__main__":
    run_ralph_loop()
```

Update `orchestrator.py` to use Ralph Loop:
```python
# In orchestrator.py, replace the trigger_claude() function:
def trigger_claude():
    logger.info("Triggering Ralph Wiggum loop...")
    subprocess.run(["python3", "ralph_loop.py"], cwd=str(VAULT_PATH))
```

---

## Step G2: Finance Watcher

Create `watchers/finance_watcher.py`:

```python
# finance_watcher.py — monitors bank transactions (via CSV or API)
import os
import csv
import json
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta
from base_watcher import BaseWatcher
from dotenv import load_dotenv

load_dotenv()

# Subscription detection patterns
SUBSCRIPTION_PATTERNS = {
    "netflix.com": "Netflix", "spotify.com": "Spotify",
    "adobe.com": "Adobe CC", "notion.so": "Notion",
    "slack.com": "Slack", "github.com": "GitHub",
    "aws.amazon.com": "AWS", "google.com/cloud": "GCP",
    "openai.com": "OpenAI", "anthropic.com": "Anthropic",
    "zoom.us": "Zoom", "dropbox.com": "Dropbox"
}

ALERT_THRESHOLDS = {
    "large_payment": 500,      # Flag payments over $500
    "unusual_merchant": True,  # Flag unknown merchants
    "subscription_increase": 0.20,  # Flag >20% subscription increase
}

class FinanceWatcher(BaseWatcher):
    def __init__(self, vault_path: str = None):
        super().__init__(vault_path, check_interval=3600)  # Check hourly
        self.accounting_dir = self.vault_path / "Accounting"
        self.accounting_dir.mkdir(exist_ok=True)
        self.seen_transactions = self._load_seen()
        self.known_subscriptions = self._load_known_subscriptions()

    def _load_seen(self) -> set:
        cache = self.vault_path / ".finance_seen.txt"
        if cache.exists():
            return set(cache.read_text().strip().splitlines())
        return set()

    def _save_seen(self):
        cache = self.vault_path / ".finance_seen.txt"
        cache.write_text("\n".join(self.seen_transactions))

    def _load_known_subscriptions(self) -> dict:
        sub_file = self.accounting_dir / "Subscriptions.md"
        if not sub_file.exists():
            return {}
        # Simple parse — in real implementation, parse markdown table
        return {}

    def check_for_updates(self) -> list:
        """Check for new transactions from CSV export or API"""
        transactions = []
        
        # Method 1: Watch for bank CSV exports in Drop folder
        drop_folder = self.vault_path / "Drop"
        for csv_file in drop_folder.glob("*.csv"):
            transactions.extend(self._parse_csv(csv_file))
            csv_file.rename(self.accounting_dir / f"imported_{csv_file.name}")
        
        # Method 2: API (implement for your bank)
        # transactions.extend(self._fetch_from_api())
        
        return [t for t in transactions if t.get("id") not in self.seen_transactions]

    def _parse_csv(self, filepath: Path) -> list:
        """Parse bank CSV — adjust columns to match your bank's format"""
        transactions = []
        try:
            with open(filepath, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Adapt these field names to your bank's CSV format
                    txn = {
                        "id": row.get("Transaction ID", f"{row.get('Date','')}_{row.get('Amount','')}"),
                        "date": row.get("Date", ""),
                        "description": row.get("Description", row.get("Merchant", "")),
                        "amount": float(row.get("Amount", 0).replace(",", "").replace("$", "")),
                        "type": row.get("Type", "debit"),
                        "balance": row.get("Balance", "")
                    }
                    transactions.append(txn)
        except Exception as e:
            self.logger.error(f"Error parsing CSV {filepath}: {e}")
        return transactions

    def create_action_file(self, txn: dict) -> Path:
        # Classify transaction
        is_large = abs(txn["amount"]) >= ALERT_THRESHOLDS["large_payment"]
        subscription_name = None
        for pattern, name in SUBSCRIPTION_PATTERNS.items():
            if pattern in txn["description"].lower():
                subscription_name = name
                break
        
        priority = "high" if is_large else "normal"
        flags = []
        if is_large:
            flags.append(f"⚠️ LARGE PAYMENT: ${abs(txn['amount']):.2f}")
        if subscription_name:
            flags.append(f"🔄 Subscription: {subscription_name}")

        # Append to monthly ledger
        month = datetime.now().strftime("%Y-%m")
        ledger = self.accounting_dir / f"{month}_transactions.md"
        with open(ledger, "a") as f:
            f.write(f"\n| {txn['date']} | {txn['description']} | ${txn['amount']:.2f} | {txn['type']} |")

        # Only create action file for notable transactions
        if is_large or subscription_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            content = f"""---
type: finance
transaction_id: {txn['id']}
date: {txn['date']}
amount: {txn['amount']}
description: {txn['description']}
priority: {priority}
status: pending
---

## Transaction Alert

**Description:** {txn['description']}
**Amount:** ${txn['amount']:.2f}
**Date:** {txn['date']}

## Flags
{chr(10).join(flags) if flags else 'None'}

## Suggested Actions
- [ ] Verify this transaction is expected
- [ ] Categorize for accounting purposes
{f"- [ ] Consider cancelling if unused: {subscription_name}" if subscription_name else ""}
"""
            filepath = self.needs_action / f"FINANCE_{priority.upper()}_{timestamp}.md"
            filepath.write_text(content)
            self.seen_transactions.add(txn["id"])
            self._save_seen()
            return filepath

        self.seen_transactions.add(txn["id"])
        self._save_seen()
        return None


if __name__ == "__main__":
    watcher = FinanceWatcher()
    watcher.run()
```

---

## Step G3: Odoo MCP Server

Install Odoo Community: https://www.odoo.com/documentation/19.0/administration/install/install.html

Create `mcp_servers/odoo_mcp/index.js`:

```javascript
#!/usr/bin/env node
// odoo_mcp/index.js — MCP server for Odoo JSON-RPC API
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";

const ODOO_URL = process.env.ODOO_URL || "http://localhost:8069";
const ODOO_DB = process.env.ODOO_DB || "mycompany";
const DRY_RUN = process.env.DRY_RUN !== "false";
let odooUID = null;

async function odooCall(model, method, args, kwargs = {}) {
  const response = await fetch(`${ODOO_URL}/web/dataset/call_kw`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0", method: "call", id: 1,
      params: {
        model, method,
        args: [ODOO_DB, odooUID, process.env.ODOO_PASSWORD, ...args],
        kwargs
      }
    })
  });
  const data = await response.json();
  if (data.error) throw new Error(JSON.stringify(data.error));
  return data.result;
}

async function authenticate() {
  if (odooUID) return odooUID;
  const response = await fetch(`${ODOO_URL}/web/session/authenticate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0", method: "call", id: 1,
      params: { db: ODOO_DB, login: process.env.ODOO_USER, password: process.env.ODOO_PASSWORD }
    })
  });
  const data = await response.json();
  odooUID = data.result?.uid;
  return odooUID;
}

const server = new Server(
  { name: "odoo-mcp", version: "1.0.0" },
  { capabilities: { tools: {} } }
);

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "create_invoice_draft",
      description: "Create a draft invoice in Odoo (requires approval to confirm)",
      inputSchema: {
        type: "object",
        properties: {
          partner_name: { type: "string" },
          amount: { type: "number" },
          description: { type: "string" },
          due_date: { type: "string", description: "YYYY-MM-DD" }
        },
        required: ["partner_name", "amount", "description"]
      }
    },
    {
      name: "list_invoices",
      description: "List recent invoices from Odoo",
      inputSchema: {
        type: "object",
        properties: {
          state: { type: "string", enum: ["draft", "posted", "cancel", "all"], default: "all" },
          limit: { type: "number", default: 20 }
        }
      }
    },
    {
      name: "get_revenue_summary",
      description: "Get revenue summary for a date range",
      inputSchema: {
        type: "object",
        properties: {
          date_from: { type: "string", description: "YYYY-MM-DD" },
          date_to: { type: "string", description: "YYYY-MM-DD" }
        },
        required: ["date_from", "date_to"]
      }
    }
  ]
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;
  await authenticate();

  if (name === "create_invoice_draft") {
    if (DRY_RUN) {
      return { content: [{ type: "text", text: `[DRY RUN] Would create draft invoice for ${args.partner_name}: $${args.amount}` }] };
    }
    // Find or create partner
    const partners = await odooCall("res.partner", "search_read",
      [[["name", "ilike", args.partner_name]]], { fields: ["id", "name"], limit: 1 });
    
    const partnerID = partners[0]?.id;
    if (!partnerID) {
      return { content: [{ type: "text", text: `Partner not found: ${args.partner_name}` }] };
    }

    const invoiceID = await odooCall("account.move", "create", [[{
      move_type: "out_invoice",
      partner_id: partnerID,
      invoice_date_due: args.due_date,
      invoice_line_ids: [[0, 0, {
        name: args.description,
        quantity: 1,
        price_unit: args.amount
      }]]
    }]]);

    return { content: [{ type: "text", text: `✅ Draft invoice created in Odoo. ID: ${invoiceID}. Requires approval to confirm.` }] };
  }

  if (name === "list_invoices") {
    const domain = args.state && args.state !== "all" ? [["state", "=", args.state]] : [];
    const invoices = await odooCall("account.move", "search_read",
      [domain], { fields: ["name", "partner_id", "amount_total", "state", "invoice_date_due"], limit: args.limit || 20 });
    
    const formatted = invoices.map(inv =>
      `- ${inv.name}: ${inv.partner_id[1]} — $${inv.amount_total} [${inv.state}] Due: ${inv.invoice_date_due}`
    ).join("\n");
    return { content: [{ type: "text", text: formatted || "No invoices found" }] };
  }

  if (name === "get_revenue_summary") {
    const invoices = await odooCall("account.move", "search_read",
      [[["move_type", "=", "out_invoice"], ["state", "=", "posted"],
        ["invoice_date", ">=", args.date_from], ["invoice_date", "<=", args.date_to]]],
      { fields: ["amount_total", "invoice_date"] }
    );
    const total = invoices.reduce((sum, inv) => sum + inv.amount_total, 0);
    return { content: [{ type: "text", text: `Revenue ${args.date_from} to ${args.date_to}: $${total.toFixed(2)} (${invoices.length} invoices)` }] };
  }

  return { content: [{ type: "text", text: `Unknown tool: ${name}` }] };
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

Add to `.env`:
```bash
ODOO_URL=http://localhost:8069
ODOO_DB=mycompany
ODOO_USER=admin
ODOO_PASSWORD=your_odoo_password
```

Add to `~/.claude/mcp.json`:
```json
{
  "name": "odoo",
  "command": "node",
  "args": ["/Users/YOUR_USERNAME/AI_Employee_Vault/mcp_servers/odoo_mcp/index.js"],
  "env": {
    "ODOO_URL": "http://localhost:8069",
    "ODOO_DB": "mycompany",
    "ODOO_USER": "admin",
    "ODOO_PASSWORD": "your_password",
    "DRY_RUN": "false"
  }
}
```

---

## Step G4: Social Media MCP (Twitter/LinkedIn/Instagram)

Create `mcp_servers/social_mcp/index.js`:

```javascript
#!/usr/bin/env node
// social_mcp — draft and post to social platforms (approval required)
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";

const DRY_RUN = process.env.DRY_RUN !== "false";

const server = new Server({ name: "social-mcp", version: "1.0.0" }, { capabilities: { tools: {} } });

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "post_linkedin",
      description: "Post to LinkedIn. Only call after human approval.",
      inputSchema: {
        type: "object",
        properties: {
          content: { type: "string", maxLength: 1300 },
          approval_file: { type: "string" }
        },
        required: ["content", "approval_file"]
      }
    },
    {
      name: "post_twitter",
      description: "Post to Twitter/X. Only call after human approval.",
      inputSchema: {
        type: "object",
        properties: {
          content: { type: "string", maxLength: 280 },
          approval_file: { type: "string" }
        },
        required: ["content", "approval_file"]
      }
    }
  ]
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  // Security: verify approval file location
  if (!args.approval_file?.includes("/Approved/") && !args.approval_file?.includes("\\Approved\\")) {
    return { content: [{ type: "text", text: "ERROR: Approval file must be in /Approved/ folder." }] };
  }

  if (DRY_RUN) {
    return { content: [{ type: "text", text: `[DRY RUN] Would ${name === "post_linkedin" ? "post to LinkedIn" : "tweet"}: ${args.content.substring(0, 100)}...` }] };
  }

  // LinkedIn: uses unofficial API or Playwright automation
  if (name === "post_linkedin") {
    // Implement with LinkedIn API or Playwright
    // LinkedIn API requires company page permissions
    // For personal profiles, Playwright automation may be needed
    return { content: [{ type: "text", text: "LinkedIn posting: implement with your LinkedIn API credentials or Playwright" }] };
  }

  // Twitter: uses Twitter API v2
  if (name === "post_twitter") {
    try {
      const response = await fetch("https://api.twitter.com/2/tweets", {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${process.env.TWITTER_BEARER_TOKEN}`,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ text: args.content })
      });
      const data = await response.json();
      if (data.data?.id) {
        return { content: [{ type: "text", text: `✅ Tweet posted: https://twitter.com/i/web/status/${data.data.id}` }] };
      }
      return { content: [{ type: "text", text: `Twitter error: ${JSON.stringify(data)}` }] };
    } catch (err) {
      return { content: [{ type: "text", text: `Error: ${err.message}` }] };
    }
  }
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

---

## Step G4: Social Media MCP (Twitter/LinkedIn/Facebook/Instagram)

Create `mcp_servers/social_mcp/index.js`:

```javascript
#!/usr/bin/env node
// social_mcp — post to LinkedIn, Twitter, Facebook, Instagram (approval required for all)
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import fs from "fs";

const DRY_RUN = process.env.DRY_RUN !== "false";

function verifyApproval(approval_file) {
  if (!approval_file?.includes("/Approved/") && !approval_file?.includes("\\Approved\\")) {
    throw new Error("Approval file must be in /Approved/ folder.");
  }
  if (!fs.existsSync(approval_file)) {
    throw new Error(`Approval file not found: ${approval_file}`);
  }
}

const server = new Server({ name: "social-mcp", version: "1.0.0" }, { capabilities: { tools: {} } });

server.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: "post_linkedin",
      description: "Post to LinkedIn. Requires approval file.",
      inputSchema: { type: "object", properties: {
        content: { type: "string", maxLength: 1300 },
        approval_file: { type: "string" }
      }, required: ["content", "approval_file"] }
    },
    {
      name: "post_twitter",
      description: "Post to Twitter/X. Requires approval file.",
      inputSchema: { type: "object", properties: {
        content: { type: "string", maxLength: 280 },
        approval_file: { type: "string" }
      }, required: ["content", "approval_file"] }
    },
    {
      name: "post_facebook",
      description: "Post to Facebook Page. Requires approval file.",
      inputSchema: { type: "object", properties: {
        content: { type: "string" },
        page_id: { type: "string", description: "Facebook Page ID" },
        approval_file: { type: "string" }
      }, required: ["content", "page_id", "approval_file"] }
    },
    {
      name: "post_instagram",
      description: "Post photo+caption to Instagram Business account. Requires approval file.",
      inputSchema: { type: "object", properties: {
        caption: { type: "string" },
        image_url: { type: "string", description: "Public URL of image to post" },
        instagram_account_id: { type: "string" },
        approval_file: { type: "string" }
      }, required: ["caption", "image_url", "instagram_account_id", "approval_file"] }
    },
    {
      name: "get_social_summary",
      description: "Get post stats/summary from all platforms for CEO briefing",
      inputSchema: { type: "object", properties: {
        since_date: { type: "string", description: "YYYY-MM-DD" }
      }, required: ["since_date"] }
    }
  ]
}));

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  try {
    if (name !== "get_social_summary") {
      verifyApproval(args.approval_file);
    }
  } catch (err) {
    return { content: [{ type: "text", text: `ERROR: ${err.message}` }] };
  }

  if (DRY_RUN) {
    return { content: [{ type: "text", text: `[DRY RUN] Would ${name}: ${JSON.stringify(args).substring(0, 150)}` }] };
  }

  // --- Twitter ---
  if (name === "post_twitter") {
    try {
      const res = await fetch("https://api.twitter.com/2/tweets", {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${process.env.TWITTER_BEARER_TOKEN}`,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ text: args.content })
      });
      const data = await res.json();
      if (data.data?.id) return { content: [{ type: "text", text: `✅ Tweeted: https://twitter.com/i/web/status/${data.data.id}` }] };
      return { content: [{ type: "text", text: `Twitter error: ${JSON.stringify(data)}` }] };
    } catch (err) { return { content: [{ type: "text", text: `Error: ${err.message}` }] }; }
  }

  // --- Facebook Page Post (via Graph API) ---
  if (name === "post_facebook") {
    try {
      const res = await fetch(
        `https://graph.facebook.com/v19.0/${args.page_id}/feed`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: args.content,
            access_token: process.env.FACEBOOK_PAGE_ACCESS_TOKEN
          })
        }
      );
      const data = await res.json();
      if (data.id) return { content: [{ type: "text", text: `✅ Facebook post published: ${data.id}` }] };
      return { content: [{ type: "text", text: `Facebook error: ${JSON.stringify(data)}` }] };
    } catch (err) { return { content: [{ type: "text", text: `Error: ${err.message}` }] }; }
  }

  // --- Instagram Business Post (via Graph API, 2-step: create container → publish) ---
  if (name === "post_instagram") {
    try {
      // Step 1: Create media container
      const containerRes = await fetch(
        `https://graph.facebook.com/v19.0/${args.instagram_account_id}/media`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            image_url: args.image_url,
            caption: args.caption,
            access_token: process.env.INSTAGRAM_ACCESS_TOKEN
          })
        }
      );
      const container = await containerRes.json();
      if (!container.id) return { content: [{ type: "text", text: `Instagram container error: ${JSON.stringify(container)}` }] };

      // Step 2: Publish container
      const publishRes = await fetch(
        `https://graph.facebook.com/v19.0/${args.instagram_account_id}/media_publish`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            creation_id: container.id,
            access_token: process.env.INSTAGRAM_ACCESS_TOKEN
          })
        }
      );
      const publish = await publishRes.json();
      if (publish.id) return { content: [{ type: "text", text: `✅ Instagram post published: ${publish.id}` }] };
      return { content: [{ type: "text", text: `Instagram publish error: ${JSON.stringify(publish)}` }] };
    } catch (err) { return { content: [{ type: "text", text: `Error: ${err.message}` }] }; }
  }

  // --- LinkedIn (personal profile requires unofficial approach or company page API) ---
  if (name === "post_linkedin") {
    // LinkedIn API v2 for Company Pages (requires r_organization_social + w_organization_social)
    // For personal profiles, use Playwright automation (below)
    const orgId = process.env.LINKEDIN_ORG_ID;
    if (orgId && process.env.LINKEDIN_ACCESS_TOKEN) {
      try {
        const res = await fetch("https://api.linkedin.com/v2/ugcPosts", {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${process.env.LINKEDIN_ACCESS_TOKEN}`,
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0"
          },
          body: JSON.stringify({
            author: `urn:li:organization:${orgId}`,
            lifecycleState: "PUBLISHED",
            specificContent: {
              "com.linkedin.ugc.ShareContent": {
                shareCommentary: { text: args.content },
                shareMediaCategory: "NONE"
              }
            },
            visibility: { "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC" }
          })
        });
        const data = await res.json();
        if (data.id) return { content: [{ type: "text", text: `✅ LinkedIn post published: ${data.id}` }] };
        return { content: [{ type: "text", text: `LinkedIn error: ${JSON.stringify(data)}` }] };
      } catch (err) { return { content: [{ type: "text", text: `Error: ${err.message}` }] }; }
    }
    return { content: [{ type: "text", text: "LinkedIn: Set LINKEDIN_ORG_ID and LINKEDIN_ACCESS_TOKEN in .env for company page posting." }] };
  }

  if (name === "get_social_summary") {
    return { content: [{ type: "text", text: "Social summary: implement by calling each platform's analytics API with since_date filter." }] };
  }

  return { content: [{ type: "text", text: `Unknown tool: ${name}` }] };
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

Add to `.env`:
```bash
# Facebook
FACEBOOK_PAGE_ACCESS_TOKEN=your_page_token   # From Meta Developer → App → Page token
FACEBOOK_PAGE_ID=your_page_id

# Instagram Business (uses same Meta Graph API)
INSTAGRAM_ACCESS_TOKEN=your_instagram_token  # Same as Facebook if linked
INSTAGRAM_ACCOUNT_ID=your_ig_business_id

# Twitter/X
TWITTER_BEARER_TOKEN=your_bearer_token

# LinkedIn (Company Pages)
LINKEDIN_ACCESS_TOKEN=your_token
LINKEDIN_ORG_ID=your_org_id
```

**Meta API Setup (Facebook + Instagram):**
1. Go to [developers.facebook.com](https://developers.facebook.com)
2. Create App → Business type
3. Add "Facebook Login" + "Instagram Graph API" products
4. Get Page Access Token via Graph API Explorer
5. For Instagram: connect Business IG account to your Facebook Page

---

## Step G5a: Add retry_handler.py (reusable decorator)

Create `utils/retry_handler.py`:

```python
# utils/retry_handler.py — reusable retry decorator with exponential backoff
import time
import logging
from functools import wraps

logger = logging.getLogger("RetryHandler")

class TransientError(Exception):
    """Raise this for errors that should trigger a retry (network, rate limit, timeout)"""
    pass

class PermanentError(Exception):
    """Raise this for errors that should NOT retry (auth failure, bad data)"""
    pass

def with_retry(max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 60.0):
    """
    Decorator: retries function on TransientError with exponential backoff.
    
    Usage:
        @with_retry(max_attempts=3, base_delay=2)
        def call_gmail_api():
            ...
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except PermanentError:
                    raise  # Never retry permanent errors
                except TransientError as e:
                    if attempt == max_attempts - 1:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts: {e}")
                        raise
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    logger.warning(f"{func.__name__} attempt {attempt+1} failed: {e}. Retrying in {delay:.1f}s")
                    time.sleep(delay)
                except Exception as e:
                    # Treat unknown exceptions as transient
                    if attempt == max_attempts - 1:
                        raise
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    logger.warning(f"{func.__name__} unexpected error attempt {attempt+1}: {e}. Retrying in {delay:.1f}s")
                    time.sleep(delay)
        return wrapper
    return decorator


# Example usage in watchers:
# from utils.retry_handler import with_retry, TransientError
#
# @with_retry(max_attempts=3, base_delay=5)
# def fetch_gmail_messages(service):
#     try:
#         return service.users().messages().list(userId="me", q="is:unread").execute()
#     except googleapiclient.errors.HttpError as e:
#         if e.resp.status in [429, 503]:   # Rate limit or service unavailable
#             raise TransientError(f"Gmail rate limited: {e}")
#         raise  # 403, 404 etc. are permanent
```

## Step G5b: Add watchdog.py (PID-based process supervisor)

Create `watchdog.py`:

```python
# watchdog.py — monitors and auto-restarts critical processes by PID
# This is the system-level watchdog (separate from health_monitor.py)
# Run this as a background daemon via PM2
import subprocess
import time
import logging
import os
import json
import signal
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [Watchdog] %(levelname)s: %(message)s")
logger = logging.getLogger("Watchdog")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))
PID_DIR = Path("/tmp/ai_employee_pids")
PID_DIR.mkdir(exist_ok=True)

# Processes to supervise: {name: command}
SUPERVISED_PROCESSES = {
    "orchestrator": ["python3", "orchestrator.py"],
    "gmail_watcher": ["python3", "watchers/gmail_watcher.py"],
    "fs_watcher": ["python3", "watchers/filesystem_watcher.py"],
    "approval_watcher": ["python3", "watchers/approval_watcher.py"],
    "scheduler": ["python3", "scheduler.py"],
}

restart_counts = {}

def is_process_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)  # Signal 0 = check if process exists
        return True
    except (OSError, ProcessLookupError):
        return False

def read_pid(name: str) -> int | None:
    pid_file = PID_DIR / f"{name}.pid"
    if pid_file.exists():
        try:
            return int(pid_file.read_text().strip())
        except ValueError:
            return None
    return None

def write_pid(name: str, pid: int):
    (PID_DIR / f"{name}.pid").write_text(str(pid))

def start_process(name: str, cmd: list) -> int:
    proc = subprocess.Popen(
        cmd,
        cwd=str(VAULT_PATH),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True
    )
    write_pid(name, proc.pid)
    logger.info(f"Started {name} with PID {proc.pid}")
    return proc.pid

def notify_human(message: str):
    """Write alert to Needs_Action for Claude to surface"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    alert = VAULT_PATH / "Needs_Action" / f"ALERT_WATCHDOG_{timestamp}.md"
    alert.write_text(f"""---
type: system_alert
severity: warning
created: {datetime.now().isoformat()}
---

## Watchdog Alert

{message}
""")

def check_and_restart():
    for name, cmd in SUPERVISED_PROCESSES.items():
        pid = read_pid(name)
        
        if pid is None or not is_process_running(pid):
            count = restart_counts.get(name, 0) + 1
            restart_counts[name] = count
            
            logger.warning(f"{name} not running (restart #{count}). Restarting...")
            new_pid = start_process(name, cmd)
            
            if count >= 3:
                notify_human(f"{name} has crashed and been restarted {count} times. PID: {new_pid}")

def main():
    logger.info("Watchdog starting — supervising: " + ", ".join(SUPERVISED_PROCESSES.keys()))
    
    # Initial start of all processes
    for name, cmd in SUPERVISED_PROCESSES.items():
        pid = read_pid(name)
        if pid is None or not is_process_running(pid):
            start_process(name, cmd)
    
    while True:
        check_and_restart()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    main()
```

Add to `ecosystem.config.js`:
```javascript
{ name: "watchdog", script: "watchdog.py", interpreter: "python3",
  watch: false, restart_delay: 5000 },
```

---

## Step G5: Weekly Business Audit Skill

Create `Skills/finance/SKILL.md`:

```markdown
# Finance & Audit Agent Skill

## Purpose
Perform weekly business audits, generate CEO briefings, and monitor financial health.

## Weekly Audit Checklist
Run every Sunday night, report ready Monday 7 AM.

### Step 1: Revenue Analysis
- Read Accounting/YYYY-MM_transactions.md
- Sum all income transactions
- Compare to Business_Goals.md monthly target
- Calculate % progress and trend

### Step 2: Expense Review
- Categorize all expenses (Software, Operations, Marketing, etc.)
- Flag subscriptions not used in 30+ days
- Flag any single expense > $500 (should already have approval file)
- Calculate burn rate vs. budget

### Step 3: Task Performance
- Count tasks in /Done/ this week
- Identify tasks that took > 2x estimated time (bottlenecks)
- Count tasks still in /Needs_Action/ (backlog health)

### Step 4: Invoice Aging
- Use Odoo MCP to list all open invoices
- Flag invoices overdue > 30 days
- Calculate outstanding receivables

### Step 5: CEO Briefing Generation
Use template from VAULT_STRUCTURE.md to write:
/Briefings/YYYY-MM-DD_Monday_Briefing.md

### Output Format
Always include:
- Executive summary (3 sentences max)
- Revenue table
- Top 3 wins
- Top 3 bottlenecks
- Proactive suggestions with estimated savings
- Next 14-day calendar of deadlines
```

---

## Step G6: Error Recovery System

Create `error_recovery.py`:

```python
# error_recovery.py — graceful degradation and error handling
import os
import json
import logging
import subprocess
import time
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ErrorRecovery")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./"))

class ErrorRecovery:
    def __init__(self):
        self.error_counts = {}
        self.degraded_components = set()

    def handle_watcher_failure(self, component: str, error: Exception):
        count = self.error_counts.get(component, 0) + 1
        self.error_counts[component] = count
        
        if count >= 3:
            self.degraded_components.add(component)
            self._create_alert(f"{component} failed {count} times", str(error))
            logger.error(f"{component} marked as degraded after {count} failures")
        else:
            # Exponential backoff
            wait = min(60 * (2 ** count), 3600)
            logger.warning(f"{component} failed (attempt {count}). Retry in {wait}s")
            time.sleep(wait)

    def _create_alert(self, title: str, details: str):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        alert_file = VAULT_PATH / "Needs_Action" / f"ALERT_SYSTEM_{timestamp}.md"
        alert_file.write_text(f"""---
type: system_alert
severity: error
created: {datetime.now().isoformat()}
status: pending
---

## System Alert: {title}

{details}

## Action Required
A system component has failed repeatedly. Manual intervention needed.

## Recovery Options
- Check PM2 logs: `pm2 logs`
- Restart component: `pm2 restart [name]`
- Check .env credentials are valid
""")

    def queue_for_later(self, task_file: Path, reason: str):
        """Move task to a retry queue when dependencies are down"""
        retry_dir = VAULT_PATH / "Retry_Queue"
        retry_dir.mkdir(exist_ok=True)
        
        content = task_file.read_text()
        retry_content = f"""---
retry_reason: {reason}
retry_after: {datetime.now().isoformat()}
original_file: {task_file.name}
---

{content}
"""
        retry_file = retry_dir / task_file.name
        retry_file.write_text(retry_content)
        task_file.unlink()
        logger.info(f"Queued {task_file.name} for retry: {reason}")
```

---

## Gold Tier PM2 Config

Create `ecosystem.config.js`:

```javascript
// ecosystem.config.js — PM2 config for all Gold tier processes
module.exports = {
  apps: [
    { name: "orchestrator", script: "orchestrator.py", interpreter: "python3",
      watch: false, restart_delay: 5000, max_restarts: 10 },
    { name: "gmail-watcher", script: "watchers/gmail_watcher.py", interpreter: "python3",
      watch: false, restart_delay: 10000 },
    { name: "whatsapp-watcher", script: "watchers/whatsapp_watcher.py", interpreter: "python3",
      watch: false, restart_delay: 15000 },
    { name: "finance-watcher", script: "watchers/finance_watcher.py", interpreter: "python3",
      watch: false, restart_delay: 5000 },
    { name: "approval-watcher", script: "watchers/approval_watcher.py", interpreter: "python3",
      watch: false, restart_delay: 5000 },
    { name: "scheduler", script: "scheduler.py", interpreter: "python3",
      watch: false, restart_delay: 5000 }
  ]
};
```

```bash
pm2 start ecosystem.config.js
pm2 save
```

---

## Gold Tier Claude Code Prompt

```
I'm building Gold tier on top of Silver. All Silver components exist.

Please build:
1. ralph_loop.py — the Ralph Wiggum autonomous loop with max 10 iterations
2. watchers/finance_watcher.py — monitors Drop/ folder for bank CSV exports, flags large transactions
3. mcp_servers/odoo_mcp/ — Odoo JSON-RPC MCP with create_invoice_draft, list_invoices, get_revenue_summary
4. mcp_servers/social_mcp/ — Social media MCP for LinkedIn and Twitter (with approval check)
5. error_recovery.py — graceful degradation system
6. ecosystem.config.js — PM2 config for all processes
7. Skills/finance/SKILL.md — finance audit Agent Skill
8. Update scheduler.py to include Sunday audit + generate CEO briefing using Odoo data

All external posts (social media) require approval files in /Approved/ before posting.
Odoo invoice creation should be draft-only; confirmation requires human approval.
```

---

## Gold Completion Checklist

- [ ] Ralph Wiggum loop running and iterating until Needs_Action is empty
- [ ] Finance watcher processing bank CSV exports
- [ ] Odoo MCP creating draft invoices (dry run first, then live)
- [ ] Social media MCP installed (Twitter API keys in .env)
- [ ] Sunday audit auto-generating CEO briefing
- [ ] Error recovery creating alerts when components fail
- [ ] PM2 ecosystem.config.js managing all processes
- [ ] 90-day log retention implemented
