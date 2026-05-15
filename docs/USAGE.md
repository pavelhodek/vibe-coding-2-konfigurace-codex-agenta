# Návod k použití – Úřední deska MÚ Bor

## Obsah

1. Instalace a příprava
2. Spuštění
3. Stahování dokumentů
4. Generování reportů
5. Vyhledávání v archivu
6. Subagenti a skill
7. Bezpečnost a omezení
8. Řešení problémů

## 1. Instalace a příprava

Předpoklady:
- Codex CLI
- uv
- Python 3.10+

Doporučený způsob spuštění bez trvalé instalace balíčků:

uv run --with requests --with beautifulsoup4 python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py --max 5

Při prvním použití projektu:

codex trust .

## 2. Spuštění

Interaktivně:

codex

Jednorázový příkaz:

codex exec "Stáhni aktuální dokumenty z úřední desky"

Poznámka k modelu:
- v .codex/config.toml je automatický výběr modelu
- je to záměr, aby konfigurace fungovala i na účtech, které nepodporují některé konkrétní modely

## 3. Stahování dokumentů

### Metoda A: Python skript (doporučeno)

Výchozí chování:
- stahuje maximálně 5 nejnovějších nových dokumentů
- dělá deduplikaci podle existujícího denního indexu
- přílohy nestahuje bez explicitního přepínače

Příkazy:

uv run --with requests --with beautifulsoup4 python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py --max 5
uv run --with requests --with beautifulsoup4 python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py --max 5 --with-attachments

Výstup:
- data/uredni_deska_YYYY-MM-DD.json
- data/documents/*.md
- data/index.md
- data/attachments/* (jen při --with-attachments)

### Metoda B: Skill

$uredni-deska Stáhni aktuální dokumenty a ulož je do data/

### Metoda C: Scraper subagent

Použij scraper agenta pro stažení nových dokumentů z úřední desky MÚ Bor.

## 4. Generování reportů

Reporty ukládej do data/reports/.

Příklady promptů:

Vygeneruj report všech aktivních dokumentů a ulož ho jako data/reports/aktivni_dnes.md.

Najdi v data/documents/ dokumenty týkající se stavebního řízení a vytvoř report data/reports/stavebni_rizeni.md.

Najdi dokumenty se sejmutím do 14 dní a ulož report do data/reports/sejmuti_14_dni.md.

## 5. Vyhledávání v archivu

Příklady:

Prohledej data/documents/ a najdi dokumenty obsahující klíčové slovo "stavební". Vypiš název, datum vyvěšení a krátké shrnutí.

V datech v data/ najdi dokumenty vyvěšené v dubnu 2026 a vytvoř přehled.

## 6. Subagenti a skill

Scraper:
- stahování a parsování dokumentů

Reporter:
- analýza uložených dokumentů
- generování reportů

Příklad orchestrace:

Spusť scraper agenta pro stažení nových dokumentů a potom reporter agenta pro vytvoření reportu aktivních dokumentů.

## 7. Bezpečnost a omezení

Povoleno:
- HTTP GET na mubor.cz a www.mubor.cz
- zápis do workspace
- spuštění lokálních skriptů ve workspace

Zakázáno nebo omezeno:
- mazání souborů nebezpečnými příkazy (hook blokuje)
- síť mimo povolené domény
- zápis mimo workspace
- více než 3 paralelní subagenti
- hloubka subagentů větší než 1

Hospodárné limity:
- default stahování: 5 dokumentů
- minimální pauza mezi HTTP požadavky: 1.2 s
- timeout HTTP požadavku: 15 s
- přílohy jen na explicitní požadavek (--with-attachments)

## 8. Řešení problémů

### Nepodporovaný model

Příznak:
- chyba o nepodporovaném modelu pro ChatGPT účet

Řešení:
- nepřipínat model v .codex/config.toml
- ponechat automatický výběr modelu

### Hooks čekají na schválení

Příznak:
- upozornění, že je potřeba review hooků

Řešení:
- otevři Codex hooks panel
- zkontroluj a schval hooks

### Stahování selhává

1. Ověř přístup na www.mubor.cz
2. Spusť skript přímo přes uv
3. Zkontroluj data/logs/operations.log

### Windows rychlé spuštění

scripts\windows\01_fetch_data.bat
scripts\windows\02_report_active.bat
scripts\windows\03_search_stavebni.bat
scripts\windows\run_fetch_with_uv.bat
scripts\windows\04_custom_request.bat
