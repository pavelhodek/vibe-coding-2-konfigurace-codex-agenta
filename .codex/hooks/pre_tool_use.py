#!/usr/bin/env python3
"""
pre_tool_use.py
---------------
PreToolUse hook – bezpečnostní filtr příkazů.

Blokuje nebezpečné operace:
- mazání souborů (rm, del, unlink, rmdir)
- zápis mimo workspace
- přístup na nedovolené domény přes curl/wget/requests
- jiné destruktivní příkazy

Vstup: JSON na stdin (viz Codex hooks schéma)
Výstup: JSON na stdout (deny = blokování, allow = pokračování)
"""

import json
import re
import sys

# ---------------------------------------------------------------------------
# Konfigurace
# ---------------------------------------------------------------------------
BLOCKED_PATTERNS = [
    # Mazání souborů
    (r"\brm\s+(-[rf]+\s+)?", "Mazání souborů je zakázáno (rm)"),
    (r"\bdel\s+", "Mazání souborů je zakázáno (del)"),
    (r"\bunlink\b", "Mazání souborů je zakázáno (unlink)"),
    (r"\brmdir\b", "Mazání složek je zakázáno (rmdir)"),
    (r"\brd\s+/s\b", "Mazání složek je zakázáno (rd /s)"),
    # Formátování a destruktivní operace
    (r"\bformat\b", "Formátování je zakázáno"),
    (r"\bmkfs\b", "Formátování je zakázáno"),
    # Curl/wget na nedovolené domény
    (r"\b(curl|wget)\s+.*https?://(?!([a-z.]*\.)?mubor\.cz)", "HTTP přístup jen na mubor.cz"),
    # Zápis mimo workspace přes přesměrování do absolutní cesty
    (r">\s*/(?!(tmp|dev/null))", "Zápis mimo workspace je zakázán"),
]

ALLOWED_DOMAINS = {"mubor.cz", "www.mubor.cz"}


def check_command(command: str) -> tuple[bool, str]:
    """
    Vrátí (allowed, reason).
    allowed=False znamená blokování.
    """
    if not command:
        return True, ""

    for pattern, reason in BLOCKED_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            return False, reason

    return True, ""


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        # Prázdný nebo neplatný vstup – propustit
        sys.exit(0)

    tool_name = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {})

    if tool_name != "Bash":
        # Hook je pouze pro Bash příkazy
        sys.exit(0)

    command = tool_input.get("command", "") if isinstance(tool_input, dict) else str(tool_input)
    allowed, reason = check_command(command)

    if not allowed:
        result = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": f"[Bezpečnostní hook] {reason}. Příkaz: {command[:100]}",
            }
        }
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(0)

    # Příkaz je v pořádku
    sys.exit(0)


if __name__ == "__main__":
    main()
