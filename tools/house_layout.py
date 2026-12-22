"""Where things are on the Home page's picture of the house (tools/make_house.py draws it, tools/build_house.py
places it and pins the numbers to it): one place for the coordinates both need.

The house is a 3D scene seen at an angle from above, without perspective: x runs along its ridges (away to the
right), y from its left side towards the viewer, z up. Its front part (the garage end) stands nearer and lower
than its main one. at() puts a point of the scene on the page.
"""
import math

TURN, RAISE = math.radians(33.7), math.radians(22)  # how far the scene is turned, and how high it's seen from
SCALE, ORIGIN = 1.06, (520, 602)                    # page pixels a unit; where the scene's 0, 0, 0 is on the page
X_ACROSS, X_UP = math.cos(TURN), math.sin(TURN) * math.sin(RAISE)
Y_ACROSS, Y_DOWN = math.sin(TURN), math.cos(TURN) * math.sin(RAISE)
Z_UP = math.cos(RAISE)


def at(x, y, z):
    """A point of the scene, on the page."""
    return (ORIGIN[0] + SCALE * (x * X_ACROSS + y * Y_ACROSS), ORIGIN[1] + SCALE * (y * Y_DOWN - x * X_UP - z * Z_UP))


# The house's two parts: (x0, x1, y0, y1, the eaves' height, the ridge's).
MAIN, FRONT = (0, 494, 0, 332, 224, 377), (-45, 465, 300, 680, 172, 315)
WALL = FRONT[3]                       # y of the wall that faces the viewer: the power's lines run on it
WINDOW = (306, 430, 50, 132)          # x0, x1, z0, z1 on that wall
INVERTER = (158, 178, 84, 126)
BATTERY = (0, 50, 16, 12, 94)         # x0, x1, how far it stands out, z0, z1
HEAT_PUMP = (506, 606, 606, 648, 92)  # x0, x1, y0, y1, height
CHARGER = (640, 662, 62, 100)         # y0, y1, z0, z1 on the garage's wall
DRIVE = (-470, 335, 640)              # out to this x, between these y
POLE = (345, 965)                     # where the grid's cable ends

# The battery's level: a strip up its left side in LEVELS steps, each level.png LEVEL_STEP above the last.
LEVELS = 10
LEVEL_FROM, LEVEL_TO = BATTERY[3] + 3, BATTERY[4] - 3
LEVEL_STEP = (LEVEL_TO - LEVEL_FROM) / float(LEVELS)
LEVEL_SIZE = (18, 20)


def level_place(step):
    """(left, top) of a step's picture on the page."""
    x, y = at(BATTERY[0], WALL, LEVEL_FROM + (step + 1) * LEVEL_STEP)
    return int(round(x)) - 4, int(round(y)) - 3


# The car stands level, side on, on the drive, its nose to the garage. The add-on's picture of it (house.car.picture)
# is 640x360 and faces left, its wheels on row 267 and the car from x 69 to 565: shown mirrored. With none, a
# drawing traced from one stands in (car.png, CAR_BOX).
CAR_W, CAR_AT = 318, at(-215, 520, 0)
CAR_K = CAR_W / 496.0


def car_point(x, y):
    """A point of the car's picture, on the page."""
    return CAR_AT[0] + CAR_W / 2.0 - (x - 69) * CAR_K, CAR_AT[1] - (267 - y) * CAR_K


def page_box(one, other):
    """(left, top, width, height) of two corners, whichever way round."""
    left, top = min(one[0], other[0]), min(one[1], other[1])
    return int(round(left)), int(round(top)), int(round(abs(one[0] - other[0]))), int(round(abs(one[1] - other[1])))


CAR_PICTURE_BOX = page_box(car_point(640, 0), car_point(0, 360))
CAR_BOX = page_box(car_point(577, 112), car_point(61, 272))

# The ways power runs, as points on the page from where it comes from to where it goes. Each is drawn as a dim
# line on the house, and lit while power flows (FLOWS): a glowing line with brighter pulses running along it.
MIDDLE = (INVERTER[2] + INVERTER[3]) / 2.0 + 3
CHARGER_AT, FLAP = at(FRONT[0] - 8, 651, CHARGER[2]), car_point(207, 182)
ROUTES = {
    'solar': [at(168, WALL, FRONT[4] - 4), at(168, WALL, INVERTER[3])],
    'battery': [at(25, WALL + 8, BATTERY[4]), at(25, WALL, MIDDLE), at(INVERTER[0], WALL, MIDDLE)],
    'home': [at(INVERTER[1], WALL, MIDDLE), at(WINDOW[0], WALL, MIDDLE)],
    'grid': [at(POLE[0], POLE[1], 0), at(168, 860, 0), at(168, WALL, 2), at(168, WALL, INVERTER[2])],
    'heat': [at(WINDOW[1], WALL, 22), at(FRONT[1], WALL, 22), at(HEAT_PUMP[0], HEAT_PUMP[3], 22)],
    'car': [CHARGER_AT, (CHARGER_AT[0] - 26, CHARGER_AT[1] + 40), (FLAP[0] + 52, FLAP[1] + 34), FLAP],
}
SUN, STORED, MAINS = (251, 191, 36), (45, 212, 150), (212, 212, 220)
SOLD, WARMTH, CHARGE = (192, 132, 252), (251, 146, 60), (94, 234, 212)
# folder in media/silo/house: (route, colour, against the route's direction). In the colour of where it comes
# from, except what's sold to the grid.
FLOWS = {
    'solar': ('solar', SUN, False),
    'battery-out': ('battery', STORED, False),
    'battery-sun': ('battery', SUN, True),
    'battery-mains': ('battery', MAINS, True),
    'home-battery': ('home', STORED, False),
    'home-sun': ('home', SUN, False),
    'home-mains': ('home', MAINS, False),
    'grid-in': ('grid', MAINS, False),
    'grid-out': ('grid', SOLD, True),
    'heat': ('heat', WARMTH, False),
    'car': ('car', CHARGE, False),
}
# A pulse every PULSE pixels moves one on in FRAMES pictures of FRAME_MS each.
PULSE, FRAMES, FRAME_MS = 60, 10, 70
GLOW = 34  # clear pixels round a route for its glow


def route_box(route):
    """(left, top, width, height) of a route's pictures on the page."""
    xs, ys = [p[0] for p in ROUTES[route]], [p[1] for p in ROUTES[route]]
    left, top = int(min(xs)) - GLOW, int(min(ys)) - GLOW
    return left, top, int(math.ceil(max(xs))) + GLOW - left, int(math.ceil(max(ys))) + GLOW - top


# The picture's part of the page (make_house.py checks it holds all of it): left, top, width, height.
PICTURE = (252, 150, 1300, 860)
