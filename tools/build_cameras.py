#!/usr/bin/env python3
"""Write the Cameras page and the doorbell panel (KodiConnectForSilo's cameras.py):

    python3 tools/build_cameras.py

- xml/Custom_1185_SiloCameras.xml, the Cameras page (the bar's camera button):
  every camera live at once, as the Home app's Cameras. Kodi plays one video
  at a time, so the camera server makes one: the cameras side by side in a
  1920x1080 video (its GRID_TILES places, three a row below the title), which
  the add-on plays in this page's video window. The page draws over each tile
  its name, rounded corners and the focus; OK plays that camera full screen
  (Back comes back here, and the grid starts again). Until the grid's picture
  comes, each tile shows the camera's last still. Behind them, the weather's
  sky (the Home page's): the page's own until the grid comes, then the grid's,
  which the server draws the same, with the tiles rounded (make_tile_mask.py).
  Under the grid, a strip of glass pills: the weather, the doorbell's last
  ring, the last person (or vehicle...) seen and the last motion.
- xml/Custom_1196_SiloDoorbell.xml, the doorbell panel: when the doorbell
  rings, a card top right over whatever is on (a dialog: the video carries on
  under it), with the doorbell's picture twice a second. OK watches it live;
  Back closes it, and it closes itself after 30 s.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_house import AMBER, WEATHER_ICON, sky_group  # noqa: E402
from build_house import prop as house_prop  # noqa: E402
from skyline_common import BACKGROUND, HINT_DIM, ROOT, TEXT, TEXT_DIM  # noqa: E402

PAGE, PANEL = 1185, 1196
# The camera server's grid (dmb cameras/cameras.py: TILE_W, TILE_H, TILE_GAP, GRID_LEFT, GRID_TOP).
TILE_W, TILE_H, TILE_GAP, GRID_LEFT, GRID_TOP = 576, 324, 24, 72, 216
MOST = 6
TILE_IDS = list(range(1851, 1851 + MOST))
TILE = 'FF1A1D22'  # a tile with no picture yet (the server's placeholder)
PLUGIN = 'plugin://plugin.video.kodiconnectforsilo/'
LIVE = '!String.IsEmpty(Window(Home).Property(silokodi.cam.grid_live))'
WATCH = 1901


def prop(name):
    return 'Window(Home).Property(silokodi.%s)' % name


def tile_place(n):
    """Tile n's (x, y), n from 0: three a row."""
    return GRID_LEFT + (n % 3) * (TILE_W + TILE_GAP), GRID_TOP + (n // 3) * (TILE_H + TILE_GAP)


def shown(n):
    return '!String.IsEmpty(%s)' % prop('cam.%d.name' % (n + 1))


def moves(n):
    """A tile's neighbours: the nearest shown one each way (three a row)."""
    out = ''
    row, col = divmod(n, 3)
    ways = {
        'onleft': [row * 3 + c for c in range(col - 1, -1, -1)],
        'onright': [row * 3 + c for c in range(col + 1, 3)],
        'onup': [r * 3 + col for r in range(row - 1, -1, -1)],
        # Down from the top row: the tile below, else the bottom row's last.
        'ondown': [r * 3 + col for r in range(row + 1, 2)] + [r * 3 + c for r in range(row + 1, 2) for c in range(col - 1, -1, -1)],
    }
    for action, targets in ways.items():
        skipped = []
        for target in targets:
            if target >= MOST:
                continue
            condition = ' + '.join([shown(target)] + ['!' + shown(k) for k in skipped])
            out += '\n                <%s condition="%s">SetFocus(%d)</%s>' % (action, condition, TILE_IDS[target], action)
            skipped.append(target)
        if action == 'onup':
            out += '\n                <onup>noop</onup>'
    return out


def tile(n):
    x, y = tile_place(n)
    cam = 'cam.%d' % (n + 1)
    return '''
        <!-- Tile %(number)d: the camera's last still until the grid's picture comes (rounded:
             the sky shows round its corners; the grid's are rounded by the server), its name
             over a shade, and the focus. -->
        <control type="group">
            <left>%(x)d</left><top>%(y)d</top>
            <visible>%(shown)s</visible>
            <control type="image">
                <width>%(w)d</width><height>%(h)d</height>
                <texture colordiffuse="%(tile)s" diffuse="silo/camera_tile_mask.png">colors/white.png</texture>
                <visible>!%(live)s</visible>
            </control>
            <control type="image">
                <width>%(w)d</width><height>%(h)d</height>
                <aspectratio>scale</aspectratio>
                <texture diffuse="silo/camera_tile_mask.png">$INFO[%(image)s]</texture>
                <visible>!%(live)s</visible>
            </control>
            <!-- The shade behind the name: over the tile's foot only, stretched
                 sideways between its rounded ends (tools/make_tile_mask.py). -->
            <control type="image">
                <top>%(scrim_y)d</top><width>%(w)d</width><height>48</height>
                <texture border="24,0,24,0" colordiffuse="B3000000">silo/camera_tile_scrim.png</texture>
            </control>
            <control type="label">
                <left>20</left><top>%(name_y)d</top><width>%(name_w)d</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_card_title</font>
                <textcolor>%(text)s</textcolor>
                <shadowcolor>80000000</shadowcolor>
                <label>$INFO[%(name)s]</label>
            </control>
            <!-- The still's age (now, 2m) until the grid is live. -->
            <control type="label">
                <left>%(age_x)d</left><top>%(name_y)d</top><width>120</width><height>40</height>
                <align>right</align><aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <shadowcolor>80000000</shadowcolor>
                <label>$INFO[%(age)s]</label>
                <visible>!%(live)s</visible>
            </control>
            <control type="image">
                <left>-10</left><top>-10</top><width>%(ring_w)d</width><height>%(ring_h)d</height>
                <texture border="32" colordiffuse="%(text)s">silo/camera_ring.png</texture>
                <visible>Control.HasFocus(%(id)d)</visible>
                <animation effect="fade" start="0" end="100" time="120">Visible</animation>
            </control>
            <control type="button" id="%(id)d">
                <width>%(w)d</width><height>%(h)d</height>
                <label />
                <texturefocus />
                <texturenofocus />
                <onclick>RunPlugin(%(plugin)s?mode=camera&amp;id=$INFO[%(camera_id)s])</onclick>%(moves)s
            </control>
        </control>''' % {
        'number': n + 1, 'x': x, 'y': y, 'w': TILE_W, 'h': TILE_H, 'shown': shown(n), 'tile': TILE, 'live': LIVE,
        'image': prop(cam + '.image'), 'name_y': TILE_H - 56, 'scrim_y': TILE_H - 48,
        'name_w': TILE_W - 160, 'text': TEXT, 'name': prop(cam + '.name'), 'age_x': TILE_W - 140, 'dim': TEXT_DIM,
        'age': prop(cam + '.age'), 'ring_w': TILE_W + 20, 'ring_h': TILE_H + 20, 'id': TILE_IDS[n], 'plugin': PLUGIN,
        'camera_id': prop(cam + '.id'), 'moves': moves(n)}


# Two rows of pills under the grid: one can't hold them all when their times say 'yesterday' (1,900 px and more).
STRIP_Y, STRIP_H, STRIP_GAP = GRID_TOP + 2 * TILE_H + TILE_GAP + 20, 52, 16
ROW_STEP = STRIP_H + 12
HINT_W = 420
# The second row's pills: (the add-on's property, as text).
STRIP = ('cam.recent.ring', 'cam.recent.sighting', 'cam.recent.motion')


def strip_pill(label, condition, colour=TEXT):
    """A glass pill as wide as its text (a button: a grouplist sizes it), never focused."""
    return '''
            <control type="button">
                <width>auto</width><height>%(h)d</height>
                <label>%(label)s</label>
                <font>silo_detail</font>
                <textcolor>%(text)s</textcolor>
                <focusedcolor>%(text)s</focusedcolor>
                <textoffsetx>24</textoffsetx>
                <aligny>center</aligny>
                <texturenofocus border="26" colordiffuse="26FFFFFF">silo/pill.png</texturenofocus>
                <texturefocus border="26" colordiffuse="26FFFFFF">silo/pill.png</texturefocus>
                <visible>%(visible)s</visible>
            </control>''' % {'h': STRIP_H, 'label': label, 'text': colour, 'visible': condition}


def strip_row(y, width, pills, animation=''):
    return '''
        <control type="grouplist">
            <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
            <orientation>horizontal</orientation>
            <itemgap>%(gap)d</itemgap>
            <usecontrolcoords>false</usecontrolcoords>%(animation)s%(pills)s
        </control>''' % {'x': GRID_LEFT, 'y': y, 'w': width, 'h': STRIP_H, 'gap': STRIP_GAP, 'pills': pills,
                          'animation': animation}


def swap(rows):
    """Moved by so many rows while there's no weather and no lock: what happened lately takes the first row then,
    and the hint the second."""
    return '''
            <animation effect="slide" end="0,%d" time="0" condition="String.IsEmpty(%s) + String.IsEmpty(%s)">Conditional</animation>''' % (
        rows * ROW_STEP, house_prop('outside.line'), house_prop('door'))


def strip():
    """Under the grid, each only when known: the weather (its icon over the first pill's start, where its label
    leaves room with non-breaking spaces: Kodi draws even a clear [COLOR]) and the front door's lock, then on a
    row of their own the last ring, sighting and motion."""
    weather = house_prop('outside.line')
    now = strip_pill('%s$INFO[%s]' % ('&#160;' * 7, weather), '!String.IsEmpty(%s)' % weather)
    # The front door's lock: amber when it isn't locked, or its battery is low.
    door, ok = house_prop('door'), '!String.IsEmpty(%s)' % house_prop('door.ok')
    now += strip_pill('$INFO[%s]' % door, '!String.IsEmpty(%s) + %s' % (door, ok))
    now += strip_pill('$INFO[%s]' % door, '!String.IsEmpty(%s) + !%s' % (door, ok), AMBER)
    lately = ''.join(strip_pill('$INFO[%s]' % prop(key), '!String.IsEmpty(%s)' % prop(key)) for key in STRIP)
    return '''        <!-- The weather and the door; under them what happened lately (KodiConnectForSilo's cam.recent.*). -->''' \
        + strip_row(STRIP_Y, 1920 - 2 * GRID_LEFT - HINT_W - 24, now) \
        + strip_row(STRIP_Y + ROW_STEP, 1920 - 2 * GRID_LEFT, lately, swap(-1)) + '''
        <control type="image">
            <left>%(icon_x)d</left><top>%(icon_y)d</top><width>40</width><height>40</height>
            <aspectratio>keep</aspectratio>
            <texture>%(icon)s</texture>
            <visible>!String.IsEmpty(%(weather)s) + !String.IsEmpty(%(icon_prop)s)</visible>
        </control>''' % {'icon_x': GRID_LEFT + 20, 'icon_y': STRIP_Y + 6,
                         'icon': WEATHER_ICON % '$INFO[%s]' % house_prop('outside.icon'), 'weather': weather,
                         'icon_prop': house_prop('outside.icon')}


def page():
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_cameras.py: edit that, not this. -->
<window id="%(page)d">
    <!-- Back from a camera full screen: on its tile again (Kodi keeps the focus). -->
    <defaultcontrol always="false">%(first)d</defaultcontrol>
    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
            <visible>!%(live)s</visible>
        </control>
%(sky)s
        <!-- The camera server's grid, played here by KodiConnectForSilo: the whole
             screen, its tiles where the tiles below are drawn. -->
        <control type="videowindow">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <visible>%(live)s</visible>
        </control>
        <include content="SiloFrame">
            <param name="title">Cameras</param>
            <param name="sub">$VAR[SiloCamerasSub]</param>
        </include>%(tiles)s
%(strip)s
        <control type="label">
            <left>%(hint_x)d</left><top>%(strip_y)d</top><width>%(hint_w)d</width><height>%(strip_h)d</height>
            <align>right</align><aligny>center</aligny>
            <font>silo_detail</font>
            <textcolor>%(hint)s</textcolor>
            <label>OK to watch a camera full screen</label>%(swap)s
            <visible>%(live)s</visible>
        </control>
        <control type="label">
            <left>%(left)d</left><top>%(empty_y)d</top><width>1400</width><height>60</height>
            <font>silo_meta</font>
            <textcolor>%(text)s</textcolor>
            <label>No cameras</label>
            <visible>String.IsEmpty(%(count)s)</visible>
        </control>
        <control type="label">
            <left>%(left)d</left><top>%(empty_hint_y)d</top><width>1400</width><height>44</height>
            <font>silo_detail</font>
            <textcolor>%(hint)s</textcolor>
            <label>Set your camera server in KodiConnectForSilo's settings, under Cameras.</label>
            <visible>String.IsEmpty(%(count)s)</visible>
        </control>
    </controls>
</window>
''' % {'page': PAGE, 'first': TILE_IDS[0], 'background': BACKGROUND, 'live': LIVE, 'tiles': ''.join(tile(n) for n in range(MOST)),
       'left': GRID_LEFT, 'hint': HINT_DIM, 'strip': strip(), 'strip_y': STRIP_Y, 'strip_h': STRIP_H,
       'hint_x': 1920 - GRID_LEFT - HINT_W, 'hint_w': HINT_W, 'swap': swap(1),
       'sky': sky_group('!%s + !String.IsEmpty(%s)' % (LIVE, house_prop('sky'))), 'text': TEXT, 'count': prop('cam.count'),
       'empty_y': GRID_TOP, 'empty_hint_y': GRID_TOP + 54}


PANEL_W, PANEL_X, PANEL_Y = 600, 1920 - 72 - 600, 64
PICTURE_W, PICTURE_H = PANEL_W - 48, (PANEL_W - 48) * 9 // 16


def panel():
    picture_y = 96
    button_y = picture_y + PICTURE_H + 24
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_cameras.py: edit that, not this. -->
<!-- The doorbell panel (KodiConnectForSilo's cameras.py opens it on a ring and
     closes it after 30 s): over whatever is on, which carries on under it. -->
<window id="%(panel)d" type="dialog">
    <defaultcontrol always="true">%(watch)d</defaultcontrol>
    <controls>
        <control type="group">
            <left>%(x)d</left><top>%(y)d</top>
            <animation effect="slide" start="680,0" end="0,0" time="280" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="slide" start="0,0" end="680,0" time="200" tween="cubic" easing="in">WindowClose</animation>
            <control type="image">
                <width>%(w)d</width><height>%(h)d</height>
                <texture border="28" colordiffuse="SkylineGlass">silo/menu_panel.png</texture>
            </control>
            <control type="label">
                <left>24</left><top>20</top><width>%(label_w)d</width><height>44</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(name)s]</label>
            </control>
            <control type="label">
                <left>24</left><top>20</top><width>%(label_w)d</width><height>44</height>
                <align>right</align><aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>Someone's at the door</label>
            </control>
            <control type="group">
                <left>24</left><top>%(picture_y)d</top>
                <control type="image">
                    <width>%(pw)d</width><height>%(ph)d</height>
                    <texture colordiffuse="FF1A1D22">colors/white.png</texture>
                </control>
                <!-- The one before under the newest, so it never blinks as the next loads. -->
                <control type="image">
                    <width>%(pw)d</width><height>%(ph)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture>$INFO[%(prev)s]</texture>
                </control>
                <control type="image">
                    <width>%(pw)d</width><height>%(ph)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture>$INFO[%(image)s]</texture>
                </control>
                <control type="image">
                    <width>%(pw)d</width><height>%(ph)d</height>
                    <texture border="24" colordiffuse="SkylineGlass">silo/card_corners.png</texture>
                </control>
            </control>
            <control type="button" id="%(watch)d">
                <left>24</left><top>%(button_y)d</top><width>220</width><height>60</height>
                <label>Watch live</label>
                <font>silo_tab</font>
                <align>center</align><aligny>center</aligny>
                <textcolor>%(text)s</textcolor>
                <focusedcolor>FF000000</focusedcolor>
                <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                <texturenofocus border="30" colordiffuse="26FFFFFF">silo/pill.png</texturenofocus>
                <onclick>RunPlugin(%(plugin)s?mode=camera&amp;id=$INFO[%(door_id)s]&amp;panel=1)</onclick>
                <onleft>noop</onleft><onright>noop</onright><onup>noop</onup><ondown>noop</ondown>
            </control>
            <control type="label">
                <left>268</left><top>%(button_y)d</top><width>%(hint_w)d</width><height>60</height>
                <aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(hint)s</textcolor>
                <label>Back to close</label>
            </control>
        </control>
    </controls>
</window>
''' % {'panel': PANEL, 'watch': WATCH, 'x': PANEL_X, 'y': PANEL_Y, 'w': PANEL_W, 'h': button_y + 60 + 24, 'label_w': PANEL_W - 48,
       'text': TEXT, 'dim': TEXT_DIM, 'name': prop('cam.door.name'), 'picture_y': picture_y, 'pw': PICTURE_W,
       'ph': PICTURE_H, 'prev': prop('cam.door.prev'), 'image': prop('cam.door.image'), 'button_y': button_y,
       'plugin': PLUGIN, 'door_id': prop('cam.door.id'), 'hint': HINT_DIM, 'hint_w': PANEL_W - 268 - 24}


VARIABLES = '''    <!-- Silo Skyline cameras (tools/build_cameras.py) -->
    <variable name="SiloCamerasSub">
        <value condition="%(live)s">Live</value>
        <value condition="!String.IsEmpty(%(count)s)">Starting the live view…</value>
    </variable>
    <!-- end Silo Skyline cameras -->
''' % {'live': LIVE, 'count': prop('cam.count')}


if __name__ == '__main__':
    from skyline_common import write_section
    for name, text in (('Custom_%d_SiloCameras.xml' % PAGE, page()), ('Custom_%d_SiloDoorbell.xml' % PANEL, panel())):
        with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
            handle.write(text)
        print('Wrote xml/%s' % name)
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), '<!-- Silo Skyline cameras (tools/build_cameras.py) -->',
                  '<!-- end Silo Skyline cameras -->', VARIABLES, '</includes>')
