#!/usr/bin/env python3
"""Write media/silo/page_material.jpg: the Material theme's picture behind the pages without artwork
(SiloPage, tools/build_frame.py): soft glows of purple and teal over the theme's page colour.

    uv run --no-project --with pillow --with numpy python tools/make_theme_page.py

Drawn, not a photograph, with a fixed seed, so a rebuild draws the same picture. Saved at half size: it is soft
all over, and loaded it is 2 MB instead of 8 MB. Its grain, one step of the eight bits, keeps the glows from
showing as bands.
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 960, 540
PAGE = (29, 30, 43)  # colors/Material.xml's SkylineBackground
# Each glow: its middle and reach as parts of the screen's width and height, and its colour.
GLOWS = (((.42, .55), .55, (122, 58, 138)), ((.95, .35), .55, (28, 96, 104)), ((.05, .15), .50, (48, 44, 96)),
         ((.62, 1.05), .50, (70, 40, 104)), ((.15, 1.0), .45, (24, 70, 88)))
STRENGTH = .72


def main():
    y, x = np.mgrid[0:H, 0:W].astype(float)
    x, y = x / W, y / H
    page = np.ones((H, W, 3)) * PAGE
    for (cx, cy), reach, colour in GLOWS:
        near = np.clip(1 - np.hypot(x - cx, (y - cy) * H / W * 1.4) / reach, 0, 1)
        near = (near * near * (3 - 2 * near) * STRENGTH)[..., None]
        page += (np.array(colour) - page) * near
    page += np.random.default_rng(1).uniform(-1, 1, (H, W, 1))
    out = os.path.join(ROOT, 'media', 'silo', 'page_material.jpg')
    Image.fromarray(np.clip(page.round(), 0, 255).astype('uint8')).save(out, quality=92)
    print(out, os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    main()
