# 📋 SUBMISSION GUIDE + ETHICS & RESPONSIBLE AUTOMATION

## Hackathon Submission Requirements

### Required for All Tiers

**1. GitHub Repository**
```bash
# Make your vault a GitHub repo (private is fine, add judges as collaborators)
cd ~/AI_Employee_Vault
git init
git add -A
git commit -m "Initial Digital FTE submission"
git branch -M main
git remote add origin git@github.com:YOUR_USERNAME/digital-fte.git
git push -u origin main
```

**2. README.md in repo root (required content)**
```markdown
# My Digital FTE — Personal AI Employee

## Tier Achieved
[ ] Bronze / [ ] Silver / [ ] Gold / [ ] Platinum

## Architecture Overview
[Describe your Perception → Reasoning → Action flow]

## Setup Instructions
1. Clone repo
2. Run MASTER_SETUP.md steps
3. Fill in .env (template provided, never committed)
4. Run: ./run.sh

## How Credentials Are Handled
- All secrets stored in OS keychain / .env (not committed)
- .env file listed in .gitignore
- OAuth tokens excluded from git history
- DRY_RUN=true by default — enables safe testing

## Components Built
- [List your watchers, MCP servers, Agent Skills]

## Known Limitations
- [Be honest about what's not working or stubbed out]
```

**3. Demo Video (5–10 minutes)**
Record yourself showing:
1. Vault structure (Obsidian open) — 1 min
2. A watcher detecting a real event (email/file) — 2 min
3. Claude processing it and creating a Plan + Approval file — 2 min
4. You approving (moving file) and Claude executing via MCP — 2 min
5. Dashboard.md updated with activity — 1 min
6. (Gold+) CEO Briefing being generated — 1 min
7. (Platinum) Cloud/local handoff — 1 min

**Recommended recording tools:** Loom (free), OBS Studio (free), macOS QuickTime

**4. Security Disclosure**
In your README or a separate `SECURITY.md`:
```markdown
## Security Disclosure

### Credentials
- Gmail OAuth: stored as pickle file, excluded from git
- All API keys: stored in .env, git-ignored
- WhatsApp session: local only, never synced to cloud

### Permission Model
- Payments: always require human approval regardless of amount
- Emails to new contacts: always require approval
- Social posts: always require approval
- File read/write inside vault: auto-approved

### Human Oversight
- All external actions logged to /Logs/YYYY-MM-DD.json
- 90-day audit log retention
- DRY_RUN mode available for safe testing
```

**5. Tier Declaration**
In your README, clearly state which tier you built and link to the submission form:
```
Submit at: https://forms.gle/JR9T1SJq5rmQyGkGA
```

---

## Judging Criteria — How to Score Maximum Points

| Criterion | Weight | How to Maximize |
|-----------|--------|-----------------|
| Functionality (30%) | Does it work? | Demonstrate end-to-end flow in video. Test all watchers |
| Innovation (25%) | Creative solutions | Add a unique feature beyond spec (e.g., Slack integration, custom dashboard) |
| Practicality (20%) | Would you use it? | Show real Gmail/WhatsApp, not just test files |
| Security (15%) | Credential handling, HITL | Show .gitignore, approval workflow, DRY_RUN mode |
| Documentation (10%) | Clear README, demo | Clean README.md, well-commented code |

---

## Ethics & Responsible Automation

### When Your AI Employee Should NOT Act Autonomously

The hackathon document and best practices both identify situations where automation must pause:

```markdown
# /Vault/Company_Handbook.md — Ethics Addendum

## Never Auto-Act On:
- Emotional contexts: condolence messages, conflict resolution, sensitive negotiations
- Legal matters: contract signing, legal advice, regulatory filings  
- Medical decisions: health-related actions for you or others
- Financial edge cases: unusual transactions, new payees, large amounts
- Irreversible actions: anything that cannot be easily undone (file deletion, account cancellations)
- New external contacts: first-time communication with anyone not in known_contacts.txt
```

### Transparency Principles — Add to CLAUDE.md

```
## Transparency Rules
- When drafting emails AI composed: include "AI-assisted" in signature
- When auto-responding on WhatsApp: include "Handled by AI assistant"  
- Maintain full audit trail — all actions logged
- Give contacts an opt-out: "Reply HUMAN to speak directly with [Your Name]"
```

### Privacy Checklist

```bash
# Run before sharing code or deploying:
# 1. No real email addresses in code
grep -r "@" --include="*.py" --include="*.js" . | grep -v "example.com" | grep -v "#"

# 2. No real names in test files
grep -r "client_a\|client_b" . --include="*.md"

# 3. No secrets committed
git log --all -S "sk-ant" --pretty=format:"%h %s"    # Should return nothing
git log --all -S "Bearer " --pretty=format:"%h %s"   # Should return nothing

# 4. .env is ignored
git check-ignore -v .env   # Should show it's ignored
```

### Your Oversight Schedule

The hackathon document recommends — and we strongly agree — this oversight cadence:

```markdown
# /Vault/Tasks/Oversight_Calendar.md

## Human Oversight Schedule

### Daily (2 minutes)
- [ ] Check Dashboard.md for any alerts
- [ ] Scan /Pending_Approval/ for items awaiting review
- [ ] Glance at /Logs/[today].json for unexpected actions

### Weekly (15 minutes)
- [ ] Review CEO Briefing in /Briefings/
- [ ] Check all /Done/ items from the week
- [ ] Review any ALERT_* files that appeared
- [ ] Verify PM2 processes are healthy: `pm2 status`

### Monthly (1 hour)
- [ ] Rotate API credentials (especially banking)
- [ ] Review Company_Handbook.md — update rules if needed
- [ ] Audit known_contacts.txt — add new regular contacts
- [ ] Check subscription cancellations Claude suggested
- [ ] Review and prune old logs

### Quarterly (Full review)
- [ ] Full security audit (git history, exposed credentials check)
- [ ] Review all MCP server access logs
- [ ] Update CLAUDE.md rules based on any mistakes observed
- [ ] Renew/rotate OAuth tokens before expiry
```

### The Accountability Principle

> **You are responsible for your AI Employee's actions.**
> The automation runs on your behalf, using your credentials, acting in your name.
> If it sends a wrong email — that's your email. If it posts something inappropriate — that's your post.
> Regular oversight isn't optional. It's essential.

### Dev/Test Accounts (Separate from Production)

Before going live with real accounts:

```bash
# Create test environment
GMAIL_TEST_ACCOUNT=test+ai_employee@gmail.com  # Gmail alias for testing
BANK_SANDBOX_URL=https://sandbox.yourbank.com  # Use bank's sandbox API

# Test flags in .env
DRY_RUN=true                    # No real external actions
TEST_MODE=true                   # Use sandbox/test accounts
TEST_EMAIL_OVERRIDE=you@gmail.com  # Redirect all emails to yourself

# In orchestrator.py — redirect all emails in test mode:
# if os.getenv("TEST_MODE") == "true":
#     actual_to = os.getenv("TEST_EMAIL_OVERRIDE", to)
```

---

## Lessons Learned Template (Required for Gold+)

Create `/Vault/Plans/Architecture_and_Lessons.md`:

```markdown
# Architecture & Lessons Learned

## What I Built
[Describe your tier and key components]

## Architecture Decisions

### Why file-based state (instead of a database)
- Obsidian provides a free, local, visual GUI for the vault
- Human can inspect and override any state by simply moving/editing a file
- No database infrastructure to maintain or secure

### Why PM2 (instead of systemd/supervisord)
- Cross-platform (Mac, Linux, Windows)
- Easy developer experience with `pm2 logs`, `pm2 restart`
- Can handle Python scripts, not just Node.js

### Why MCP (instead of direct API calls from Claude)
- Separation of concerns: Claude reasons, MCP executes
- MCP servers can enforce additional safety rules (e.g., always check /Approved/)
- Easier to swap implementations without changing Claude's reasoning

## What Worked Well
- [Your observations]

## What I'd Do Differently
- [Honest retrospective]

## Biggest Technical Challenges
- [What was harder than expected]

## Future Improvements
- [What you'd add with more time]
```
