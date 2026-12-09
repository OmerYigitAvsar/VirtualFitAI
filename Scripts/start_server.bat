@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_server.ps1" -CpuBfloat16 %*
if errorlevel 1 pause
