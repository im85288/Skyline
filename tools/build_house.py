#!/usr/bin/env python3
"""Write the Home page (KodiConnectForSilo's house.py):

    python3 tools/build_house.py

- xml/Custom_1178_SiloHouse.xml: the house at a glance, full screen, from the bar's
  house button, under the same heading as the Cameras page, on the weather's sky. A drawn
  house in the middle (tools/make_house.py) with moving dots for the power flowing now:
  from the panels, the battery or the grid into the house, back to the battery or the
  grid, to the heat pump and the car. Four tiles each side, each with a thin line to its
  part of the house: solar, the home, heating and the car on the left; what Predbat does
  now and next, the battery and the grid on the right. Anything needing attention shows
  in amber under the heading. Read-only; Back closes it. The add-on publishes every value
  as text (silokodi.house.*) and asks again every 30 s while it shows.
- xml/Variables.xml: the battery bar's colour (SiloHouseBatteryColour).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_layout import (CABLE_BOX, CAR_BOX, CAR_PICTURE_BOX, FRAME_MS, GAP, PIC_W, PIC_X, PIC_Y,  # noqa: E402
                          ROUTES, TILE_H, TILE_W, TOP, WAYS, route_box)
from skyline_common import HINT_DIM, ROOT, SAFE_X, TEXT, TEXT_DIM, write_section  # noqa: E402

PAGE = 1178
FOCUS = 1781
TILE_FILL = '14FFFFFF'  # 8% white, as the panel's tiles were
SKY_VEIL = '8C000000'   # the weather background's veil (55% black): the sky shows, the tiles stay readable
PAD = 24
LINE_H = 30
AMBER, GREEN = 'FFE8A33D', 'FF34D399'
# Predbat's kinds as colours (dmb plan_chart.py's bands, brighter).
KIND_COLOURS = (('charge', 'FF60A5FA'), ('hold', 'FFA1A1AA'), ('export', 'FFC084FC'), ('demand', TEXT))
WEATHER_ICON = 'weather/small/%s.png'  # Kodi's weather codes (house.py's ICONS)
BAR_SEGMENTS, BAR_GAP = 20, 3


def prop(name):
    return 'Window(Home).Property(silokodi.house.%s)' % name


def shown(name):
    return '!String.IsEmpty(%s)' % prop(name)


def label(x, y, w, h, text, font, color, extra=''):
    return '''
                <control type="label">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <font>%s</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>%s
                </control>''' % (x, y, w, h, font, color, text, extra)


def visible(condition):
    return '\n                    <visible>%s</visible>' % condition


def image(x, y, w, h, texture, color, extra=''):
    return '''
                <control type="image">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <texture colordiffuse="%s">%s</texture>%s
                </control>''' % (x, y, w, h, color, texture, extra)


def tile(x, y, h, heading, inner):
    return '''
            <control type="group">
                <left>%d</left><top>%d</top>
                <control type="image">
                    <width>%d</width><height>%d</height>
                    <texture border="30" colordiffuse="%s">silo/pill.png</texture>
                </control>%s%s
            </control>''' % (x, y, TILE_W, h, TILE_FILL,
                             label(PAD, 18, TILE_W - 2 * PAD, 30, heading, 'silo_detail', HINT_DIM), inner)


def value(key, color=TEXT, extra=''):
    return label(PAD, 50, TILE_W - 2 * PAD, 56, '$INFO[%s]' % prop(key), 'silo_osd_title', color, extra)


def lines(keys, top=104, step=LINE_H):
    return ''.join(label(PAD, top + n * step, TILE_W - 2 * PAD, 30, '$INFO[%s]' % prop(key), 'silo_detail',
                         TEXT_DIM) for n, key in enumerate(keys))


def kind_value(key):
    """The plan's action in its kind's colour: one label a kind."""
    return ''.join(value(key, color, visible('String.IsEqual(%s,%s)' % (prop(key + '.kind'), kind)))
                   for kind, color in KIND_COLOURS)


def battery_bar(top):
    """The battery as 20 segments, lit up to its level in SiloHouseBatteryColour."""
    width = TILE_W - 2 * PAD
    seg = (width - (BAR_SEGMENTS - 1) * BAR_GAP) / float(BAR_SEGMENTS)
    level = prop('battery.level')
    out = ''
    for n in range(BAR_SEGMENTS):
        x = PAD + int(round(n * (seg + BAR_GAP)))
        w = int(round(seg))
        out += image(x, top, w, 8, 'colors/white.png', '26FFFFFF')
        out += image(x, top, w, 8, 'colors/white.png', '$VAR[SiloHouseBatteryColour]',
                     visible('Integer.IsGreater(%s,%d)' % (level, n * 100 // BAR_SEGMENTS)))
    return out


VARIABLES_START = '    <!-- Silo Skyline Home page (tools/build_house.py) -->\n'
VARIABLES_END = '    <!-- end Silo Skyline Home page -->\n'


def variables():
    """The battery bar's colour, one for all its lit segments (one image each, not one per colour)."""
    level = prop('battery.level')
    return '''    <!-- The battery bar: red under 20%%, amber under 50%%, else green. -->
    <variable name="SiloHouseBatteryColour">
        <value condition="Integer.IsLess(%s,20)">FFF87171</value>
        <value condition="Integer.IsLess(%s,50)">FFFBBF24</value>
        <value>%s</value>
    </variable>
''' % (level, level, GREEN)


def column(x, tiles):
    return ''.join(tile(x, TOP + n * (TILE_H + GAP), TILE_H, heading, inner) for n, (heading, inner) in enumerate(tiles))


def car_inner():
    picture_w, picture_h = 160, 90  # Porsche's 640x360, transparent
    return (value('car') + image(TILE_W - PAD - picture_w, 34, picture_w, picture_h, '$INFO[%s]' % prop('car.picture'),
                                 'FFFFFFFF', '\n                    <aspectratio>keep</aspectratio>')
            + lines(['car.sub']) + label(PAD, 104 + LINE_H, TILE_W - 2 * PAD, 30, '$INFO[%s]' % prop('car.age'),
                                         'silo_detail', HINT_DIM))


def now_inner():
    """What Predbat does now, then a free session if there is one, else the plan's lowest point."""
    free = '!String.IsEmpty(%s) + !String.IsEqual(%s,None)' % (prop('free'), prop('free'))
    return (kind_value('plan.now') + lines(['plan.now.sub'])
            + label(PAD, 104 + LINE_H, TILE_W - 2 * PAD, 30, '$INFO[%s,Free power ,]' % prop('free'), 'silo_detail',
                    GREEN, visible(free))
            + label(PAD, 104 + LINE_H, TILE_W - 2 * PAD, 30, '$INFO[%s]' % prop('plan.lowest'), 'silo_detail',
                    TEXT_DIM, visible('![%s]' % free)))


def tiles():
    left = column(SAFE_X, (('Solar', value('solar', 'FFF5C451') + lines(['solar.sub', 'solar.sub2'])),
                           ('Home', value('home') + lines(['home.sub', 'home.sub2'])),
                           ('Heating', value('heating') + lines(['heating.sub', 'heating.sub2'])),
                           ('Car', car_inner())))
    right = column(1920 - SAFE_X - TILE_W, (('Now', now_inner()),
                                            ('Next', kind_value('plan.next')
                                             + lines(['plan.next.sub', 'plan.next.sub2'])),
                                            ('Battery', value('battery') + lines(['battery.sub']) + battery_bar(150)),
                                            ('Grid', value('grid') + lines(['grid.sub', 'grid.sub2']))))
    return left + right


def car():
    """The car on the drive: the add-on's picture of it (house.car.picture, side on and facing left), turned
    to face the charger; with none, a drawn one stands in. The charger's cable lies over either."""
    picture = prop('car.picture')
    left, top, w, h = CAR_PICTURE_BOX
    out = '''
                <control type="image">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <aspectratio>stretch</aspectratio>
                    <texture flipx="true" background="true">$INFO[%s]</texture>
                    <visible>!String.IsEmpty(%s)</visible>
                </control>''' % (left, top, w, h, picture, picture)
    for name, (left, top, w, h), condition in (('car', CAR_BOX, 'String.IsEmpty(%s)' % picture),
                                               ('cable', CABLE_BOX, '')):
        out += '''
                <control type="image">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <texture>silo/house/%s.png</texture>%s
                </control>''' % (left, top, w, h, name,
                                 '\n                    <visible>%s</visible>' % condition if condition else '')
    return out


def house():
    """The drawn house with the car on its drive, and over them each route's moving dots while power flows
    that way (house.flow.<route> is 'in' or 'out'): a few frames played in a loop."""
    flows = ''
    for route, ways in WAYS.items():
        left, top, w, h = route_box(ROUTES[route])
        for way, (folder, _colour, _backwards) in ways.items():
            flows += '''
                <control type="multiimage">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <imagepath>silo/house/%s/</imagepath>
                    <timeperimage>%d</timeperimage>
                    <fadetime>0</fadetime>
                    <randomize>false</randomize>
                    <loop>yes</loop>
                    <aspectratio>stretch</aspectratio>
                    <visible>String.IsEqual(%s,%s)</visible>
                </control>''' % (left, top, w, h, folder, FRAME_MS, prop('flow.' + route), way)
    return '''
            <control type="group">
                <left>%d</left><top>%d</top>
                <control type="image">
                    <!-- Only the picture's rows (make_house.py's HOUSE_TOP, HOUSE_H): clear above and below. -->
                    <top>89</top><width>%d</width><height>704</height>
                    <texture>silo/house/house.png</texture>
                </control>%s%s
            </control>''' % (PIC_X, PIC_Y, PIC_W, car(), flows)


def sky_group(condition):
    """The weather now as a page's sky (media/silo/sky, tools/make_sky.py; the add-on's house.sky, by day or
    night), fading from one to the next, under a veil that keeps the tiles readable: darker at the top (the
    heading) and towards the foot. The camera server draws the same into its grid (make_sky.py --veiled)."""
    return '''        <control type="group">
            <visible>%(visible)s</visible>
            <animation effect="fade" start="0" end="100" time="600">WindowOpen</animation>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                <fadetime>900</fadetime>
                <texture background="true">$INFO[%(sky)s,silo/sky/,.jpg]</texture>
            </control>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                <texture colordiffuse="%(veil)s">colors/black.png</texture>
            </control>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>260</height>
                <texture flipy="true" colordiffuse="99000000">silo/card_scrim.png</texture>
            </control>
            <control type="image">
                <left>0</left><top>640</top><width>1920</width><height>440</height>
                <texture colordiffuse="80000000">silo/card_scrim.png</texture>
            </control>
        </control>''' % {'visible': condition, 'sky': prop('sky'), 'veil': SKY_VEIL}


def page():
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_house.py: edit that, not this. -->
<!-- The Home page: the house at a glance (KodiConnectForSilo's house.py publishes
     silokodi.house.*, read from Home Assistant and Predbat through the camera server). -->
<window id="%(page)d">
    <defaultcontrol always="true">%(focus)d</defaultcontrol>
    <backgroundcolor>SkylineBackground</backgroundcolor>
    <controls>
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="SkylineBackground">colors/white.png</texture>
        </control>
%(sky)s
        <include content="SiloFrame">
            <param name="title">Home</param>
            <param name="sub">$INFO[%(updated)s,Updated ,]</param>
        </include>
        <!-- The weather now, beside the clock: its icon, temperature, condition and the day's high and low. -->
        <control type="group">
            <left>1236</left><top>44</top>
            <visible>%(weather_shown)s</visible>%(weather)s
        </control>
        <control type="group">%(notes)s%(house)s%(tiles)s
        </control>
        <!-- Nothing to choose: Back closes it. -->
        <control type="button" id="%(focus)d">
            <width>1</width><height>1</height>
            <label />
            <texturefocus /><texturenofocus />
            <onclick>noop</onclick>
            <onleft>noop</onleft><onright>noop</onright><onup>noop</onup><ondown>noop</ondown>
        </control>
    </controls>
</window>
''' % {'page': PAGE, 'focus': FOCUS, 'updated': prop('updated'),
       'sky': sky_group(shown('sky')),
       # Under the heading: Home Assistant not answering, else anything needing attention, in amber.
       'notes': (label(170, 148, 1300, 36, "Home Assistant isn't answering: these may be old", 'silo_detail', AMBER,
                       visible(shown('error')))
                 + label(170, 148, 1300, 36, '$INFO[%s]' % prop('alerts'), 'silo_detail', AMBER,
                         visible('String.IsEmpty(%s)' % prop('error')))),
       'weather_shown': shown('outside'),
       'weather': (image(0, 6, 84, 84, WEATHER_ICON % '$INFO[%s]' % prop('outside.icon'), 'FFFFFFFF',
                         '\n                    <aspectratio>keep</aspectratio>' + visible(shown('outside.icon')))
                   + label(96, 2, 260, 66, '$INFO[%s]' % prop('outside'), 'silo_osd_title', TEXT)
                   + label(96, 62, 300, 36, '$INFO[%s]' % prop('outside.sub'), 'silo_detail', TEXT_DIM)),
       'house': house(), 'tiles': tiles()}


if __name__ == '__main__':
    name = 'Custom_%d_SiloHouse.xml' % PAGE
    with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
        handle.write(page())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), VARIABLES_START, VARIABLES_END,
                  VARIABLES_START + variables() + VARIABLES_END, '</includes>')
    print('Wrote xml/%s and its battery colour in xml/Variables.xml' % name)
