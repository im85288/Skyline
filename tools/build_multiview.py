#!/usr/bin/env python3
"""Write the Multiview page (KodiConnectForSilo's multiview.py):

    python3 tools/build_multiview.py

xml/Custom_1179_SiloMultiview.xml, the TV page's Multiview button: two to four
TV channels at once, as Sky's Multiview. Kodi plays one video at a time, so the
IPTV playlist server makes one picture of them (its multiview.py:
3840x2160, side by side or Spotlight), which the add-on plays in this page's
video window, the whole screen. The page draws over each tile the focus (an
edge in the theme's focus colour), the mark of the one heard and, focused, its
channel's logo top left as the TV page's cards (its name where it has none),
over a shade so a white logo reads on a bright picture, until no key has been
pressed for LOGO_FOR seconds: then it fades, as the broadcaster's own score and
clock sit top left. The focus fades too once you've settled (RING_FOR seconds
without a key; the mark of the one heard stays), and any key brings it back:

No hints at the foot: the picture is the page.

- the sound follows the focus onto a tile (silo.mv.focus; the add-on tells the
  server), as Sky's;
- OK on a small Spotlight tile makes it the big one; OK on the big one, or on
  any in Side by side, plays that channel full screen; Back comes back here,
  and the picture starts again;
- Up from the tiles: Channels (choose them), Side by side and Spotlight (the
  focused channel big). The buttons keep the sound where it is.
- A goal in the match on a tile you aren't listening to (KodiConnectForSilo's
  tilegoals.py, once it's in the picture): that tile's edge pulses green for
  its first seconds, and a strip at its foot names the scorer, the minute and
  the score for 20 s (gone once you move to the tile).

Until the picture comes, each tile shows its channel's logo and name.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glass import raised_glass  # noqa: E402
from skyline_common import BACKGROUND, ROOT, SAFE_X, TEXT, TEXT_DIM  # noqa: E402

PAGE = 1179
PLUGIN = 'plugin://plugin.video.kodiconnectforsilo/'
# The server's picture (multiview.py tiles()), halved to the skin's 1920x1080.
SHAPES = (('side', 2), ('side', 3), ('side', 4), ('spotlight', 2), ('spotlight', 3), ('spotlight', 4))
TILE_BASE = 6201                       # shape s's tile n: TILE_BASE + 4 * s + n
BUTTONS, CHANNELS, SIDE, SPOT, LIVE_NOW = 6240, 6241, 6242, 6243, 6244
# KodiConnectForSilo's multiview.py focuses a tile by these numbers (tile_control,
# CHANNELS_BUTTON): keep SHAPES' order, TILE_BASE and CHANNELS in step with it.
# Live now: the matches on now ticked in the channel list (the add-on's live_now).
PILLS = ((CHANNELS, 'Channels', 'pick', '', 200),
         (LIVE_NOW, 'Live now', 'live', '', 196),
         (SIDE, 'Side by side', 'layout', 'side', 236),
         (SPOT, 'Spotlight', 'layout', 'spotlight', 212))
EMPTY = 'FF1A1D22'                     # a tile before the picture comes
# The channel list (KodiConnectForSilo's multiview.Picker opens this file): Kodi's
# own multiple choice can't stop at a number, so this one, whose ticks the add-on
# keeps, refuses one past the account's tiles and says so.
PICKER = 'SiloMultiviewPick.xml'
PICK_LIST, PICK_DONE, PICK_BAR, PICK_BUTTONS = 50, 60, 61, 9001
AMBER = 'FFE8A33D'                     # a refused tick's note (build_house's amber)
# The menus' glass over Multiview: Live TV's blue at 90 per cent (the mini guide's 70
# read poorly over the small tiles behind).
MENU_GLASS = 'E6485A78'
RING = 8                               # the focus's width, inside the tile (the tiles touch)
LOGO_FOR = 3                           # seconds a focused tile's logo stays after the last key press
RING_FOR = 15                          # and its focus, before it fades (back at once on a key)
INNER = 2                              # a dark line inside it, so it shows on a bright picture
# A goal in a tile's match while another is heard (KodiConnectForSilo's tilegoals.py).
GOAL_EDGE = 'FF2FD27A'                 # the tile's edge, pulsing its first seconds
GOAL_FILL = 'FF1F9D57'                 # the GOAL tag: build_home's HIGHLIGHTS green, solid
GOAL_RING = 6                          # that edge's width
STRIP_MOST = 928                       # the strip's widest (a Side by side tile's, less its margins)


def prop(name):
    return 'Window(Home).Property(silokodi.%s)' % name


LIVE = '!String.IsEmpty(%s)' % prop('mv.live')
FOCUS = 'Window(Home).Property(silo.mv.focus)'
LAST = 'Window(Home).Property(silo.mv.last)'


def shape_name(layout, count):
    return '%s%d' % ('spot' if layout == 'spotlight' else 'side', count)


def is_shape(layout, count):
    return 'String.IsEqual(%s,%s)' % (prop('mv.shape'), shape_name(layout, count))


def tiles(layout, count, moves=False):
    """[(x, y, w, h)] of each tile on the 1920x1080 page, the first channel first
    (multiview.py's tiles() at half size: keep the two in step). Spotlight is
    picture-in-picture: the first full screen, the others over its right edge;
    moves: where they'd be beside it, for the arrow keys (neighbours() looks for
    tiles wholly one way, and every small one is inside the big one)."""
    if layout == 'spotlight' and moves:
        spots = [(0, 0, 2880, 1620)] + [(2880, 540 * i, 960, 540) for i in range(count - 1)]
    elif layout == 'spotlight':
        small = count - 1
        top = (2160 - small * 540 - (small - 1) * PIP_GAP) // 2
        spots = [(0, 0, 3840, 2160)] + [(3840 - PIP_MARGIN - 960, top + i * (540 + PIP_GAP), 960, 540)
                                         for i in range(small)]
    elif count <= 2:
        spots = [(0, 0, 1920, 1080), (1920, 0, 1920, 1080)][:count]
    else:
        spots = [(x, y, 1920, 1080) for x, y in
                 ([(0, 0), (1920, 0), (960, 1080)] if count == 3 else [(0, 0), (1920, 0), (0, 1080), (1920, 1080)])]
    top = (2160 - max(y + h for _, y, _, h in spots)) // 2
    return [(x // 2, (y + top) // 2, w // 2, h // 2) for x, y, w, h in spots]


PIP_MARGIN, PIP_GAP = 48, 24  # multiview.py's: Spotlight's small tiles in from the edge, apart


def tile_id(s, n):
    return TILE_BASE + 4 * s + n


def neighbours(spots, n):
    """{'left': index or None, ...}: the nearest tile wholly that way; of those as
    near, one in line with this one (the top or left one of several, as Spotlight's
    small ones beside its big one), else the closest across."""
    x, y, w, h = spots[n]
    ways = {'left': lambda o: o[0] + o[2] <= x + 1, 'right': lambda o: o[0] >= x + w - 1,
            'up': lambda o: o[1] + o[3] <= y + 1, 'down': lambda o: o[1] >= y + h - 1}
    out = {}
    for way, beyond in ways.items():
        found = []
        for k, o in enumerate(spots):
            if k == n or not beyond(o):
                continue
            if way in ('left', 'right'):
                along = abs(o[0] + o[2] / 2 - (x + w / 2))
                start, size, mine, my_size = o[1], o[3], y, h
            else:
                along = abs(o[1] + o[3] / 2 - (y + h / 2))
                start, size, mine, my_size = o[0], o[2], x, w
            in_line = min(start + size, mine + my_size) - max(start, mine) > 0
            found.append(((along, 0, start) if in_line else (along, 1, abs(start - mine)), k))
        out[way] = min(found)[1] if found else None
    return out


def edge(left, top, width, height, colour):
    return '''
                <control type="image">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <texture colordiffuse="%s">colors/white.png</texture>
                </control>''' % (left, top, width, height, colour)


def ring(width, height, inset, thick, colour):
    """A frame thick wide, inset from a width x height tile's sides."""
    w, h = width - 2 * inset, height - 2 * inset
    return (edge(inset, inset, w, thick, colour) + edge(inset, inset + h - thick, w, thick, colour)
            + edge(inset, inset + thick, thick, h - 2 * thick, colour)
            + edge(inset + w - thick, inset + thick, thick, h - 2 * thick, colour))


def tile(s, n):
    layout, count = SHAPES[s]
    spots = tiles(layout, count)
    x, y, w, h = spots[n]
    number = n + 1
    control_id = tile_id(s, n)
    moves = ''
    for way, target in neighbours(tiles(layout, count, moves=True), n).items():
        if target is not None:
            moves += '\n                <on%s>SetFocus(%d)</on%s>' % (way, tile_id(s, target), way)
        elif way == 'up':
            moves += '\n                <onup>SetFocus(%d)</onup>' % CHANNELS
        else:
            moves += '\n                <on%s>noop</on%s>' % (way, way)
    small = h < 400
    name_font = 'silo_detail' if small else 'silo_card_title'
    # The logo's box: the channels' logos run from wide strips (Sky's, 7-10:1)
    # to nearly square (BBC's), kept to their shape at its top left.
    pad = 14 if small else 24
    badge_w = min(w // 4, 300)
    badge_h = badge_w * 2 // 11
    mark = 36 if small else 44
    # The goal strip: Spotlight's small tiles get a smaller one.
    strip_pad, strip_h, tag_h, tag_w, score_w = (10, 44, 28, 64, 150) if small else (16, 60, 38, 92, 240)
    strip_w = min(w - 2 * strip_pad, STRIP_MOST)
    tag_x = (strip_h - tag_h) // 2
    who_x, score_x = tag_x + tag_w + 14, strip_w - tag_x - 6 - score_w
    return '''
        <!-- %(shape)s, tile %(number)d -->
        <control type="group">
            <left>%(x)d</left><top>%(y)d</top>
            <visible>%(visible)s</visible>%(outline)s
            <!-- Before the picture comes: the channel's logo and name. -->
            <control type="group">
                <visible>!%(live)s</visible>
                <control type="image">
                    <left>4</left><top>4</top><width>%(iw)d</width><height>%(ih)d</height>
                    <texture colordiffuse="%(empty)s">colors/white.png</texture>
                </control>
                <control type="image">
                    <left>%(logo_x)d</left><top>%(logo_y)d</top><width>%(logo_w)d</width><height>%(logo_h)d</height>
                    <aspectratio>keep</aspectratio>
                    <texture>$INFO[%(logo)s]</texture>
                </control>
                <control type="label">
                    <left>24</left><top>%(empty_name_y)d</top><width>%(name_w)d</width><height>44</height>
                    <align>center</align><aligny>center</aligny>
                    <font>%(name_font)s</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(name)s]</label>
                </control>
            </control>
            <!-- Its channel's stream dropped (the server's down, the add-on's mv.N.down):
                 the logo and Reconnecting over the tile's dark stand-in, until it's back. -->
            <control type="group">
                <visible>%(live)s + !String.IsEmpty(%(down)s)</visible>
                <animation effect="fade" start="0" end="100" time="200">Visible</animation>
                <control type="image">
                    <left>4</left><top>4</top><width>%(iw)d</width><height>%(ih)d</height>
                    <texture colordiffuse="%(empty)s">colors/white.png</texture>
                </control>
                <control type="image">
                    <left>%(logo_x)d</left><top>%(logo_y)d</top><width>%(logo_w)d</width><height>%(logo_h)d</height>
                    <aspectratio>keep</aspectratio>
                    <texture>$INFO[%(logo)s]</texture>
                </control>
                <control type="label">
                    <left>24</left><top>%(empty_name_y)d</top><width>%(name_w)d</width><height>44</height>
                    <align>center</align><aligny>center</aligny>
                    <font>%(name_font)s</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>Reconnecting…</label>
                </control>
            </control>
            <!-- Focused: its channel's logo top left, as the TV page's cards, over a
                 shade from the top so a white logo reads on a bright picture; its
                 name where it has no logo. Only while keys are pressed: it fades
                 %(logo_for)d s after the last, as the broadcaster's score and clock
                 sit there. -->
            <control type="group">
                <visible>Control.HasFocus(%(id)d) + %(live)s + !System.IdleTime(%(logo_for)d)</visible>
                <animation effect="fade" start="0" end="100" time="150">Visible</animation>
                <animation effect="fade" start="100" end="0" time="400">Hidden</animation>
                <control type="image">
                    <width>%(w)d</width><height>%(shade_h)d</height>
                    <texture flipy="true" colordiffuse="B3000000">silo/card_scrim.png</texture>
                </control>
                <control type="image">
                    <left>%(pad)d</left><top>%(pad)d</top><width>%(badge_w)d</width><height>%(badge_h)d</height>
                    <aspectratio align="left" aligny="top">keep</aspectratio>
                    <texture background="true">$INFO[%(logo)s]</texture>
                </control>
                <control type="label">
                    <left>%(pad)d</left><top>%(pad)d</top><width>%(name_w)d</width><height>%(badge_h)d</height>
                    <aligny>center</aligny>
                    <font>%(name_font)s</font>
                    <textcolor>%(text)s</textcolor>
                    <shadowcolor>80000000</shadowcolor>
                    <label>$INFO[%(name)s]</label>
                    <visible>String.IsEmpty(%(logo)s)</visible>
                </control>
            </control>
            <!-- The one heard: its mark top right. -->
            <control type="group">
                <left>%(mark_x)d</left><top>16</top>
                <visible>String.IsEqual(%(sound)s,%(number)d)</visible>
                <control type="image">
                    <width>%(mark)d</width><height>%(mark)d</height>
                    <texture colordiffuse="B3000000">silo/pill.png</texture>
                </control>
                <control type="image">
                    <left>%(icon_x)d</left><top>%(icon_x)d</top><width>%(icon)d</width><height>%(icon)d</height>
                    <texture colordiffuse="%(text)s">silo/icon_audio.png</texture>
                </control>
            </control>%(focus)s
            <!-- A goal in this tile's match while another is heard (KodiConnectForSilo's
                 tilegoals.py, once it's in the picture): its edge pulses for the first
                 seconds (mv.N.goalnew), and a strip at its foot says who scored, when, and
                 the score (mv.N.goal, .goalscore) for 20 s. -->
            <control type="group">
                <visible>!String.IsEmpty(%(goalnew)s) + %(live)s</visible>
                <animation effect="fade" start="0" end="100" time="200">Visible</animation>
                <animation effect="fade" start="100" end="0" time="600">Hidden</animation>
                <animation effect="fade" start="100" end="35" time="450" pulse="true" condition="true">Conditional</animation>%(goal_ring)s
            </control>
            <control type="group">
                <left>%(strip_x)d</left><top>%(strip_y)d</top>
                <visible>!String.IsEmpty(%(goal)s) + %(live)s</visible>
                <animation effect="fade" start="0" end="100" time="250">Visible</animation>
                <animation effect="slide" start="0,24" end="0,0" time="250" tween="cubic" easing="out">Visible</animation>
                <animation effect="fade" start="100" end="0" time="500">Hidden</animation>
                <control type="image">
                    <width>%(strip_w)d</width><height>%(strip_h)d</height>
                    <texture border="8" colordiffuse="D90D0F12">silo/badge_solid.png</texture>
                </control>
                <control type="image">
                    <left>%(tag_x)d</left><top>%(tag_x)d</top><width>%(tag_w)d</width><height>%(tag_h)d</height>
                    <texture border="8" colordiffuse="%(goal_fill)s">silo/badge_solid.png</texture>
                </control>
                <control type="label">
                    <left>%(tag_x)d</left><top>%(tag_x)d</top><width>%(tag_w)d</width><height>%(tag_h)d</height>
                    <align>center</align><aligny>center</aligny>
                    <font>%(tag_font)s</font>
                    <textcolor>FFFFFFFF</textcolor>
                    <label>GOAL</label>
                </control>
                <control type="label">
                    <left>%(who_x)d</left><width>%(who_w)d</width><height>%(strip_h)d</height>
                    <aligny>center</aligny>
                    <font>%(goal_font)s</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(goal)s]</label>
                </control>
                <control type="label">
                    <left>%(score_x)d</left><width>%(score_w)d</width><height>%(strip_h)d</height>
                    <align>right</align><aligny>center</aligny>
                    <font>%(goal_font)s</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(goalscore)s]</label>
                </control>
            </control>
            <control type="button" id="%(id)d">
                <width>%(w)d</width><height>%(h)d</height>
                <label />
                <texturefocus />
                <texturenofocus />
                <onfocus>SetProperty(silo.mv.focus,%(number)d,home)</onfocus>
                <onfocus>SetProperty(silo.mv.last,%(number)d,home)</onfocus>
                <onclick>RunPlugin(%(plugin)s?mode=multiview&amp;action=full&amp;n=%(number)d)</onclick>%(moves)s
            </control>
        </control>''' % {
        'shape': shape_name(layout, count), 'number': number, 'x': x, 'y': y, 'w': w, 'h': h,
        'visible': is_shape(layout, count), 'live': LIVE, 'iw': w - 8, 'ih': h - 8, 'empty': EMPTY,
        'logo_x': w * 3 // 10, 'logo_y': h // 5, 'logo_w': w * 2 // 5, 'logo_h': h * 2 // 5,
        'logo': prop('mv.%d.logo' % number), 'down': prop('mv.%d.down' % number), 'empty_name_y': h * 2 // 3, 'name_w': w - 48, 'name_font': name_font,
        'dim': TEXT_DIM, 'name': prop('mv.%d.name' % number), 'id': control_id, 'text': TEXT,
        'pad': pad, 'badge_w': badge_w, 'badge_h': badge_h, 'shade_h': 3 * pad + badge_h + 24,
        'logo_for': LOGO_FOR,
        'goal': prop('mv.%d.goal' % number), 'goalscore': prop('mv.%d.goalscore' % number),
        'goalnew': prop('mv.%d.goalnew' % number), 'goal_ring': ring(w, h, 0, GOAL_RING, GOAL_EDGE),
        'goal_fill': GOAL_FILL, 'strip_x': strip_pad, 'strip_y': h - strip_h - strip_pad, 'strip_w': strip_w,
        'strip_h': strip_h, 'tag_x': tag_x, 'tag_w': tag_w, 'tag_h': tag_h,
        'tag_font': 'silo_badge' if small else 'silo_card_title', 'goal_font': 'silo_detail' if small else 'silo_card_title',
        'who_x': who_x, 'who_w': score_x - who_x - 10, 'score_x': score_x, 'score_w': score_w,
        'mark_x': w - mark - 16, 'sound': prop('mv.sound'), 'mark': mark,
        'icon_x': mark // 5, 'icon': mark - 2 * (mark // 5),
        # Spotlight's big tile fills the screen: its sound mark shows the focus, no frame.
        'focus': '' if layout == 'spotlight' and not n else '''
            <!-- The focus: an edge inside the tile, a dark line inside that. Settled
                 (no key for %d s), it fades; a key brings it back at once. -->
            <control type="group">
                <visible>Control.HasFocus(%d)</visible>
                <animation effect="fade" start="0" end="100" time="120">Visible</animation>
                <animation effect="fade" start="100" end="0" time="800" reversible="false" condition="System.IdleTime(%d)">Conditional</animation>%s
            </control>''' % (RING_FOR, control_id, RING_FOR,
                             ring(w, h, 0, RING, 'SkylineFocus') + ring(w, h, RING, INNER, '66000000')),
        'plugin': PLUGIN, 'moves': moves,
        # Spotlight's small tiles lie over the big picture: a dark edge sets them apart.
        'outline': ('\n            <!-- Over the big picture: a dark edge. -->' + ring(w, h, 0, 2, '99000000')
                    if layout == 'spotlight' and n else '')}


def to_last_tile(action):
    """Focus the tile focused last (silo.mv.last) in the shape shown, else its first."""
    out = ''
    for s, (layout, count) in enumerate(SHAPES):
        for n in range(count):
            out += '\n        <%s condition="%s + String.IsEqual(%s,%d)">SetFocus(%d)</%s>' % (
                action, is_shape(layout, count), LAST, n + 1, tile_id(s, n), action)
        others = ' + '.join('!String.IsEqual(%s,%d)' % (LAST, n + 1) for n in range(count))
        out += '\n        <%s condition="%s + %s">SetFocus(%d)</%s>' % (
            action, is_shape(layout, count), others, tile_id(s, 0), action)
    return out


def pill(control_id, label, action, layout, width, left, right):
    chosen = ''
    if layout:  # the layout showing: a lighter pill
        chosen = '''
                <control type="image">
                    <width>%d</width><height>60</height>
                    <texture border="30" colordiffuse="66FFFFFF">silo/pill.png</texture>
                    <visible>String.IsEqual(%s,%s) + !Control.HasFocus(%d)</visible>
                </control>''' % (width, prop('mv.layout'), layout, control_id)
    click = 'RunPlugin(%s?mode=multiview&amp;action=%s%s)' % (PLUGIN, action, '&amp;layout=' + layout if layout else '')
    downs = to_last_tile('ondown').replace('\n        ', '\n                    ')
    return '''
            <control type="group">
                <width>%(w)d</width><height>60</height>%(chosen)s
                <control type="button" id="%(id)d">
                    <width>%(w)d</width><height>60</height>
                    <label>%(label)s</label>
                    <font>silo_tab</font>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(text)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus border="30" colordiffuse="26FFFFFF">silo/pill.png</texturenofocus>
                    <onfocus>ClearProperty(silo.mv.focus,home)</onfocus>
                    <onclick>%(click)s</onclick>
                    <onleft>%(left)s</onleft><onright>%(right)s</onright>
                    <onup>noop</onup>%(downs)s
                </control>
            </control>''' % {'w': width, 'chosen': chosen, 'id': control_id, 'label': label, 'text': TEXT,
                             'click': click, 'downs': downs, 'left': left, 'right': right}


def page():
    buttons_w = sum(p[4] for p in PILLS) + 16 * (len(PILLS) - 1)
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_multiview.py: edit that, not this. -->
<window id="%(page)d">
    <!-- On a tile: the one focused last (and back from a channel full screen, that one),
         else Channels (none chosen yet). -->
    <defaultcontrol always="true">%(channels)d</defaultcontrol>%(onload)s
    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
            <visible>!%(live)s</visible>
        </control>
        <!-- The server's picture, played here by KodiConnectForSilo: the whole screen,
             its tiles where the tiles below are drawn. -->
        <control type="videowindow">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <visible>%(live)s</visible>
        </control>%(tiles)s
        <!-- Up from the tiles: Channels and the layouts, over a shade at the top. -->
        <control type="group">
            <visible>ControlGroup(%(buttons)d).HasFocus() | String.IsEmpty(%(count)s)</visible>
            <animation effect="slide" start="0,-200" end="0,0" time="200" tween="cubic" easing="out">Visible</animation>
            <animation effect="slide" start="0,0" end="0,-200" time="160" tween="cubic" easing="in">Hidden</animation>
            <control type="image">
                <width>1920</width><height>200</height>
                <texture flipy="true" colordiffuse="E6000000">silo/card_scrim.png</texture>
            </control>
            <control type="label">
                <left>%(x)d</left><top>48</top><width>800</width><height>60</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>%(text)s</textcolor>
                <label>Multiview</label>
            </control>
            <control type="grouplist" id="%(buttons)d">
                <left>%(buttons_x)d</left><top>48</top><width>%(buttons_w)d</width><height>60</height>
                <orientation>horizontal</orientation>
                <itemgap>16</itemgap>%(pills)s
            </control>
        </control>
        <!-- What's happening: starting, opening a channel, a change, or why there's no picture. -->
        <control type="group">
            <left>510</left><top>880</top>
            <visible>!String.IsEmpty(%(note)s)</visible>
            <control type="image">
                <width>900</width><height>72</height>
                <texture border="36" colordiffuse="D90D0F12">silo/pill.png</texture>
            </control>
            <control type="label">
                <left>36</left><width>828</width><height>72</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(note)s]</label>
            </control>
        </control>
    </controls>
</window>
''' % {'page': PAGE, 'channels': CHANNELS, 'onload': to_last_tile('onload').replace('\n        ', '\n    '),
       'background': BACKGROUND, 'live': LIVE,
       'tiles': ''.join(tile(s, n) for s, (_, count) in enumerate(SHAPES) for n in range(count)),
       'buttons': BUTTONS, 'count': prop('mv.count'), 'x': SAFE_X, 'text': TEXT,
       'buttons_x': 1920 - SAFE_X - buttons_w, 'buttons_w': buttons_w,
       'pills': ''.join(pill(*p, left='SetFocus(%d)' % PILLS[k - 1][0] if k else 'noop',
                             right='SetFocus(%d)' % PILLS[k + 1][0] if k + 1 < len(PILLS) else 'noop')
                        for k, p in enumerate(PILLS)), 'note': prop('mv.note')}


def picker_row(focused):
    """A channel in the list, as a row of Live TV's mini guide: its logo, name and
    what's on, and a tick (or an empty ring); focused, raised into the mini guide's
    glass card (its text white, the rest softer)."""
    if focused:
        title, sub, mark, ring = TEXT, 'B3EDEDED', TEXT, '80FFFFFF'
    else:
        title, sub, mark, ring = 'C8EDEDED', '99EDEDED', TEXT, '66FFFFFF'
    return '''
                    <control type="image">
                        <left>24</left><top>30</top><width>150</width><height>44</height>
                        <aspectratio align="left">keep</aspectratio>
                        <texture background="true">$INFO[ListItem.Icon]</texture>
                    </control>
                    <control type="label">
                        <left>194</left><top>14</top><width>290</width><height>40</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(title)s</textcolor>
                        <selectedcolor>%(title_ticked)s</selectedcolor>
                        <scroll>%(scroll)s</scroll>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                    <control type="label">
                        <left>194</left><top>54</top><width>290</width><height>34</height>
                        <aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>%(sub)s</textcolor>
                        <selectedcolor>%(sub_ticked)s</selectedcolor>
                        <label>$INFO[ListItem.Label2]</label>
                    </control>
                    <control type="image">
                        <left>500</left><top>32</top><width>40</width><height>40</height>
                        <aspectratio>keep</aspectratio>
                        <texture colordiffuse="%(mark)s">silo/check.png</texture>
                        <visible>ListItem.IsSelected</visible>
                    </control>
                    <control type="image">
                        <left>500</left><top>32</top><width>40</width><height>40</height>
                        <texture colordiffuse="%(ring)s">silo/pill_ring.png</texture>
                        <visible>!ListItem.IsSelected</visible>
                    </control>''' % {'title': title, 'sub': sub, 'mark': mark, 'ring': ring,
                                     'scroll': 'true' if focused else 'false',
                                     # Ticked: Kodi's gold, as its own list (it reads on the glass card too).
                                     'title_ticked': 'selected', 'sub_ticked': 'selected'}


def picker():
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_multiview.py: edit that, not this. -->
<!-- Multiview's channel list (KodiConnectForSilo's multiview.Picker), as Kodi's side
     panel of choices with a tick for each chosen channel. The add-on keeps the ticks
     and sets the window's heading, count and note (a refused tick). On Live TV's glass (90 per cent),
     the picture undimmed, as Live TV's menus (DialogContextMenu.xml over live TV). -->
<window>
    <defaultcontrol always="true">%(list)d</defaultcontrol>
    <depth>DepthOSD</depth>
    <controls>
        <control type="group">
            <left>1280</left>
            <animation effect="slide" start="640,0" end="0,0" time="260" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="slide" start="0,0" end="640,0" time="200" tween="cubic" easing="in">WindowClose</animation>
            <control type="image">
                <width>640</width><height>1080</height>
                <texture colordiffuse="%(glass)s">colors/white.png</texture>
            </control>
            <control type="label">
                <left>40</left><top>48</top><width>560</width><height>56</height>
                <aligny>center</aligny>
                <font>silo_row</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window.Property(heading)]</label>
            </control>
            <control type="label">
                <left>40</left><top>104</top><width>560</width><height>36</height>
                <aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>$INFO[Window.Property(count)]</label>
                <visible>String.IsEmpty(Window.Property(note))</visible>
            </control>
            <control type="label">
                <left>40</left><top>104</top><width>560</width><height>36</height>
                <aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(amber)s</textcolor>
                <label>$INFO[Window.Property(note)]</label>
                <visible>!String.IsEmpty(Window.Property(note))</visible>
            </control>
            <control type="list" id="%(list)d">
                <left>40</left><top>156</top><width>560</width><height>728</height>
                <onup>%(list)d</onup>
                <ondown>%(list)d</ondown>
                <onleft>%(buttons)d</onleft>
                <onright>%(buttons)d</onright>
                <pagecontrol>%(bar)d</pagecontrol>
                <scrolltime>200</scrolltime>
                <itemlayout height="104" width="560">%(row)s
                </itemlayout>
                <focusedlayout height="104" width="560">
                    <!-- The mini guide's card (Live TV's raised glass, tools/glass.py). -->
                    <control type="group">
                        <animation effect="fade" start="100" end="50" time="0">UnFocus</animation>%(card)s
                    </control>%(focused_row)s
                </focusedlayout>
            </control>
            <control type="scrollbar" id="%(bar)d">
                <left>618</left><top>156</top><width>6</width><height>728</height>
                <onleft>%(list)d</onleft>
                <orientation>vertical</orientation>
            </control>
            <!-- Done along the foot (Left or Right from the list); Back leaves the choice as it was. -->
            <control type="grouplist" id="%(buttons)d">
                <left>40</left><top>952</top><width>560</width><height>80</height>
                <orientation>horizontal</orientation>
                <onup>%(list)d</onup>
                <onleft>%(list)d</onleft>
                <onright>%(list)d</onright>
                <include content="DefaultDialogButton">
                    <param name="id" value="%(done)d" />
                    <param name="label" value="Done" />
                    <param name="width" value="272" />
                    <param name="height" value="80" />
                    <param name="border" value="40" />
                </include>
            </control>
        </control>
    </controls>
</window>
''' % {'list': PICK_LIST, 'done': PICK_DONE, 'bar': PICK_BAR, 'buttons': PICK_BUTTONS, 'text': TEXT,
       'dim': TEXT_DIM, 'amber': AMBER, 'glass': MENU_GLASS,
       'card': raised_glass(0, 4, 560, 96, indent='                        '), 'row': picker_row(False), 'focused_row': picker_row(True)}


if __name__ == '__main__':
    for name, xml in (('Custom_%d_SiloMultiview.xml' % PAGE, page()), (PICKER, picker())):
        with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
            handle.write(xml)
        print('Wrote xml/%s' % name)
