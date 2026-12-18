#!/usr/bin/env python3
"""Draw the Home page's house (media/silo/house/house.png) and its moving power flows
(media/silo/house/<route>-<way>/0..7.png), from tools/house_layout.py's coordinates:

    uv run --with pillow python3 tools/make_house.py

A flat picture in the skin's style: a house with solar panels on its roof, the battery on its
right wall, the heat pump and the car on its left, the grid's pylon on the right, on a glass
disc. The thin lines run from each tile beside it to its part of the picture. Drawn at twice the
size and scaled down, so the edges are smooth.
"""
import math
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_layout import (CONNECTORS, DOT_R, DOT_STEP, FRAMES, PIC_H, PIC_W, ROUTE_COLOURS, ROUTES,  # noqa: E402
                          SCENE_K, WAYS, connector, place, route_box)
from skyline_common import ROOT  # noqa: E402

OUT = os.path.join(ROOT, 'media', 'silo', 'house')
S = 2  # drawn at twice the size
# house.png keeps only the picture's rows, with a clear one each side: it was clear above row 90 and from
# 792 down, which cost 415 KB once loaded. build_house.py draws it at this top and height in the frame.
HOUSE_TOP, HOUSE_H = 89, 704


def sc(points):
    """Scene points at the drawing's size."""
    return [tuple(v * S for v in place(p)) for p in points]


def box(d, x0, y0, x1, y1, fill, r=0, outline=None, width=1):
    (a, b), (c, e) = sc([(x0, y0), (x1, y1)])
    d.rounded_rectangle((a, b, c, e), radius=r * S * SCENE_K, fill=fill, outline=outline, width=width * S)


def house():
    img = Image.new('RGBA', (PIC_W * S, PIC_H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # The glass disc it stands on, with a soft shadow under the house.
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(sc([(150, 650), (760, 760)]), fill=(0, 0, 0, 110))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14 * S)))
    d.ellipse(sc([(92, 612), (808, 798)]), fill=(255, 255, 255, 22), outline=(255, 255, 255, 60), width=2 * S)

    # The connectors from the tiles (behind everything else).
    for name in CONNECTORS:
        line = connector(name)
        d.line([(x * S, y * S) for x, y in line], fill=(255, 255, 255, 70), width=2 * S, joint='curve')
        x, y = line[-1]
        d.ellipse(((x - 5) * S, (y - 5) * S, (x + 5) * S, (y + 5) * S), fill=(255, 255, 255, 150))

    # The grid's pylon, right, with its wire to the house.
    px, top, base = 750, 300, 690
    leg = [(px - 46, base), (px - 12, top + 40), (px + 12, top + 40), (px + 46, base)]
    grey = (154, 164, 176, 255)
    d.line(sc([leg[0], leg[1]]), fill=grey, width=4 * S)
    d.line(sc([leg[3], leg[2]]), fill=grey, width=4 * S)
    d.line(sc([(px, top), (px - 12, top + 40)]), fill=grey, width=3 * S)
    d.line(sc([(px, top), (px + 12, top + 40)]), fill=grey, width=3 * S)
    for y in range(top + 70, base - 60, 70):
        w = 12 + (y - top - 40) * 34 / float(base - top - 40)
        d.line(sc([(px - w, y), (px + w, y)]), fill=grey, width=2 * S)
        d.line(sc([(px - w, y), (px + w + 8, y + 70)]), fill=(154, 164, 176, 160), width=2 * S)
        d.line(sc([(px + w, y), (px - w - 8, y + 70)]), fill=(154, 164, 176, 160), width=2 * S)
    for y, half in ((top + 40, 46), (top + 100, 58)):
        d.line(sc([(px - half, y), (px + half, y)]), fill=grey, width=4 * S)
    d.line(sc([(px - 58, top + 100), (650, 446), (612, 466)]), fill=(120, 128, 140, 255), width=2 * S,
           joint='curve')

    # The house: walls, roof, solar panels, windows lit warm, the door.
    wall, wall_dark = (226, 221, 212, 255), (196, 190, 180, 255)
    box(d, 300, 430, 612, 690, wall)
    box(d, 300, 430, 612, 446, wall_dark)
    roof = sc([(262, 436), (352, 286), (560, 286), (650, 436)])
    d.polygon(roof, fill=(58, 66, 80, 255))
    d.line(sc([(262, 436), (650, 436)]), fill=(40, 46, 56, 255), width=6 * S)
    # Panels: two rows on the roof's face, narrowing with it.
    for row, (y0, y1) in enumerate(((302, 360), (368, 424))):
        inset0 = 352 - 262 - (y0 - 286) * 90 / 150.0
        inset1 = 352 - 262 - (y1 - 286) * 90 / 150.0
        left0, right0 = 262 + inset0 + 18, 650 - inset0 - 18
        left1, right1 = 262 + inset1 + 18, 650 - inset1 - 18
        n = 5
        for k in range(n):
            a0 = left0 + (right0 - left0) * k / n + 3
            b0 = left0 + (right0 - left0) * (k + 1) / n - 3
            a1 = left1 + (right1 - left1) * k / n + 3
            b1 = left1 + (right1 - left1) * (k + 1) / n - 3
            d.polygon(sc([(a0, y0), (b0, y0), (b1, y1), (a1, y1)]), fill=(30, 58, 102, 255),
                      outline=(90, 127, 181, 255))
            d.line(sc([((a0 + a1) / 2, (y0 + y1) / 2), ((b0 + b1) / 2, (y0 + y1) / 2)]),
                   fill=(70, 104, 156, 255), width=1 * S)
    glow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    windows = [(334, 470, 400, 530), (512, 470, 578, 530), (334, 580, 400, 640), (512, 580, 578, 640)]
    for x0, y0, x1, y1 in windows:
        g.rectangle(sc([(x0 - 10, y0 - 10), (x1 + 10, y1 + 10)]), fill=(255, 196, 110, 90))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(12 * S)))
    for x0, y0, x1, y1 in windows:
        box(d, x0, y0, x1, y1, (255, 214, 140, 255), r=3, outline=(90, 84, 76, 255), width=3)
        d.line(sc([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)]), fill=(90, 84, 76, 255), width=2 * S)
        d.line(sc([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)]), fill=(90, 84, 76, 255), width=2 * S)
    box(d, 432, 590, 480, 690, (74, 56, 46, 255), r=3)
    d.ellipse(sc([(468, 638), (474, 644)]), fill=(214, 180, 110, 255))
    box(d, 300, 686, 612, 694, (150, 144, 136, 255))

    # The battery on the right wall, with its light.
    box(d, 626, 556, 668, 690, (238, 240, 243, 255), r=8, outline=(170, 176, 184, 255), width=2)
    box(d, 644, 574, 650, 620, (52, 211, 153, 255), r=3)

    # The heat pump, left, with its fan.
    box(d, 186, 606, 262, 690, (229, 231, 235, 255), r=6, outline=(160, 166, 174, 255), width=2)
    d.ellipse(sc([(196, 618), (244, 666)]), fill=(70, 76, 86, 255))
    for k in range(3):
        a = k * 2 * math.pi / 3
        d.line(sc([(220, 642), (220 + 18 * math.cos(a), 642 + 18 * math.sin(a))]), fill=(150, 156, 166, 255),
               width=4 * S)
    d.ellipse(sc([(214, 636), (226, 648)]), fill=(200, 204, 210, 255))

    # The charger on the left wall, and the car on the drive.
    box(d, 308, 694 - 70, 326, 694 - 36, (40, 46, 56, 255), r=3)
    box(d, 314, 694 - 62, 320, 694 - 56, (94, 234, 212, 255), r=1)
    body = [(x + 40, y) for x, y in ((56, 772), (60, 748), (92, 736), (132, 714), (196, 710), (232, 724), (252, 744),
                                      (254, 772))]
    d.polygon(sc(body), fill=(46, 125, 79, 255))
    d.polygon(sc([(x + 40, y) for x, y in ((104, 736), (138, 718), (192, 716), (220, 730), (220, 738), (104, 740))]),
              fill=(26, 40, 52, 255))
    d.line(sc([(200, 716), (200, 740)]), fill=(46, 125, 79, 255), width=3 * S)
    for cx in (140, 254):
        d.ellipse(sc([(cx - 20, 752), (cx + 20, 792)]), fill=(24, 26, 30, 255))
        d.ellipse(sc([(cx - 10, 762), (cx + 10, 782)]), fill=(150, 156, 166, 255))
    d.line(sc([(318, 660), (306, 700), (282, 740)]), fill=(30, 34, 40, 255), width=3 * S, joint='curve')

    # Two bushes.
    for cx, cy, r in ((290, 676, 22), (620, 680, 18)):
        d.ellipse(sc([(cx - r, cy - r), (cx + r, cy + r)]), fill=(58, 110, 72, 255))
    return img.resize((PIC_W, PIC_H), Image.LANCZOS)


def along(points, distance):
    """The point that distance along the route."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        if distance <= length:
            t = distance / length
            return x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        distance -= length
    return None


def flow_frames(route, folder, colour, backwards):
    points = ROUTES[route]
    left, top, w, h = route_box(points)
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:]))
    path = os.path.join(OUT, folder)
    os.makedirs(path)
    for frame in range(FRAMES):
        img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.line([((x - left) * S, (y - top) * S) for x, y in points], fill=colour + (60,), width=3 * S,
               joint='curve')
        shift = DOT_STEP * frame / float(FRAMES)
        distance = (-shift if backwards else shift) % DOT_STEP
        while distance <= total:
            # Dots fade in at the start and out at the end, so the loop doesn't jump.
            edge = min(distance, total - distance)
            alpha = int(255 * min(1.0, edge / 14.0))
            x, y = along(points, distance)
            r = DOT_R
            d.ellipse((((x - left) - r) * S, ((y - top) - r) * S, ((x - left) + r) * S, ((y - top) + r) * S),
                      fill=colour + (alpha,))
            distance += DOT_STEP
        glow = img.filter(ImageFilter.GaussianBlur(4 * S))
        out = Image.alpha_composite(glow, img).resize((w, h), Image.LANCZOS)
        out.save(os.path.join(path, '%d.png' % frame), optimize=True)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    picture = house()
    box = picture.getchannel('A').getbbox()
    assert HOUSE_TOP < box[1] and box[3] < HOUSE_TOP + HOUSE_H, 'the house now reaches rows %d-%d' % (box[1], box[3])
    picture.crop((0, HOUSE_TOP, picture.width, HOUSE_TOP + HOUSE_H)).save(os.path.join(OUT, 'house.png'), optimize=True)
    for route, ways in WAYS.items():
        for folder, colour, backwards in ways.values():
            flow_frames(route, folder, ROUTE_COLOURS[colour], backwards)
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    print('Wrote media/silo/house (%d KB)' % (size // 1024))


if __name__ == '__main__':
    main()
