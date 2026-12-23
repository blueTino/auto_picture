import asyncio
from pathlib import Path
from .media import check, probe, concat, Cancelled
from .script_parser import split_text
from .storage import key


async def _save(text, settings, target, cancel):
    import edge_tts
    task = asyncio.create_task(edge_tts.Communicate(text, settings['voice'], rate=f"{settings['rate']:+d}%",
                                                 pitch=f"{settings['pitch']:+d}Hz").save(str(target)))
    try:
        for _ in range(1200):
            check(cancel)
            done, _ = await asyncio.wait([task], timeout=.1)
            if done:
                await task
                return
        raise TimeoutError('TTS 요청 시간 초과')
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


def synthesize(text, settings, folder: Path, cancel):
    audio, duration = _synthesize_raw(text, settings, folder, cancel)
    keep = settings.get('pause_limit', .35)
    if keep > 0:
        from .audio_processor import shorten_pauses
        return shorten_pauses(audio, folder / 'short_pauses', cancel, keep)
    return audio, duration


def _synthesize_raw(text, settings, folder: Path, cancel):
    folder.mkdir(parents=True, exist_ok=True)
    identifier = key('tts-v1', text, settings['voice'], settings['rate'], settings['pitch'])
    output = folder / f'{identifier}.mp3'
    if output.exists():
        try:
            return output, probe(output, cancel)
        except Cancelled:
            raise
        except Exception:
            output.unlink()
    chunks = []
    for chunk in split_text(text):
        if not chunk.strip():
            continue
        target = folder / (key(chunk, settings['voice'], settings['rate'], settings['pitch']) + '.mp3')
        try:
            probe(target, cancel)
        except Cancelled:
            raise
        except Exception:
            for attempt in range(3):
                check(cancel)
                temp = target.with_suffix('.partial.mp3')
                try:
                    asyncio.run(_save(chunk, settings, temp, cancel))
                    probe(temp, cancel)
                    temp.replace(target)
                    break
                except Cancelled:
                    raise
                except Exception:
                    temp.unlink(missing_ok=True)
                    if attempt == 2:
                        raise
                    cancel.wait(2 ** attempt)
        chunks.append(target)
    temp = output.with_suffix('.partial.mp3')
    concat(chunks, temp, cancel)
    duration = probe(temp, cancel)
    temp.replace(output)
    return output, duration
