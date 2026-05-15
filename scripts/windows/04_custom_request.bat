@echo off
setlocal
cd /d "%~dp0\..\.."

if "%~1"=="" (
  echo Pouziti:
  echo   scripts\windows\04_custom_request.bat "Tvuj request pro Codex"
  exit /b 1
)

echo [Codex] Spoustim vlastni request...
codex "%*"

endlocal
