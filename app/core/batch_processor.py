import logging
import math
from pathlib import Path
import shutil
from .media import check, probe, render, concat, executable, Cancelled
from .ppt_converter import convert
from .project_loader import slide_count
from .script_parser import parse_script
from .storage import key, file_hash, load_json, save_json
from .tts_engine import synthesize


def process(lectures, project, output, settings, cancel, report):
    output.mkdir(parents=True, exist_ok=True)
    cache = project / 'cache'
    cache.mkdir(exist_ok=True)
    state_path = cache / 'state.json'
    state = load_json(state_path, {})
    executable('ffmpeg')
    executable('ffprobe')
    for index, lecture in enumerate(lectures):
        def update(stage, fraction=0):
            report(lecture.name, stage, int(100*(index+fraction)/len(lectures)))
        try:
            check(cancel)
            update('입력 검증')
            count = slide_count(lecture.ppt)
            scripts = parse_script(lecture.script.read_text(encoding='utf-8-sig'), count)
            fingerprint = key('pipeline-v1', file_hash(lecture.ppt), scripts, settings)
            target = output / (lecture.name + '.mp4')
            previous = state.get(lecture.name, {})
            if previous.get('key') == fingerprint and previous.get('output') == str(target.resolve()) and target.exists():
                try:
                    duration = probe(target, cancel, True)
                    if abs(duration-previous['duration']) < .5 and file_hash(target) == previous['sha256']:
                        update('완료 (기존 결과 재사용)', 1)
                        continue
                except Cancelled:
                    raise
                except Exception:
                    pass
            if shutil.disk_usage(output).free < 512*1024*1024:
                raise RuntimeError('출력 디스크 여유 공간이 512MB 미만입니다.')
            state[lecture.name] = dict(status='진행 중', key=fingerprint)
            save_json(state_path, state)
            update('PPT 변환 중', .05)
            images = convert(lecture.ppt, cache/'slides'/key(file_hash(lecture.ppt), settings['backend']), count, settings['backend'], cancel)
            segments = []
            expected = 0
            for i, (image, script) in enumerate(zip(images, scripts)):
                check(cancel)
                update(f'TTS 생성 중 {i+1}/{count}', .1+.8*i/count)
                audio, duration = synthesize(script, settings, cache/'audio', cancel)
                expected += math.ceil((duration+settings['gap'])*30)/30
                segment_dir = cache/'segments'
                segment_dir.mkdir(exist_ok=True)
                segment = segment_dir / (key('segment-v1', file_hash(image), file_hash(audio), settings['gap'], settings['crf'], settings['fade'])+'.mp4')
                valid = False
                if segment.exists():
                    try:
                        valid = abs(probe(segment, cancel, True)-(duration+settings['gap'])) < .25
                    except Cancelled:
                        raise
                    except Exception:
                        pass
                if not valid:
                    update(f'영상 렌더링 중 {i+1}/{count}', .1+.8*i/count)
                    partial = segment.with_suffix('.partial.mp4')
                    render(image, audio, partial, duration, settings, cancel)
                    probe(partial, cancel, True)
                    partial.replace(segment)
                segments.append(segment)
            update('전체 영상 연결 및 검증', .93)
            partial = output / (lecture.name+'.partial.mp4')
            concat(segments, partial, cancel)
            actual = probe(partial, cancel, True)
            if abs(actual-expected) > max(1, count*.08):
                raise ValueError(f'최종 길이 불일치: 예상 {expected:.2f}초 / 실제 {actual:.2f}초')
            check(cancel)
            partial.replace(target)
            state[lecture.name] = dict(status='완료', key=fingerprint, output=str(target.resolve()), duration=actual, sha256=file_hash(target))
            save_json(state_path, state)
            update(f'완료 · {actual/60:.1f}분 · 대본 {sum(map(len, scripts)):,}자', 1)
        except Cancelled:
            state[lecture.name] = dict(status='취소')
            save_json(state_path, state)
            update('취소')
            raise
        except Exception as exc:
            logging.exception('강의 실패: %s', lecture.name)
            state[lecture.name] = dict(status='오류', error=str(exc))
            save_json(state_path, state)
            update('오류: '+str(exc), 1)
            if not settings['continue_errors']:
                raise
