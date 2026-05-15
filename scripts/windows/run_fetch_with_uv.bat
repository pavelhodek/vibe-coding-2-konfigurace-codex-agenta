@echo off
setlocal
cd /d "%~dp0\..\.."

echo [uv] Spoustim scraper primo pres uv (bez pip install)
uv run --with requests --with beautifulsoup4 python .agents/skills/uredni-deska/scripts/fetch_uredni_deska.py --max 5

endlocal
