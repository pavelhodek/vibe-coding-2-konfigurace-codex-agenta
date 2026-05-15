@echo off
setlocal
cd /d "%~dp0\..\.."

echo [Codex] Hledam dokumenty pro stavebni rizeni
codex "Najdi v data/ dokumenty tykajici se stavebniho rizeni a vytvor report data/reports/stavebni_rizeni.md"

endlocal
