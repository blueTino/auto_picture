import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


class Cancelled(Exception):
    pass


def check(cancel):
    if cancel.is_set():
        raise Cancelled('사용자가 취소했습니다.')


def executable(name: str) -> str:
    bundled = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[2])) / 'tools' / (name + '.exe')
    found = str(bundled) if bundled.exists() else shutil.which(name)
    if not found:
        raise RuntimeError(f'{name}를 찾을 수 없습니다. PATH 또는 프로그램 tools 폴더에 설치하세요.')
    return found


def run(args, cancel, timeout=3600, include_stderr=False):
    check(cancel)
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen([str(a) for a in args], stdout=out, stderr=err,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        import time
        start = time.monotonic()
        try:
            while proc.poll() is None:
                check(cancel)
                if time.monotonic()-start > timeout:
                    raise TimeoutError(f'실행 시간 초과: {args[0]}')
                cancel.wait(.15)
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        out.seek(0)
        err.seek(0)
        if proc.returncode:
            raise RuntimeError(err.read().decode('utf-8', errors='replace')[-6000:])
        result = out.read().decode('utf-8', errors='replace')
        return result + err.read().decode('utf-8', errors='replace') if include_stderr else result


def probe(path, cancel, video=False):
    data = json.loads(run([executable('ffprobe'), '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path], cancel, 60))
    types = {s['codec_type'] for s in data['streams']}
    duration = float(data['format']['duration'])
    if 'audio' not in types or (video and 'video' not in types) or not math.isfinite(duration) or duration <= 0:
        raise ValueError(f'손상된 미디어: {path}')
    return duration


def concat(paths, output, cancel):
    # Relative ASCII aliases avoid concat-demuxer quoting issues in arbitrary user paths.
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        root = Path(directory)
        for i, path in enumerate(paths):
            alias = root / f'{i:06d}{path.suffix}'
            try:
                os.link(path, alias)
            except OSError:
                shutil.copy2(path, alias)
        manifest = root / 'list.txt'
        manifest.write_text(''.join(f"file '{i:06d}{p.suffix}'\n" for i, p in enumerate(paths)), encoding='utf-8')
        run([executable('ffmpeg'), '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', manifest, '-c', 'copy', output], cancel)


def render(image, audio, output, duration, settings, cancel):
    total = duration + settings['gap']
    vf = 'scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1'
    if settings.get('fade'):
        fade = min(.25, total/3)
        vf += f',fade=t=in:st=0:d={fade},fade=t=out:st={total-fade}:d={fade}'
    run([executable('ffmpeg'), '-y', '-v', 'error', '-loop', '1', '-framerate', '30', '-i', image,
         '-i', audio, '-vf', vf, '-af', 'apad', '-t', f'{total:.6f}', '-c:v', 'libx264', '-tune', 'stillimage',
         '-preset', 'fast', '-crf', str(settings['crf']), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-ar', '48000',
         '-ac', '2', '-movflags', '+faststart', output], cancel)
