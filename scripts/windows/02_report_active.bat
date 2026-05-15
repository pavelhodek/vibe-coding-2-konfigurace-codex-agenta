@echo off
setlocal
cd /d "%~dp0\..\.."

echo [Codex] Generuji report aktivnich dokumentu
codex "Vygeneruj report vsech aktivnich dokumentu z data/ a uloz ho jako data/reports/aktivni_dnes.md"

endlocal
