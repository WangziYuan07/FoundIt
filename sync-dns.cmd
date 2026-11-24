@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" sync_dns.py --force
echo.
pause
