import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
import threading
from app.core.project_loader import slide_count
from app.core.script_parser import parse_script
from app.core.ppt_converter import convert
from app.core.tts_engine import synthesize
from app.core.storage import DEFAULTS, save_json

root=Path(__file__).resolve().parents[1]
work=root/'test_lecture_01'
work.mkdir(exist_ok=True)
source=Path('D:/Users/download/1장 강의.pptx')
scripts=parse_script(Path('D:/Users/download/1장 강의 파일.txt').read_text(encoding='utf-8-sig'),slide_count(source))[:5]
cancel=threading.Event()
images=convert(source,work/'slides',5,'PowerPoint',cancel)
print('Exported 5 slides',flush=True)
result=[]
for i,text in enumerate(scripts,1):
    audio,duration=synthesize(text,DEFAULTS,work/'cache'/'audio',cancel)
    result.append(dict(slide=i,text=text,image=str(images[i-1]),audio=str(audio),duration=duration))
    save_json(work/'prepared.json',result)
    print(f'Slide {i}: {duration:.2f}s',flush=True)
print('Total seconds:',sum(x['duration']+.5 for x in result),flush=True)
