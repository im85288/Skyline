#!/usr/bin/env python3
"""Write the Home page (KodiConnectForSilo's house.py):

    python3 tools/build_house.py

- xml/Custom_1178_SiloHouse.xml: the house at a glance, full screen, from the bar's
  house button, laid out as the Cameras page under the same heading. Four tiles across
  the top (the battery, what Predbat is doing now, what it does next, the day's bill),
  Predbat's plan as a chart the camera server draws (dmb cameras/plan_chart.py) with its
  times and coming steps, and four tiles below (power now, today's energy, heating and
  hot water, the car). Anything needing attention shows in amber under the heading.
  Read-only; Back closes it. The add-on publishes every value as text
  (silokodi.house.*) and asks again every 30 s while it shows.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import HINT_DIM, ROOT, SAFE_X, TEXT, TEXT_DIM  # noqa: E402

PAGE = 1178
FOCUS = 1781
LEFT, WIDTH, GAP = SAFE_X, 1920 - 2 * SAFE_X, 24
TILE_W = (WIDTH - 3 * GAP) // 4
TOP_Y, TOP_H = 196, 180                        # the plan's summary tiles
PLAN_Y, PLAN_H = TOP_Y + TOP_H + GAP, 350      # the chart
LOW_Y = PLAN_Y + PLAN_H + GAP                  # the tiles below
LOW_H = 1016 - LOW_Y
TILE_FILL = '14FFFFFF'  # 8% white, as the panel's tiles were
SKY_VEIL = '8C000000'   # the weather background's veil (55% black): the sky shows, the tiles stay readable
PAD = 24
LINE_H = 32
# The chart: the camera server draws it CHART_W x CHART_H, starting on a 3-hour mark and
# spanning 27 hours (plan_chart.py); its 0-100% runs from CHART_INSET below its top to as
# far above its bottom. Kodi writes the times under it and the percentages beside it.
SCALE_W = 92
CHART_X, CHART_Y = LEFT + SCALE_W, PLAN_Y + 64
CHART_W, CHART_H, CHART_INSET = WIDTH - SCALE_W - PAD, 160, 8
MARKS = 10
AMBER, GREEN = 'FFE8A33D', 'FF34D399'
# Predbat's kinds as colours: the chart's bands (plan_chart.py's BANDS), brighter.
KIND_COLOURS = (('charge', 'FF60A5FA'), ('hold', 'FFA1A1AA'), ('export', 'FFC084FC'), ('demand', TEXT))
LEGEND = (('Charge', 'FF60A5FA'), ('Hold', 'FFA1A1AA'), ('Export', 'FFC084FC'))
WEATHER_ICON = 'weather/small/%s.png'  # Kodi's weather codes (house.py's ICONS)
MARK_ICON = 30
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


def lines(keys, top=106, step=LINE_H):
    return ''.join(label(PAD, top + n * step, TILE_W - 2 * PAD, 30, '$INFO[%s]' % prop(key), 'silo_detail',
                         TEXT_DIM) for n, key in enumerate(keys))


def kind_value(key):
    """The plan's action in its kind's colour: one label a kind."""
    return ''.join(value(key, color, visible('String.IsEqual(%s,%s)' % (prop(key + '.kind'), kind)))
                   for kind, color in KIND_COLOURS)


def battery_bar(top):
    """The battery as 20 segments, lit up to its level, red under 20%, amber under 50%, else green."""
    width = TILE_W - 2 * PAD
    seg = (width - (BAR_SEGMENTS - 1) * BAR_GAP) / float(BAR_SEGMENTS)
    level = prop('battery.level')
    colour = (('Integer.IsLess(%s,20)' % level, 'FFF87171'),
              ('[Integer.IsGreaterOrEqual(%s,20) + Integer.IsLess(%s,50)]' % (level, level), 'FFFBBF24'),
              ('Integer.IsGreaterOrEqual(%s,50)' % level, GREEN))
    out = ''
    for n in range(BAR_SEGMENTS):
        x = PAD + int(round(n * (seg + BAR_GAP)))
        w = int(round(seg))
        out += image(x, top, w, 8, 'colors/white.png', '26FFFFFF')
        lit = 'Integer.IsGreater(%s,%d)' % (level, n * 100 // BAR_SEGMENTS)
        for condition, color in colour:
            out += image(x, top, w, 8, 'colors/white.png', color, visible('%s + %s' % (lit, condition)))
    return out


def top_tiles():
    x = [LEFT + n * (TILE_W + GAP) for n in range(4)]
    free = '!String.IsEmpty(%s) + !String.IsEqual(%s,None)' % (prop('free'), prop('free'))
    return (tile(x[0], TOP_Y, TOP_H, 'Battery', value('battery') + lines(['battery.sub'], 106)
                 + battery_bar(150))
            + tile(x[1], TOP_Y, TOP_H, 'Now', kind_value('plan.now') + lines(['plan.now.sub', 'rates'], 106))
            + tile(x[2], TOP_Y, TOP_H, 'Next', kind_value('plan.next')
                   + lines(['plan.next.sub', 'plan.next.sub2'], 106))
            + tile(x[3], TOP_Y, TOP_H, "Today's bill", value('bill') + lines(['bill.sub'], 106)
                   + label(PAD, 106 + LINE_H, TILE_W - 2 * PAD, 30, '$INFO[%s]' % prop('bill.sub2'), 'silo_detail',
                           TEXT_DIM, visible('![%s]' % free))
                   + label(PAD, 106 + LINE_H, TILE_W - 2 * PAD, 30, '$INFO[%s,Free power ,]' % prop('free'),
                           'silo_detail', GREEN, visible(free))))


def plan_panel():
    legend, x = '', WIDTH - PAD
    for name, color in reversed(LEGEND):
        x -= 130
        legend += image(x, 27, 18, 18, 'colors/white.png', color) + label(x + 28, 20, 100, 32, name, 'silo_detail',
                                                                          TEXT_DIM)
    usable = CHART_H - 2 * CHART_INSET
    scale = ''.join(label(0, CHART_Y - PLAN_Y + CHART_INSET + int(usable * (100 - p) / 100.0) - 15, SCALE_W - 12, 30,
                          '%d%%' % p, 'silo_detail', HINT_DIM, '\n                    <align>right</align>')
                    for p in (100, 50, 0))
    marks = ''
    for n in range(MARKS):
        x = SCALE_W + int(n * CHART_W / float(MARKS - 1))
        top = CHART_Y - PLAN_Y + CHART_H + 2
        # The time, and under it the hour's forecast: its icon and temperature.
        marks += label(x - 60, top, 120, 30, '$INFO[%s]' % prop('t%d' % n), 'silo_detail', HINT_DIM,
                       '\n                    <align>center</align>')
        marks += image(x - MARK_ICON - 2, top + 32, MARK_ICON, MARK_ICON, WEATHER_ICON % '$INFO[%s]' % prop('w%d' % n),
                       'CCFFFFFF', '\n                    <aspectratio>keep</aspectratio>' + visible(shown('w%d' % n)))
        marks += label(x + 4, top + 32, 70, 30, '$INFO[%s]' % prop('wt%d' % n), 'silo_detail', TEXT_DIM)
    return '''
            <control type="group">
                <left>%(x)d</left><top>%(y)d</top>
                <control type="image">
                    <width>%(w)d</width><height>%(h)d</height>
                    <texture border="30" colordiffuse="%(fill)s">silo/pill.png</texture>
                </control>%(heading)s%(lowest)s%(legend)s%(missing)s
                <control type="group">%(group_visible)s
                    <control type="image">
                        <left>%(cx)d</left><top>%(cy)d</top><width>%(cw)d</width><height>%(ch)d</height>
                        <texture>$INFO[%(picture)s]</texture>
                    </control>%(scale)s%(marks)s%(steps)s
                </control>
            </control>''' % {
        'x': LEFT, 'y': PLAN_Y, 'w': WIDTH, 'h': PLAN_H, 'fill': TILE_FILL,
        'heading': label(PAD, 18, 200, 36, 'Plan', 'silo_detail', HINT_DIM),
        'lowest': label(PAD + 90, 18, 700, 36, '$INFO[%s]' % prop('plan.lowest'), 'silo_detail', TEXT_DIM),
        'legend': legend,
        'missing': label(PAD, 140, WIDTH - 2 * PAD, 36, "Predbat's plan isn't available", 'silo_detail', HINT_DIM,
                         '\n                    <align>center</align>' + visible('String.IsEmpty(%s)' % prop('plan.on'))),
        'group_visible': '\n                    <visible>%s</visible>' % shown('plan.on'),
        'cx': SCALE_W, 'cy': CHART_Y - PLAN_Y, 'cw': CHART_W, 'ch': CHART_H, 'picture': prop('plan.picture'),
        'scale': scale, 'marks': marks,
        'steps': label(PAD, PLAN_H - 42, WIDTH - 2 * PAD, 30, '$INFO[%s,Coming up     ,]' % prop('plan.steps'),
                       'silo_detail', TEXT_DIM)}


def car_tile(x):
    picture_w, picture_h = 176, 99  # Porsche's 640x360, transparent
    return tile(x, LOW_Y, LOW_H, 'Car',
                value('car') + image(TILE_W - PAD - picture_w, 30, picture_w, picture_h, '$INFO[%s]' % prop('car.picture'),
                                     'FFFFFFFF', '\n                    <aspectratio>keep</aspectratio>')
                + label(PAD, 136, TILE_W - 2 * PAD, 60, '$INFO[%s]' % prop('car.sub'), 'silo_detail', TEXT_DIM,
                        '\n                    <wrapmultiline>true</wrapmultiline>')
                + label(PAD, LOW_H - 46, TILE_W - 2 * PAD, 30, '$INFO[%s]' % prop('car.age'), 'silo_detail', HINT_DIM))


def low_tiles():
    x = [LEFT + n * (TILE_W + GAP) for n in range(4)]
    # Four lines under the value in LOW_H: a little closer than the top tiles' two.
    return (tile(x[0], LOW_Y, LOW_H, 'Using now', value('power') + lines(['power.sub', 'power.sub2', 'power.sub3'],
                                                                        step=30))
            + tile(x[1], LOW_Y, LOW_H, 'Used today',
                   value('energy') + lines(['energy.sub', 'energy.sub2', 'energy.sub3', 'energy.sub4'], step=30))
            + tile(x[2], LOW_Y, LOW_H, 'Heating',
                   value('heating') + lines(['heating.sub', 'heating.sub2', 'heating.sub3'], step=30))
            + car_tile(x[3]))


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
        <!-- The weather now as the page's sky (media/silo/sky, tools/make_sky.py; the add-on's
             house.sky, by day or night), fading from one to the next, under a veil that keeps
             the tiles readable: darker at the top (the heading) and towards the foot. -->
        <control type="group">
            <visible>%(sky_shown)s</visible>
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
        </control>
        <include content="SiloFrame">
            <param name="title">Home</param>
            <param name="sub">$INFO[%(updated)s,Updated ,]</param>
        </include>
        <!-- The weather now, beside the clock: its icon, temperature, condition and the day's high and low. -->
        <control type="group">
            <left>1236</left><top>44</top>
            <visible>%(weather_shown)s</visible>%(weather)s
        </control>
        <control type="group">%(notes)s%(top)s%(plan)s%(low)s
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
       'sky': prop('sky'), 'sky_shown': shown('sky'), 'veil': SKY_VEIL,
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
       'top': top_tiles(), 'plan': plan_panel(), 'low': low_tiles()}


if __name__ == '__main__':
    name = 'Custom_%d_SiloHouse.xml' % PAGE
    with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
        handle.write(page())
    print('Wrote xml/%s' % name)
