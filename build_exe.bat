@echo off
cd /d "%~dp0"
set "BUILD_PYTHON=.venv\Scripts\python.exe"
if exist .venv-release\Scripts\python.exe set "BUILD_PYTHON=.venv-release\Scripts\python.exe"
if not exist .venv\Scripts\python.exe goto fail
set "MEDIA_ARGS="
if exist tools\ffmpeg.exe if exist tools\ffprobe.exe set "MEDIA_ARGS=--add-binary tools\ffmpeg.exe;tools --add-binary tools\ffprobe.exe;tools"
%BUILD_PYTHON% -m PyInstaller --noconfirm --clean --windowed --onedir --name AILectureVideoMaker --collect-all edge_tts --hidden-import win32com.client --hidden-import pythoncom %MEDIA_ARGS% main.py
if errorlevel 1 goto fail
%BUILD_PYTHON% tools\prepare_release.py
if errorlevel 1 goto fail
%BUILD_PYTHON% tools\verify_frozen.py
if errorlevel 1 goto fail
echo Build completed. Test dist\AILectureVideoMaker\AILectureVideoMaker.exe on Windows.
pause
exit /b 0
:fail
echo Build failed. Run install.bat first and review the error above.
pause
exit /b 1
