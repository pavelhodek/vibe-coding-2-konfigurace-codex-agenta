@echo off
setlocal
cd /d "%~dp0\..\.."

echo [Codex] Stahuji aktualni dokumenty do data/
codex "Stahni aktualni dokumenty z uredni desky a uloz je do data/."

endlocal
