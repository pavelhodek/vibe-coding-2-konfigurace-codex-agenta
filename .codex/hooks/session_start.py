#!/usr/bin/env python3
"""
session_start.py
----------------
SessionStart hook – inicializační kontext pro nové sezení.

Vrátí stručný přehled stavu workspace (počet dokumentů, datum posledního stažení)
jako additionalContext, který Codex dostane do systémového kontextu.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def get_workspace_status() -> str:
    """Sestaví stručný přehled stavu dat v workspace."""
    data_dir = Path("data")
    lines = []

    # Počet uložených dokumentů
    docs_dir = data_dir / "documents"
    if docs_dir.exists():
        count = len(list(docs_dir.glob("*.md")))
        lines.append(f"Uloženo dokumentů: {count}")

    # Datum posledního stažení
    json_files = sorted(data_dir.glob("uredni_deska_*.json"), reverse=True) if data_dir.exists() else []
    if json_files:
        latest = json_files[0].stem.replace("uredni_deska_", "")
        lines.append(f"Poslední stažení: {latest}")
    else:
        lines.append("Data zatím nebyla stažena. Použij skill $uredni-deska nebo spusť scraper agenta.")

    # Upozornění na blížící se sejmutí
    soon_count = 0
    today = datetime.now().date()
    if docs_dir.exists():
        for md in docs_dir.glob("*.md"):
            text = md.read_text(encoding="utf-8", errors="ignore")
            import re
            match = re.search(r"\|\s*Sejmutí\s*\|\s*(\d{4}-\d{2}-\d{2})", text)
            if match:
                try:
                    sejmuti = datetime.strptime(match.group(1), "%Y-%m-%d").date()
                    delta = (sejmuti - today).days
                    if 0 <= delta <= 7:
                        soon_count += 1
                except ValueError:
                    pass
    if soon_count:
        lines.append(f"⚠ Dokumenty se sejmutím do 7 dní: {soon_count}")

    return "\n".join(lines) if lines else "Workspace je prázdný."


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        payload = {}

    source = payload.get("source", "startup")
    if source not in ("startup", "resume"):
        sys.exit(0)

    status = get_workspace_status()

    result = {
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": (
                f"=== Stav workspace úřední desky ===\n{status}\n"
                "=== Dostupné příkazy ===\n"
                "- $uredni-deska  (skill pro stahování)\n"
                "- Subagenti: scraper (stahování), reporter (reporty)\n"
            ),
        }
    }
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
