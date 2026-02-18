# Email Agent Skill

## Purpose
Handle all email-related tasks: reading, drafting, categorizing, and (with approval) sending.

## Trigger Conditions
- File appears in /Needs_Action/ with `type: email` in frontmatter
- User requests email composition

## Standard Workflow
1. Read the email task file from /Needs_Action/
2. Check Company_Handbook.md for tone and communication rules
3. Draft a response following the handbook guidelines
4. If recipient is known contact and reply only -> create approval file
5. If new contact or bulk send -> flag as HIGH priority, require approval
6. Write approval file to /Pending_Approval/EMAIL_*.md
7. Do NOT send until file is moved to /Approved/

## Response Format
Always include:
- Subject line
- Opening (reference their message)
- Body (address their request)
- CTA (next step)
- Signature with AI disclosure: "This reply was drafted with AI assistance."

## Quality Checks
- Under 200 words unless complex topic
- No spelling errors
- Matches client tone (formal/casual based on their email)
- Check Accounting/Rates.md if pricing is mentioned

## Output Files
- Plan: `/Plans/PLAN_email_<description>.md`
- Approval: `/Pending_Approval/APPROVAL_email_<recipient>_<date>.md`
- Log entry: `/Logs/YYYY-MM-DD.json`
