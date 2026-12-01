"""Two-phase host generation: 8-step draft pass, then a 20-step delivery pass.

Usage:
  python two_phase_generate.py draft      # every host segment at 8 steps, into gen_draft/
  python two_phase_generate.py delivery --only s01 s05   # chosen segments at 20 steps, into gen/

Draft clips are throwaway: they exist so layout, pacing and lip-sync problems surface in ~90 s
per segment instead of ~200 s. Delivery clips go into gen/ and are what Remotion consumes.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path(r'C:\Users\huaka\.dsh\skills\huahua-zhuchi\assets\looks\look-04-blazer\host_look.jpg')

PROMPT = (
    'Locked camera, realistic close medium portrait of the exact same woman in the reference photo, '
    'dark navy blazer over a white top, black hair, plain light wall and background. '
    'Framing identical for the whole clip: whole head inside the frame with headroom, head and '
    'shoulders steady, no zoom, no push-in, no reframing, no camera movement. '
    'She speaks directly to camera in Mandarin and follows the supplied speech audio precisely. '
    'Clear natural lip, tongue and jaw articulation, a calm confident speaking face, '
    'never a fixed smile. Lips close during actual pauses. Small natural head nods and shoulder '
    'movement. Realistic skin pores and fine hair detail, without beauty-filter smoothing. '
    'No captions, no text, no logo. Exact spoken dialogue: '
)

PHASES = {
    'draft': {'steps': '8', 'out_dir': 'gen_draft', 'seed_base': 20261115},
    'delivery': {'steps': '20', 'out_dir': 'gen', 'seed_base': 20261115},
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['draft', 'delivery'])
    parser.add_argument('--only', nargs='*', help='Only these segment ids (delivery pass)')
    args = parser.parse_args()

    phase = PHASES[args.phase]
    out_dir = ROOT / phase['out_dir']
    out_dir.mkdir(parents=True, exist_ok=True)

    timeline = json.loads((ROOT / 'script' / 'timeline.json').read_text(encoding='utf-8'))
    order = [s for s in timeline['segments'] if s['needs_host']]
    if args.only:
        order = [s for s in order if s['id'] in set(args.only)]
    if not order:
        raise SystemExit('no matching host segments')

    for number, segment in enumerate(order, start=1):
        out = out_dir / f"renoise-{segment['id']}.mp4"
        if out.exists():
            print('skip existing', out.name, flush=True)
            continue
        command = [sys.executable, str(ROOT / 'scripts' / 'h3_host_adapter.py'),
                   '--audio', segment['audio'], '--image', str(REFERENCE), '--out', str(out),
                   '--text', segment['text'], '--prompt', PROMPT + segment['text'],
                   '--steps', phase['steps'],
                   '--seed', str(phase['seed_base'] + number * 11), '--submit']
        print(f"[{args.phase}] GENERATE {segment['id']} {segment['seconds']:.2f}s "
              f"steps={phase['steps']}", flush=True)
        subprocess.run(command, cwd=ROOT, check=True)
        print(f"[{args.phase}] DONE {segment['id']}", flush=True)
    print(f"{args.phase} pass complete -> {out_dir}", flush=True)


if __name__ == '__main__':
    main()
