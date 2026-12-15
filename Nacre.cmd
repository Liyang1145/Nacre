@echo off
cd /d "%~dp0"
set "PYTHONUTF8=1"
".venv\Scripts\python.exe" -m tools.browser
if errorlevel 1 pause

