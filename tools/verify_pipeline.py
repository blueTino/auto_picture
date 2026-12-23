"""Real PowerPoint -> edge-tts -> FFmpeg smoke test using the bundled example."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import threading
from app.core.project_loader import discover
from app.core.batch_processor import process
from app.core.storage import DEFAULTS
from app.core.media import probe, run, executable

root=Path(__file__).resolve().parents[1]
cancel=threading.Event()
events=[]


def report(*event):
    events.append(event)
    print(*event,flush=True)


process(discover(root/'examples'),root/'examples',root/'qa'/'실제 영상 출력',DEFAULTS,cancel,report)
output=root/'qa'/'실제 영상 출력'/'lecture_01.mp4'
if not events or not events[-1][1].startswith('완료'):
    raise RuntimeError('Pipeline did not finish successfully')
print('Verified duration:',probe(output,cancel,True),flush=True)
run([executable('ffmpeg'),'-v','error','-i',output,'-f','null','-'],cancel)
print('Full video/audio decode passed:',output,flush=True)
