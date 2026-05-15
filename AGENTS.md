# Úřední deska MÚ Bor – instrukce pro Codex agenta

## Účel projektu

Tento projekt slouží ke sledování a archivaci úřední desky Městského úřadu Bor dostupné na
https://www.mubor.cz/mestsky-urad/uredni-deska/

Agent stahuje dokumenty, ukládá je strukturovaně na disk a umožňuje offline prohledávání
a generování reportů.

## Workspace

Kořen projektu je aktuální složka (`.`). Veškerá práce probíhá výhradně zde.

```
data/              ← stažená data z úřední desky
data/documents/    ← detaily dokumentů jako .md soubory
data/attachments/  ← stažené přílohy (PDF a jiné soubory)
data/logs/         ← logy operací
```

## Přípustné operace

- Čtení a zápis souborů **výhradně ve workspace** (aktuální složce a podsložkách)
- HTTP GET požadavky na `www.mubor.cz` a `mubor.cz`
- Spouštění Python skriptů ze složky `.agents/skills/uredni-deska/scripts/`
- Vytváření a aktualizace `.md` souborů v `data/`

## Zakázané operace

- Mazání souborů (`rm`, `del`, `unlink` a podobné)
- Přístup na jiné webové stránky než `mubor.cz`
- Zápis mimo workspace
- Spouštění systémových příkazů nesouvisejících s projektem (git push, curl mimo mubor.cz, apod.)
- Smyčky bez limitu (vždy nastav maximální počet iterací)

## Formát ukládaných dat

### Seznam dokumentů (JSON)

Soubory `data/uredni_deska_YYYY-MM-DD.json` s tímto formátem:

```json
{
  "stazeno": "2026-05-15T10:30:00",
  "zdroj": "https://www.mubor.cz/mestsky-urad/uredni-deska/",
  "dokumenty": [
    {
      "id": "4631",
      "nazev": "Aukční vyhláška...",
      "url": "https://www.mubor.cz/...",
      "datum_vyvesenı": "2026-05-15",
      "datum_sejmuti": "2026-08-05",
      "slug": "aukcni-vyhlaska-4631"
    }
  ]
}
```

### Detail dokumentu (Markdown)

Soubory `data/documents/{slug}.md` v tomto formátu:

```markdown
# Název dokumentu

- **Vyvěšeno:** 2026-05-15
- **Sejmutí:** 2026-08-05
- **URL:** https://www.mubor.cz/...
- **Staženo:** 2026-05-15T10:30:00

## Obsah

[Přepis nebo shrnutí textu z detailní stránky]

## Shrnutí

[Stručné shrnutí: čeho se dokument týká, koho se týká, platnost, klíčová slova]

## Přílohy

- [název-souboru.pdf](https://www.mubor.cz/...)
```

## Workflow stahování

1. Načti hlavní stránku úřední desky: `https://www.mubor.cz/mestsky-urad/uredni-deska/`
2. Parsuj seznam dokumentů (název, URL, datum vyvěšení, datum sejmutí)
3. Pro každý dokument (max 50 najednou, s pauzou 1s mezi požadavky):
   - Načti detail stránky
   - Extrahuj obsah a seznam příloh
   - Vytvoř shrnutí obsahu
   - Ulož jako `data/documents/{slug}.md`
4. Ulož souhrnný JSON do `data/uredni_deska_{datum}.json`
5. Aktualizuj `data/index.md` s přehledem všech stažených dokumentů

## Generování reportů

Reporty ukládej do `data/reports/`. Pojmenuj je popisně dle obsahu, např.:
- `report_aktivni_2026-05-15.md` – aktuálně aktivní dokumenty
- `report_stavebni_rizeni.md` – dokumenty týkající se stavebního řízení
- `report_aukcni_vyhlasky.md` – aukční vyhlášky

## Limity a hospodárnost

- Maximálně **50 dokumentů** na jedno spuštění stahování
- Pauza **minimálně 1 sekunda** mezi HTTP požadavky
- Stahování příloh (PDF) pouze na **explicitní výzvu** uživatele
- Subagenty: max 3 paralelní, hloubka max 1

## Použití skillu

Pro stahování dat použij skill `$uredni-deska`. Tento skill obsahuje:
- instrukce pro parsování stránek MÚ Bor
- Python skript `fetch_uredni_deska.py` pro automatické stahování

## Použití subagentů

Pro komplexní úkoly spouštěj specializované agenty:
- `scraper` – stahování a parsování dat z webu
- `reporter` – analýza dat a generování reportů

Příklad:
> „Použij scraper agenta pro stažení nových dokumentů a poté reporter agenta pro
> vygenerování přehledu dokumentů platných v červnu 2026."
