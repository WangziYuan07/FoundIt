@echo off
rem Stop FoundIt for good: tell the supervisor not to restart, then kill the server.
cd /d "%~dp0"
echo stop > stop.flag
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
echo FoundIt stopped. Run foundit-start.vbs (or log in again) to bring it back.
