# 🤖 CLAUDE CODE PROMPTS — Copy-Paste Ready

Use these prompts directly with Claude Code. Run from your vault directory:
```bash
cd ~/AI_Employee_Vault
claude   # Then paste any prompt below
```

---

## 🚀 MASTER BOOTSTRAP PROMPT
*Run this first — sets up the entire vault structure in one shot*

```
I'm starting a Personal AI Employee project using this vault as the workspace.

Please do the following:
1. Read the VAULT_STRUCTURE.md file in this directory
2. Create ALL template files listed there (Dashboard.md, Company_Handbook.md, Business_Goals.md, Accounting/Rates.md, Accounting/Current_Month.md)
3. Create the full folder structure: Needs_Action, In_Progress, Plans, Done, Pending_Approval, Approved, Rejected, Accounting, Invoices, Briefings, Tasks, Logs, Skills, Drop
4. Create CLAUDE.md with these rules:
   - Check /Needs_Action for tasks when triggered
   - Read Company_Handbook.md before any action
   - Create Plan.md before executing anything
   - NEVER send emails or payments without an approval file in /Pending_Approval/
   - Move completed items to /Done/
   - Update Dashboard.md after each batch
   - Output <task_complete>ALL_DONE</task_complete> when finished
5. Create Skills/email/SKILL.md, Skills/whatsapp/SKILL.md, Skills/finance/SKILL.md, Skills/social/SKILL.md with appropriate Agent Skill instructions
6. Create a test task in /Needs_Action/TEST_task_001.md
7. Process that test task to verify the system works end-to-end

Ask me for any business-specific details you need.
```

---

## 🥉 BRONZE: Build Watchers + Orchestrator

```
Build the Bronze tier watcher system for my Personal AI Employee vault.

Create these files:
1. watchers/base_watcher.py
   - Abstract BaseWatcher class
   - run() loop with error handling
   - log_event() method writing to /Logs/YYYY-MM-DD.json
   - Reads VAULT_PATH from .env

2. watchers/filesystem_watcher.py
   - Watches /Drop/ folder for new files
   - Creates FILE_*.md in /Needs_Action/ for each new file
   - Uses watchdog library
   - Inherits BaseWatcher

3. watchers/gmail_watcher.py
   - Monitors Gmail for unread+important emails
   - Creates EMAIL_*.md in /Needs_Action/
   - Stores processed IDs in .gmail_processed.txt
   - Handles OAuth2 token refresh
   - Reads credentials path from .env

4. orchestrator.py (Bronze version)
   - Polls /Needs_Action/ every 60 seconds
   - Triggers: claude --cwd . --print [MAIN_PROMPT]
   - The MAIN_PROMPT should tell Claude to process all files, create plans, create approval files for any sends, move to Done
   - Logs trigger events

5. requirements.txt with all dependencies

6. run.sh that activates venv and starts all processes with PM2

Test by:
- Creating a file in Drop/ folder
- Verifying EMAIL_*.md appears in Needs_Action/
- Verifying Claude processes it and moves to Done/
```

---

## 🥈 SILVER: WhatsApp + Email MCP + Approval System

```
Build the Silver tier components for my Personal AI Employee.

Bronze is already working. Now build:

1. watchers/whatsapp_watcher.py
   - Uses Playwright with persistent session
   - Scans WhatsApp Web for unread messages with keywords: urgent, asap, invoice, payment, help, problem
   - Creates WHATSAPP_URGENT_*.md or WHATSAPP_*.md in /Needs_Action/
   - Saves seen message IDs to avoid duplicates
   - Session path from WHATSAPP_SESSION_PATH env var

2. mcp_servers/email_mcp/index.js (Node.js MCP server)
   - Tool: send_email(to, subject, body, approval_file)
   - Tool: draft_email(to, subject, body)
   - send_email MUST verify approval_file is in /Approved/ folder before sending
   - Supports DRY_RUN mode
   - package.json with @modelcontextprotocol/sdk and googleapis

3. watchers/approval_watcher.py
   - Watches /Approved/ folder with watchdog
   - Parses frontmatter from approval files to determine action type
   - For email approvals: calls Claude Code with instruction to use email MCP
   - Moves processed approvals to /Done/
   - Logs all actions to /Logs/

4. scheduler.py
   - Uses schedule library
   - 8:00 AM daily: trigger daily briefing
   - Every Monday 7:00 AM: trigger weekly CEO briefing
   - Every 15 min: check if approvals > 4 hours old (create alert if so)
   
5. Skills/social/SKILL.md
   - LinkedIn post drafting guidelines
   - Always creates approval file, never posts directly
   - Includes A/B draft format

6. Skills/whatsapp/SKILL.md
   - WhatsApp reply guidelines
   - Urgent vs normal response templates

Update ~/.claude/mcp.json to include the email MCP server.
Show me the full mcp.json content to add.
```

---

## 🥇 GOLD: Ralph Loop + Finance + Odoo + Social MCP

```
Build the Gold tier components for my Personal AI Employee.

Silver is working. Now build:

1. ralph_loop.py
   - MAX_ITERATIONS=10 (from env)
   - Each iteration: claude --cwd . --print [PROMPT]
   - PROMPT tells Claude to claim items via move to /In_Progress/, process, move to Done
   - Checks for <task_complete>ALL_DONE</task_complete> in output
   - If not complete after MAX_ITERATIONS, creates ALERT in /Needs_Action/
   - Logs each iteration to /Logs/

2. watchers/finance_watcher.py
   - Watches /Drop/ for CSV bank exports
   - Parses transactions (date, description, amount columns)
   - For transactions > $500 or matching subscription patterns: creates FINANCE_HIGH_*.md
   - Appends all transactions to /Accounting/YYYY-MM_transactions.md
   - Subscription patterns to detect: Netflix, Spotify, Adobe, Notion, Slack, GitHub, AWS, OpenAI

3. mcp_servers/odoo_mcp/index.js
   - Connects to Odoo JSON-RPC API
   - Tool: create_invoice_draft(partner_name, amount, description, due_date)
   - Tool: list_invoices(state, limit)
   - Tool: get_revenue_summary(date_from, date_to)
   - DRY_RUN support
   - ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD from env

4. mcp_servers/social_mcp/index.js
   - Tool: post_linkedin(content, approval_file)
   - Tool: post_twitter(content, approval_file)
   - Both MUST verify approval_file is in /Approved/ before posting
   - Twitter uses API v2 Bearer token
   - LinkedIn uses placeholder (Playwright implementation note)
   - DRY_RUN support

5. error_recovery.py
   - Class ErrorRecovery with exponential backoff
   - handle_watcher_failure(component, error)
   - queue_for_later(task_file, reason) moves to /Retry_Queue/
   - Creates alerts in /Needs_Action/ when components fail 3+ times

6. ecosystem.config.js
   - PM2 config for all processes: orchestrator, gmail-watcher, whatsapp-watcher, finance-watcher, approval-watcher, scheduler, health-monitor

7. Skills/finance/SKILL.md
   - Full weekly audit checklist
   - Revenue analysis, expense review, invoice aging, bottleneck identification
   - CEO briefing generation instructions

Update orchestrator.py to use ralph_loop.py instead of direct claude call.
Update scheduler.py to run Sunday night audit using Odoo MCP data.
```

---

## 💎 PLATINUM: Cloud/Local Split Architecture

```
Build the Platinum tier split architecture for my Personal AI Employee.

Gold is working locally. Now build:

FOR CLOUD VM:
1. orchestrator_cloud.py
   - Claim-by-move: moves files to /In_Progress/cloud/ before processing
   - Skips files already in /In_Progress/ by any agent
   - Draft-only Claude prompt (no sends, no WhatsApp, no payments)
   - After each batch: writes summary to /Updates/cloud_update_YYYY-MM-DD_HHMM.md
   - Does NOT write to Dashboard.md
   - git pull before processing, git push after
   - AGENT_ID=cloud from env

2. ecosystem.cloud.config.js
   - PM2 config for cloud: cloud-orchestrator, cloud-gmail-watcher, cloud-fs-watcher
   - All with AGENT_ID=cloud env var

FOR LOCAL MACHINE:
3. Update orchestrator.py
   - Add merge_cloud_updates() function
   - Reads all /Updates/*.md files
   - Triggers Claude to merge into Dashboard.md
   - Moves processed update files to /Done/
   - Git pull at start of each loop iteration

FOR BOTH:
4. health_monitor.py
   - Checks PM2 process status every 5 minutes
   - Checks /Needs_Action/ for items stuck > 6 hours
   - Checks /Logs/ for today's log (alert if empty)
   - Creates ALERT_HEALTH_*.md in /Needs_Action/ for any issues

5. .gitignore (complete version)
   - Exclude: .env, *.json (OAuth tokens), whatsapp_session/, .venv/, __pycache__/
   - Include: *.md, *.py, *.js, *.sh, *.txt

6. git_sync.sh helper script
   - pull-before: git pull --rebase
   - push-after: git add -A && git commit -m "Agent update TIMESTAMP" && git push
   - Handle merge conflicts by preferring remote for /Updates/ and local for Dashboard.md

Show the final README for the complete platinum-tier deployment with Cloud VM setup steps.
```

---

## 🔍 TESTING & DEBUGGING PROMPTS

### Test Bronze flow:
```
Test the Bronze tier setup:
1. Create a file at Drop/test_invoice_request.txt with content "Please send invoice for January work, $1500"
2. Verify the filesystem watcher creates a FILE_*.md in Needs_Action/
3. Process that file manually using the main orchestrator prompt
4. Verify:
   - Plan.md was created in Plans/
   - An approval file was created in Pending_Approval/ (not auto-sent)
   - Dashboard.md was updated
   - Original file is in Done/
Report any errors you encounter.
```

### Test HITL approval:
```
Test the human-in-the-loop approval workflow:
1. Check if there are any files in /Pending_Approval/
2. If yes, show me their contents
3. Explain what action will happen when I move one to /Approved/
4. Create a TEST approval file in Pending_Approval/ for a hypothetical email to test@example.com
5. Confirm the approval watcher is running (or explain how to start it)
```

### Debug stuck tasks:
```
Audit the vault for any stuck or problematic tasks:
1. List all files in /Needs_Action/ with their age (created timestamp)
2. List all files in /In_Progress/ (should be empty if no Claude is running)
3. List all files in /Pending_Approval/ with their age
4. Check /Logs/[today].json for any errors
5. Check if any approval files in /Pending_Approval/ are > 4 hours old
6. Generate a health report and update Dashboard.md
```

### Generate a CEO briefing on demand:
```
Generate an immediate CEO briefing based on current vault data:
1. Read Business_Goals.md for targets
2. Scan /Done/ for tasks completed in the last 7 days (check file modification dates)
3. Read /Accounting/[current month]_transactions.md
4. Identify any subscriptions from /Accounting/Subscriptions.md not used in 30+ days
5. Check /Pending_Approval/ for any overdue approvals
6. Write a comprehensive CEO briefing to /Briefings/[TODAY]_CEO_Briefing.md using the template from VAULT_STRUCTURE.md
7. Update Dashboard.md with the briefing summary
```

---

## 💡 SKILL CREATION PROMPTS

### Create a new Agent Skill:
```
Create a new Agent Skill for [YOUR SKILL NAME].

The skill should:
1. Be saved to Skills/[skill-name]/SKILL.md
2. Include: Purpose, Trigger Conditions, Step-by-step Workflow, Output Format, Quality Checks, Error Handling
3. Follow the pattern of existing Skills/ files in this vault

The skill needs to handle: [DESCRIBE WHAT IT SHOULD DO]

Rules:
- Any external action (send, post, pay) must go through /Pending_Approval/
- Log all actions
- Always reference Company_Handbook.md for tone and rules
```
