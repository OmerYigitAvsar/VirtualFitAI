@echo off
setlocal
cd /d "%~dp0.."
set PYTHONUTF8=1
echo Tailscale erisim kodu:
".venv\Scripts\python.exe" -m Backend.server --show-code
pause
