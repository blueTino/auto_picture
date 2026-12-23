"""Shorten the middle of long silent intervals without changing speech tempo."""
import re
import wave
from pathlib import Path
from .media import executable, run, probe, check
from .storage import key, file_hash


def silence_cuts(log, sample_rate, frames, keep=.35, minimum=.8):
    starts = re.findall(r'silence_start:\s*([\d.]+)', log)
    ends = re.findall(r'silence_end:\s*([\d.]+)', log)
    cuts = []
    for start, end in zip(starts, ends):
        start, end = float(start), float(end)
        if end-start < max(minimum, keep):
            continue
        # Preserve both edges of the detected silence to protect word endings/onsets.
        left = max(0, round((start+keep/2)*sample_rate))
        right = min(frames, round((end-keep/2)*sample_rate))
        if right > left:
            cuts.append((left, right))
    return cuts


def shorten_pauses(source: Path, folder: Path, cancel, keep=.35):
    if keep <= 0:
        return source, probe(source, cancel)
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / (key('pause-v1', file_hash(source), keep, .8, -45)+'.wav')
    if output.exists():
        return output, probe(output, cancel)
    decoded = output.with_suffix('.decoded.wav')
    partial = output.with_suffix('.partial.wav')
    try:
        log = run([executable('ffmpeg'), '-y', '-hide_banner', '-nostats', '-i', source,
                   '-af', 'silencedetect=noise=-45dB:d=0.8', '-c:a', 'pcm_s16le', decoded], cancel,
                  include_stderr=True)
        with wave.open(str(decoded), 'rb') as audio:
            params = audio.getparams()
            pcm = audio.readframes(params.nframes)
        cuts = silence_cuts(log, params.framerate, params.nframes, keep)
        stride = params.nchannels * params.sampwidth
        with wave.open(str(partial), 'wb') as audio:
            audio.setparams(params)
            cursor = 0
            for left, right in cuts:
                check(cancel)
                audio.writeframes(pcm[cursor*stride:left*stride])
                cursor = right
            audio.writeframes(pcm[cursor*stride:])
        duration = probe(partial, cancel)
        partial.replace(output)
        return output, duration
    finally:
        decoded.unlink(missing_ok=True)
        partial.unlink(missing_ok=True)
