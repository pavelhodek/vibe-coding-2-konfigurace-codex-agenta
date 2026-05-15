# Data – úřední deska MÚ Bor

Tato složka slouží jako úložiště dat stažených agentem.

## Struktura

```
data/
├── index.md                    ← přehledový index (generován agentem)
├── uredni_deska_YYYY-MM-DD.json ← JSON přehled dokumentů
├── documents/                  ← detaily dokumentů (Markdown)
│   └── {slug}.md
├── attachments/                ← stažené přílohy (PDF, na výzvu)
├── reports/                    ← generované reporty
│   └── {nazev}.md
└── logs/                       ← logy operací
    └── operations.log
```

Obsah je generován Codex agentem. Nesmazávej ručně soubory z `documents/` – agent si udržuje vlastní index.
