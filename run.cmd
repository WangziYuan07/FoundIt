@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo No .venv found. Create it first:
  echo   python -m venv .venv
  echo   .venv\Scripts\python.exe -m pip install -r requirements.txt
  pause
  exit /b 1
)
if not exist "foundit.db" (
  echo Seeding demo data...
  ".venv\Scripts\python.exe" seed.py
)
echo Syncing the duckdns record to this machine...
".venv\Scripts\python.exe" sync_dns.py
echo.
".venv\Scripts\python.exe" app.py --lan
pause
