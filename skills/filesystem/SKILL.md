# Filesystem Agent Skill

## Purpose
Process files dropped into the /Drop folder that the filesystem watcher detects and moves to /Needs_Action/.

## Trigger Conditions
- File appears in /Needs_Action/ with `type: file_drop` in frontmatter

## Standard Workflow
1. Read the metadata .md file from /Needs_Action/
2. Identify the file type and contents
3. Determine the appropriate action:
   - Text/document files: Summarize contents, suggest next steps
   - CSV/data files: Parse and create a summary report
   - Images: Note the file for human review
   - Unknown: Flag for human review
4. Create a plan in /Plans/PLAN_file_<description>.md
5. Execute the plan (summarize, categorize, etc.)
6. Move completed task to /Done/
7. Update Dashboard.md

## Safety Rules
- Never execute dropped scripts or binaries
- Never move files outside the vault without approval
- If file size > 10MB, flag for human review

## Output Files
- Plan: `/Plans/PLAN_file_<description>.md`
- Summary: Written into the plan file
- Log entry: `/Logs/YYYY-MM-DD.json`
