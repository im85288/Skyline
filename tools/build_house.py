#!/usr/bin/env python3
"""Write the Home page (KodiConnectForSilo's house.py):

    python3 tools/build_house.py

- xml/Custom_1178_SiloHouse.xml: the house at a glance, full screen, from the bar's house button, under the same
  heading as the Cameras page, on the weather's sky. The house (tools/make_house.py) is seen at an angle, dark with
  its window lit, or light by day, with each number pinned to its part: solar, the home, the heat pump, the car, the
  battery and the grid, dim while there's none. Power flowing now is a glowing line that runs the way it goes, in the
  colour of where it comes from. Along the foot, a line of words: what's planned now and next, and today so far.
  Anything needing attention shows in amber under the heading. Read-only; Back closes it. The add-on publishes every
  value as text (silokodi.house.*) and asks again every 30 s while it shows.
- xml/Variables.xml: the battery's level's colour (SiloHouseBatteryColour) and the picture for the time of day
  (SiloHousePicture).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_layout import (CAR_AT, CAR_BOX, CAR_PICTURE_BOX, FLOWS, FRAME_MS, FRONT, HEAT_PUMP, LEVEL_SIZE,  # noqa: E402
                          LEVELS, ORIGIN, PICTURE, POLE, SCALE, WALL, WINDOW, at, level_place, route_box)
from skyline_common import HINT_DIM, ROOT, SAFE_X, TEXT, TEXT_DIM, write_section  # noqa: E402

PAGE = 1178
FOCUS = 1781
SKY_VEIL = '8C000000'   # the weather background's veil (55% black): the sky shows, the words stay readable
PIN = '99D4D4D8'        # the thin line from a number to its part of the house
PIN_TOP = 872           # where the numbers under the house start
FOOT_TOP, FOOT_H = 984, 40
AMBER, GREEN = 'FFE8A33D', 'FF34D399'
# Predbat's kinds as colours (dmb plan_chart.py's bands, brighter).
KIND_COLOURS = (('charge', 'FF60A5FA'), ('hold', 'FFA1A1AA'), ('export', 'FFC084FC'), ('demand', TEXT))
WEATHER_ICON = 'weather/small/%s.png'  # Kodi's weather codes (house.py's ICONS)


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


def flowing(route, way='in'):
    """Power runs along a route now, into the house ('in': the heat pump's and the car's only way too) or out of it."""
    return 'String.IsEqual(%s,%s)' % (prop('flow.' + route), way)


VARIABLES_START = '    <!-- Silo Skyline Home page (tools/build_house.py) -->\n'
VARIABLES_END = '    <!-- end Silo Skyline Home page -->\n'


def variables():
    """The battery's level's colour, one for all its steps, and the house by day or by night."""
    level = prop('battery.level')
    return '''    <!-- The battery's level: red under 20%%, amber under 50%%, else green. -->
    <variable name="SiloHouseBatteryColour">
        <value condition="Integer.IsLess(%s,20)">FFF87171</value>
        <value condition="Integer.IsLess(%s,50)">FFFBBF24</value>
        <value>%s</value>
    </variable>
    <variable name="SiloHousePicture">
        <value condition="String.EndsWith(%s,-day)">silo/house/day.png</value>
        <value>silo/house/night.png</value>
    </variable>
''' % (level, level, GREEN, prop('sky'))


def picture(name, box, extra=''):
    left, top, w, h = box
    return image(left, top, w, h, name if name.startswith('$') else 'silo/house/%s.png' % name, 'FFFFFFFF', extra)


def car():
    """The car on the drive: the add-on's picture of it (house.car.picture, side on and facing left), turned to face
    the garage; with none, a drawn one stands in. The charger's cable runs to it while it's plugged in."""
    left, top, w, h = CAR_PICTURE_BOX
    address = prop('car.picture')
    return '''
                <control type="image">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <aspectratio>stretch</aspectratio>
                    <texture flipx="true" background="true">$INFO[%s]</texture>
                    <visible>!String.IsEmpty(%s)</visible>
                </control>''' % (left, top, w, h, address, address) + (
        picture('car', CAR_BOX, visible('String.IsEmpty(%s)' % address))
        + picture('cable', route_box('car'), visible(shown('car.plugged'))))


def flow_conditions():
    """{folder of house_layout.FLOWS: when it shows}. What the home uses, and what charges the battery, is in the
    colour of where it comes from: the battery first, then the sun, then the grid."""
    sun, stored, mains = flowing('solar'), flowing('battery'), flowing('grid')
    charging = flowing('battery', 'out')
    return {'solar': sun, 'battery-out': stored, 'grid-in': mains, 'grid-out': flowing('grid', 'out'),
            'battery-sun': '%s + %s + !%s' % (charging, sun, mains),
            'battery-mains': '%s + [!%s | %s]' % (charging, sun, mains),
            'home-battery': stored,
            'home-sun': '%s + !%s' % (sun, stored),
            'home-mains': '%s + !%s + !%s' % (mains, stored, sun),
            'heat': flowing('heat'), 'car': flowing('car')}


def house():
    """The house with the battery's level and the car, and over them the power flowing now (FLOWS): each way's
    pictures played in a loop."""
    out = picture('$VAR[SiloHousePicture]', PICTURE)
    for step in range(LEVELS):
        out += image(*(level_place(step) + LEVEL_SIZE + ('silo/house/level.png', '$VAR[SiloHouseBatteryColour]', visible(
            'Integer.IsGreater(%s,%d)' % (prop('battery.level'), step * 100 // LEVELS)))))
    out += car()
    conditions = flow_conditions()
    for folder, (route, _colour, _backwards) in FLOWS.items():
        left, top, w, h = route_box(route)
        out += '''
                <control type="multiimage">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <imagepath>silo/house/%s/</imagepath>
                    <timeperimage>%d</timeperimage>
                    <fadetime>0</fadetime>
                    <randomize>false</randomize>
                    <loop>yes</loop>
                    <aspectratio>stretch</aspectratio>
                    <visible>%s</visible>
                </control>''' % (left, top, w, h, folder, FRAME_MS, conditions[folder])
    return out


CENTRED = '\n                    <align>center</align>'


def number(x, top, text, lit=''):
    """A pinned value, dim unless lit (a condition)."""
    def one(color, extra=''):
        return label(x - 150, top + 30, 300, 56, text, 'silo_osd_title', color,
                     CENTRED + '\n                    <aligny>center</aligny>' + extra)  # level with the battery's row
    return one(TEXT, visible(lit)) + one(HINT_DIM, visible('!' + lit)) if lit else one(TEXT)


def pin(part, top, heading, key, inner=None, lit=''):
    """A number pinned to its part of the house (a point on the page): its heading and value (or inner), centred over
    it from top, or under it, and a thin line between them. Nothing while the value isn't known."""
    x, y = int(round(part[0])), int(round(part[1]))
    start, end = (y + 10, top - 8) if top > y else (top + 90, y)
    return '''
            <control type="group">
                <visible>%s</visible>%s
            </control>''' % (shown(key), image(x - 1, start, 2, end - start, 'colors/white.png', PIN)
                              + label(x - 150, top, 300, 30, heading, 'silo_detail', TEXT_DIM, CENTRED)
                              + (inner or number(x, top, '$INFO[%s]' % prop(key), lit)))


def words(text, font, color, h, extra=''):
    """A label as wide as its text, for a line of them (row())."""
    return '''
                <control type="label">
                    <width>auto</width><height>%d</height>
                    <aligny>center</aligny>
                    <font>%s</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>%s
                </control>''' % (h, font, color, text, extra)


def row(x, y, w, h, gap, inner, extra=''):
    return '''
            <control type="grouplist">
                <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                <orientation>horizontal</orientation>
                <itemgap>%d</itemgap>%s%s
            </control>''' % (x, y, w, h, gap, extra, inner)


def battery_number(x, top):
    """The battery's level and, while power runs, an arrow (down as it empties, up as it fills) and how much."""
    arrows = ''.join('''
                <control type="image">
                    <width>22</width><height>56</height>
                    <texture colordiffuse="%s">silo/house/%s.png</texture>
                    <visible>%s</visible>
                </control>''' % (GREEN, name, flowing('battery', way)) for name, way in (('down', 'in'), ('up', 'out')))
    return row(x - 200, top + 30, 400, 56, 10,
               words('$INFO[%s]' % prop('battery'), 'silo_osd_title', TEXT, 56) + arrows
               + words('$INFO[%s]' % prop('battery.power'), 'silo_osd_title', TEXT, 56, visible(shown('battery.power'))),
               CENTRED)


def pins():
    """The numbers over the house and under it."""
    roof = at(110, (FRONT[2] + FRONT[3]) / 2 + 100, 252)
    window = at((WINDOW[0] + WINDOW[1]) / 2 + 32, WALL, WINDOW[3] - 4)
    x0, x1, y0, y1, height = HEAT_PUMP
    pump = at((x0 + x1) / 2 + 24, (y0 + y1) / 2, height)
    ridge = at(FRONT[1], (FRONT[2] + FRONT[3]) / 2, FRONT[5])[1]  # the near roof's far corner
    battery = at(25, WALL + 13, 0)
    return (pin(roof, int(ORIGIN[1] - 352 * SCALE), 'Solar', 'solar', lit=flowing('solar'))
            + pin(window, int(ridge) - 128, 'Home', 'home')
            + pin(pump, int(ridge) - 20, 'Heat pump', 'heat_pump', lit=flowing('heat'))
            + pin(CAR_AT, PIN_TOP, 'Car', 'car')
            + pin(battery, PIN_TOP, 'Battery', 'battery', battery_number(int(round(battery[0])), PIN_TOP))
            + pin(at(POLE[0], POLE[1], 0), PIN_TOP, 'Grid', 'grid',
                  lit='[%s | %s]' % (flowing('grid'), flowing('grid', 'out'))))


def foot():
    """Along the foot: what's planned now and next, and today so far; a free session, over it."""
    def heading(text, key):
        return words(text, 'silo_detail', HINT_DIM, FOOT_H, visible(shown(key)))

    def plan(key, subs):
        return (''.join(words('$INFO[%s]' % prop(key), 'silo_card_title', color, FOOT_H,
                              visible('String.IsEqual(%s,%s)' % (prop(key + '.kind'), kind)))
                        for kind, color in KIND_COLOURS)
                + words(subs, 'silo_detail', TEXT_DIM, FOOT_H, visible(shown(key))) + space(key))

    def space(key):
        return '''
                <control type="group">
                    <width>18</width><height>%d</height>
                    <visible>%s</visible>
                </control>''' % (FOOT_H, shown(key))
    free = prop('free')
    return (row(SAFE_X, FOOT_TOP, 1920 - 2 * SAFE_X, FOOT_H, 10,  # its longest words just fit the page
                heading('Now', 'plan.now') + plan('plan.now', '$INFO[%s]' % prop('plan.now.sub'))
                + heading('Next', 'plan.next')
                + plan('plan.next', '$INFO[%s]$INFO[%s, · ]' % (prop('plan.next.sub'), prop('plan.next.sub2')))
                + heading('Today', 'today.line') + words('$INFO[%s]' % prop('today.line'), 'silo_detail', TEXT, FOOT_H))
            + label(SAFE_X, FOOT_TOP - 44, 460, 36, '$INFO[%s,Free power ,]' % free, 'silo_card_title', GREEN,
                    visible('!String.IsEmpty(%s) + !String.IsEqual(%s,None)' % (free, free))))


def sky_group(condition):
    """The weather now as a page's sky (media/silo/sky, tools/make_sky.py; the add-on's house.sky, by day or
    night), fading from one to the next, under a veil that keeps the words readable: darker at the top (the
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
        <control type="group">%(notes)s%(house)s%(pins)s%(foot)s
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
       'house': house(), 'pins': pins(), 'foot': foot()}


if __name__ == '__main__':
    name = 'Custom_%d_SiloHouse.xml' % PAGE
    with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
        handle.write(page())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), VARIABLES_START, VARIABLES_END,
                  VARIABLES_START + variables() + VARIABLES_END, '</includes>')
    print('Wrote xml/%s and its two variables in xml/Variables.xml' % name)
