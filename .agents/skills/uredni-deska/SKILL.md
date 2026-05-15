---
name: uredni-deska
description: >
  Načti, parsuj a archivuj dokumenty z úřední desky Městského úřadu Bor
  (https://www.mubor.cz/mestsky-urad/uredni-deska/). Použij tento skill
  kdykoli uživatel chce stáhnout dokumenty z úřední desky, aktualizovat data,
  prohledat archiv nebo generovat report. Nepoužívej pro jiné webové stránky.
---

# Skill: Úřední deska MÚ Bor

## Kdy použít tento skill

- Stažení aktuálního obsahu úřední desky
- Aktualizace archivu dokumentů v `data/`
- Zobrazení nebo prohledání uložených dokumentů
- Generování reportů ze stažených dat

## Příprava

Ujisti se, že existují složky:

```
data/
data/documents/
data/attachments/
data/logs/
data/reports/
```

Pokud neexistují, vytvoř je.

Zkontroluj, zda jsou dostupné Python balíčky `requests` a `beautifulsoup4`.
Pokud ne, informuj uživatele a pokračuj alternativní metodou (web search).

## Postup A: Stahování pomocí Python skriptu

Spusť skript:

```bash
python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py
```

Skript automaticky:
1. Stáhne seznam dokumentů z hlavní stránky
2. Pro každý dokument stáhne detail
3. Uloží `data/uredni_deska_DATUM.json` a soubory `data/documents/*.md`

## Postup B: Manuální stahování (fallback bez Pythonu)

1. Načti stránku `https://www.mubor.cz/mestsky-urad/uredni-deska/` pomocí web_search nebo prohlížeče
2. Extrahuj ze stránky seznam položek ve formátu:
   - název (text odkazu)
   - URL detailu
   - datum vyvěšení (text „Vyvěšeno: DD. M. YYYY")
   - datum sejmutí (text „Datum sejmutí: DD. M. YYYY")
3. Pro každý dokument (max 20 na jedno spuštění):
   - Načti detail stránky
   - Extrahuj popis, obsah a seznam odkazů na přílohy (PDF)
   - Ulož jako `data/documents/{slug}.md`
4. Ulož JSON přehled do `data/uredni_deska_{DATUM}.json`

## Formát dokumentu (data/documents/{slug}.md)

```markdown
# {Název dokumentu}

| Pole | Hodnota |
|------|---------|
| Vyvěšeno | YYYY-MM-DD |
| Sejmutí | YYYY-MM-DD |
| URL | https://www.mubor.cz/... |
| Staženo | YYYY-MM-DDTHH:MM:SS |

## Obsah

{Text z detailní stránky dokumentu}

## Shrnutí

{2–5 vět: čeho se dokument týká, koho se týká, klíčová fakta, platnost}

**Klíčová slova:** {slovo1}, {slovo2}, ...

## Přílohy

- [{název_souboru.pdf}]({URL přílohy})
```

## Formát JSON indexu (data/uredni_deska_DATUM.json)

```json
{
  "stazeno": "ISO-8601 datetime",
  "zdroj": "https://www.mubor.cz/mestsky-urad/uredni-deska/",
  "pocet": 42,
  "dokumenty": [
    {
      "id": "4631",
      "slug": "aukcni-vyhlaska-4631",
      "nazev": "Aukční vyhláška...",
      "url": "https://www.mubor.cz/...",
      "datum_vyvesenı": "YYYY-MM-DD",
      "datum_sejmuti": "YYYY-MM-DD",
      "soubor": "data/documents/aukcni-vyhlaska-4631.md"
    }
  ]
}
```

## Aktualizace indexu

Po každém stahování aktualizuj nebo vytvoř `data/index.md`:

```markdown
# Index úřední desky MÚ Bor

Naposledy aktualizováno: DATUM

## Aktivní dokumenty ({počet})

| Název | Vyvěšeno | Sejmutí | Soubor |
|-------|----------|---------|--------|
| ... | ... | ... | ... |
```

## Bezpečnostní pravidla

- Nikdy nemaž existující soubory
- Pauza minimálně 1 sekundu mezi HTTP požadavky
- Maximálně 50 dokumentů na jedno spuštění
- Přílohy (PDF) stahuj pouze na výslovnou žádost uživatele
- Nepřistupuj na jiné domény než mubor.cz
