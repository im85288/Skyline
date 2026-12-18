"""Where things are on the Home page's house picture (tools/make_house.py draws it, tools/build_house.py
places it): one place for the coordinates both need.

The picture fills the space between the page's two columns of tiles, PIC_W x PIC_H at PIC_X, PIC_Y.
Its own coordinates run from its top left corner.
"""
from skyline_common import SAFE_X

TILE_W, GAP, COL_GAP = 400, 24, 32
TOP, BOTTOM = 196, 1016
TILE_H = (BOTTOM - TOP - 3 * GAP) // 4
PIC_X = SAFE_X + TILE_W + COL_GAP
PIC_Y = TOP
PIC_W = 1920 - 2 * PIC_X
PIC_H = BOTTOM - TOP


def tile_mid(row):
    """The middle of a row of tiles, in the picture's coordinates."""
    return row * (TILE_H + GAP) + TILE_H // 2


# The picture is drawn in scene coordinates (tools/make_house.py) and placed by place(): scaled by
# SCENE_K about SCENE_ANCHOR, which lands on PIC_ANCHOR.
SCENE_K, SCENE_ANCHOR, PIC_ANCHOR = 1.2, (450, 800), (440, 792)


def place(point):
    """A scene point in the picture's coordinates."""
    return (PIC_ANCHOR[0] + (point[0] - SCENE_ANCHOR[0]) * SCENE_K,
            PIC_ANCHOR[1] + (point[1] - SCENE_ANCHOR[1]) * SCENE_K)


# The thin lines from each tile to its part of the picture: (side, row, elbow x in the picture, the part
# in scene coordinates).
CONNECTORS = {
    'solar': ('left', 0, 250, (372, 330)),
    'home': ('left', 1, 220, (318, 500)),
    'heating': ('left', 2, 110, (205, 612)),
    'car': ('left', 3, 40, (150, 716)),
    'battery': ('right', 2, 760, (668, 572)),
    'grid': ('right', 3, 850, (760, 640)),
}


def connector(name):
    """A connector's points in the picture, from the tile's edge."""
    side, row, elbow, part = CONNECTORS[name]
    y = tile_mid(row)
    return [(0 if side == 'left' else PIC_W, y), (elbow, y), place(part)]


# The routes power takes, each drawn as moving dots (frames in media/silo/house/<route>-<way>/),
# listed in scene coordinates from the source into the house; 'out' plays them the other way.
SCENE_ROUTES = {
    'solar': [(450, 372), (450, 566)],
    'battery': [(624, 668), (492, 668)],
    'grid': [(692, 400), (650, 446), (612, 466)],
    'heat': [(330, 652), (262, 652)],               # the house to the heat pump
    'car': [(318, 664), (306, 700), (280, 738)],    # the house's charger to the car
}
ROUTES = {name: [tuple(int(round(v)) for v in place(p)) for p in points] for name, points in SCENE_ROUTES.items()}
ROUTE_COLOURS = {'solar': (245, 196, 81), 'battery': (52, 211, 153), 'grid-in': (161, 161, 170),
                 'grid-out': (192, 132, 252), 'heat': (251, 146, 60), 'car': (94, 234, 212)}
DOT_R, DOT_STEP, FRAMES, FRAME_MS = 5, 26, 8, 70
ROUTE_PAD = DOT_R + 6


def route_box(points):
    """(left, top, width, height) of a route's frames, in the picture's coordinates."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    left, top = min(xs) - ROUTE_PAD, min(ys) - ROUTE_PAD
    return left, top, max(xs) + ROUTE_PAD - left, max(ys) + ROUTE_PAD - top


# Which frames each route uses for each way it can run: (folder, colour key, reversed).
WAYS = {
    'solar': {'in': ('solar-in', 'solar', False)},
    'battery': {'in': ('battery-in', 'battery', False), 'out': ('battery-out', 'battery', True)},
    'grid': {'in': ('grid-in', 'grid-in', False), 'out': ('grid-out', 'grid-out', True)},
    'heat': {'in': ('heat-in', 'heat', False)},
    'car': {'in': ('car-in', 'car', False)},
}
