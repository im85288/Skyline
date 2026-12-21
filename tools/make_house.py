#!/usr/bin/env python3
"""Draw the Home page's house (media/silo/house/house.png), its moving power flows
(media/silo/house/<route>-<way>/0..7.png), the car that stands in when the add-on has no picture of
the car (car.png) and the charger's cable (cable.png), from tools/house_layout.py's coordinates; and
the house without the lines to the tiles (house_alone.png), for the Recents page's hero:

    uv run --with pillow python3 tools/make_house.py

A flat picture in the skin's style: a house with solar panels on its roof, the battery standing at
its right, the heat pump and the charger on its left, the grid's pylon on the right, on a glass
disc; the car on the drive is drawn over it by the page. The battery and the heat pump keep their
real proportions against the house. The thin lines run from each tile beside it to its part of the
picture. Drawn at twice the size and scaled down, so the edges are smooth.
"""
import math
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_layout import (CABLE, CABLE_BOX, CAR_BOX, CONNECTORS, DOT_R, DOT_STEP, FRAMES, PIC_H, PIC_W,  # noqa: E402
                          ROUTE_COLOURS, ROUTES, SCENE_K, WAYS, car_point, connector, place, route_box)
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


def circle(d, cx, cy, r, fill=None, outline=None, width=1):
    (a, b), (c, e) = sc([(cx - r, cy - r), (cx + r, cy + r)])
    d.ellipse((a, b, c, e), fill=fill, outline=outline, width=max(1, int(width * S)))


def battery(d):
    """The home battery standing right of the house: white and upright with rounded, softly shaded edges,
    the dark edge at its right carrying its status light."""
    x0, y0, x1, y1 = 630, 636, 664, 690
    box(d, x1 - 6, y0 + 1.5, x1 + 1, y1 - 1, (58, 62, 70, 255), r=4)
    box(d, x0, y0, x1 - 2, y1, (241, 242, 245, 255), r=5, outline=(192, 197, 204, 255), width=1)
    d.line(sc([(x0 + 4, y0 + 2.6), (x1 - 7, y0 + 2.6)]), fill=(252, 252, 253, 255), width=1 * S)
    d.line(sc([(x0 + 4, y1 - 3.5), (x1 - 7, y1 - 3.5)]), fill=(224, 226, 231, 255), width=2 * S)
    d.line(sc([(x1 - 0.6, y0 + 14), (x1 - 0.6, y0 + 30)]), fill=(52, 211, 153, 255), width=2 * S)


def heat_pump(d):
    """The heat pump on its feet left of the house, wider than tall: a white case, a dark slatted front,
    one round fan behind a ringed grille and a small badge."""
    x0, y0, x1, y1 = 188, 642, 252, 686
    for fx in (x0 + 7, x1 - 15):
        box(d, fx, y1 - 1, fx + 8, 690, (60, 64, 72, 255), r=1)
    box(d, x0, y0, x1, y1, (232, 234, 238, 255), r=3, outline=(165, 171, 180, 255), width=1)
    box(d, x0 + 2.5, y0 + 3, x1 - 2.5, y1 - 5, (50, 54, 60, 255), r=1.5)
    y = y0 + 6
    while y < y1 - 7:
        d.line(sc([(x0 + 4, y), (x1 - 4, y)]), fill=(70, 75, 83, 255), width=1 * S)
        y += 3.2
    cx, cy, r = 212, 663, 16
    circle(d, cx, cy, r + 1.2, fill=(34, 37, 42, 255))
    circle(d, cx, cy, r, fill=(18, 20, 24, 255))
    for k in range(3):  # the blades behind the grille
        a = 0.3 + k * 2 * math.pi / 3
        blade = [(cx + 3 * math.cos(a + 1.2), cy + 3 * math.sin(a + 1.2)),
                 (cx + (r - 2) * math.cos(a - 0.15), cy + (r - 2) * math.sin(a - 0.15)),
                 (cx + (r - 2) * math.cos(a + 0.45), cy + (r - 2) * math.sin(a + 0.45)),
                 (cx + 3 * math.cos(a - 0.6), cy + 3 * math.sin(a - 0.6))]
        d.polygon(sc(blade), fill=(84, 90, 100, 255))
    for ring in (4.5, 8, 11.5, 15):
        circle(d, cx, cy, ring, outline=(46, 50, 56, 255), width=1)
    circle(d, cx, cy, 2.6, fill=(120, 126, 136, 255))
    box(d, x1 - 12, y0 + 5, x1 - 5, y0 + 7, (236, 238, 240, 255), r=0.8)


# The stand-in car: an estate's side traced from a picture like the add-on's (house_layout.car_point),
# in picture pixels: the roofline from the nose to the tail, the side windows, the wheels' centres.
CAR_TOP = [(69, 250), (72, 214), (79, 203), (99, 190), (129, 176), (169, 167), (209, 163), (219, 161), (249, 145),
           (289, 127), (329, 121), (369, 120), (409, 121), (449, 125), (489, 130), (509, 133), (519, 146), (539, 158),
           (552, 166), (560, 200), (565, 232), (562, 250)]
CAR_WINDOWS = [(252, 166), (292, 131), (330, 125), (420, 124), (470, 128), (500, 134), (503, 150), (494, 166)]
CAR_WHEELS = (165, 470)
CAR_GREEN, CAR_GREEN_DARK = (61, 123, 60, 255), (44, 94, 44, 255)


def car():
    img = Image.new('RGBA', (PIC_W * S, PIC_H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    P = car_point
    d.polygon(sc([P(x, y) for x, y in CAR_TOP]), fill=CAR_GREEN)
    d.polygon(sc([P(70, 236), P(565, 236), P(562, 250), P(69, 250)]), fill=CAR_GREEN_DARK)
    d.polygon(sc([P(x, y) for x, y in CAR_WINDOWS]), fill=(26, 40, 52, 255))
    for x in (352, 458):  # the pillars between the windows
        d.line(sc([P(x, 124), P(x - 2, 166)]), fill=CAR_GREEN, width=3 * S)
    d.line(sc([P(548, 168), P(556, 176)]), fill=(225, 50, 60, 255), width=3 * S)   # the tail light
    d.line(sc([P(84, 198), P(100, 192)]), fill=(235, 240, 245, 255), width=3 * S)  # the headlight
    box(d, *P(214, 178), *P(200, 186), fill=CAR_GREEN_DARK, r=1)                 # the charging flap
    for wheel in CAR_WHEELS:
        x, y = P(wheel, 222)
        circle(d, x, y, 18, fill=(24, 26, 30, 255))
        circle(d, x, y, 12.5, fill=(196, 200, 206, 255))
        for k in range(10):
            a = k * math.pi / 5
            d.line(sc([(x + 4 * math.cos(a), y + 4 * math.sin(a)), (x + 11.5 * math.cos(a), y + 11.5 * math.sin(a))]),
                   fill=(110, 114, 122, 255), width=1 * S)
        box(d, x - 9, y - 9, x - 3, y - 4, (200, 40, 48, 255), r=1)
        circle(d, x, y, 3.5, fill=(70, 74, 80, 255))
    return img.resize((PIC_W, PIC_H), Image.LANCZOS)


def cable():
    img = Image.new('RGBA', (PIC_W * S, PIC_H * S), (0, 0, 0, 0))
    ImageDraw.Draw(img).line(sc(CABLE), fill=(30, 34, 40, 255), width=3 * S, joint='curve')
    return img.resize((PIC_W, PIC_H), Image.LANCZOS)


def house(lines=True):
    img = Image.new('RGBA', (PIC_W * S, PIC_H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # The glass disc it stands on, with a soft shadow under the house.
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(sc([(150, 650), (760, 760)]), fill=(0, 0, 0, 110))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(14 * S)))
    d.ellipse(sc([(92, 612), (808, 798)]), fill=(255, 255, 255, 22), outline=(255, 255, 255, 60), width=2 * S)

    # The connectors from the tiles (behind everything else).
    for name in CONNECTORS if lines else ():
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

    # A bush at the house's corner, the battery beside it, the heat pump on the left.
    circle(d, 608, 685, 12, fill=(58, 110, 72, 255))
    battery(d)
    heat_pump(d)

    # The charger on the left wall (its cable and the car are drawn over the picture by the page).
    box(d, 308, 694 - 70, 326, 694 - 36, (40, 46, 56, 255), r=3)
    box(d, 314, 694 - 62, 320, 694 - 56, (94, 234, 212, 255), r=1)

    # A bush between the heat pump and the house.
    circle(d, 290, 676, 22, fill=(58, 110, 72, 255))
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
    alone = house(lines=False)
    alone.crop((0, HOUSE_TOP, alone.width, HOUSE_TOP + HOUSE_H)).save(os.path.join(OUT, 'house_alone.png'), optimize=True)
    for name, layer, (left, top, w, h) in (('car', car(), CAR_BOX), ('cable', cable(), CABLE_BOX)):
        box = layer.getchannel('A').getbbox()
        assert left <= box[0] and top <= box[1] and box[2] <= left + w and box[3] <= top + h, \
            '%s.png now reaches %s' % (name, box)
        layer.crop((left, top, left + w, top + h)).save(os.path.join(OUT, name + '.png'), optimize=True)
    for route, ways in WAYS.items():
        for folder, colour, backwards in ways.values():
            flow_frames(route, folder, ROUTE_COLOURS[colour], backwards)
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    print('Wrote media/silo/house (%d KB)' % (size // 1024))


if __name__ == '__main__':
    main()
