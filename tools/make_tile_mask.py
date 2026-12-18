#!/usr/bin/env python3
"""The Cameras page's tile shape: a 576x324 rounded rectangle with silo/card_corners.png's corners (border 24),
for the tiles over the weather's sky (they were rounded by painting the corners in the page's colour):

    uv run --with pillow python3 tools/make_tile_mask.py [../dmb/cameras/sky/tile-mask.png]

- media/silo/camera_tile_mask.png: white, the shape as alpha; the page's stills use it as their diffuse.
- media/silo/camera_tile_scrim.png: the tile's shade behind its name (card_scrim.png over its foot, SCRIM_H),
  cut to the same shape, so it doesn't square off the bottom corners.
- with a path, the same shape in grey for the camera server, which rounds its grid's tiles with it
  (dmb cameras/cameras.py: alphamerge).
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, BORDER = 576, 324, 24  # the grid's tiles (build_cameras.py's TILE_W, TILE_H)
SCRIM_H = 96


def shape():
    """card_corners.png stretched as Kodi does with border 24, inverted: opaque inside, clear in the corners."""
    corners = Image.open(os.path.join(ROOT, 'media', 'silo', 'card_corners.png')).getchannel('A')
    cw, ch = corners.size
    out = Image.new('L', (W, H), 0)
    b = BORDER
    pieces = (((0, 0, b, b), (0, 0, b, b)), ((cw - b, 0, cw, b), (W - b, 0, W, b)),
              ((0, ch - b, b, ch), (0, H - b, b, H)), ((cw - b, ch - b, cw, ch), (W - b, H - b, W, H)),
              ((b, 0, cw - b, b), (b, 0, W - b, b)), ((b, ch - b, cw - b, ch), (b, H - b, W - b, H)),
              ((0, b, b, ch - b), (0, b, b, H - b)), ((cw - b, b, cw, ch - b), (W - b, b, W, H - b)),
              ((b, b, cw - b, ch - b), (b, b, W - b, H - b)))
    for source, (x0, y0, x1, y1) in pieces:
        out.paste(corners.crop(source).resize((x1 - x0, y1 - y0), Image.BILINEAR), (x0, y0))
    return out.point(lambda a: 255 - a)


def main():
    alpha = shape()
    mask = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    mask.putalpha(alpha)
    mask.save(os.path.join(ROOT, 'media', 'silo', 'camera_tile_mask.png'), optimize=True)
    print('Wrote media/silo/camera_tile_mask.png')
    gradient = Image.open(os.path.join(ROOT, 'media', 'silo', 'card_scrim.png')).getchannel('A')
    shade = Image.new('L', (W, H), 0)
    shade.paste(gradient.resize((W, SCRIM_H), Image.BILINEAR), (0, H - SCRIM_H))
    scrim = Image.new('RGBA', (W, H), (255, 255, 255, 0))
    scrim.putalpha(Image.composite(shade, Image.new('L', (W, H), 0), alpha))
    scrim.save(os.path.join(ROOT, 'media', 'silo', 'camera_tile_scrim.png'), optimize=True)
    print('Wrote media/silo/camera_tile_scrim.png')
    if len(sys.argv) > 1:
        alpha.save(sys.argv[1], optimize=True)
        print('Wrote %s' % sys.argv[1])


if __name__ == '__main__':
    main()
