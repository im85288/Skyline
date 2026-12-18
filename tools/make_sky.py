#!/usr/bin/env python3
"""Write media/silo/sky/<sky>.jpg: the Home page's weather backgrounds (KodiConnectForSilo's
house.py names the one for the weather now, silokodi.house.sky; build_house.py shows it
behind the page, under a veil, fading from one to the next).

    uv run --with pillow --with numpy python3 tools/make_sky.py
    uv run --with pillow --with numpy python3 tools/make_sky.py --veiled ../dmb/cameras/sky

Drawn, not photographs: a sky's colours top to bottom, soft fractal clouds, and the
sun's glow, the moon and stars, rain, snow, fog or a storm's light. Each sky is drawn
by day and by night (the add-on chooses by the sunrise and sunset). Fixed seeds, so a
rebuild draws the same pictures.

A soft sky (cloud, fog or a clear day: nothing small or sharp, no stars, rain or snow) is
saved at half size, 960x540: Kodi stretches it to the screen and it draws within 5/255 of
the full one, but loaded it is 2 MB, not 8 MB (every pixel costs 4 bytes); saved at
quality 90, so its grain still keeps the gradients from banding. The camera
server's veiled copies stay full size and as they were (drawn afresh, not read from
these files).
"""
import io
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'media', 'silo', 'sky')
W, H = 1920, 1080

# Each sky: (top colour, bottom colour) by day and by night, clouds (cover 0-1, brightness by
# day and night), and what falls or shines.
SKIES = {
    'clear':  {'day': ((38, 94, 168), (132, 182, 222)), 'night': ((6, 10, 26), (22, 36, 70)),
               'cover': 0.0, 'sun': True, 'stars': True},
    'partly': {'day': ((46, 100, 168), (140, 184, 220)), 'night': ((8, 12, 28), (26, 38, 66)),
               'cover': 0.42, 'cloud': (236, 88), 'sun': True, 'stars': True},
    'cloudy': {'day': ((92, 104, 122), (150, 160, 172)), 'night': ((16, 19, 26), (38, 42, 52)),
               'cover': 0.85, 'cloud': (196, 60)},
    'rain':   {'day': ((66, 76, 92), (112, 122, 136)), 'night': ((12, 14, 20), (30, 34, 44)),
               'cover': 0.9, 'cloud': (150, 48), 'rain': 1.0},
    'pouring': {'day': ((50, 58, 72), (92, 100, 114)), 'night': ((8, 10, 16), (24, 28, 36)),
                'cover': 0.95, 'cloud': (124, 40), 'rain': 2.0},
    'storm':  {'day': ((36, 38, 56), (78, 76, 96)), 'night': ((8, 8, 18), (26, 24, 40)),
               'cover': 0.95, 'cloud': (110, 36), 'rain': 1.4, 'flash': True},
    'snow':   {'day': ((150, 162, 178), (206, 214, 224)), 'night': ((20, 24, 34), (52, 58, 72)),
               'cover': 0.8, 'cloud': (226, 80), 'snow': True},
    'fog':    {'day': ((150, 156, 162), (186, 190, 194)), 'night': ((30, 32, 36), (58, 60, 64)),
               'cover': 0.5, 'cloud': (210, 74), 'fog': True},
}


def gradient(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    return np.array(top, float)[None, None] * (1 - t) + np.array(bottom, float)[None, None] * t * np.ones((1, W, 1))


def noise(rng, scale_px, octaves=5):
    """Soft fractal noise 0-1, feature size about scale_px."""
    total, weight, amp = np.zeros((H, W)), 0.0, 1.0
    size = scale_px
    for _ in range(octaves):
        gw, gh = max(2, int(W / size) + 2), max(2, int(H / size) + 2)
        grid = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
        layer = np.asarray(grid.resize((W, H), Image.BICUBIC), float) / 255
        total += layer * amp
        weight += amp
        amp *= 0.5
        size = max(4, size / 2)
    return total / weight


def blur(a, radius):
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), float) / 255


def soft(sky, night):
    """Nothing small or sharp in it: no stars, rain or snow."""
    return not (night and sky.get('stars')) and not sky.get('rain') and not sky.get('snow')


def skies():
    """Each sky by day and by night: (file name, sky, night, seed)."""
    for k, (name, sky) in enumerate(SKIES.items()):
        for night in (False, True):
            yield '%s-%s.jpg' % (name, 'night' if night else 'day'), sky, night, 1000 + 2 * k + night


def draw(sky, night, seed, full=False):
    """The sky as a picture: a soft one at half size, unless full."""
    rng = np.random.default_rng(seed)
    img = gradient(*sky['night' if night else 'day'])
    yy, xx = np.mgrid[0:H, 0:W]
    if sky.get('sun') and not night:
        # The sun's glow, top middle: the open space between the page's heading and the weather.
        d = np.hypot(xx - W * 0.5, yy - H * 0.075) / W
        glow = np.exp(-(d / 0.22) ** 2)
        img += glow[..., None] * np.array([90, 70, 30])[None, None]
        img += (np.exp(-(d / 0.035) ** 2))[..., None] * np.array([120, 110, 80])[None, None]
    if sky.get('stars') and night:
        stars = np.zeros((H, W))
        n = 900
        sx, sy = rng.integers(0, W, n), rng.integers(0, int(H * 0.75), n)
        stars[sy, sx] = rng.random(n) ** 3
        stars = np.maximum(stars, blur(stars, 1.2) * 3)
        img += stars[..., None] * 200
        # The moon, top middle (as the sun), with a halo.
        d = np.hypot(xx - W * 0.5, yy - H * 0.075)
        img += (np.exp(-(d / 170) ** 2) * 0.25)[..., None] * np.array([120, 130, 160])[None, None]
        img += np.clip((38 - d) / 3, 0, 1)[..., None] * np.array([150, 150, 140])[None, None]
    cover = sky.get('cover', 0)
    if cover:
        n = noise(rng, 520) * 0.75 + noise(rng, 180, 3) * 0.25
        # More cloud higher up; thresholded softly by the cover.
        n = n + (1 - yy / H) * 0.12
        threshold = np.quantile(n, 1 - cover)
        mass = np.clip((n - threshold) / 0.12, 0, 1) ** 1.2
        shade = blur(np.clip(n - threshold, 0, 0.3) / 0.3, 18)  # thicker cloud a little darker underneath
        bright = sky['cloud'][1 if night else 0]
        colour = bright * (1 - 0.28 * shade)
        img = img * (1 - mass[..., None] * 0.9) + (colour * mass)[..., None] * 0.9
    if sky.get('fog'):
        bands = blur(noise(rng, 900, 3), 30)
        haze = (0.35 + 0.4 * (yy / H)) * (0.6 + 0.4 * bands)
        base = 200 if not night else 70
        img = img * (1 - haze[..., None]) + base * haze[..., None]
    if sky.get('rain'):
        layer = Image.new('L', (W, H), 0)
        px = layer.load()
        count = int(2600 * sky['rain'])
        for _ in range(count):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
            length, b = int(rng.integers(18, 46)), int(rng.integers(60, 150))
            for k in range(length):
                xi, yi = x - k // 4, y + k
                if 0 <= xi < W and 0 <= yi < H:
                    px[xi, yi] = max(px[xi, yi], b)
        streaks = np.asarray(layer.filter(ImageFilter.GaussianBlur(0.8)), float) / 255
        img += streaks[..., None] * (110 if not night else 70)
    if sky.get('snow'):
        flakes = np.zeros((H, W))
        n = 2200
        fx, fy = rng.integers(0, W, n), rng.integers(0, H, n)
        flakes[fy, fx] = 0.4 + rng.random(n) * 0.6
        flakes = blur(flakes, 1.6) * 9 + blur(flakes, 4) * 6
        img += np.clip(flakes, 0, 1)[..., None] * (230 if not night else 170)
    if sky.get('flash'):
        d = np.hypot(xx - W * 0.5, yy - H * 0.15) / W
        img += (np.exp(-(d / 0.3) ** 2) * (0.35 if night else 0.25))[..., None] * np.array([150, 150, 210])[None, None]
    if soft(sky, night) and not full:
        img = img.reshape(H // 2, 2, W // 2, 2, 3).mean(axis=(1, 3))  # each 2x2 block's mean
    # A little grain so the gradients don't band on the TV (at the size it's saved).
    img += rng.normal(0, 1.6, img.shape)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def veiled(folder):
    """Each sky as the Home and Cameras pages show it, under build_house.py's veil and scrims (55% black,
    the card scrim at 60% over the top 260 px, flipped, and at 50% over the foot): for the camera server,
    whose grid video is the Cameras page's background (dmb cameras/sky/)."""
    os.makedirs(folder, exist_ok=True)
    scrim = Image.open(os.path.join(ROOT, 'media', 'silo', 'card_scrim.png')).convert('RGBA')

    def shade(height, strength, flip):
        alpha = scrim.getchannel('A').resize((W, height), Image.BILINEAR)
        if flip:
            alpha = alpha.transpose(Image.FLIP_TOP_BOTTOM)
        layer = Image.new('RGBA', (W, height), (0, 0, 0, 0))
        layer.putalpha(alpha.point(lambda a: a * strength // 255))
        return layer
    for name, kind, night, seed in skies():
        # Full size, through the JPEG the skin's files once all were (quality 82), so the copies come out as before.
        jpeg = io.BytesIO()
        draw(kind, night, seed, full=True).save(jpeg, 'JPEG', quality=82, optimize=True)
        sky = Image.open(jpeg).convert('RGBA')
        sky.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 0x8C)))
        sky.alpha_composite(shade(260, 0x99, True), (0, 0))
        sky.alpha_composite(shade(440, 0x80, False), (0, 640))
        sky.convert('RGB').save(os.path.join(folder, name), quality=85, optimize=True)
        print('Wrote %s' % os.path.join(folder, name))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == '--veiled':
        return veiled(sys.argv[2])
    os.makedirs(OUT, exist_ok=True)
    for name, sky, night, seed in skies():
        # A half-size sky at quality 90: at 82 too much of its grain was lost, and on the 4K screen under
        # the veil it showed flatter patches (bands) than the full-size one.
        draw(sky, night, seed).save(os.path.join(OUT, name), quality=90 if soft(sky, night) else 82, optimize=True)
        print('Wrote media/silo/sky/%s' % name)


if __name__ == '__main__':
    main()
