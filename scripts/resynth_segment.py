"""Re-synthesise one segment with the pronunciation guard applied.

The spoken text uses the approved respelling (库达) while the subtitle keeps the display form
(CUDA), so the viewer reads CUDA and hears the right thing.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import re
import sys
import wave
from pathlib import Path

import av
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import pronunciation  # noqa: E402

BACKEND = Path(r'F:\AI\VideoTools\digital-human-host\skills\hk-zhuchi\scripts\backend.py')
VOICE = 'zh_female_vv_uranus_bigtts'
RATE = 30          # a touch slower so 库达 中的两个字都听得清
FPS = 24
SR = 48000


def load_backend():
    spec = importlib.util.spec_from_file_location('hh_backend', BACKEND)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def synth(backend, text, tag):
    token = hashlib.sha256((VOICE + '|' + str(RATE) + '|' + text).encode()).hexdigest()[:20]
    path = ROOT / 'audio' / 'cache' / f'{tag}-{token}.wav'
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        backend.tts_doubao(text, path, speaker=VOICE, rate=RATE)
    return path


def samples(path):
    out = []
    with av.open(str(path)) as container:
        resampler = av.AudioResampler(format='s16', layout='mono', rate=SR)
        for frame in container.decode(audio=0):
            for converted in resampler.resample(frame):
                out.append(converted.to_ndarray().reshape(-1))
        for converted in resampler.resample(None):
            out.append(converted.to_ndarray().reshape(-1))
    return np.concatenate(out).astype(np.int16)


def save_wav(path, data):
    if path.exists():
        path.unlink()
    with wave.open(str(path), 'wb') as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        handle.writeframes(data.tobytes())


def phrases(text):
    chunks = [p for p in re.split(r'(?<=[，。！？：、])', text) if p.strip()]
    result = []
    for phrase in chunks:
        while len(phrase) > 18:
            result.append(phrase[:16])
            phrase = phrase[16:]
        if phrase:
            result.append(phrase)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sid', required=True)
    parser.add_argument('--display', required=True, help='Text as shown in subtitles')
    parser.add_argument('--start-frame', type=int, required=True, help='Segment absolute start')
    args = parser.parse_args()

    spoken = pronunciation.respell(args.display)
    result = pronunciation.audit(args.display)
    print('display:', args.display)
    print('spoken :', spoken)
    if not result.ok:
        raise SystemExit('读音守卫拒绝：' + '; '.join(result.notes))

    backend = load_backend()
    arrays, subs, local = [], [], 0
    lines = [s for s in re.split(r'(?<=[。！？])', args.display) if s.strip()]
    for index, line in enumerate(lines):
        line_spoken = pronunciation.respell(line)
        data = samples(synth(backend, line_spoken, args.sid))
        pieces = phrases(line)
        weights = [max(1, len(p.strip())) for p in pieces]
        total = sum(weights)
        cursor = 0
        for piece, weight in zip(pieces, weights):
            start = local + int(len(data) * cursor / total)
            cursor += weight
            end = local + int(len(data) * cursor / total)
            a, b = round(start / SR * FPS), round(end / SR * FPS)
            subs.append({'from': args.start_frame + a, 'frames': max(1, b - a), 'text': piece})
        arrays.append(data)
        local += len(data)
        if index < len(lines) - 1:
            pause = np.zeros(int(0.20 * SR), dtype=np.int16)
            arrays.append(pause)
            local += len(pause)

    data = np.concatenate(arrays)
    frames = math.ceil(len(data) / SR * FPS)
    wanted = int(frames * SR / FPS)
    data = np.pad(data, (0, wanted - len(data)))
    wav = ROOT / 'audio' / f'{args.sid}.wav'
    save_wav(wav, data)
    print(f'{args.sid}: {frames} frames ({frames / FPS:.2f}s) -> {wav}')
    print('subs:', json.dumps(subs, ensure_ascii=False))


if __name__ == '__main__':
    main()
