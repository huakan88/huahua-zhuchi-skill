#!/usr/bin/env python3
"""TTS 读音自检：把每段 wav 用 whisper 回读，和稿子对比。

用法:
  python scripts/tts_qa.py <episode.json>          # 读 segments[].audio + segments[].text
  python scripts/tts_qa.py <folder>                # 读 folder/episode.json

输出: 每段 相似度 / 回读文本 / 疑似读错的字。相似度 < 0.8 视为不通过。
重点看专有名词：CAR→卡、CAR-T→卡T、年份必须是「二零二六」（〇 会被念成 xing）。
"""
import json, re, sys, difflib
from pathlib import Path

import numpy as np
import soundfile as sf
import faster_whisper
import faster_whisper.transcribe as ft


def decode_audio(path, sampling_rate=16000):
    data, sr = sf.read(path, dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    if sr != sampling_rate:
        n = int(round(len(data) * sampling_rate / sr))
        data = np.interp(np.linspace(0, len(data) - 1, n), np.arange(len(data)), data).astype("float32")
    return data


ft.decode_audio = decode_audio


def norm(s):
    return re.sub(r"[\s，。：、；！？,.!?:;\"“”‘’（）()\-]", "", s)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    arg = Path(sys.argv[1])
    root = arg if arg.is_dir() else arg.parent
    ep_path = arg / "episode.json" if arg.is_dir() else arg
    ep = json.loads(ep_path.read_text(encoding="utf-8"))
    model = faster_whisper.WhisperModel("small", device="cpu", compute_type="int8", local_files_only=True)
    bad = 0
    for seg in ep.get("segments", []):
        wav = root / "public" / seg["audio"]
        if not wav.exists():
            wav = root / seg["audio"]
        if not wav.exists():
            print("MISS", seg.get("id"), wav)
            bad += 1
            continue
        segs, _ = model.transcribe(str(wav), language="zh", beam_size=5, vad_filter=False)
        heard = "".join(s.text for s in segs).strip()
        a, b = norm(heard), norm(seg.get("text", ""))
        score = difflib.SequenceMatcher(None, a, b).ratio()
        flag = "OK  " if score >= 0.8 else "FAIL"
        if score < 0.8:
            bad += 1
        print(f"{flag} {seg.get('id')} sim={score:.2f} heard={heard}")
    print("---", "全部通过" if bad == 0 else f"{bad} 段不通过")
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
