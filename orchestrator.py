# orchestrator.py — Bronze version: triggers Claude when Needs_Action has files
import os
import subprocess
import time
import logging
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [Orchestrator] %(levelname)s: %(message)s"
)
logger = logging.getLogger("Orchestrator")

VAULT_PATH = Path(os.getenv("VAULT_PATH", "."))
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
LOGS_DIR = VAULT_PATH / "Logs"
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", "60"))

CLAUDE_PROMPT = """
You are the AI Employee. A new task has appeared in /Needs_Action.

1. Read CLAUDE.md for your operating rules
2. Read Company_Handbook.md for business rules
3. List all .md files in /Needs_Action/ (ignore README.md and template files)
4. For each task file, create a Plan in /Plans/
5. Execute the plan (draft replies, create approval files as needed)
6. Move completed items to /Done/
7. Update Dashboard.md with what you did

Do not send emails or make payments without creating an approval file first.
"""


def log_event(action_type: str, details: dict):
    LOGS_DIR.mkdir(exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = LOGS_DIR / f"{today}.json"
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action_type": action_type,
        "actor": "orchestrator",
        **details
    }
    logs = []
    if log_file.exists():
        try:
            logs = json.loads(log_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            logs = []
    logs.append(entry)
    log_file.write_text(json.dumps(logs, indent=2), encoding="utf-8")


def get_pending_tasks() -> list:
    """Get .md files in Needs_Action, excluding README and templates."""
    if not NEEDS_ACTION.exists():
        return []
    skip = {"README.md", "EMAIL_TEMPLATE.md", "PLAN_TEMPLATE.md"}
    return [f for f in NEEDS_ACTION.glob("*.md") if f.name not in skip]


def trigger_claude():
    logger.info("Triggering Claude Code to process Needs_Action...")
    log_event("claude_triggered", {"reason": "pending tasks found"})
    try:
        result = subprocess.run(
            ["claude", "--cwd", str(VAULT_PATH.resolve()), "--print", CLAUDE_PROMPT],
            capture_output=True, text=True, timeout=300
        )
        logger.info(f"Claude completed. Exit code: {result.returncode}")
        if result.stdout:
            logger.info(f"Output (first 500 chars): {result.stdout[:500]}")
        if result.stderr:
            logger.warning(f"Stderr: {result.stderr[:200]}")
        log_event("claude_completed", {
            "exit_code": result.returncode,
            "result": "success" if result.returncode == 0 else "error"
        })
    except subprocess.TimeoutExpired:
        logger.error("Claude timed out after 5 minutes")
        log_event("claude_timeout", {"result": "error"})
    except FileNotFoundError:
        logger.error("claude command not found — is Claude Code installed?")
        log_event("claude_not_found", {"result": "error"})


def main():
    logger.info(f"Orchestrator started. Watching: {NEEDS_ACTION.resolve()}")
    NEEDS_ACTION.mkdir(exist_ok=True)
    LOGS_DIR.mkdir(exist_ok=True)

    while True:
        pending = get_pending_tasks()
        if pending:
            logger.info(f"Found {len(pending)} pending items: {[f.name for f in pending]}")
            trigger_claude()
        else:
            logger.debug("No pending items")
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
