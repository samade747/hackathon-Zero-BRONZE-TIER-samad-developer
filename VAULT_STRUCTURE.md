# 📁 VAULT STRUCTURE + ALL TEMPLATES

## Complete Folder Layout

```
AI_Employee_Vault/
│
├── CLAUDE.md                    # Claude Code system prompt (auto-loaded)
├── Dashboard.md                 # Real-time status overview
├── Company_Handbook.md          # Rules of engagement
├── Business_Goals.md            # OKRs, targets, thresholds
│
├── Needs_Action/                # Watchers drop files here → Claude reads
├── In_Progress/                 # Claude moves here while working (claim lock)
├── Plans/                       # PLAN_*.md files Claude creates before acting
├── Done/                        # Completed tasks archive
│
├── Pending_Approval/            # Claude writes APPROVAL_*.md here
├── Approved/                    # Human moves file here → triggers action
├── Rejected/                    # Human rejected — Claude logs and moves on
│
├── Accounting/
│   ├── Current_Month.md
│   ├── Rates.md                 # Your hourly/project rates
│   └── Subscriptions.md        # Known recurring charges
│
├── Invoices/                    # Generated invoice PDFs/MDs
├── Briefings/                   # Weekly CEO briefings
├── Tasks/                       # Project task boards
├── Logs/                        # JSON audit logs by date
│
└── Skills/                      # Claude Agent Skills (SKILL.md files)
    ├── email/SKILL.md
    ├── whatsapp/SKILL.md
    ├── finance/SKILL.md
    └── social/SKILL.md
```

---

## Template: Dashboard.md

```markdown
# 🤖 AI Employee Dashboard
*Last updated: {{DATE}} {{TIME}}*

## 📊 Business Snapshot
| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| MTD Revenue | $0 | $10,000 | 🔴 |
| Open Invoices | 0 | 0 | 🟢 |
| Pending Messages | 0 | 0 | 🟢 |
| Tasks This Week | 0 | — | — |

## 📥 Queue Status
- **Needs Action**: 0 items
- **Pending Approval**: 0 items
- **In Progress**: 0 items

## 🔔 Alerts
*(none)*

## ✅ Recent Activity (Last 24h)
*(no activity yet)*

## 📅 Upcoming Deadlines
*(none set)*
```

---

## Template: Company_Handbook.md

```markdown
# 📖 Company Handbook — Rules of Engagement

## Identity
- **Business Name**: [YOUR BUSINESS NAME]
- **Owner**: [YOUR NAME]
- **Timezone**: [YOUR TIMEZONE]
- **Business Hours**: 9:00 AM – 6:00 PM [TIMEZONE]

## Communication Rules

### Email
- Always respond within 24 hours to existing clients
- New leads: Draft reply, flag for human approval before sending
- Tone: Professional but warm
- Signature: Include "AI-assisted" disclosure when AI drafted the reply

### WhatsApp
- Urgent keywords: urgent, asap, invoice, payment, help, problem, error
- Auto-respond to non-urgent: "Got it! I'll follow up within a few hours."
- Flag as urgent if: client mentions deadline, payment issue, or project blocker

## Financial Rules

### Auto-Approve (no human needed)
- Reading bank data
- Generating invoice drafts
- Logging transactions
- Generating expense reports

### ALWAYS Require Approval
- Sending any payment
- Amounts over $50
- New payees (never seen before)
- Subscription cancellations

## Content Rules

### Social Media (LinkedIn/Twitter/Instagram)
- Only post pre-approved content from /Plans/
- Never auto-post — always require approval
- Tone: Expert, helpful, not salesy
- Post frequency: Max 1x per day per platform

## Escalation Rules
If unsure → create an approval file, do not act.
If task fails 3 times → create an ALERT file in /Needs_Action.
```

---

## Template: Business_Goals.md

```markdown
# 🎯 Business Goals

---
last_updated: 2026-01-07
review_frequency: weekly
---

## Q1 2026 Objectives

### Revenue Target
- Monthly goal: $10,000
- Current MTD: $0

### Key Metrics
| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Client response time | < 24 hours | > 48 hours |
| Invoice payment rate | > 90% | < 80% |
| Monthly software costs | < $500 | > $600 |

### Active Projects
*(add your projects here)*

### Subscription Audit Rules
Flag for review if:
- No login in 30 days
- Cost increased > 20%
- Duplicate functionality with another tool
```

---

## Template: Accounting/Rates.md

```markdown
# 💰 Service Rates

## Hourly Rates
| Service | Rate (USD/hr) |
|---------|--------------|
| Consulting | $150 |
| Development | $120 |
| Strategy | $200 |

## Project Minimums
- Minimum engagement: $500
- Rush surcharge: +25% for < 48hr turnaround

## Active Clients
| Client | Rate Type | Rate | Payment Terms |
|--------|-----------|------|---------------|
| Client A | Hourly | $150 | Net 30 |
| Client B | Project | TBD | 50% upfront |
```

---

## Template: Skills/email/SKILL.md (Agent Skill)

```markdown
# Email Agent Skill

## Purpose
Handle all email-related tasks: reading, drafting, categorizing, and (with approval) sending.

## Trigger Conditions
- File appears in /Needs_Action/ with `type: email` in frontmatter
- User requests email composition

## Standard Workflow
1. Read the email task file
2. Check Company_Handbook.md for tone/rules
3. Draft a response
4. If recipient is known contact + reply only → create approval file
5. If new contact or bulk send → flag as HIGH priority, require approval
6. Write approval file to /Pending_Approval/EMAIL_*.md
7. Do NOT send until file is moved to /Approved/

## Response Format
Always include:
- Subject line
- Opening (reference their message)
- Body (address their request)
- CTA (next step)
- Signature with AI disclosure

## Quality Checks
- Under 200 words unless complex
- No spelling errors
- Matches client tone (formal/casual based on their email)
```

---

## Template: Needs_Action Email File (auto-generated by watcher)

```markdown
---
type: email
id: {{MESSAGE_ID}}
from: {{SENDER}}
subject: {{SUBJECT}}
received: {{TIMESTAMP}}
priority: high
status: pending
---

## Email Snippet
{{SNIPPET}}

## Suggested Actions
- [ ] Draft reply
- [ ] Forward to relevant party
- [ ] Archive after processing
```

---

## Template: Pending_Approval File (generated by Claude)

```markdown
---
type: approval_request
action: {{ACTION_TYPE}}
created: {{TIMESTAMP}}
expires: {{EXPIRY}}
status: pending
risk_level: medium
---

## What Will Happen If You Approve
{{DESCRIPTION}}

## Details
{{DETAILS}}

## To Approve
Move this file to /Approved/ folder.

## To Reject
Move this file to /Rejected/ folder.
```

---

## Template: CEO Briefing (auto-generated weekly)

```markdown
# 📋 Monday Morning CEO Briefing
*Generated: {{DATE}} | Period: {{PERIOD_START}} → {{PERIOD_END}}*

## Executive Summary
{{ONE_SENTENCE_SUMMARY}}

## 💰 Revenue
- This Week: ${{WEEK_REVENUE}}
- MTD: ${{MTD_REVENUE}} ({{PERCENT}}% of ${{TARGET}} target)
- Trend: {{ON_TRACK / BEHIND / AHEAD}}

## ✅ Completed This Week
{{COMPLETED_TASKS_LIST}}

## 🚧 Bottlenecks
| Task | Expected | Actual | Delay | Root Cause |
|------|----------|--------|-------|------------|
{{BOTTLENECKS_TABLE}}

## 💡 Proactive Suggestions
{{AI_SUGGESTIONS}}

## 📅 Upcoming (Next 14 Days)
{{UPCOMING_DEADLINES}}

---
*Generated by AI Employee | Review and approve actions in /Pending_Approval/*
```
