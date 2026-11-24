' FoundIt - start the server with no console window.
' This file is copied into the user's Startup folder, so it runs at every logon.
' It only launches supervise.py; that script syncs DNS, runs the server, and
' restarts it if it dies.
Option Explicit
Dim sh, base, py, script
Set sh = CreateObject("WScript.Shell")
base = "C:\Users\34389\Desktop\26 Fall Python\foundit"
py = base & "\.venv\Scripts\pythonw.exe"
script = base & "\supervise.py"
sh.CurrentDirectory = base
sh.Run """" & py & """ """ & script & """", 0, False
