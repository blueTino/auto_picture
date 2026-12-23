import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import re
import threading
from app.core.project_loader import slide_count
from app.core.script_parser import parse_script
from app.core.tts_engine import synthesize
from app.core.media import render, concat, probe, run, executable
from app.core.storage import DEFAULTS, save_json

root=Path(__file__).resolve().parents[1]
work=root/'test_lecture_01'
out=root/'outputs'
out.mkdir(exist_ok=True)
segments=work/'preview_segments'
segments.mkdir(exist_ok=True)
cancel=threading.Event()
scripts=parse_script(Path('D:/Users/download/1장 강의 파일.txt').read_text(encoding='utf-8-sig'),15)[:5]
excerpts=[]
for text in scripts:
    boundaries=[m.end() for m in re.finditer(r'[.!?](?:\s|$)',text)]
    end=min(boundaries,key=lambda n:abs(n-390))
    excerpts.append(text[:end].strip())
script_path=out/'1강_앞5페이지_테스트용_발췌대본.txt'
script_path.write_text('\n\n'.join(f'[슬라이드 {i}]\n{text}' for i,text in enumerate(excerpts,1)),encoding='utf-8-sig')
paths=[]
timing=[]
position=0
for i,text in enumerate(excerpts,1):
    audio,duration=synthesize(text,DEFAULTS,work/'cache'/'preview_audio',cancel)
    segment=segments/f'{i:02d}.mp4'
    render(work/'slides'/f'{i:04d}.png',audio,segment,duration,DEFAULTS,cancel)
    actual=probe(segment,cancel,True)
    timing.append(dict(slide=i,start=position,duration=actual,characters=len(text)))
    position+=actual
    paths.append(segment)
    print(f'Rendered slide {i}: {actual:.2f}s',flush=True)
output=out/'1강_앞5페이지_약5분_테스트.mp4'
concat(paths,output,cancel)
duration=probe(output,cancel,True)
run([executable('ffmpeg'),'-v','error','-i',output,'-f','null','-'],cancel)
save_json(out/'1강_테스트_검증결과.json',dict(duration=duration,slides=timing,source='D:/Users/download/1장 강의.pptx',script=str(script_path),full_decode='passed'))
print(f'Completed and full decode passed: {output} ({duration:.3f}s)',flush=True)
