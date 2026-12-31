#!/usr/bin/env python3
"""The icons a menu item of the viewer's own can show in the bar instead of
its name: media/silo/bar_<name>.png, from icons the skin has already, each
trimmed and fitted to one size (the bar's own icons fill theirs, the sources
don't) with its edges sharpened again after the scaling.

    uv run --no-project --with pillow python tools/make_bar_icons.py

KodiConnectForSilo's menu.py lists the same names (ICONS). Two more are drawn
here (DRAWN), for the tabs the Customise menu page lists that the bar shows by
name: Home's and live TV's.
"""
import os

from PIL import Image, ImageDraw

MEDIA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'media')
SIZE, INSIDE = 80, 74
ICONS = {'star': 'icons/sidemenu/favourites', 'heart': 'silo/menu_favorites', 'bookmark': 'silo/menu_watchlist',
         'film': 'silo/film', 'tv': 'icons/sidemenu/tv', 'music': 'icons/sidemenu/music',
         'pictures': 'icons/sidemenu/pictures', 'games': 'icons/sidemenu/games', 'sport': 'silo/sports_hub',
         'play': 'silo/play_circle', 'apps': 'silo/menu_browse', 'collection': 'silo/menu_collections',
         'sparkle': 'silo/menu_recommended', 'list': 'silo/menu_default'}


def fitted(source):
    alpha = Image.open(source).convert('RGBA').getchannel('A')
    alpha = alpha.crop(alpha.getbbox())
    scale = INSIDE * 4.0 / max(alpha.size)
    alpha = alpha.resize([max(1, round(side * scale)) for side in alpha.size], Image.LANCZOS)
    # An edge blurred by the scaling, back to about two pixels wide before it's brought down.
    alpha = alpha.point([max(0, min(255, round((value - 128) * 2.5 + 128))) for value in range(256)])
    sheet = Image.new('L', (SIZE * 4, SIZE * 4), 0)
    sheet.paste(alpha, ((SIZE * 4 - alpha.width) // 2, (SIZE * 4 - alpha.height) // 2))
    out = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    out.putalpha(sheet.resize((SIZE, SIZE), Image.LANCZOS))
    return out


def drawn(draw):
    """draw(ImageDraw, unit) on a sheet eight times the size, 80 units a side, brought down."""
    sheet = Image.new('L', (SIZE * 8, SIZE * 8), 0)
    draw(ImageDraw.Draw(sheet), SIZE * 8 / 80.0)
    out = Image.new('RGBA', (SIZE, SIZE), (255, 255, 255, 0))
    out.putalpha(sheet.resize((SIZE, SIZE), Image.LANCZOS))
    return out


def lines(pen, u, points, w):
    """A line through points with round ends and corners."""
    pen.line([(x * u, y * u) for x, y in points], 255, round(w * u))
    for x, y in points:
        pen.ellipse([(x - w / 2.0) * u, (y - w / 2.0) * u, (x + w / 2.0) * u, (y + w / 2.0) * u], 255)


def home(pen, u):
    """A house in outline (the energy panel's is filled in)."""
    lines(pen, u, [(8, 38), (40, 9), (72, 38)], 7)
    lines(pen, u, [(17, 33), (17, 71), (63, 71), (63, 33)], 7)


def live(pen, u):
    """A mast with waves either side."""
    pen.ellipse([33 * u, 33 * u, 47 * u, 47 * u], 255)
    for r in (20, 33):
        box = [(40 - r) * u, (40 - r) * u, (40 + r) * u, (40 + r) * u]
        for start in (-45, 135):
            pen.arc(box, start, start + 90, 255, round(6.5 * u))


DRAWN = {'home': home, 'live': live}


if __name__ == '__main__':
    for name, source in ICONS.items():
        fitted(os.path.join(MEDIA, source + '.png')).save(os.path.join(MEDIA, 'silo', 'bar_%s.png' % name), optimize=True)
    for name, draw in DRAWN.items():
        drawn(draw).save(os.path.join(MEDIA, 'silo', 'bar_%s.png' % name), optimize=True)
    print('Wrote media/silo/bar_*.png: %s' % ', '.join(list(ICONS) + list(DRAWN)))
