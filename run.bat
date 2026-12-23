@echo off
cd /d "%~dp0"
if exist .venv-release\Scripts\python.exe (
  .venv-release\Scripts\python.exe main.py
  if errorlevel 1 pause
  exit /b
)
if not exist .venv\Scripts\python.exe (
  echo Run install.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe main.py
if errorlevel 1 pause
