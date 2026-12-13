#!/usr/bin/env python3
"""Live TV's Sports Hub (window 1184), as Sky Stream's: a panel at the right
over a match, opened from the overlay's Sports Hub button while sport plays
(KodiConnectForSilo's tv.playing_sport); or full screen from the TV page's
Sports button (silokodi.hub.full), the viewer's next match at the left with
Remind me (or Watch while it's on). Its tabs are five lists in one place,
each shown while it has focus: On TV (OK watches what's on, or sets a
reminder for what's to come), Fixtures (OK sets a reminder, or watches),
Results (OK shows the score), Table (the viewer's team marked) and
Highlights (OK plays). Left and Right change tab (Left from On TV: the next
match's button, full screen), Up and Down move in it, Back closes.
KodiConnectForSilo's sportshub.py publishes every value (silokodi.hub.*)
and refreshes them while the hub is open.

    python3 tools/build_hub.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_tv import ACCENT, LIVE_GLASS, LIVE_RED, genre_live, live_badge, sky_key  # noqa: E402
from skyline_common import ROOT, SAFE_X, TEXT, write_section  # noqa: E402

HUB_ID = 1184
LIVE_LIST, RESULTS_LIST, TABLE_LIST, HIGHLIGHTS_LIST, FIXTURES_LIST = 5701, 5702, 5703, 5704, 5705
TABS = ((LIVE_LIST, 'On TV'), (FIXTURES_LIST, 'Fixtures'), (RESULTS_LIST, 'Results'), (TABLE_LIST, 'Table'),
        (HIGHLIGHTS_LIST, 'Highlights'))
LIVE, FIXTURES, RESULTS, TABLE, HIGHLIGHTS = 16, 8, 6, 24, 8  # sportshub.py's places
REMIND, WATCH = 5710, 5711  # the full hub's next match's buttons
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
FULL = 'String.IsEqual(Window(Home).Property(silokodi.hub.full),1)'
# Full screen with a next match to show (the viewer has teams): its buttons can take focus.
FULL_NEXT = FULL + ' + !String.IsEmpty(Window(Home).Property(silokodi.hub.next.title))'
NEXT_LIVE = '!String.IsEmpty(Window(Home).Property(silokodi.hub.next.live))'
OUTCOME = {'W': 'FF2E9E5B', 'D': 'FF7A8394', 'L': LIVE_RED}


def prop(name):
    return P % name


def items(kind, count, fields, empty, click=None):
    """A list's static items from the published places (silokodi.hub.<kind>.N.*),
    each while it has a value, and a last one saying there are none: an
    empty list can't take focus (Left/Right would leave nothing selected)."""
    out = ''
    for n in range(1, count + 1):
        first = prop('%s.%d.%s' % (kind, n, fields[0]))
        props = ''.join('\n                    <property name="%s">$INFO[%s]</property>'
                        % (field, prop('%s.%d.%s' % (kind, n, field))) for field in fields)
        # click(n): actions, each an action or (condition, action).
        action = ''.join('\n                    <onclick%s>%s</onclick>' % (
            (' condition="%s"' % a[0], a[1]) if isinstance(a, tuple) else ('', a)) for a in (click(n) if click else ()))
        out += """
                <item>
                    <label>$INFO[%(first)s]</label>%(props)s%(action)s
                    <visible>!String.IsEmpty(%(first)s)</visible>
                </item>""" % {'first': first, 'props': props, 'action': action}
    return out + """
                <item>
                    <label>%(empty)s</label>
                    <property name="empty">1</property>
                    <visible>String.IsEmpty(%(first)s)</visible>
                </item>""" % {'empty': empty, 'first': prop('%s.1.%s' % (kind, fields[0]))}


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
                        <control type="label">
                            <left>%(ux)d</left><top>16</top><width>140</width><height>28</height>
                            <align>right</align><aligny>center</aligny>
                            <font>silo_badge</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>UPCOMING</label>
                            <visible>String.IsEqual(ListItem.Property(tag),UPCOMING)</visible>
                        </control>
                    </control>""" % {
        'real': real, 'ink': ink, 'soft': soft, 'tw': CW - 200 - 170, 'sw': CW - 200 - 24, 'bw': CW - 200 - 24,
        'track': '33000000' if focused else '33FFFFFF', 'sx': CW - 164, 'bx': CW - 84, 'ux': CW - 164,
        'clock': soft, 'badge': live_badge('true', indent='                            ')}


def result_layout(focused):
    """A result: the date and competition, then home v away with their badges;
    the score hidden until OK (sportshub's shown), then the team's W, D or L."""
    ink = 'FF000000' if focused else TEXT
    soft = 'B3000000' if focused else DIM
    shown = '!String.IsEmpty(ListItem.Property(shown))'
    mid = CW // 2
    chips = ''.join("""
                        <control type="group">
                            <left>%(x)d</left><top>14</top>
                            <visible>%(shown)s + String.IsEqual(ListItem.Property(outcome),%(o)s)</visible>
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
                        </control>""" % {'x': CW - 60, 'shown': shown, 'o': o, 'c': c} for o, c in OUTCOME.items())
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
                            <visible>%(shown)s</visible>
                        </control>
                        <control type="label">
                            <left>%(sx)d</left><top>56</top><width>140</width><height>40</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_badge</font>
                            <textcolor>%(soft)s</textcolor>
                            <label>%(hint)s</label>
                            <visible>!%(shown)s</visible>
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
        'ink': ink, 'soft': soft, 'shown': shown, 'chips': chips, 'lw': CW - 120, 'nw': mid - 70 - 76 - 8,
        'sx': mid - 70, 'ax': mid + 70 + 8, 'abx': CW - 64, 'hint': 'Show score' if focused else 'Score hidden'}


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
    for name, control_id in [('Tab', list_id) for list_id, _ in TABS] + [('Button', REMIND), ('Button', WATCH)]:
        out += """    <variable name="SiloHub%(name)s%(id)d">
        <value condition="Control.HasFocus(%(id)d)">SkylineFocusText</value>
        <value>%(text)s</value>
    </variable>
""" % {'name': name, 'id': control_id, 'text': TEXT}
    # The next match's button says whether its reminder is set.
    out += """    <variable name="SiloHubRemind">
        <value condition="!String.IsEmpty(Window(Home).Property(silokodi.hub.next.reminded))">Reminder set</value>
        <value>Remind me</value>
    </variable>
"""
    return out + '    %s\n' % VAR_END


def to_table():
    """Onto the Table tab: on the viewer's team's row."""
    return 'SetFocus(%d,$INFO[%s],absolute)' % (TABLE_LIST, prop('table.mine'))


def hero_button(control_id, label, icon, clicks, visible, right):
    """The next match's button, as the TV page's: an icon and a label in a
    pill, lit when focused; Right goes to the tabs."""
    lit = 'Control.HasFocus(%d)' % control_id
    return """
                <control type="group">
                    <width>300</width><height>56</height>
                    <visible>%(visible)s</visible>
                    <control type="button" id="%(id)d">
                        <width>300</width><height>56</height>
                        <label />
                        <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
                        <texturenofocus border="28" colordiffuse="33FFFFFF">silo/pill_28.png</texturenofocus>%(clicks)s
                        <onleft>noop</onleft><onright>%(right)s</onright><onup>noop</onup><ondown>noop</ondown>
                    </control>
                    <control type="image">
                        <left>26</left><top>15</top><width>26</width><height>26</height>
                        <texture colordiffuse="$VAR[SiloHubButton%(id)d]">%(icon)s</texture>
                    </control>
                    <control type="label">
                        <left>66</left><width>220</width><height>56</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>$VAR[SiloHubButton%(id)d]</textcolor>
                        <label>%(label)s</label>
                    </control>
                </control>""" % {'id': control_id, 'text': TEXT, 'icon': icon, 'label': label, 'visible': visible,
                                 'right': right, 'lit': lit,
                                 'clicks': ''.join('\n                        <onclick>%s</onclick>' % a for a in clicks)}


def next_match():
    """The full hub's left: the viewer's next match (sportshub's next.*):
    its competition, the badges and names, when, where and how soon, its
    channel once the guide lists it; Remind me (Reminder set once it is),
    or Watch while it's on."""
    n = lambda field: 'Window(Home).Property(silokodi.hub.next.%s)' % field  # noqa: E731
    known = '!String.IsEmpty(%s)' % n('title')
    remind = hero_button(REMIND, '$VAR[SiloHubRemind]', 'silo/bell.png', ['RunPlugin($INFO[%s])' % n('remind')],
                         '!%s' % NEXT_LIVE, 'SetFocus(%d)' % LIVE_LIST)
    watch = hero_button(WATCH, 'Watch', 'silo/icon_play.png',
                        ['Dialog.Close(%d)' % HUB_ID, 'RunPlugin($INFO[%s])' % n('watch')], NEXT_LIVE,
                        'SetFocus(%d)' % LIVE_LIST)
    side = """
                <control type="image">
                    <left>%(x)d</left><top>230</top><width>240</width><height>240</height>
                    <aspectratio>keep</aspectratio>
                    <texture background="true">$INFO[%(badge)s]</texture>
                </control>
                <control type="label">
                    <left>%(nx)d</left><top>484</top><width>360</width><height>44</height>
                    <align>center</align>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(name)s]</label>
                </control>"""
    sides = (side % {'x': 0, 'nx': -60, 'badge': n('home_badge'), 'name': n('home'), 'text': TEXT}
             + side % {'x': 420, 'nx': 360, 'badge': n('away_badge'), 'name': n('away'), 'text': TEXT})
    return """
            <control type="group">
                <left>%(x)d</left>
                <visible>%(full)s</visible>
                <control type="label">
                    <top>110</top><width>900</width><height>34</height>
                    <font>silo_detail</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>Next match</label>
                </control>
                <control type="label">
                    <top>150</top><width>900</width><height>40</height>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(competition)s]</label>
                </control>
                <control type="group">
                    <visible>%(known)s</visible>%(sides)s
                    <control type="label">
                        <left>240</left><top>230</top><width>180</width><height>240</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_tv_title</font>
                        <textcolor>%(dim)s</textcolor>
                        <label>v</label>
                    </control>
                    <control type="label">
                        <top>566</top><width>900</width><height>44</height>
                        <font>silo_row</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[%(when)s]</label>
                    </control>
                    <control type="label">
                        <top>618</top><width>900</width><height>36</height>
                        <font>silo_meta</font>
                        <textcolor>%(dim)s</textcolor>
                        <label>$INFO[%(facts)s]</label>
                    </control>
                    <control type="label">
                        <top>658</top><width>900</width><height>36</height>
                        <font>silo_meta</font>
                        <textcolor>%(dim)s</textcolor>
                        <label>$INFO[%(channel)s]</label>
                    </control>
                    <control type="grouplist">
                        <top>740</top><width>900</width><height>56</height>
                        <orientation>horizontal</orientation>
                        <itemgap>14</itemgap>%(remind)s%(watch)s
                    </control>
                </control>
                <control type="label">
                    <top>230</top><width>860</width><height>120</height>
                    <font>silo_meta</font>
                    <wrapmultiline>true</wrapmultiline>
                    <textcolor>%(dim)s</textcolor>
                    <label>Add your teams in KodiConnectForSilo's Live TV settings to see their next match here.</label>
                    <visible>!%(known)s</visible>
                </control>
            </control>""" % {'x': SAFE_X, 'full': FULL, 'dim': DIM, 'text': TEXT, 'known': known, 'sides': sides,
                             'competition': n('competition'), 'when': n('when'), 'facts': n('facts'),
                             'channel': n('channel'), 'remind': remind, 'watch': watch}


HUB_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_hub.py: edit that, not this. Live TV's Sports Hub. -->
<window id="%(id)d" type="dialog">
    <defaultcontrol always="true">%(first)d</defaultcontrol>
    <!-- Full screen (the TV page's Sports button): the next match's button first. -->
    <onload condition="%(full_next)s + !%(next_live)s">SetFocus(%(remind)d)</onload>
    <onload condition="%(full_next)s + %(next_live)s">SetFocus(%(watch)d)</onload>
    <!-- Results' scores hide again for the next time. -->%(hide)s
    <controls>
        <!-- Full screen: the page behind the panel, and the next match. -->
        <control type="group">
            <visible>%(full)s</visible>
            <animation effect="fade" start="0" end="100" time="220">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="180">WindowClose</animation>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="FF0B0E14">colors/white.png</texture>
            </control>%(next)s
        </control>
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
            <!-- Full screen: the day and time (nothing's playing to say it). -->
            <control type="label">
                <left>%(cx)d</left><top>88</top><width>%(cw)d</width><height>44</height>
                <aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[System.Date(dddd d mmmm)]</label>
                <visible>%(full)s</visible>
            </control>
            <control type="label">
                <left>%(cx)d</left><top>136</top><width>%(cw)d</width><height>34</height>
                <font>silo_meta</font>
                <textcolor>%(dim)s</textcolor>
                <label>$INFO[System.Time]</label>
                <visible>%(full)s</visible>
            </control>
            <!-- The match playing: LIVE, its title, and ESPN's clock (else its times). -->
            <control type="grouplist">
                <left>%(cx)d</left><top>88</top><width>%(cw)d</width><height>44</height>
                <visible>!%(full)s</visible>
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
                <visible>!%(full)s</visible>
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
    fixture_on = lambda n: '!String.IsEmpty(%s)' % prop('fx.%d.live' % n)  # noqa: E731
    lists = (
        list_xml(LIVE_LIST, 132, 120, items('live', LIVE, ('title', 'sub', 'logo', 'picture', 'tag', 'progress', 'score', 'clock'),
                                       'No live sport on TV in the next two days', play_or_remind('live', live_on)),
                 live_layout, [(FULL_NEXT + ' + !' + NEXT_LIVE, 'SetFocus(%d)' % REMIND),
                               (FULL_NEXT + ' + ' + NEXT_LIVE, 'SetFocus(%d)' % WATCH), ('![%s]' % FULL_NEXT, 'noop')],
                 FIXTURES_LIST)
        + list_xml(FIXTURES_LIST, 116, 104, items(
            'fx', FIXTURES, ('home', 'away', 'line', 'time', 'home_badge', 'away_badge', 'reminded', 'live'),
            'No fixtures: add your teams in KodiConnectForSilo\'s Live TV settings', play_or_remind('fx', fixture_on)),
            fixture_layout, LIVE_LIST, RESULTS_LIST)
        + list_xml(RESULTS_LIST, 116, 104, items(
            'result', RESULTS, ('home', 'away', 'date', 'competition', 'home_badge', 'away_badge', 'score', 'outcome',
                                'shown'),
            'No results: add your teams in KodiConnectForSilo\'s Live TV settings',
            lambda n: ('SetProperty(silokodi.hub.result.%d.shown,1,home)' % n,)),
            result_layout, FIXTURES_LIST, to_table())
        + list_xml(TABLE_LIST, 60, 56, items('table', TABLE, ('name', 'rank', 'badge', 'played', 'gd', 'points', 'mine'),
                                         'No table for your team\'s league'),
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
            + sky_key('OK', 'Remind me', '[%s | %s] + String.IsEmpty(ListItem.Property(empty))'
                      ' + String.IsEmpty(ListItem.Property(reminded)) + !String.IsEqual(ListItem.Property(tag),LIVE)'
                      ' + String.IsEmpty(ListItem.Property(live))' % (on(LIVE_LIST), on(FIXTURES_LIST)))
            + sky_key('OK', 'Remove reminder', '[%s | %s] + !String.IsEmpty(ListItem.Property(reminded))'
                      % (on(LIVE_LIST), on(FIXTURES_LIST)))
            + sky_key('OK', 'Watch', on(FIXTURES_LIST) + ' + !String.IsEmpty(ListItem.Property(live))')
            + sky_key('OK', 'Show score', on(RESULTS_LIST) + ' + String.IsEmpty(ListItem.Property(empty))')
            + sky_key('OK', 'Play', on(HIGHLIGHTS_LIST) + ' + String.IsEmpty(ListItem.Property(empty))')
            + sky_key('Back', 'Close', 'true'))
    hide = ''.join('\n    <onunload>ClearProperty(silokodi.hub.result.%d.shown,home)</onunload>' % n
                   for n in range(1, RESULTS + 1))
    return HUB_XML % {'id': HUB_ID, 'first': LIVE_LIST, 'hide': hide, 'x': HUB_X, 'w': HUB_W, 'panel': PANEL,
                      'cx': CX, 'cw': CW, 'dim': DIM, 'text': TEXT, 'title': prop('title'),
                      'channel': prop('channel'), 'clock': prop('clock'), 'ty': TABS_Y, 'tabs': tab_pills(),
                      'hy': LIST_Y - 30, 'table': TABLE_LIST, 'league': prop('table.name'), 'headings': headings,
                      'lists': lists, 'keys': keys,
                      'live': live_badge('true', indent='                        '),
                      'on_live': genre_live('VideoPlayer'), 'full': FULL, 'full_next': FULL_NEXT, 'next_live': NEXT_LIVE,
                      'remind': REMIND, 'watch': WATCH, 'next': next_match()}


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloSportsHub.xml' % HUB_ID), 'w', encoding='utf-8') as handle:
        handle.write(build_hub())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), VAR_START, VAR_END, variables(), '</includes>')
    print('Wrote xml/Custom_%d_SiloSportsHub.xml and its variables' % HUB_ID)
