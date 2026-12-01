"""Rebuild the timeline around the re-synthesised segments.

Segments whose audio was re-recorded change length, so every downstream `from` frame shifts. This
script re-measures each segment's own WAV and walks the timeline from zero, keeping the display
text and the subtitle list produced by resynth_segment.py.
"""
import json
import math
import wave
from pathlib import Path

import av
import numpy as np

ROOT = Path(r'F:\AI\Videos\huahua-jensen-20261114')
FPS = 24
SR = 48000


def duration_frames(path):
    total = 0
    with av.open(str(path)) as container:
        for _ in container.decode(audio=0):
            pass
        total = container.duration / av.time_base if container.duration else 0
    frames = math.ceil(total * FPS)
    return frames


def frame_count(path):
    with wave.open(str(path), 'rb') as handle:
        return handle.getnframes() / handle.getframerate()


def main():
    timeline_path = ROOT / 'script' / 'timeline.json'
    timeline = json.loads(timeline_path.read_text(encoding='utf-8'))
    subs_path = ROOT / 'script' / 'subs-patch.json'
    patch = json.loads(subs_path.read_text(encoding='utf-8')) if subs_path.exists() else {}

    cursor = 0
    narration = []
    rebuilt = []
    for segment in timeline['segments']:
        wav = Path(segment['audio'])
        seconds = frame_count(wav)
        frames = math.ceil(seconds * FPS)
        item = dict(segment)
        item['from'] = cursor
        item['frames'] = frames
        item['seconds'] = frames / FPS
        if segment['id'] in patch:
            item['subs'] = patch[segment['id']]
        else:
            # Shift existing subtitles so they stay inside the segment.
            shift = cursor - segment['from']
            item['subs'] = [{**sub, 'from': sub['from'] + shift} for sub in segment['subs']]
            limit = cursor + frames
            item['subs'] = [s for s in item['subs'] if s['from'] + s['frames'] <= limit]
        narration.append(wav)
        rebuilt.append(item)
        cursor += frames

    # Concatenate every segment WAV into one narration track.
    chunks = []
    for wav in narration:
        with wave.open(str(wav), 'rb') as handle:
            chunks.append(np.frombuffer(handle.readframes(handle.getnframes()), dtype=np.int16))
    combined = np.concatenate(chunks)
    out = ROOT / 'audio' / 'narration.wav'
    with wave.open(str(out), 'wb') as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        handle.writeframes(combined.tobytes())

    timeline['segments'] = rebuilt
    timeline['durationInFrames'] = cursor
    timeline['seconds'] = cursor / FPS
    timeline_path.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding='utf-8')
    print('rebuilt timeline:', cursor, 'frames', round(cursor / FPS, 3), 's')
    for item in rebuilt:
        print(' ', item['id'], item['from'], item['frames'], round(item['seconds'], 2), 's')


if __name__ == '__main__':
    main()
