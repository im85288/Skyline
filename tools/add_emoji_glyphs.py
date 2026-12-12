#!/usr/bin/env python3
"""Give the skin's Inter fonts emoji, in the text's colour: Inter has none, and Kodi drew the boxes of missing
characters in YouTube titles and comments (and anywhere else). The shapes come from Google's black-and-white Noto
Emoji, at the weight of each Inter file and 80% of its size, which puts them about capital height. Kodi can't draw
colour emoji, and a Kodi font is one file, so the emoji have to be in Inter's files.

Kodi keeps only the low 16 bits of each character (the rest carries colour and style), so an emoji past U+FFFF,
nearly all of them, reaches the font as another character: U+1F525 (fire) as U+F525. Each is mapped under that
number too, where Inter has nothing there (the range is private use, U+F0xx to U+FAxx). Flags and other sequences
still join: they're made from glyphs, after the characters are looked up.

    python3 tools/add_emoji_glyphs.py NotoEmoji[wght].ttf   (needs fontTools; run once per Inter update)

NotoEmoji[wght].ttf: https://github.com/google/fonts/tree/main/ofl/notoemoji (SIL Open Font License 1.1, as
fonts/notoemoji_license.txt). Run tools/add_live_glyphs.py first: both edit the fonts in place, and this one
skips a font that already has emoji.
"""
import os
import sys
import tempfile

from fontTools.merge import Merger, Options
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
WEIGHTS = {'Inter-Regular.ttf': 400, 'Inter-Medium.ttf': 500, 'Inter-SemiBold.ttf': 600, 'Inter-Bold.ttf': 700}
SCALE = 0.8
FIRE = 0x1F525  # present once a font has emoji


def emoji_at(source, weight, units):
    """Noto Emoji at `weight`, its shapes scaled to SCALE of a font of `units` per em."""
    emoji = instantiateVariableFont(TTFont(source), {'wght': weight})
    for tag in ('STAT', 'vhea', 'vmtx', 'HVAR', 'VVAR'):
        if tag in emoji:
            del emoji[tag]
    scale_upem(emoji, round(units * SCALE))
    emoji['head'].unitsPerEm = units  # the shapes stay at SCALE of the size; the units now match Inter's
    return emoji


def map_16_bit(font):
    """Map each character past U+FFFF also under its low 16 bits, where the font has nothing (see above)."""
    cmap = font.getBestCmap()
    extra = {code & 0xFFFF: glyph for code, glyph in cmap.items() if code > 0xFFFF and code & 0xFFFF not in cmap}
    for table in font['cmap'].tables:
        if table.format in (4, 12):
            table.cmap.update(extra)
    return len(extra)


def add(target, source):
    path = os.path.join(FONTS, target)
    font = TTFont(path)
    if FIRE in font.getBestCmap():
        print('%s: has emoji already' % target)
        return
    with tempfile.TemporaryDirectory() as work:
        emoji_path = os.path.join(work, 'emoji.ttf')
        emoji_at(source, WEIGHTS[target], font['head'].unitsPerEm).save(emoji_path)
        # Inter first: where both have a character (digits, #, *, ©, ...), Inter's stays.
        merged = Merger(options=Options(drop_tables=['vhea', 'vmtx', 'STAT'])).merge([path, emoji_path])
    extra = map_16_bit(merged)
    merged.save(path)
    print('%s: %d glyphs, %d more characters mapped for Kodi' % (target, merged['maxp'].numGlyphs, extra))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for name in WEIGHTS:
        add(name, sys.argv[1])
