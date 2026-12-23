"""Smoke-test the frozen EXE with a clean search path and offscreen Qt."""
from pathlib import Path
import os
import json
import subprocess

root=Path(__file__).resolve().parents[1]
folder=root/'qa'/'배포 실행 검사'
folder.mkdir(parents=True,exist_ok=True)
report=folder/'frozen-smoke.json'
report.unlink(missing_ok=True)
env=dict(os.environ)
for name in list(env):
    if name.startswith(('PYTHON','QT_','QML')):
        env.pop(name)
env['PATH']=str(Path(os.environ['SystemRoot'])/'System32')
env['QT_QPA_PLATFORM']='offscreen'
startup=subprocess.STARTUPINFO()
startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow=0
result=subprocess.run([str(root/'dist'/'AILectureVideoMaker'/'AILectureVideoMaker.exe'),'--self-test',str(report)],
    cwd=folder,env=env,startupinfo=startup,capture_output=True,timeout=45)
if result.returncode or not report.exists():
    raise RuntimeError(f'Frozen smoke failed: {result.returncode}, {result.stderr!r}')
data=json.loads(report.read_text(encoding='utf-8'))
assert data['window_created'] and data['exit_code']==0,data
print(data)
