import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
import threading
from app.core.audio_processor import shorten_pauses
from app.core.media import render,concat,probe,run,executable
from app.core.storage import DEFAULTS,save_json

root=Path(__file__).resolve().parents[1]
work=root/'test_lecture_01'
rows=json.loads((work/'prepared.json').read_text(encoding='utf-8'))[:3]
cancel=threading.Event()
folder=work/'short_pause_segments'
folder.mkdir(exist_ok=True)
prepared=[]
for row in rows:
    audio,duration=shorten_pauses(Path(row['audio']),work/'cache'/'short_pauses',cancel,.35)
    prepared.append((row,audio,duration))
    print(f"Slide {row['slide']} narration: {row['duration']:.2f}s -> {duration:.2f}s",flush=True)
paths=[]
for row,audio,duration in prepared:
    target=folder/f"{row['slide']:02d}.mp4"
    render(Path(row['image']),audio,target,duration,DEFAULTS,cancel)
    probe(target,cancel,True)
    paths.append(target)
    print(f"Rendered {row['slide']}/3",flush=True)
output=root/'outputs'/'1강_앞3페이지_문장쉼축소.mp4'
concat(paths,output,cancel)
actual=probe(output,cancel,True)
run([executable('ffmpeg'),'-v','error','-i',output,'-f','null','-'],cancel)
save_json(output.with_suffix('.json'),dict(duration=actual,keep_pause=.35,threshold=-45,minimum_pause=.8,rate=-8,gap=.2,full_decode='passed',slides=[dict(slide=row['slide'],before=row['duration'],after=duration) for row,audio,duration in prepared]))
print(f'Completed: {output} ({actual:.3f}s), full decode passed',flush=True)
