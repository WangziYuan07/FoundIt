@echo off
setlocal
title FoundIt - allow phones on the LAN

net session >nul 2>&1
if errorlevel 1 (
  echo Requesting administrator rights...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

echo Opening TCP 8000 for inbound connections...
netsh advfirewall firewall delete rule name="FoundIt 8000" >nul 2>&1
netsh advfirewall firewall add rule name="FoundIt 8000" dir=in action=allow protocol=TCP localport=8000 profile=any >nul

if errorlevel 1 (
  echo.
  echo FAILED. Add it by hand:
  echo   netsh advfirewall firewall add rule name="FoundIt 8000" dir=in action=allow protocol=TCP localport=8000
) else (
  echo.
  echo Done. Phones on the same wifi can now reach port 8000.
  echo.
  echo Still nothing on the phone? The campus wifi probably blocks
  echo device-to-device traffic. Use a phone hotspot instead.
)

echo.
pause
