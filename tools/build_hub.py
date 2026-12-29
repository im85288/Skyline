#!/usr/bin/env python3
"""Live TV's Sports Hub (window 1184), as Sky Stream's: a panel at the right
over a match, opened from the overlay's Sports Hub button while sport plays
(KodiConnectForSilo's tv.playing_sport). The TV page's Sports button opens
the same values full screen: the Sports page (build_sports.py). Its tabs are
five lists in one place, each shown while it has focus: On TV (OK watches
what's on, or sets a reminder for what's to come), Fixtures and Results
(with their scores; OK on either opens the match centre, where a fixture
has its Remind me or Watch, as on the Sports page), Table (the viewer's team marked) and Highlights (OK plays). Left
and Right change tab, Up and Down move in it, Back closes.
KodiConnectForSilo's sportshub.py publishes every value (silokodi.hub.*)
and refreshes them while the hub is open.

    python3 tools/build_hub.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_tv import ACCENT, LIVE_GLASS, LIVE_RED, UPCOMING_W, genre_live, live_badge, sky_key, upcoming_badge  # noqa: E402
from skyline_common import ROOT, TEXT, write_section  # noqa: E402

HUB_ID = 1184
LIVE_LIST, RESULTS_LIST, TABLE_LIST, HIGHLIGHTS_LIST, FIXTURES_LIST = 5701, 5702, 5703, 5704, 5705
TABS = ((LIVE_LIST, 'On TV'), (FIXTURES_LIST, 'Fixtures'), (RESULTS_LIST, 'Results'), (TABLE_LIST, 'Table'),
        (HIGHLIGHTS_LIST, 'Highlights'))
# sportshub.py's places. Results: the whole season, so a kept match's highlights
# open from its match centre (Watch highlights).
LIVE, FIXTURES, RESULTS, TABLE, HIGHLIGHTS = 16, 8, 60, 24, 8
HUB_X = 1080                 # the panel's left edge: the match keeps the rest
HUB_W = 1920 - HUB_X
PAD = 48
CX, CW = HUB_X + PAD, HUB_W - 2 * PAD   # the content's left and width
PANEL = 'E6' + LIVE_GLASS[2:]           # Live TV's glass, nearly solid: a panel of text and numbers
TABS_Y = 188
LIST_Y = 276
LIST_H = 1000 - LIST_Y
DIM = 'B3EDEDED'
P = 'Window(Home).Property(silokodi.hub.%s)'
OUTCOME = {'W': 'FF2E9E5B', 'D': 'FF7A8394', 'L': LIVE_RED}


def prop(name):
    return P % name


# An empty list's OK while no team is chosen: the Your team button's own.
CHOOSE = ('\n                    <onclick condition="!String.IsEmpty(%s)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=sports_team)</onclick>'
          '\n                    <onclick condition="String.IsEmpty(%s)">noop</onclick>') % ((prop('none.pick'),) * 2)


def nothing(name):
    """What the team's list says while it's empty: why, from KodiConnectForSilo (sportshub.nothing_texts)."""
    return '$INFO[%s]' % prop('none.' + name)


def items(kind, count, fields, empty=None, click=None, value=prop, choose=False):
    """A list's static items from the published places, value('<kind>.N.<field>')
    (the hub's silokodi.hub.* unless told; the Sports page's and the match
    centre's too, build_sports.py), each while it has a value; with empty, a
    last one saying there are none: an empty list can't take focus (Left/Right
    would leave nothing selected). choose: its OK chooses the team while none is
    (KodiConnectForSilo's silokodi.hub.none.pick, and its words then say so)."""
    out = ''
    for n in range(1, count + 1):
        first = value('%s.%d.%s' % (kind, n, fields[0]))
        props = ''.join('\n                    <property name="%s">$INFO[%s]</property>'
                        % (field, value('%s.%d.%s' % (kind, n, field))) for field in fields)
        # click(n): actions, each an action or (condition, action).
        action = ''.join('\n                    <onclick%s>%s</onclick>' % (
            (' condition="%s"' % a[0], a[1]) if isinstance(a, tuple) else ('', a)) for a in (click(n) if click else ()))
        out += """
                <item>
                    <label>$INFO[%(first)s]</label>%(props)s%(action)s
                    <visible>!String.IsEmpty(%(first)s)</visible>
                </item>""" % {'first': first, 'props': props, 'action': action}
    if empty:
        out += """
                <item>
                    <label>%(empty)s</label>
                    <property name="empty">1</property>%(choose)s
                    <visible>String.IsEmpty(%(first)s)</visible>
                </item>""" % {'empty': empty, 'first': value('%s.1.%s' % (kind, fields[0])), 'choose': CHOOSE if choose else ''}
    return out


def empty_line(focused):
    """The one line of a list with nothing in it."""
    return """
                    <control type="label">
                        <left>24</left><width>%(w)d</width><height>96</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(c)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                        <visible>!String.IsEmpty(ListItem.Property(empty))</visible>
                    </control>""" % {'w': CW - 48, 'c': 'FF000000' if focused else DIM}


def focus_card(height):
    """The focused row: the skin's white, rounded (the options panel's pill)."""
    return """
                    <control type="image">
                        <width>%d</width><height>%d</height>
                        <texture border="24" colordiffuse="%s">silo/pill_24.png</texture>
                    </control>""" % (CW, height, TEXT)


def list_xml(list_id, row, card, content, layout, left, right):
    """A tab's list; left: an action, or [(condition, action)]."""
    shown = 'Control.HasFocus(%d)' % list_id
    lefts = left if isinstance(left, list) else [(None, left)]  # an id, an action, or [(condition, action)]
    moves = ''.join('<onleft%s>%s</onleft>' % (' condition="%s"' % c if c else '', a) for c, a in lefts) \
        + '<onright>%s</onright>' % right
    return """
            <control type="list" id="%(id)d">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
                <visible allowhiddenfocus="true">%(shown)s</visible>
                <orientation>vertical</orientation>
                <scrolltime tween="cubic" easing="out">160</scrolltime>
                %(moves)s
                <content>%(content)s
                </content>
                <itemlayout height="%(row)d" width="%(w)d">%(plain)s
                </itemlayout>
                <focusedlayout height="%(row)d" width="%(w)d">%(focus)s%(lit)s
                </focusedlayout>
            </control>""" % {'id': list_id, 'x': CX, 'y': LIST_Y, 'w': CW, 'h': LIST_H, 'shown': shown,
                             'moves': moves, 'content': content, 'row': row,
                             'plain': layout(False) + empty_line(False),
                             'focus': focus_card(card), 'lit': layout(True) + empty_line(True)}


def live_layout(focused):
    """A live match: the programme's picture (else the channel's logo on a dark
    tile), the title, the channel and time left (or when it starts), LIVE or
    the score and clock (grey, as the line beside it), the bar."""
    ink = 'FF000000' if focused else TEXT
    soft = 'B3000000' if focused else DIM
    real = '!String.IsEmpty(ListItem.Property(title))'
    return """
                    <control type="group">
                        <visible>%(real)s</visible>
                        <control type="image">
                            <left>16</left><top>15</top><width>160</width><height>90</height>
                            <texture diffuse="silo/card_landscape_mask.png" colordiffuse="FF1C2433">colors/white.png</texture>
                        </control>
                        <control type="image">
                            <left>36</left><top>27</top><width>120</width><height>66</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(logo)]</texture>
                            <visible>String.IsEmpty(ListItem.Property(picture))</visible>
                        </control>
                        <control type="image">
                            <left>16</left><top>15</top><width>160</width><height>90</height>
                            <aspectratio>scale</aspectratio>
                            <texture background="true" diffuse="silo/card_landscape_mask.png">$INFO[ListItem.Property(picture)]</texture>
                        </control>
                        <control type="label">
                            <left>200</left><top>14</top><width>%(tw)d</width><height>36</height>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(title)]</label>
                        </control>
                        <!-- The channel and time left: the row's width, short of the clock when ESPN gives one. -->
                        <control type="label">
                            <left>200</left><top>52</top><width>%(sw)d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>$INFO[ListItem.Property(sub)]</label>
                            <visible>String.IsEmpty(ListItem.Property(clock))</visible>
                        </control>
                        <control type="label">
                            <left>200</left><top>52</top><width>%(tw)d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>$INFO[ListItem.Property(sub)]</label>
                            <visible>!String.IsEmpty(ListItem.Property(clock))</visible>
                        </control>
                        <control type="progress">
                            <left>200</left><top>96</top><width>%(bw)d</width><height>6</height>
                            <texturebg colordiffuse="%(track)s">colors/white.png</texturebg>
                            <midtexture colordiffuse="%(ink)s">colors/white.png</midtexture>
                            <info>ListItem.Property(progress)</info>
                            <visible>!String.IsEmpty(ListItem.Property(progress))</visible>
                        </control>
                        <!-- ESPN's score and clock, else LIVE (or UPCOMING) -->
                        <control type="label">
                            <left>%(sx)d</left><top>10</top><width>140</width><height>40</height>
                            <align>right</align>
                            <font>silo_tab</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(score)]</label>
                        </control>
                        <control type="label">
                            <left>%(sx)d</left><top>52</top><width>140</width><height>32</height>
                            <align>right</align>
                            <font>silo_card_sub</font>
                            <textcolor>%(clock)s</textcolor>
                            <label>$INFO[ListItem.Property(clock)]</label>
                        </control>
                        <control type="group">
                            <left>%(bx)d</left><top>16</top>
                            <visible>String.IsEmpty(ListItem.Property(score)) + String.IsEqual(ListItem.Property(tag),LIVE)</visible>%(badge)s
                        </control>
                        <control type="group">
                            <left>%(ux)d</left><top>16</top>
                            <visible>String.IsEmpty(ListItem.Property(score)) + String.IsEqual(ListItem.Property(tag),UPCOMING)</visible>%(upcoming)s
                        </control>
                    </control>""" % {
        'real': real, 'ink': ink, 'soft': soft, 'tw': CW - 200 - 170, 'sw': CW - 200 - 24, 'bw': CW - 200 - 24,
        'track': '33000000' if focused else '33FFFFFF', 'sx': CW - 164, 'bx': CW - 84, 'ux': CW - 24 - UPCOMING_W,
        'clock': soft, 'badge': live_badge('true', indent='                            '),
        'upcoming': upcoming_badge('true', indent='                            ')}


def result_layout(focused):
    """A result: the date and competition, then home v away with their badges;
    the score between, then the team's W, D or L."""
    ink = 'FF000000' if focused else TEXT
    soft = 'B3000000' if focused else DIM
    mid = CW // 2
    chips = ''.join("""
                        <control type="group">
                            <left>%(x)d</left><top>14</top>
                            <visible>String.IsEqual(ListItem.Property(outcome),%(o)s)</visible>
                            <control type="image">
                                <width>36</width><height>28</height>
                                <texture border="8" colordiffuse="%(c)s">silo/badge_solid.png</texture>
                            </control>
                            <control type="label">
                                <width>36</width><height>28</height>
                                <align>center</align><aligny>center</aligny>
                                <font>silo_badge</font>
                                <textcolor>FFFFFFFF</textcolor>
                                <label>%(o)s</label>
                            </control>
                        </control>""" % {'x': CW - 60, 'o': o, 'c': c} for o, c in OUTCOME.items())
    return """
                    <control type="group">
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>
                        <control type="label">
                            <left>24</left><top>12</top><width>%(lw)d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>$INFO[ListItem.Property(date)]$INFO[ListItem.Property(competition),  ·  ]</label>
                        </control>%(chips)s
                        <control type="image">
                            <left>24</left><top>56</top><width>40</width><height>40</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(home_badge)]</texture>
                        </control>
                        <control type="label">
                            <left>76</left><top>56</top><width>%(nw)d</width><height>40</height>
                            <aligny>center</aligny>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(home)]</label>
                        </control>
                        <control type="label">
                            <left>%(sx)d</left><top>56</top><width>140</width><height>40</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_tab</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(score)]</label>
                        </control>
                        <control type="label">
                            <left>%(ax)d</left><top>56</top><width>%(nw)d</width><height>40</height>
                            <align>right</align><aligny>center</aligny>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(away)]</label>
                        </control>
                        <control type="image">
                            <left>%(abx)d</left><top>56</top><width>40</width><height>40</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(away_badge)]</texture>
                        </control>
                    </control>""" % {
        'ink': ink, 'soft': soft, 'chips': chips, 'lw': CW - 120, 'nw': mid - 70 - 76 - 8,
        'sx': mid - 70, 'ax': mid + 70 + 8, 'abx': CW - 64}


def fixture_layout(focused):
    """A fixture: its date, competition and channel (once the guide lists
    it), then home v away with their badges and the kick-off time between;
    a bell while its reminder is set, LIVE while it's on."""
    ink = 'FF000000' if focused else TEXT
    soft = 'B3000000' if focused else DIM
    mid = CW // 2
    return """
                    <control type="group">
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>
                        <control type="label">
                            <left>24</left><top>12</top><width>%(lw)d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>$INFO[ListItem.Property(line)]</label>
                        </control>
                        <control type="image">
                            <left>%(bx)d</left><top>12</top><width>28</width><height>28</height>
                            <texture colordiffuse="%(ink)s">silo/bell.png</texture>
                            <visible>!String.IsEmpty(ListItem.Property(reminded))</visible>
                        </control>
                        <control type="group">
                            <left>%(lx)d</left><top>12</top>
                            <visible>!String.IsEmpty(ListItem.Property(live))</visible>%(badge)s
                        </control>
                        <control type="image">
                            <left>24</left><top>56</top><width>40</width><height>40</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(home_badge)]</texture>
                        </control>
                        <control type="label">
                            <left>76</left><top>56</top><width>%(nw)d</width><height>40</height>
                            <aligny>center</aligny>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(home)]</label>
                        </control>
                        <control type="label">
                            <left>%(sx)d</left><top>56</top><width>140</width><height>40</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_tab</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(time)]</label>
                        </control>
                        <control type="label">
                            <left>%(ax)d</left><top>56</top><width>%(nw)d</width><height>40</height>
                            <align>right</align><aligny>center</aligny>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(away)]</label>
                        </control>
                        <control type="image">
                            <left>%(abx)d</left><top>56</top><width>40</width><height>40</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(away_badge)]</texture>
                        </control>
                    </control>""" % {
        'ink': ink, 'soft': soft, 'lw': CW - 120, 'nw': mid - 70 - 76 - 8, 'sx': mid - 70, 'ax': mid + 70 + 8,
        'abx': CW - 64, 'bx': CW - 56, 'lx': CW - 84, 'badge': live_badge('true', indent='                            ')}


# The table's columns: (left, width, field, heading).
COLUMNS = ((410, 90, 'played', 'P'), (500, 100, 'gd', 'GD'), (600, CW - 24 - 600, 'points', 'Pts'))


def table_layout(focused):
    """A league row: rank, badge, team, played, goal difference, points; the
    viewer's team's in the accent colour."""
    mine = '!String.IsEmpty(ListItem.Property(mine))'
    ink = 'FF000000' if focused else TEXT
    cells = ''.join("""
                        <control type="label">
                            <left>%d</left><width>%d</width><height>56</height>
                            <align>right</align><aligny>center</aligny>
                            <font>silo_card_sub</font>
                            <textcolor>%s</textcolor>
                            <label>$INFO[ListItem.Property(%s)]</label>
                        </control>""" % (x, w, ink, field) for x, w, field, _ in COLUMNS)
    marked = '' if focused else """
                        <control type="image">
                            <width>%d</width><height>56</height>
                            <texture border="24" colordiffuse="40%s">silo/pill_24.png</texture>
                            <visible>%s</visible>
                        </control>""" % (CW, ACCENT[2:], mine)
    return """
                    <control type="group">
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>%(marked)s
                        <control type="label">
                            <left>12</left><width>48</width><height>56</height>
                            <align>right</align><aligny>center</aligny>
                            <font>silo_card_sub</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>$INFO[ListItem.Property(rank)]</label>
                        </control>
                        <control type="image">
                            <left>76</left><top>11</top><width>34</width><height>34</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(badge)]</texture>
                        </control>
                        <control type="label">
                            <left>126</left><width>280</width><height>56</height>
                            <aligny>center</aligny>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(name)]</label>
                        </control>%(cells)s
                    </control>""" % {'marked': marked, 'soft': 'B3000000' if focused else DIM, 'ink': ink,
                                     'cells': cells}


def highlight_layout(focused):
    """A highlight: its picture, title and length."""
    ink = 'FF000000' if focused else TEXT
    soft = 'B3000000' if focused else DIM
    return """
                    <control type="group">
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>
                        <control type="image">
                            <left>16</left><top>15</top><width>160</width><height>90</height>
                            <texture diffuse="silo/card_landscape_mask.png" colordiffuse="FF1C2433">colors/white.png</texture>
                        </control>
                        <control type="image">
                            <left>16</left><top>15</top><width>160</width><height>90</height>
                            <aspectratio>scale</aspectratio>
                            <texture background="true" diffuse="silo/card_landscape_mask.png">$INFO[ListItem.Property(picture)]</texture>
                        </control>
                        <control type="progress">
                            <left>24</left><top>95</top><width>144</width><height>4</height>
                            <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                            <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                            <info>ListItem.Property(percent)</info>
                            <visible>!String.IsEmpty(ListItem.Property(percent))</visible>
                        </control>
                        <control type="textbox">
                            <left>200</left><top>16</top><width>%(tw)d</width><height>66</height>
                            <font>silo_card_title</font>
                            <textcolor>%(ink)s</textcolor>
                            <label>$INFO[ListItem.Property(title)]</label>
                            <autoscroll>false</autoscroll>
                        </control>
                        <control type="label">
                            <left>200</left><top>80</top><width>%(tw)d</width><height>30</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>$INFO[ListItem.Property(sub)]</label>
                        </control>
                    </control>""" % {'ink': ink, 'soft': soft, 'tw': CW - 224, 'text': TEXT}


def tab_pills():
    """The tabs, the shown one (its list has focus) white; not buttons: Left
    and Right on the lists move between them. One label a tab, its colour a
    variable (VARIABLES): a second, black label shown only on focus was laid
    out too narrow, off centre and its last letter cut ("Tabl")."""
    out = ''
    for list_id, name in TABS:
        width = 12 * len(name) + 40  # five tabs in the panel's 744 px (Highlights' text: ~115 px)
        out += """
                <control type="group">
                    <width>%(w)d</width><height>48</height>
                    <control type="image">
                        <width>%(w)d</width><height>48</height>
                        <texture border="24" colordiffuse="%(text)s">silo/pill_24.png</texture>
                        <visible>Control.HasFocus(%(id)d)</visible>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>48</height>
                        <texture border="24" colordiffuse="26FFFFFF">silo/pill_24.png</texture>
                        <visible>!Control.HasFocus(%(id)d)</visible>
                    </control>
                    <control type="label">
                        <width>%(w)d</width><height>48</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>$VAR[SiloHubTab%(id)d]</textcolor>
                        <label>%(name)s</label>
                    </control>
                </control>""" % {'w': width, 'id': list_id, 'name': name, 'text': TEXT}
    return out


VAR_START, VAR_END = '<!-- Silo Skyline Sports Hub (tools/build_hub.py) -->', '<!-- end Silo Skyline Sports Hub -->'


def variables():
    """Variables.xml's section: each tab's text colour, the theme's focus text
    (black on Silo's white pill) on the shown one. build_colours doesn't
    reach Variables.xml, so the colour's name is written here."""
    out = '    %s\n' % VAR_START
    for name, control_id in [('Tab', list_id) for list_id, _ in TABS]:
        out += """    <variable name="SiloHub%(name)s%(id)d">
        <value condition="Control.HasFocus(%(id)d)">SkylineFocusText</value>
        <value>%(text)s</value>
    </variable>
""" % {'name': name, 'id': control_id, 'text': TEXT}
    return out + '    %s\n' % VAR_END


def to_table():
    """Onto the Table tab: on the viewer's team's row."""
    return 'SetFocus(%d,$INFO[%s],absolute)' % (TABLE_LIST, prop('table.mine'))


HUB_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_hub.py: edit that, not this. Live TV's Sports Hub. -->
<window id="%(id)d" type="dialog">
    <defaultcontrol always="true">%(first)d</defaultcontrol>
    <controls>
        <control type="group">
            <animation effect="slide" start="%(w)d,0" end="0,0" time="260" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="slide" start="0,0" end="%(w)d,0" time="200" tween="cubic" easing="in">WindowClose</animation>
            <control type="image">
                <left>%(x)d</left><top>0</top><width>%(w)d</width><height>1080</height>
                <texture colordiffuse="%(panel)s">colors/white.png</texture>
            </control>
            <control type="label">
                <left>%(cx)d</left><top>48</top><width>%(cw)d</width><height>32</height>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>Sports Hub</label>
            </control>
            <!-- The match playing: LIVE, its title, and ESPN's clock (else its times). -->
            <control type="grouplist">
                <left>%(cx)d</left><top>88</top><width>%(cw)d</width><height>44</height>
                <orientation>horizontal</orientation>
                <itemgap>14</itemgap>
                <usecontrolcoords>true</usecontrolcoords>
                <control type="group">
                    <width>60</width><height>44</height>
                    <visible>%(on_live)s</visible>
                    <control type="group">
                        <top>8</top>%(live)s
                    </control>
                </control>
                <control type="label">
                    <width>auto</width><height>44</height>
                    <aligny>center</aligny>
                    <font>silo_tab</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(title)s]</label>
                </control>
            </control>
            <control type="label">
                <left>%(cx)d</left><top>136</top><width>%(cw)d</width><height>34</height>
                <font>silo_meta</font>
                <textcolor>%(dim)s</textcolor>
                <label>$INFO[%(channel)s]$INFO[%(clock)s,  ·  ]</label>
            </control>
            <control type="grouplist">
                <left>%(cx)d</left><top>%(ty)d</top><width>%(cw)d</width><height>48</height>
                <orientation>horizontal</orientation>
                <itemgap>12</itemgap>%(tabs)s
            </control>
            <!-- The table's headings: its league, then the columns. -->
            <control type="group">
                <left>%(cx)d</left><top>%(hy)d</top>
                <visible>Control.HasFocus(%(table)d) + !String.IsEmpty(%(league)s)</visible>
                <control type="label">
                    <left>126</left><width>280</width><height>30</height>
                    <font>silo_badge</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(league)s]</label>
                </control>%(headings)s
            </control>%(lists)s
            <control type="grouplist">
                <left>%(cx)d</left><top>1016</top><width>%(cw)d</width><height>38</height>
                <orientation>horizontal</orientation>
                <itemgap>12</itemgap>
                <usecontrolcoords>true</usecontrolcoords>%(keys)s
            </control>
        </control>
    </controls>
</window>
"""


def build_hub():
    def play(kind):  # close the hub, then play the card's
        return lambda n: ('Dialog.Close(%d)' % HUB_ID, 'RunPlugin($INFO[%s])' % prop('%s.%d.play' % (kind, n)))

    def play_or_remind(kind, on):  # what's on: close and watch; else its reminder, the hub staying
        return lambda n: (('%s' % on(n), 'Dialog.Close(%d)' % HUB_ID),
                          'RunPlugin($INFO[%s])' % prop('%s.%d.play' % (kind, n)))
    live_on = lambda n: 'String.IsEqual(%s,LIVE)' % prop('live.%d.tag' % n)  # noqa: E731
    centre = lambda kind: lambda n: ('RunPlugin($INFO[%s])' % prop('%s.%d.centre' % (kind, n)),)  # noqa: E731
    lists = (
        list_xml(LIVE_LIST, 132, 120, items('live', LIVE, ('title', 'sub', 'logo', 'picture', 'tag', 'progress', 'score', 'clock', 'reminded'),
                                       'No live sport on TV in the next two days', play_or_remind('live', live_on)),
                 live_layout, 'noop', FIXTURES_LIST)
        + list_xml(FIXTURES_LIST, 116, 104, items(
            'fx', FIXTURES, ('home', 'away', 'line', 'time', 'home_badge', 'away_badge', 'reminded', 'live'),
            nothing('fx'), centre('fx'), choose=True),
            fixture_layout, LIVE_LIST, RESULTS_LIST)
        + list_xml(RESULTS_LIST, 116, 104, items(
            'result', RESULTS, ('home', 'away', 'date', 'competition', 'home_badge', 'away_badge', 'score', 'outcome'),
            nothing('result'), centre('result'), choose=True),
            result_layout, FIXTURES_LIST, to_table())
        + list_xml(TABLE_LIST, 60, 56, items('table', TABLE, ('name', 'rank', 'badge', 'played', 'gd', 'points', 'mine'),
                                         nothing('table'), choose=True),
                   table_layout, RESULTS_LIST, HIGHLIGHTS_LIST)
        + list_xml(HIGHLIGHTS_LIST, 132, 120, items('hl', HIGHLIGHTS, ('title', 'sub', 'picture', 'percent'),
                                               'No highlights on BBC iPlayer yet', play('hl')),
                   highlight_layout, to_table(), 'noop'))
    headings = ''.join("""
                <control type="label">
                    <left>%d</left><width>%d</width><height>30</height>
                    <align>right</align>
                    <font>silo_badge</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>
                </control>""" % (x, w, DIM, heading) for x, w, _, heading in COLUMNS)
    on = lambda list_id: 'Control.HasFocus(%d)' % list_id  # noqa: E731
    keys = (sky_key('◀ ▶', 'Tabs', 'true')
            + sky_key('OK', 'Watch', on(LIVE_LIST) + ' + String.IsEqual(ListItem.Property(tag),LIVE)')
            + sky_key('OK', 'Remind me', on(LIVE_LIST) + ' + String.IsEmpty(ListItem.Property(empty))'
                      ' + String.IsEmpty(ListItem.Property(reminded)) + !String.IsEqual(ListItem.Property(tag),LIVE)')
            + sky_key('OK', 'Remove reminder', on(LIVE_LIST) + ' + !String.IsEmpty(ListItem.Property(reminded))')
            + sky_key('OK', 'Match centre', '[%s | %s] + String.IsEmpty(ListItem.Property(empty))'
                      % (on(FIXTURES_LIST), on(RESULTS_LIST)))
            + sky_key('OK', 'Play', on(HIGHLIGHTS_LIST) + ' + String.IsEmpty(ListItem.Property(empty))')
            + sky_key('Back', 'Close', 'true'))
    return HUB_XML % {'id': HUB_ID, 'first': LIVE_LIST, 'x': HUB_X, 'w': HUB_W, 'panel': PANEL,
                      'cx': CX, 'cw': CW, 'dim': DIM, 'text': TEXT, 'title': prop('title'),
                      'channel': prop('channel'), 'clock': prop('clock'), 'ty': TABS_Y, 'tabs': tab_pills(),
                      'hy': LIST_Y - 30, 'table': TABLE_LIST, 'league': prop('table.name'), 'headings': headings,
                      'lists': lists, 'keys': keys,
                      'live': live_badge('true', indent='                        '),
                      'on_live': genre_live('VideoPlayer')}


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloSportsHub.xml' % HUB_ID), 'w', encoding='utf-8') as handle:
        handle.write(build_hub())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), VAR_START, VAR_END, variables(), '</includes>')
    print('Wrote xml/Custom_%d_SiloSportsHub.xml and its variables' % HUB_ID)
