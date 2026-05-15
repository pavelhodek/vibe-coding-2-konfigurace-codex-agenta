#!/usr/bin/env python3
"""
post_tool_use.py
----------------
PostToolUse hook – logování provedených operací.

Zapisuje stručný log do data/logs/operations.log.
Vstup: JSON na stdin (viz Codex hooks schéma)
Výstup: žádný (exit 0 = úspěch)
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path


LOG_FILE = Path("data/logs/operations.log")
MAX_LOG_BYTES = 1_000_000  # 1 MB – rotace logu


def ensure_log_dir() -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


def rotate_if_needed() -> None:
    """Pokud log přesáhne MAX_LOG_BYTES, přejmenuje na .bak a začne znovu."""
    if LOG_FILE.exists() and LOG_FILE.stat().st_size > MAX_LOG_BYTES:
        bak = LOG_FILE.with_suffix(".log.bak")
        LOG_FILE.rename(bak)


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        sys.exit(0)

    tool_name = payload.get("tool_name", "unknown")
    tool_input = payload.get("tool_input", {})
    session_id = payload.get("session_id", "")

    # Stručná reprezentace vstupu
    if isinstance(tool_input, dict):
        cmd_preview = tool_input.get("command", str(tool_input))[:120]
    else:
        cmd_preview = str(tool_input)[:120]

    timestamp = datetime.now().isoformat(timespec="seconds")
    log_line = f"{timestamp} | session={session_id[:8]} | tool={tool_name} | {cmd_preview}\n"

    try:
        ensure_log_dir()
        rotate_if_needed()
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_line)
    except OSError:
        # Log selhání nepřerušuje práci agenta
        pass

    sys.exit(0)


if __name__ == "__main__":
    main()
