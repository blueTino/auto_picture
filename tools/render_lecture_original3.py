"""Render the first three slides with their complete, already synthesized narration."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import threading
from app.core.media import render, concat, probe, run, executable
from app.core.storage import DEFAULTS, save_json

root = Path(__file__).resolve().parents[1]
work = root / 'test_lecture_01'
out = root / 'outputs'
segments = work / 'original3_segments'
segments.mkdir(parents=True, exist_ok=True)
out.mkdir(exist_ok=True)
prepared = json.loads((work / 'prepared.json').read_text(encoding='utf-8'))[:3]
if len(prepared) != 3 or [item['slide'] for item in prepared] != [1, 2, 3]:
    raise ValueError('Expected prepared original narration for slides 1 through 3')
cancel = threading.Event()
paths = []
timing = []
position = 0.0
for item in prepared:
    number = item['slide']
    audio = Path(item['audio'])
    duration = probe(audio, cancel)
    segment = segments / f'{number:02d}.mp4'
    render(Path(item['image']), audio, segment, duration, DEFAULTS, cancel)
    actual = probe(segment, cancel, True)
    if abs(actual - (duration + DEFAULTS['gap'])) > .25:
        raise ValueError(f'Slide {number}: unexpected duration')
    timing.append(dict(slide=number, start=position, duration=actual, narration_duration=duration))
    position += actual
    paths.append(segment)
    print(f'Rendered original slide {number}/3: {actual:.2f}s', flush=True)

script = out / '1강_앞3페이지_원문대본.txt'
script.write_text('\n\n'.join(f"[슬라이드 {item['slide']}]\n{item['text']}" for item in prepared), encoding='utf-8-sig')
output = out / '1강_앞3페이지_원문전체_테스트.mp4'
partial = output.with_suffix('.partial.mp4')
concat(paths, partial, cancel)
duration = probe(partial, cancel, True)
if abs(duration - position) > .5:
    raise ValueError('Final video duration mismatch')
run([executable('ffmpeg'), '-v', 'error', '-i', partial, '-f', 'null', '-'], cancel)
partial.replace(output)
save_json(out / '1강_앞3페이지_원문전체_검증결과.json', dict(duration=duration, slides=timing, settings=DEFAULTS, full_decode='passed', script=str(script)))
print(f'Completed and full decode passed: {output} ({duration:.3f}s)', flush=True)
