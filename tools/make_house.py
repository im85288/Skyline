#!/usr/bin/env python3
"""Draw the Home page's house, from tools/house_layout.py's coordinates:

    uv run --with pillow python3 tools/make_house.py

- media/silo/house/{night,day}.png: the house seen at an angle, dark with its window lit, or light by day, with
  panels on both roofs, the battery, the inverter and the charger on its walls, the heat pump beside it, the
  drive, and each route power can take as a dim line; its shadow and a faint reflection under it
- media/silo/house/<flow>/0..9.png: power running along a route (FLOWS), a glowing line with pulses moving on it
- car.png (the car that stands in when the add-on has no picture of it), cable.png (the charger's, to the car),
  level.png (a step of the battery's level, white: the page colours it), up.png and down.png (its arrows)

Drawn at twice the size and scaled down, so the edges are smooth.
"""
import math
import os
import shutil
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_layout import (BATTERY, CAR_BOX, CAR_K, CHARGER, DRIVE, FLOWS, FRAMES, FRONT, HEAT_PUMP, INVERTER,  # noqa: E402
                          LEVEL_SIZE, LEVEL_STEP, MAIN, PICTURE, PULSE, ROUTES, SCALE, WALL, WINDOW, X_ACROSS, X_UP,
                          Y_ACROSS, Y_DOWN, at, car_point, level_place, route_box)
from skyline_common import ROOT  # noqa: E402

OUT = os.path.join(ROOT, 'media', 'silo', 'house')
S = 2  # drawn at twice the size
NIGHT = {'gable': (58, 58, 63), 'near': (66, 66, 71), 'wall': (38, 38, 43), 'roof': (52, 57, 62),
         'edge': (30, 32, 36), 'panel': (17, 20, 28), 'seam': (47, 53, 66), 'door': (50, 50, 55), 'line': (27, 27, 31),
         'pane': (255, 222, 170), 'frame': (24, 24, 28), 'battery': (214, 217, 221), 'cable': (74, 76, 82),
         'lit': True, 'mirror': .20}
DAY = {'gable': (206, 202, 196), 'near': (216, 212, 206), 'wall': (178, 175, 170), 'roof': (84, 90, 98),
       'edge': (62, 66, 72), 'panel': (27, 40, 68), 'seam': (70, 88, 124), 'door': (188, 185, 180),
       'line': (140, 137, 132), 'pane': (150, 176, 198), 'frame': (92, 94, 98), 'battery': (246, 247, 248),
       'cable': (120, 122, 128), 'lit': False, 'mirror': .10}


def mix(one, other, part):
    return tuple(int(a + (b - a) * part) for a, b in zip(one, other))


class Sheet(object):
    """A clear picture of a part of the page, drawn on in the scene's or the page's coordinates."""

    def __init__(self, box, mirrored=False):
        self.left, self.top, self.w, self.h = box
        self.mirrored = mirrored  # drawn as its reflection in the ground
        self.image = Image.new('RGBA', (self.w * S, self.h * S))
        self.draw = ImageDraw.Draw(self.image)

    def page(self, points):
        return [((x - self.left) * S, (y - self.top) * S) for x, y in points]

    def scene(self, points):
        return self.page([at(x, y, -z if self.mirrored else z) for x, y, z in points])

    def area(self, points, colour, outline=None):
        self.draw.polygon(self.scene(points), fill=colour)
        if outline:
            self.draw.line(self.scene(points + points[:1]), fill=outline, width=S)

    def soft(self, points, colour, blur):
        """An area with a blurred edge."""
        layer = Image.new('RGBA', self.image.size, colour[:3] + (0,))
        ImageDraw.Draw(layer).polygon(points, fill=colour)
        self.image.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur * S)))

    def box(self, x0, x1, y0, y1, z0, z1, colour):
        """A box, its three sides in view each in its own light."""
        for side, light in (([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], .82),
                            ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], .95),
                            ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 1.1)):
            self.area(side, tuple(min(255, int(v * light)) for v in colour))

    def small(self):
        return self.image.resize((self.w, self.h), Image.LANCZOS)


def part(sheet, look, sizes, gable):
    """One part of the house: its end and front walls, and its roof with the panels on the slope in view."""
    x0, x1, y0, y1, eaves, ridge = sizes
    middle, over = (y0 + y1) / 2.0, 16                    # the roof reaches this far over the walls
    low = eaves - over * (ridge - eaves) / (middle - y0)  # its edge's height
    sheet.area([(x0, y0, 0), (x0, y0, eaves), (x0, middle, ridge), (x0, y1, eaves), (x0, y1, 0)], gable)
    sheet.area([(x0, y1, 0), (x1, y1, 0), (x1, y1, eaves), (x0, y1, eaves)], look['wall'])
    for side in (y0 - over, y1 + over):
        sheet.area([(x0 - over, side, low), (x0 - over, middle, ridge), (x0 - over, middle, ridge + 12),
                    (x0 - over, side, low + 12)], look['edge'])

    def slope(x, down):
        """A point on the slope in view: down 0 its ridge, 1 its edge."""
        return x, middle + (y1 + over - middle) * down, ridge + 12 + (low - ridge) * down

    def on_slope(a, b, top, foot):
        return [slope(a, top), slope(b, top), slope(b, foot), slope(a, foot)]
    sheet.area(on_slope(x0 - over, x1 + over, 0, 1), look['roof'])
    sheet.area([(x0 - over, y1 + over, low), (x1 + over, y1 + over, low), (x1 + over, y1 + over, low + 12),
                (x0 - over, y1 + over, low + 12)], look['edge'])
    a, b, top, foot, across, rows = x0 + 26, x1 - 22, .1, .88, 6, 4
    sheet.area(on_slope(a, b, top, foot), look['seam'])
    wide, tall = (b - a) / float(across), (foot - top) / float(rows)
    for i in range(across):
        for j in range(rows):
            sheet.area(on_slope(a + wide * i + 1.6, a + wide * (i + 1) - 1.6,
                                top + tall * j + .006, top + tall * (j + 1) - .006),
                       mix(look['panel'], look['seam'], .1 * (i + j) / (across + rows)))


def house(look, mirrored=False):
    """The house and what's on and beside it, or its reflection."""
    sheet = Sheet(PICTURE, mirrored)
    part(sheet, look, MAIN, look['gable'])
    sheet.area([(MAIN[0], 195, 0), (MAIN[0], 195, 140), (MAIN[0], 268, 140), (MAIN[0], 268, 0)],
               look['door'], look['line'])
    part(sheet, look, FRONT, look['near'])
    x, y0, y1 = FRONT[0], FRONT[2] + 45, FRONT[3] - 52  # the garage door
    sheet.area([(x, y0, 0), (x, y0, 142), (x, y1, 142), (x, y1, 0)], look['door'], look['line'])
    for z in (36, 71, 106):
        sheet.draw.line(sheet.scene([(x, y0, z), (x, y1, z)]), fill=look['line'], width=S)
    x0, x1, z0, z1 = WINDOW
    sheet.area([(x0, WALL, z0), (x1, WALL, z0), (x1, WALL, z1), (x0, WALL, z1)], look['frame'])
    wide, tall = (x1 - x0 - 16) / 2.0, (z1 - z0 - 12) / 2.0
    for px in (x0 + 5, x0 + 11 + wide):
        for pz in (z0 + 4, z0 + 8 + tall):
            sheet.area([(px, WALL, pz), (px + wide, WALL, pz), (px + wide, WALL, pz + tall), (px, WALL, pz + tall)],
                       look['pane'])
    if not mirrored:
        for name, route in ROUTES.items():
            if name != 'car':  # its cable is there only while it's plugged in
                sheet.draw.line(sheet.page(route), fill=look['cable'], width=int(4.5 * SCALE * S), joint='curve')
    y0, y1, z0, z1 = CHARGER
    sheet.box(x - 8, x, y0, y1, z0, z1, (46, 50, 58))
    x0, x1, z0, z1 = INVERTER
    sheet.box(x0, x1, WALL, WALL + 8, z0, z1, (92, 95, 101))
    x0, x1, out, z0, z1 = BATTERY
    sheet.box(x0, x1, WALL, WALL + out, z0, z1, look['battery'])
    x0, x1, y0, y1, z1 = HEAT_PUMP
    sheet.box(x0, x1, y0, y1, 0, z1, (44, 47, 53))
    x, z = x0 + 58, z1 / 2.0  # its fan
    ring = [(x + 34 * math.cos(n * math.pi / 24), y1, z + 34 * math.sin(n * math.pi / 24)) for n in range(48)]
    sheet.area(ring, (24, 26, 30), (98, 102, 110))
    for n in range(5):
        a = n * 2 * math.pi / 5
        sheet.draw.line(sheet.scene([(x, y1, z), (x + 30 * math.cos(a), y1, z + 30 * math.sin(a))]),
                        fill=(84, 88, 96), width=3 * S)
    return sheet


def reflection(look):
    """The house upside down under itself, fading with the distance below the walls' foot."""
    picture = house(look, mirrored=True).image
    left, foot = at(FRONT[0], WALL, 0)  # the corner nearest the viewer
    fade = Image.new('L', PICTURE[2:])
    dots, reach = fade.load(), 150 * SCALE
    for px in range(fade.width):
        x = px + PICTURE[0]
        edge = foot + (x - left) * Y_DOWN / Y_ACROSS if x < left else foot - (x - left) * X_UP / X_ACROSS
        for y in range(max(PICTURE[1], int(edge)), min(PICTURE[1] + PICTURE[3], int(edge + reach))):
            dots[px, y - PICTURE[1]] = int(255 * look['mirror'] * min(1, 1 - (y - edge) / reach))
    picture.putalpha(ImageChops.multiply(picture.getchannel('A'), fade.resize(picture.size)))
    return picture.filter(ImageFilter.GaussianBlur(1.5 * S))


def scene(look):
    """The picture behind the page's numbers: the ground's shadow and drive, the reflection, the house."""
    sheet = Sheet(PICTURE)
    sheet.soft(sheet.scene([(-60, -20, 0), (540, -20, 0), (600, 730, 0), (-60, 730, 0)]), (0, 0, 0, 150), 30)
    far, y0, y1 = DRIVE
    drive = Image.new('RGBA', sheet.image.size)
    lines = ImageDraw.Draw(drive)
    lines.polygon(sheet.scene([(FRONT[0], y0, 0), (FRONT[0], y1, 0), (far, y1, 0), (far, y0, 0)]), fill=(255, 255, 255, 20))
    lines.line(sheet.scene([(FRONT[0], y0, 0), (far, y0, 0), (far, y1, 0), (FRONT[0], y1, 0)]),
               fill=(255, 255, 255, 34), width=S)
    sheet.image.alpha_composite(drive)
    left, foot = car_point(577, 267)[0], car_point(0, 267)[1]  # the car's shadow
    width = car_point(61, 0)[0] - left
    turns = [n * math.pi / 24 for n in range(48)]
    sheet.soft(sheet.page([(left + width * (.5 + .5 * math.cos(a)), foot - 1 + 12 * math.sin(a)) for a in turns]),
               (0, 0, 0, 150), 7)
    sheet.image.alpha_composite(reflection(look))
    x0, x1, z0, z1 = WINDOW
    light = (255, 214, 150)
    if look['lit']:  # the window's light on the ground
        sheet.soft(sheet.scene([(x0 - 6, WALL + 10, 0), (x1 + 6, WALL + 10, 0), (x1 + 40, WALL + 140, 0),
                                (x0 + 24, WALL + 140, 0)]), light + (60,), 16)
    sheet.image.alpha_composite(house(look).image)
    if look['lit']:
        sheet.soft(sheet.scene([(x0, WALL, z0), (x1, WALL, z0), (x1, WALL, z1), (x0, WALL, z1)]), light + (90,), 14)
    return sheet.small()


def along(points):
    """Points a pixel apart along a route, each with its distance from the start."""
    out, gone = [], 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length))
        out += [(x0 + (x1 - x0) * n / steps, y0 + (y1 - y0) * n / steps, gone + length * n / steps) for n in range(steps)]
        gone += length
    return out + [points[-1] + (gone,)]


def plain(picture, colour):
    """The picture with the glow's faint pixels in exactly its colour: blending leaves them a step or two off, which
    can't be seen but makes the file half as large again."""
    pixels = []
    for r, g, b, alpha in picture.getdata():
        off = max(abs(r - colour[0]), abs(g - colour[1]), abs(b - colour[2]))
        pixels.append((0, 0, 0, 0) if not alpha else colour + (alpha,) if off * alpha <= 255 else (r, g, b, alpha))
    picture.putdata(pixels)
    return picture


def flow_frames(folder, route, colour, backwards):
    """A route lit: brighter pulses, each with a tail fading behind it, one PULSE on in FRAMES pictures."""
    points = along(ROUTES[route][::-1] if backwards else ROUTES[route])
    os.makedirs(os.path.join(OUT, folder))
    for frame in range(FRAMES):
        line, bright = Sheet(route_box(route)), Sheet(route_box(route))
        for (x0, y0, gone), (x1, y1, _) in zip(points, points[1:]):
            power = (1 - ((PULSE * frame / float(FRAMES) - gone) % PULSE) / PULSE) ** 2  # 1 at a pulse's head
            for sheet, fill, width in ((line, mix(colour, (255, 255, 255), .1 + .6 * power), 5.5),
                                       (bright, colour + (int(120 + 135 * power),), 9)):
                r = width * SCALE / 2 * (.8 + .2 * power)
                for x, y in ((x0, y0), (x1, y1)):
                    (cx, cy), = sheet.page([(x, y)])
                    sheet.draw.ellipse((cx - r * S, cy - r * S, cx + r * S, cy + r * S), fill=fill)
        out = Image.new('RGBA', line.image.size, colour + (0,))
        for blur, strength in ((12, 1.5), (5, 1.1)):
            glow = Image.new('RGBA', out.size, colour + (0,))
            glow.putalpha(bright.image.getchannel('A').filter(ImageFilter.GaussianBlur(blur * S)).point(
                lambda v, strength=strength: min(255, int(v * strength))))
            out.alpha_composite(glow)
        out.alpha_composite(line.image)
        out = plain(out.resize((line.w, line.h), Image.LANCZOS), colour)
        out.save(os.path.join(OUT, folder, '%d.png' % frame), optimize=True)


# The stand-in car: an estate's side traced from a picture like the add-on's (house_layout.car_point),
# in picture pixels: the roofline from the nose to the tail, the side windows, the wheels' centres.
CAR_TOP = [(69, 250), (72, 214), (79, 203), (99, 190), (129, 176), (169, 167), (209, 163), (219, 161), (249, 145),
           (289, 127), (329, 121), (369, 120), (409, 121), (449, 125), (489, 130), (509, 133), (519, 146), (539, 158),
           (552, 166), (560, 200), (565, 232), (562, 250)]
CAR_WINDOWS = [(252, 166), (292, 131), (330, 125), (420, 124), (470, 128), (500, 134), (503, 150), (494, 166)]
CAR_WHEELS = (165, 470)
CAR_GREEN, CAR_GREEN_DARK = (61, 123, 60, 255), (44, 94, 44, 255)


def car():
    sheet = Sheet(CAR_BOX)
    d = sheet.draw

    def spots(points):
        return sheet.page([car_point(x, y) for x, y in points])

    def circle(x, y, r, fill):
        (cx, cy), = spots([(x, y)])
        d.ellipse((cx - r * CAR_K * S, cy - r * CAR_K * S, cx + r * CAR_K * S, cy + r * CAR_K * S), fill=fill)
    d.polygon(spots(CAR_TOP), fill=CAR_GREEN)
    d.polygon(spots([(70, 236), (565, 236), (562, 250), (69, 250)]), fill=CAR_GREEN_DARK)
    d.polygon(spots(CAR_WINDOWS), fill=(26, 40, 52, 255))
    for x in (352, 458):  # the pillars between the windows
        d.line(spots([(x, 124), (x - 2, 166)]), fill=CAR_GREEN, width=4 * S)
    d.line(spots([(548, 168), (556, 176)]), fill=(225, 50, 60, 255), width=4 * S)   # the tail light
    d.line(spots([(84, 198), (100, 192)]), fill=(235, 240, 245, 255), width=4 * S)  # the headlight
    d.polygon(spots([(200, 178), (214, 178), (214, 186), (200, 186)]), fill=CAR_GREEN_DARK)  # the charging flap
    for x in CAR_WHEELS:
        circle(x, 224, 43, (24, 26, 30, 255))
        circle(x, 224, 30, (196, 200, 206, 255))
        for n in range(10):
            a = n * math.pi / 5
            d.line(spots([(x + 9 * math.cos(a), 224 + 9 * math.sin(a)), (x + 27 * math.cos(a), 224 + 27 * math.sin(a))]),
                   fill=(110, 114, 122, 255), width=S)
        circle(x, 224, 8, (70, 74, 80, 255))
    return sheet.small()


def cable():
    sheet = Sheet(route_box('car'))
    sheet.draw.line(sheet.page(ROUTES['car']), fill=(92, 96, 104, 255), width=4 * S, joint='curve')
    return sheet.small()


def level():
    """A step of the battery's level: white, leaning as the battery's side does."""
    left, top = level_place(0)
    sheet = Sheet((left, top) + LEVEL_SIZE)
    x, _x1, out, z0, _z1 = BATTERY
    foot = z0 + 3 + .6  # LEVEL_FROM, and a hair between the steps
    sheet.area([(x, WALL + 1, foot), (x, WALL + out - 1, foot), (x, WALL + out - 1, foot + LEVEL_STEP - 1.2),
                (x, WALL + 1, foot + LEVEL_STEP - 1.2)], (255, 255, 255))
    return sheet.small()


def arrow(points):
    image = Image.new('RGBA', (22 * S, 56 * S))
    ImageDraw.Draw(image).polygon([(x * S, y * S) for x, y in points], fill=(255, 255, 255, 255))
    return image.resize((22, 56), Image.LANCZOS)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    pictures = {'night': scene(NIGHT), 'day': scene(DAY), 'car': car(), 'cable': cable(), 'level': level(),
                'down': arrow([(4, 23), (18, 23), (11, 34)]), 'up': arrow([(4, 34), (18, 34), (11, 23)])}
    for name, picture in pictures.items():
        left, top, right, foot = picture.getchannel('A').point(lambda v: 255 * (v > 2)).getbbox()
        assert min(left, top) > 0 and right < picture.width and foot < picture.height, \
            '%s.png reaches its edge: %s of %s' % (name, (left, top, right, foot), picture.size)
        picture.save(os.path.join(OUT, name + '.png'), optimize=True)
    for folder, (route, colour, backwards) in FLOWS.items():
        flow_frames(folder, route, colour, backwards)
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
    print('Wrote media/silo/house (%d KB)' % (size // 1024))


if __name__ == '__main__':
    main()
