"""Reuse the rendered still-slide streams, trimming only end-of-slide silence."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import threading
from app.core.media import executable, run, probe, concat
from app.core.storage import save_json

root = Path(__file__).resolve().parents[1]
work = root / 'test_lecture_01'
prepared = json.loads((work / 'prepared.json').read_text(encoding='utf-8'))[:3]
folder = work / 'gap02_segments'
folder.mkdir(exist_ok=True)
cancel = threading.Event()
paths = []
timing = []
for item in prepared:
    number = item['slide']
    source = work / 'original3_segments' / f'{number:02d}.mp4'
    target = folder / f'{number:02d}.mp4'
    expected = item['duration'] + .2
    run([executable('ffmpeg'), '-y', '-v', 'error', '-i', source,
         '-t', f'{expected:.6f}', '-map', '0:v:0', '-map', '0:a:0',
         '-c', 'copy', '-movflags', '+faststart', target], cancel)
    actual = probe(target, cancel, True)
    if abs(actual-expected) > .1:
        raise ValueError(f'Slide {number} duration mismatch')
    paths.append(target)
    timing.append(dict(slide=number, duration=actual, original_narration=item['duration']))
    print(f'Slide {number}: {actual:.3f}s', flush=True)
output = root / 'outputs' / '1강_앞3페이지_전환여백0.2초.mp4'
concat(paths, output, cancel)
duration = probe(output, cancel, True)
run([executable('ffmpeg'), '-v', 'error', '-i', output, '-f', 'null', '-'], cancel)
save_json(output.with_suffix('.json'), dict(duration=duration, gap=.2, rate=-8, pitch=-12,
    sentence_pauses='unchanged', slides=timing, full_decode='passed'))
print(f'Completed: {output} ({duration:.3f}s); full decode passed', flush=True)
