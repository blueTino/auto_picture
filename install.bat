@echo off
cd /d "%~dp0"
py -3.11 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo Installation completed. Start run.bat.
pause
exit /b 0
:fail
echo Installation failed. Install Python 3.11 and check your connection.
pause
exit /b 1
