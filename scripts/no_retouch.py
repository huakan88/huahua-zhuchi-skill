"""Negative prompt for the Huahua host render.

H3's conditioning accepts a text prompt only; the sampler graph has no separate negative input,
so "negative prompting" here means an explicit EXCLUSION CLAUSE appended to the visual prompt.
Phrased as prohibitions because the model responds to them far better than to silence.
"""
# Appended to every host visual prompt. Kept short: long clause lists dilute each other.
NO_RETOUCH = (
    'This must look like a candid phone snapshot of a real person, not a retouched photo. '
    'Skin shows real pores, fine lines, uneven tone, slight redness and tiny blemishes; '
    'NO beauty filter, NO skin smoothing, NO airbrushing, NO magazine retouch, NO plastic or wax '
    'texture, NO porcelain skin, NO poreless face. '
    'Lighting is soft window light with real falloff and shadow, not flat studio beauty-dish light; '
    'NO rim glow, NO specular hot spots on the nose or cheekbones. '
    'Do not smile; mouth relaxed and moving with speech, expression natural and unposed, '
    'as if explaining something to one person across a table.'
)


def build(prompt: str, base_clause: str = NO_RETOUCH) -> str:
    """Return the prompt with the no-retouch clause appended exactly once."""
    if base_clause and base_clause not in prompt:
        return prompt.rstrip() + ' ' + base_clause
    return prompt
