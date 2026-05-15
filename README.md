# Úřední deska MÚ Bor – Codex Agent

Demonstrační projekt ukazuje použití Codex agenta pro automatizované sledování úřední desky Městského úřadu Bor.

## Co projekt dělá

Agent umí:
- načíst seznam dokumentů z úřední desky MÚ Bor
- stáhnout detail dokumentu (název, datum vyvěšení/sejmutí, text, přílohy)
- ukládat data do složky data/ pro offline práci
- generovat reporty ve formátu Markdown
- prohledávat uložené dokumenty podle tématu

## Aktuální stav implementace

- výchozí limit stahování je 5 nejnovějších nových dokumentů
- skript přeskočí dokumenty, které už byly dříve stažené (deduplikace přes JSON index)
- přílohy se stahují pouze na explicitní požadavek přepínačem --with-attachments
- denní JSON index se slučuje s existujícím souborem místo přepsání

## Struktura projektu
```
.
├── .gitignore
├── AGENTS.md
├── GOAL.md
├── README.md
├── .codex/
│   ├── config.toml
│   ├── hooks.json
│   ├── hooks/
│   │   ├── pre_tool_use.py
│   │   ├── post_tool_use.py
│   │   └── session_start.py
│   └── agents/
│       ├── scraper.toml
│       └── reporter.toml
├── .agents/
│   └── skills/
│       └── uredni-deska/
│           ├── SKILL.md
│           └── scripts/
│               └── fetch_uredni_deska.py
├── scripts/
│   └── windows/
│       ├── 01_fetch_data.bat
│       ├── 02_report_active.bat
│       ├── 03_search_stavebni.bat
│       ├── 04_custom_request.bat
│       └── run_fetch_with_uv.bat
├── data/
│   ├── documents/
│   ├── attachments/
│   ├── logs/
│   ├── reports/
│   ├── index.md
│   └── uredni_deska_YYYY-MM-DD.json
└── docs/
    └── USAGE.md
```

## Rychlý start

### Předpoklady

- Codex CLI
- uv
- Python 3.10+

### Stažení dat přes Python skript

Jednorázově bez instalace balíčků do projektu:

uv run --with requests --with beautifulsoup4 python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py --max 5

Stažení včetně příloh:

uv run --with requests --with beautifulsoup4 python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py --max 5 --with-attachments

### Spuštění přes Codex CLI

cd /cesta/k/uredni-deska
codex "Stáhni aktuální dokumenty z úřední desky a ulož je do data/."
codex "Vygeneruj report všech aktivních dokumentů z data/ a ulož ho jako data/reports/aktivni_dnes.md"
codex "Najdi v data/ všechny dokumenty týkající se stavebního řízení a vytvoř přehled"

Poznámka k modelu:
- v config.toml je záměrně automatický výběr modelu, aby nedocházelo k chybám s nepodporovaným modelem pro daný účet

### Rychlé použití na Windows (.bat)

scripts\windows\01_fetch_data.bat
scripts\windows\02_report_active.bat
scripts\windows\03_search_stavebni.bat
scripts\windows\run_fetch_with_uv.bat
scripts\windows\04_custom_request.bat

run_fetch_with_uv.bat používá výchozí limit 5 dokumentů.

## Bezpečnostní omezení

Projekt je nastaven tak, aby:
- psal pouze do workspace (sandbox mode)
- neprováděl mazání souborů přes zakázané příkazy (hook)
- přistupoval jen na mubor.cz a www.mubor.cz
- omezil paralelní agenty a hloubku orchestrace
- vyžadoval schválení příkazů (approval policy on-request)

## Koncepty Codex agenta použité v projektu

| Koncept | Použití |
|---------|---------|
| AGENTS.md | Kontextové instrukce pro agenta |
| .codex/config.toml | Sandbox, approval, limity agentů, permissions |
| Skills (SKILL.md) | Znovupoužitelný workflow pro scraping |
| Subagenti (.codex/agents/) | scraper a reporter |
| Hooks (hooks.json) | PreToolUse, PostToolUse, SessionStart |
| Network permissions | Omezení na doménu mubor.cz |

Podrobný návod je v docs/USAGE.md.
