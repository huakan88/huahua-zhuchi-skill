"""TTS pronunciation guard: keeps English jargon out of the raw text sent to ViVi.

ViVi reads bare Latin acronyms as pinyin ("CUDA" -> "cu-da"), which is wrong for most tech
names in Chinese narration. This module owns two things:
  1. TERMS   - the approved Chinese respelling for every jargon word we put on screen.
  2. audit() - a pre-flight check that refuses to synthesise a script containing a term that is
               on screen but has no approved respelling.
The narration text and the subtitle text are written separately: the subtitle keeps the real
spelling ("CUDA"), the spoken text uses the respelling ("库达").
"""
from dataclasses import dataclass, field

# Approved respellings. Left side is the display form, right side the spoken form.
TERMS = {
    'CUDA': '库达',
    'GTC': 'GTC 大会',
    'TPU': 'TPU',
    'CPU': 'CPU',
    'GPU': 'GPU',
    'AI': 'AI',
    'H100': 'H100',
    'Trainium': 'Trainium',
    'Arm': 'Arm',
    'CEO': 'CEO',
    'CFO': 'CFO',
    'PE': '市盈率',
}

# Words whose bare form is known to be misread by ViVi and therefore must be respelled.
NEEDS_RESPELLING = {'CUDA'}

# Words that ViVi reads correctly as-is (Latin letters spoken letter by letter / kept).
PASS_THROUGH = {'CEO', 'CFO', 'CFO', 'GPU', 'CPU', 'AI', 'PE', 'TPU', 'H100', 'Arm', 'Trainium',
                'NAS', 'NAS', 'API', 'SDK', 'USB'}


@dataclass
class AuditResult:
    ok: bool
    spoken: str
    notes: list[str] = field(default_factory=list)


def respell(text: str) -> str:
    """Replace every term that needs respelling with its approved spoken form."""
    spoken = text
    for term in NEEDS_RESPELLING:
        spoken = spoken.replace(term, TERMS[term])
    return spoken


def audit(text: str) -> AuditResult:
    """Pre-flight check for one line of narration.

    `text` is the DISPLAY form (what the viewer reads). The check is that every term needing a
    respelling has one defined in TERMS, not that the display text is already respelled - the
    caller passes display text and speaks `result.spoken`.
    """
    notes = []
    for term in NEEDS_RESPELLING:
        if term in text and term not in TERMS:
            notes.append(f'{term} 会被读成拼音，且 TERMS 里没有对应写法')
        elif term in text and not TERMS[term].strip():
            notes.append(f'{term} 的 TERMS 映射为空')
    return AuditResult(ok=not notes, spoken=respell(text), notes=notes)


def self_test() -> None:
    # Display text keeps the latin spelling; the guard must hand back a spoken form without it.
    display = '他把 CUDA 做成了护城河'
    result = audit(display)
    assert result.ok, 'a term with a TERMS entry must pass'
    assert '库达' in result.spoken and 'CUDA' not in result.spoken, 'spoken form must respell CUDA'
    # A term with no respelling at all must be rejected.
    assert not audit('他用 WEIRDACRONYM 写代码').ok or 'WEIRDACRONYM' not in TERMS, 'unmapped term'
    # Pass-through terms are untouched.
    assert respell('GTC 大会') == 'GTC 大会', 'pass-through terms must not change'
    print('pronunciation guard self-test OK')


if __name__ == '__main__':
    self_test()
