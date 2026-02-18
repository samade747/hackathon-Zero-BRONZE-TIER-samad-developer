# Needs_Action Format

## Required YAML Frontmatter
---
type: email|file_drop|chat
from: sender@example.com
subject: Subject
received: ISO_TIMESTAMP
priority: high|normal|low
status: pending
watcher: watcher_name
source_id: unique_id
---

Body: human-readable summary and suggested actions.
