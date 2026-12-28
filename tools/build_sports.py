#!/usr/bin/env python3
"""Live TV's Sports page (window 1186) and match centre (window 1187).

The Sports page is the Sports Hub full screen, opened from the TV page's
Sports button (KodiConnectForSilo's sports_hub&full=1), laid out as the TV
page: the viewer's next match as the hero (Remind me, or Watch while it's
on, and Match preview; while it's on, the page behind it is the two clubs'
colours), the hub's five tabs and Matches under it, and the shown tab's
cards in a row under those. Down goes hero, tabs, row; Up comes back. The
tab stays shown wherever the focus is. OK on a card: On TV watches what's
on (or sets a reminder for what's to come), Matches, Fixtures and Results
open the match centre, Highlights play.

Matches has a strip of match days between the tabs and its cards, five to a
line and two lines at a time: every match of the league on that day. The
strip opens on today's, or the next day there is one (onload).

The match centre is one match (KodiConnectForSilo's matchcentre.py, its
values silokodi.mc.*): the teams, the score (shown: the viewer always knows
it), how it stands, each side's scorers and who was sent off; Lineups on a
pitch in each side's formation and its club's colour, with each player's
goals and card and who came on for him, Stats as bars, Timeline (goals, cards and
substitutions: OK on one plays the match's catch-up from just before it,
KodiConnectForSilo's moments.py). A fixture's centre has its Remind me (or
Watch) button; a finished match's, Highlights when the IPTV playlist
server kept them (KodiConnectForSilo's highlights.py).

The page reads the hub's values (silokodi.hub.*, sportshub.py), so the
panel (build_hub.py) and the page never disagree.

    python3 tools/build_sports.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_hub import DIM, FIXTURES, HIGHLIGHTS, HUB_ID, LIVE, OUTCOME, RESULTS, TABLE, items  # noqa: E402
from build_tv import LIVE_RED, UPCOMING_W, live_badge, sky_key, upcoming_badge  # noqa: E402
from skyline_common import ROOT, SAFE_X, TEXT, clock, focus_sheen, focus_zoom, write_section  # noqa: E402

PAGE_ID, CENTRE_ID = 1186, 1187
HERO, REMIND, WATCH, PREVIEW, TEAM = 5709, 5710, 5711, 5712, 5713
TABS_LIST = 5720
ON_TV, FIXTURE_ROW, RESULT_ROW, TABLE_ROW, HIGHLIGHT_ROW = 5721, 5722, 5723, 5724, 5725
DAY_LIST, MATCH_LIST = 5726, 5727  # the match days and that day's matches
ROWS = ((ON_TV, 'On TV'), (MATCH_LIST, 'Matches'), (FIXTURE_ROW, 'Fixtures'), (RESULT_ROW, 'Results'), (TABLE_ROW, 'Table'),
        (HIGHLIGHT_ROW, 'Highlights'))
ACTIONS, ACTION, GOALS, SECTIONS, STATS_LIST, TIMELINE = 5800, 5802, 5803, 5810, 5820, 5830
BACKGROUND = 'FF0B0E14'
TILE = 'FF1C2433'
AWAY = 'FF4A72E8'  # the away side's bars
CARD_W, CARD_H, CARD_GAP = 432, 243, 28
LIVE_MINUTE_W = 122  # "LIVE  90+6'"
ROW_Y = 616
DAYS, DAY_MATCHES = 8, 12  # sportshub.py's places
DAY_W, DAY_H, DAY_Y = 160, 40, 592
MATCH_W, MATCH_H, MATCH_Y = 331, 170, 654  # a card on the Matches tab; its cell is 22 wider and 18 higher
MATCH_ROOM_X, MATCH_ROOM_Y = 20, 10  # round the cards, inside the list: Kodi cuts off what grows out of one
MATCH_LIT = 'FF33405A'
WIDE = 1920 - SAFE_X  # rows run off the right edge, as the TV page's
LINES, PER_LINE, EVENTS, STATS = 5, 5, 24, 10  # matchcentre.py's places
SECTIONS_Y, TOP = 268, 344  # the match centre's sections (with its buttons after them), and what they show
PITCH_X, PITCH_Y, PITCH_W, PITCH_H = SAFE_X, TOP, 1744, 648
SLOT_W, SLOT_H, DISC = 210, 126, 52  # a player on the pitch
CARD_YELLOW, CARD_RED, CAME_ON = 'FFF5C518', LIVE_RED, 'FFC9F0B4'
VAR_START, VAR_END = '<!-- Silo Skyline Sports page (tools/build_sports.py) -->', '<!-- end Silo Skyline Sports page -->'


def hub(name):
    return 'Window(Home).Property(silokodi.hub.%s)' % name


def mc(name):
    return 'Window(Home).Property(silokodi.mc.%s)' % name


def tab_shown(n):
    return 'Integer.IsEqual(Container(%d).CurrentItem,%d)' % (TABS_LIST, n)


def label(x, y, w, h, text, font, colour, align='left', extra=''):
    return """
                <control type="label">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <align>%s</align><aligny>center</aligny>
                    <font>%s</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>%s
                </control>""" % (x, y, w, h, align, font, colour, text, extra)


def image(x, y, w, h, texture, colour=None, extra='', aspect=None):
    return """
                <control type="image">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>%s
                    <texture%s>%s</texture>%s
                </control>""" % (x, y, w, h, '\n                    <aspectratio>%s</aspectratio>' % aspect if aspect else '',
                                 ' colordiffuse="%s"' % colour if colour else '', texture, extra)


def pill_button(control_id, text, icon, clicks, visible, moves, width=300, picture=False, wider=None, slide=None):
    """A hero button, as the TV page's: an icon and a label in a pill, white
    when focused. picture: the icon is a picture (a team's badge), not tinted.
    wider: (condition, width) for a longer name the label takes under that
    condition: the pill grows to fit it (Kodi can't size a pill to its label)
    and the buttons after it slide over by the difference (slide: (condition,
    pixels) on those)."""
    def pill(w, condition):
        return """
                    <control type="image">
                        <width>%(w)d</width><height>56</height>
                        <texture border="28" colordiffuse="%(text)s">silo/pill_28.png</texture>
                        <visible>Control.HasFocus(%(id)d)%(when)s</visible>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>56</height>
                        <texture border="28" colordiffuse="33FFFFFF">silo/pill_28.png</texture>
                        <visible>!Control.HasFocus(%(id)d)%(when)s</visible>
                    </control>""" % {'w': w, 'id': control_id, 'text': TEXT, 'when': ' + %s' % condition if condition else ''}
    if wider:
        pills = pill(width, '![%s]' % wider[0]) + pill(wider[1], '[%s]' % wider[0])
        textures = '\n                        <texturefocus />\n                        <texturenofocus />'
    else:
        pills = ''
        textures = ('\n                        <texturefocus border="28" colordiffuse="%s">silo/pill_28.png</texturefocus>'
                    '\n                        <texturenofocus border="28" colordiffuse="33FFFFFF">silo/pill_28.png</texturenofocus>' % TEXT)
    return """
                <control type="group">
                    <width>%(w)d</width><height>56</height>
                    <visible>%(visible)s</visible>%(slide)s%(pills)s
                    <control type="button" id="%(id)d">
                        <width>%(bw)d</width><height>56</height>
                        <label />%(textures)s%(clicks)s
                        %(moves)s
                    </control>
%(icon_xml)s
                    <control type="label">
                        <left>66</left><width>%(lw)d</width><height>56</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>$VAR[SiloSportsButton%(id)d]</textcolor>
                        <label>%(label)s</label>
                    </control>
                </control>""" % {'id': control_id, 'w': width, 'bw': wider[1] if wider else width,
                                 'lw': (wider[1] if wider else width) - 80, 'pills': pills, 'textures': textures,
                                 'slide': ('\n                    <animation effect="slide" end="%d,0" time="0" condition="%s">Conditional</animation>'
                                           % (slide[1], slide[0])) if slide else '',
                                 'label': text, 'visible': visible, 'moves': moves,
                                 'icon_xml': ("""
                    <control type="image">
                        <left>20</left><top>10</top><width>36</width><height>36</height>
                        <aspectratio>keep</aspectratio>
                        <texture background="true">%s</texture>
                    </control>""" % icon) if picture else ("""
                    <control type="image">
                        <left>26</left><top>15</top><width>26</width><height>26</height>
                        <texture colordiffuse="$VAR[SiloSportsButton%d]">%s</texture>
                    </control>""" % (control_id, icon)),
                                 'clicks': ''.join('\n                        <onclick%s>%s</onclick>' % (
                                     (' condition="%s"' % c[0], c[1]) if isinstance(c, tuple) else ('', c))
                                     for c in clicks)}


def pill_list(list_id, names, x, y, moves, item_w=210):
    """Tabs (or sections) as a horizontal list of pills: the current one
    white while the list has focus, lighter while it hasn't (it stays the one
    shown)."""
    has = 'Control.HasFocus(%d)' % list_id
    items = [n if isinstance(n, tuple) else (n, None) for n in names]
    content = ''.join("""
                <item><label>%s</label><onclick>noop</onclick>%s</item>""" % (
        name, '<visible>%s</visible>' % visible if visible else '') for name, visible in items)
    pill = lambda colour, cond: image(0, 0, item_w - 16, 52, 'silo/pill_26.png', colour,  # noqa: E731
                                      '\n                    <visible>%s</visible>' % cond if cond else '').replace(
        '<texture colordiffuse', '<texture border="26" colordiffuse')
    text = lambda colour: label(0, 0, item_w - 16, 52, '$INFO[ListItem.Label]', 'silo_detail', colour, 'center')  # noqa
    return """
            <control type="list" id="%(id)d">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>52</height>
                <orientation>horizontal</orientation>
                %(moves)s
                <content>%(content)s
                </content>
                <itemlayout width="%(iw)d" height="52">%(rest)s%(rest_text)s
                </itemlayout>
                <focusedlayout width="%(iw)d" height="52">%(lit)s%(shown)s%(lit_text)s%(shown_text)s
                </focusedlayout>
            </control>""" % {
        'id': list_id, 'x': x, 'y': y, 'w': item_w * len(items), 'moves': moves, 'content': content, 'iw': item_w,
        'rest': pill('1FFFFFFF', None), 'rest_text': text(DIM),
        'lit': pill(TEXT, has), 'shown': pill('47FFFFFF', '!' + has),
        'lit_text': text('SkylineFocusText').replace('</label>', '</label>\n                    <visible>%s</visible>' % has, 1),
        'shown_text': text(TEXT).replace('</label>', '</label>\n                    <visible>!%s</visible>' % has, 1)}


def row_list(list_id, n, content, layout, moves, orientation='horizontal', width=WIDE, height=CARD_H + 140,
             item=(CARD_W + CARD_GAP, CARD_H + 120), x=SAFE_X):
    return """
            <control type="%(type)s" id="%(id)d">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
                <visible allowhiddenfocus="true">%(shown)s</visible>
                <orientation>%(o)s</orientation>
                <scrolltime tween="cubic" easing="out">200</scrolltime>
                %(moves)s
                <content>%(content)s
                </content>
                <itemlayout width="%(iw)d" height="%(ih)d">%(plain)s
                </itemlayout>
                <focusedlayout width="%(iw)d" height="%(ih)d">
                    <control type="group">
                        <visible>%(has)s</visible>%(lit)s
                    </control>
                    <control type="group">
                        <visible>!%(has)s</visible>%(plain)s
                    </control>
                </focusedlayout>
            </control>""" % {'type': 'list', 'id': list_id, 'x': x, 'y': ROW_Y, 'w': width, 'h': height,
                             'shown': tab_shown(n), 'o': orientation, 'moves': moves, 'content': content,
                             'iw': item[0], 'ih': item[1], 'plain': layout(False), 'lit': layout(True),
                             'has': 'Control.HasFocus(%d)' % list_id}


def empty_card(focused):
    return """
                    <control type="group">
                        <visible>!String.IsEmpty(ListItem.Property(empty))</visible>%s%s
                    </control>""" % (image(0, 0, 1100, 96, 'silo/pill_28.png', TEXT if focused else '1AFFFFFF').replace(
        '<texture colordiffuse', '<texture border="28" colordiffuse'),
        label(32, 0, 1040, 96, '$INFO[ListItem.Label]', 'silo_meta', 'FF000000' if focused else DIM))


def lift(focused):
    """The skin's focus (the TV page's cards'): the card grows a little."""
    return focus_zoom('true') if focused else ''


def sheen(focused):
    """...with Silo's veil and hairline rim over its art."""
    return focus_sheen(CARD_W, CARD_H, 'silo/card_landscape_mask.png', 'silo/card_landscape_rim.png', 'true').replace(
        '<left>6</left><top>6</top>', '<left>0</left><top>0</top>') if focused else ''


def picture_card(tags):
    """On TV's and Highlights' card: the picture (else the channel's logo on
    a tile), LIVE (with a match's minute) or UPCOMING, the bar, then the title
    (with the score) and the line. Both read over the page's photo: brighter
    than Home's cards'."""
    def layout(focused):
        # Kodi can't size a pill to its label: one for LIVE (or FT), a wider one with the minute.
        short = 'String.IsEqual(ListItem.Property(badge),LIVE) | String.IsEqual(ListItem.Property(badge),FT)'
        badge = ''.join("""
                        <control type="group">
                            <left>%d</left><top>16</top>
                            <visible>String.IsEqual(ListItem.Property(tag),LIVE) + %s</visible>%s
                        </control>""" % (CARD_W - 20 - width, condition, live_badge(
            'true', indent='                            ', text='$INFO[ListItem.Property(badge)]', width=width))
            for width, condition in ((60, '[%s]' % short), (LIVE_MINUTE_W, '![%s]' % short))) if tags else ''
        upcoming = """
                        <control type="group">
                            <left>%d</left><top>16</top>
                            <visible>String.IsEqual(ListItem.Property(tag),UPCOMING)</visible>%s
                        </control>""" % (CARD_W - 20 - UPCOMING_W, upcoming_badge('true', indent='                            ')) if tags else ''
        return """
                    <control type="group">%(lift)s
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>%(tile)s%(logo)s%(picture)s%(scrim)s%(sheen)s%(badge)s%(upcoming)s
                        <control type="progress">
                            <left>16</left><top>%(by)d</top><width>%(bw)d</width><height>6</height>
                            <texturebg colordiffuse="40FFFFFF">colors/white.png</texturebg>
                            <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                            <info>ListItem.Property(%(bar)s)</info>
                            <visible>!String.IsEmpty(ListItem.Property(%(bar)s))</visible>
                        </control>%(title)s%(sub)s
                    </control>%(empty)s""" % {
            'lift': lift(focused), 'sheen': sheen(focused),
            'tile': image(0, 0, CARD_W, CARD_H, 'colors/white.png', TILE).replace(
                '<texture colordiffuse', '<texture diffuse="silo/card_landscape_mask.png" colordiffuse'),
            'logo': image(116, 62, 200, 120, '$INFO[ListItem.Property(logo)]', None,
                          '\n                    <visible>String.IsEmpty(ListItem.Property(picture))</visible>', 'keep')
            .replace('<texture>', '<texture background="true">'),
            'picture': image(0, 0, CARD_W, CARD_H, '$INFO[ListItem.Property(picture)]', None, '', 'scale').replace(
                '<texture>', '<texture background="true" diffuse="silo/card_landscape_mask.png">'),
            'scrim': image(0, 0, CARD_W, 80, 'silo/scrim_bottom.png', '80000000').replace('<texture colordiffuse', '<texture flipy="true" colordiffuse') if tags else '',
            'badge': badge, 'upcoming': upcoming, 'by': CARD_H - 18, 'bw': CARD_W - 32, 'text': TEXT,
            'bar': 'progress' if tags else 'percent',
            'title': label(0, CARD_H + 20, CARD_W, 40, '$INFO[ListItem.Property(%s)]' % ('heading' if tags else 'title'),
                           'silo_card_title', TEXT),
            'sub': label(0, CARD_H + 58, CARD_W, 34, '$INFO[ListItem.Property(sub)]', 'silo_card_sub',
                         TEXT if focused else DIM),
            'empty': empty_card(focused)}
    return layout


def match_card(middle, corner, line='line', foot=''):
    """Fixtures' and Results' card: the day and competition (line), both
    badges with the time (or score) between, the names under them; white when
    focused. foot: a fixture's last line, under a rule: its channel, and a
    bell once it has a reminder; the rest makes room for it."""
    size, badge_y, name_y = (84, 56, 142) if foot else (104, 64, 180)
    def layout(focused):
        ink = TEXT
        soft = TEXT if focused else DIM
        return """
                    <control type="group">%(lift)s
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>%(tile)s%(sheen)s%(line)s%(corner)s%(hb)s%(ab)s%(mid)s%(hn)s%(an)s%(foot)s
                    </control>%(empty)s""" % {
            'lift': lift(focused), 'sheen': sheen(focused),
            'tile': image(0, 0, CARD_W, CARD_H, 'colors/white.png', TILE).replace(
                '<texture colordiffuse', '<texture diffuse="silo/card_landscape_mask.png" colordiffuse'),
            # A fixture's corner is empty but while it's on ("Tonight"): room for a long competition's name.
            'line': label(20, 12, CARD_W - (36 if foot else 86), 36, '$INFO[ListItem.Property(%s)]' % line, 'silo_card_sub', soft),
            'corner': corner(focused),
            'hb': image(92 - size // 2, badge_y, size, size, '$INFO[ListItem.Property(home_badge)]', None, '', 'keep')
            .replace('<texture>', '<texture background="true">'),
            'ab': image(CARD_W - 92 - size // 2, badge_y, size, size, '$INFO[ListItem.Property(away_badge)]', None, '', 'keep')
            .replace('<texture>', '<texture background="true">'),
            'mid': label(144, badge_y + size // 2 - 40, CARD_W - 288, 80, '$INFO[ListItem.Property(%s)]' % middle,
                         'silo_row' if foot else 'silo_osd_title', ink, 'center'),
            'hn': label(0, name_y, 184, 40, '$INFO[ListItem.Property(home)]', 'silo_card_sub', ink, 'center'),
            'an': label(CARD_W - 184, name_y, 184, 40, '$INFO[ListItem.Property(away)]', 'silo_card_sub', ink, 'center'),
            'foot': (image(20, 190, CARD_W - 40, 1, 'colors/white.png', '33FFFFFF')
                     + label(20, 196, CARD_W - 84, 38, '$INFO[ListItem.Property(%s)]' % foot, 'silo_card_sub', soft)
                     + image(CARD_W - 46, 202, 26, 26, 'silo/bell.png', TEXT,
                             '\n                    <visible>!String.IsEmpty(ListItem.Property(reminded))</visible>'))
            if foot else '',
            'empty': empty_card(focused)}
    return layout


def day_items():
    """The strip's match days (silokodi.hub.day.N.name), each knowing its
    place: the cards are the selected day's. OK goes down to them. The place
    is "d3", not 3: Kodi reads a bare number in a property as one of its own
    strings' (3 is "Videos")."""
    return ''.join("""
                <item>
                    <label>$INFO[%(name)s]</label>
                    <property name="day">d%(n)d</property>
                    <onclick>SetFocus(%(cards)d,0,absolute)</onclick>
                    <visible>!String.IsEmpty(%(name)s)</visible>
                </item>""" % {'name': hub('day.%d.name' % n), 'n': n, 'cards': MATCH_LIST} for n in range(1, DAYS + 1))


def day_strip(shown, moves):
    """The match days as words, the selected one in a pill: white while the
    strip has focus, the cards' own when it hasn't."""
    has = 'Control.HasFocus(%d)' % DAY_LIST
    pill = lambda colour, cond: image(0, 0, DAY_W - 10, DAY_H, 'silo/pill_20.png', colour,  # noqa: E731
                                      '\n                    <visible>%s</visible>' % cond).replace(
        '<texture colordiffuse', '<texture border="20" colordiffuse')
    text = lambda colour, cond='true': label(  # noqa: E731
        0, 0, DAY_W - 10, DAY_H, '$INFO[ListItem.Label]', 'silo_detail', colour, 'center',
        '' if cond == 'true' else '\n                    <visible>%s</visible>' % cond)
    return """
            <control type="list" id="%(id)d">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
                <visible allowhiddenfocus="true">%(shown)s</visible>
                <orientation>horizontal</orientation>
                %(moves)s
                <content>%(content)s
                </content>
                <itemlayout width="%(iw)d" height="%(h)d">%(rest)s
                </itemlayout>
                <focusedlayout width="%(iw)d" height="%(h)d">%(lit)s
                </focusedlayout>
            </control>""" % {
        'id': DAY_LIST, 'x': SAFE_X, 'y': DAY_Y, 'w': DAY_W * DAYS, 'h': DAY_H, 'iw': DAY_W, 'shown': shown,
        'moves': moves, 'content': day_items(), 'rest': text(DIM),
        'lit': pill(TEXT, has) + pill('33FFFFFF', '!' + has) + text('FF000000', has) + text(TEXT, '!' + has)}


def match_items():
    """Every day's places on the Matches tab, a day's while the strip is on
    it; a last item says there are none at all."""
    fields = ('home', 'away', 'home_badge', 'away_badge', 'home_goals', 'away_goals', 'badge', 'when', 'channel',
              'name', 'sub', 'lost', 'mine', 'live', 'reminded', 'added')
    out = ''
    for day in range(1, DAYS + 1):
        for n in range(1, DAY_MATCHES + 1):
            place = 'm.%d.%d' % (day, n)
            out += """
                <item>
                    <label>$INFO[%(home)s]</label>%(props)s
                    <onclick>%(centre)s</onclick>
                    <visible>String.IsEqual(Container(%(strip)d).ListItem.Property(day),d%(day)d) + !String.IsEmpty(%(home)s)</visible>
                </item>""" % {'home': hub(place + '.home'), 'strip': DAY_LIST, 'day': day,
                              'centre': 'RunPlugin($INFO[%s])' % hub(place + '.centre'),
                              'props': ''.join('\n                    <property name="%s">$INFO[%s]</property>'
                                               % (f, hub('%s.%s' % (place, f))) for f in fields)}
    return out + """
                <item>
                    <label>No matches for your team's league</label>
                    <property name="empty">1</property>
                    <visible>String.IsEmpty(%s)</visible>
                </item>""" % hub('day.first')


def match_tile(focused):
    """A match on the Matches tab: LIVE and the minute (else its kick-off, or
    Full time) with its channel, each side's badge, name and goals, and the
    scorers. The viewer's team's is outlined; the side that lost is dim."""
    ox, oy = MATCH_ROOM_X, MATCH_ROOM_Y
    has = lambda field: '!String.IsEmpty(ListItem.Property(%s))' % field  # noqa: E731
    when = lambda cond: '\n                    <visible>%s</visible>' % cond  # noqa: E731
    words = lambda field: '$INFO[ListItem.Property(%s)]' % field  # noqa: E731
    pill = lambda x, y, w, h, colour, extra='': image(x, y, w, h, 'silo/pill_18.png', colour, extra).replace(  # noqa: E731
        '<texture colordiffuse', '<texture border="18" colordiffuse')
    # Kodi can't size a pill to its label: one each for LIVE, "LIVE  63'" (or HT) and "LIVE  90+6'".
    bare, added = 'String.IsEqual(ListItem.Property(badge),LIVE)', '!String.IsEmpty(ListItem.Property(added))'
    plain = 'String.IsEmpty(ListItem.Property(added))'
    live = ''.join("""
                        <control type="group">
                            <left>%d</left><top>%d</top>
                            <visible>%s + %s</visible>%s
                        </control>""" % (ox + 16, oy + 12, has('badge'), cond, live_badge(
                            'true', indent='                            ', text=words('badge'), width=width))
        for width, cond in ((60, bare), (100, '!%s + %s' % (bare, plain)), (LIVE_MINUTE_W, added)))

    def side(name, y):
        lost = 'String.IsEqual(ListItem.Property(lost),%s)' % name
        return (image(ox + 18, oy + y + 3, 32, 32, words(name + '_badge'), None, '', 'keep')
                .replace('<texture>', '<texture background="true">')
                + ''.join(label(ox + 62, oy + y, 200, 38, words(name), 'silo_detail', colour, 'left', when(cond))
                          + label(ox + MATCH_W - 78, oy + y, 60, 38, words(name + '_goals'), 'silo_tab', colour, 'right',
                                  when(cond))
                          for colour, cond in ((DIM, lost), (TEXT, '!' + lost))))
    return """
                    <control type="group">
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>
                        <control type="group">
                            <width>%(w)d</width><height>%(h)d</height>%(lift)s%(tile)s%(live)s%(home)s%(away)s%(rest)s
                        </control>
                    </control>
                    <control type="group">
                        <left>%(ox)d</left><top>%(oy)d</top>%(empty)s
                    </control>""" % {
        'w': MATCH_W + 2 * ox, 'h': MATCH_H + 2 * oy, 'ox': ox, 'oy': oy, 'lift': lift(focused), 'live': live,
        'empty': empty_card(focused),
        'tile': pill(ox, oy, MATCH_W, MATCH_H, 'FF6B7488', when(has('mine')))
        + pill(ox, oy, MATCH_W, MATCH_H, MATCH_LIT if focused else TILE, when('!' + has('mine')))
        + pill(ox + 2, oy + 2, MATCH_W - 4, MATCH_H - 4, MATCH_LIT if focused else TILE, when(has('mine'))),
        'home': side('home', 44), 'away': side('away', 82),
        'rest': label(ox + 18, oy + 12, 150, 28, words('when'), 'silo_badge', DIM, 'left', when(has('home_goals')))
        + label(ox + 18, oy + 12, 150, 28, words('when'), 'silo_badge', TEXT, 'left', when('!' + has('home_goals')))
        + label(ox + 104, oy + 12, MATCH_W - 122, 28, words('channel'), 'silo_badge', DIM, 'right', when('!' + has('badge')))
        + label(ox + 118, oy + 12, MATCH_W - 136, 28, words('channel'), 'silo_badge', DIM, 'right', when(
            has('badge') + ' + ' + plain))
        + label(ox + 140, oy + 12, MATCH_W - 158, 28, words('channel'), 'silo_badge', DIM, 'right', when(added))
        + label(ox + 18, oy + 126, MATCH_W - 36, 30, words('sub'), 'silo_badge', TEXT if focused else DIM, 'left',
                '\n                    <scroll>true</scroll>' if focused else '')
        + image(ox + MATCH_W - 44, oy + 128, 26, 26, 'silo/bell.png', TEXT, when(has('reminded')))}


def match_grid(shown, moves):
    """The selected day's matches, five to a line; more than two lines scroll."""
    has = 'Control.HasFocus(%d)' % MATCH_LIST
    return """
            <control type="panel" id="%(id)d">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
                <visible allowhiddenfocus="true">%(shown)s</visible>
                <orientation>vertical</orientation>
                <scrolltime tween="cubic" easing="out">200</scrolltime>
                %(moves)s
                <content>%(content)s
                </content>
                <itemlayout width="%(iw)d" height="%(ih)d">%(plain)s
                </itemlayout>
                <focusedlayout width="%(iw)d" height="%(ih)d">
                    <control type="group">
                        <visible>%(has)s</visible>%(lit)s
                    </control>
                    <control type="group">
                        <visible>!%(has)s</visible>%(plain)s
                    </control>
                </focusedlayout>
            </control>""" % {
        'id': MATCH_LIST, 'x': SAFE_X - MATCH_ROOM_X, 'y': MATCH_Y - MATCH_ROOM_Y, 'iw': MATCH_W + 22, 'ih': MATCH_H + 18,
        'w': 5 * (MATCH_W + 22) + 2 * MATCH_ROOM_X, 'h': 2 * (MATCH_H + 18) + MATCH_ROOM_Y, 'shown': shown, 'moves': moves,
        'content': match_items(), 'plain': match_tile(False), 'lit': match_tile(True), 'has': has}


def fixture_corner(focused):
    del focused
    return """
                        <control type="group">
                            <left>%d</left><top>18</top>
                            <visible>!String.IsEmpty(ListItem.Property(live))</visible>%s
                        </control>""" % (CARD_W - 84, live_badge('true', indent='                            '))


def result_corner(focused):
    return ''.join(image(CARD_W - 60, 16, 36, 28, 'silo/badge_solid.png', colour,
                         '\n                    <visible>String.IsEqual(ListItem.Property(outcome),%s)</visible>' % o)
                   .replace('<texture colordiffuse', '<texture border="8" colordiffuse')
                   + label(CARD_W - 60, 16, 36, 28, o, 'silo_badge', 'FFFFFFFF', 'center',
                           '\n                    <visible>String.IsEqual(ListItem.Property(outcome),%s)</visible>' % o)
                   for o, colour in OUTCOME.items())


# The table's columns: (left, width, field, heading).
TABLE_W = 1100
COLUMNS = ((700, 120, 'played', 'P'), (820, 140, 'gd', 'GD'), (960, 110, 'points', 'Pts'))


def table_row(focused):
    ink = 'FF000000' if focused else TEXT
    soft = 'B3000000' if focused else DIM
    mine = '!String.IsEmpty(ListItem.Property(mine))'
    cols = ''.join(label(x, 0, w, 60, '$INFO[ListItem.Property(%s)]' % f, 'silo_meta', ink if f == 'points' else soft,
                         'right') for x, w, f, _ in COLUMNS)
    return """
                    <control type="group">
                        <visible>String.IsEmpty(ListItem.Property(empty))</visible>%s%s%s%s%s%s
                    </control>%s""" % (
        image(0, 2, TABLE_W, 56, 'silo/pill_28.png', TEXT).replace('<texture colordiffuse', '<texture border="28" colordiffuse') if focused else
        image(0, 2, TABLE_W, 56, 'silo/pill_28.png', '1FFFFFFF', '\n                    <visible>%s</visible>' % mine)
        .replace('<texture colordiffuse', '<texture border="28" colordiffuse'),
        label(24, 0, 60, 60, '$INFO[ListItem.Property(rank)]', 'silo_meta', soft, 'right'),
        image(108, 10, 40, 40, '$INFO[ListItem.Property(badge)]', None, '', 'keep').replace('<texture>', '<texture background="true">'),
        label(168, 0, 500, 60, '$INFO[ListItem.Property(name)]', 'silo_meta', ink),
        cols, '', empty_card(focused))


def page():
    n = hub
    known = '!String.IsEmpty(%s)' % n('next.title')
    live = '!String.IsEmpty(%s)' % n('next.live')
    to_tabs = 'SetFocus(%d)' % TABS_LIST
    button_moves = '<onup>noop</onup><ondown>%s</ondown>' % to_tabs
    has_preview = '!String.IsEmpty(%s)' % n('next.centre')
    # On now or just over (sportshub.next_match): the score, clock and scorers.
    playing_not = 'String.IsEmpty(%s)' % n('next.state')
    # Right: Match preview, else Your team.
    to_preview = '<onleft>noop</onleft><onright condition="%s">SetFocus(%d)</onright>' \
        '<onright condition="!%s">SetFocus(%d)</onright>' % (has_preview, PREVIEW, has_preview, TEAM)
    # Your team's Left: Match preview, else Watch or Remind me.
    from_team = ('<onleft condition="%s">SetFocus(%d)</onleft>'
                 '<onleft condition="!%s + %s">SetFocus(%d)</onleft>'
                 '<onleft condition="!%s + !%s">SetFocus(%d)</onleft><onright>noop</onright>'
                 % (has_preview, PREVIEW, has_preview, live, WATCH, has_preview, live, REMIND))
    # The reminder button grows for "Remove reminder"; the buttons after it make room.
    reminded = '!String.IsEmpty(%s)' % n('next.reminded')
    remind_w, remove_w = 260, 330
    after_remind = ('Control.IsVisible(%d) + %s' % (REMIND, reminded), remove_w - remind_w)
    hero_buttons = (
        pill_button(REMIND, '$VAR[SiloSportsRemind]', 'silo/bell.png', ['RunPlugin($INFO[%s])' % n('next.remind')],
                    '!%s + %s' % (live, playing_not), button_moves + to_preview, remind_w, wider=(reminded, remove_w))
        + pill_button(WATCH, 'Watch', 'silo/icon_play.png',
                      ['Dialog.Close(%d)' % PAGE_ID, 'RunPlugin($INFO[%s])' % n('next.watch')], live,
                      button_moves + to_preview, 220)
        + pill_button(PREVIEW, '$INFO[%s]' % n('next.centre_label'), 'silo/icon_info.png', ['RunPlugin($INFO[%s])' % n('next.centre')],
                      has_preview, button_moves + '<onleft condition="%s">SetFocus(%d)</onleft>'
                      '<onleft condition="!%s">SetFocus(%d)</onleft><onright>SetFocus(%d)</onright>'
                      % (live, WATCH, live, REMIND, TEAM), 320, slide=after_remind)
        # The Premier League's clubs, badges and all (sportshub.choose_team).
        + pill_button(TEAM, 'Your team', '$INFO[%s]' % n('team.badge'),
                      ['RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=sports_team)'], 'true',
                      button_moves + from_team, 250, picture=True, slide=after_remind))
    # Matches: its days, or the line saying there are none.
    days = '!String.IsEmpty(%s)' % n('day.first')
    downs = ''.join('<ondown condition="%s">%s</ondown>' % (tab_shown(i + 1) + (' + !' + days if list_id == MATCH_LIST else ''), (
        'SetFocus(%d,$INFO[%s],absolute)' % (TABLE_ROW, n('table.mine')) if list_id == TABLE_ROW else 'SetFocus(%d)' % list_id))
        for i, (list_id, _) in enumerate(ROWS)) + '<ondown condition="%s + %s">SetFocus(%d)</ondown>' % (
            tab_shown(2), days, DAY_LIST)
    tab_moves = '<onup condition="%s">SetFocus(%d)</onup><onup condition="!%s">noop</onup>%s' % (
        known, HERO, known, downs)
    row_moves = '<onup>%s</onup><ondown>noop</ondown>' % to_tabs

    def close_play(kind, condition=None):
        def click(i):
            play = 'RunPlugin($INFO[%s])' % n('%s.%d.play' % (kind, i))
            close = 'Dialog.Close(%d)' % PAGE_ID
            return ((condition(i), close), play) if condition else (close, play)
        return click
    centre = lambda kind: lambda i: ('RunPlugin($INFO[%s])' % n('%s.%d.centre' % (kind, i)),)  # noqa: E731
    on_now = lambda i: 'String.IsEqual(%s,LIVE)' % n('live.%d.tag' % i)  # noqa: E731
    rows = (
        # On TV's play and reminded: the key hints tell a reminder's OK from a channel's; its channel
        # is Menu's (sportshub.page_menu).
        row_list(ON_TV, 1, items('live', LIVE, (
            'title', 'heading', 'badge', 'sub', 'logo', 'picture', 'tag', 'progress', 'play', 'reminded', 'channel'),
                                 'No live sport on TV in the next two days', close_play('live', on_now), value=n),
                 picture_card(True), row_moves)
        + day_strip(tab_shown(2), '<onup>%s</onup><ondown>SetFocus(%d,0,absolute)</ondown><onleft>noop</onleft>'
                                  '<onright>noop</onright>' % (to_tabs, MATCH_LIST))
        + match_grid(tab_shown(2), '<onup condition="%s">SetFocus(%d)</onup><onup condition="!%s">%s</onup>'
                                   '<ondown>noop</ondown><onleft>noop</onleft><onright>noop</onright>'
                     % (days, DAY_LIST, days, to_tabs))
        + row_list(FIXTURE_ROW, 3, items('fx', FIXTURES, (
            'home', 'away', 'top', 'foot', 'time', 'home_badge', 'away_badge', 'reminded', 'live'),
            'No fixtures: add your teams in KodiConnectForSilo\'s Live TV settings', centre('fx'), value=n),
            match_card('time', fixture_corner, 'top', 'foot'), row_moves)
        + row_list(RESULT_ROW, 4, items('result', RESULTS, (
            'home', 'away', 'line', 'score', 'home_badge', 'away_badge', 'outcome'),
            'No results: add your teams in KodiConnectForSilo\'s Live TV settings', centre('result'), value=n),
            match_card('score', result_corner), row_moves)
        + row_list(TABLE_ROW, 5, items('table', TABLE, ('name', 'rank', 'badge', 'played', 'gd', 'points', 'mine'),
                                       'No table for your team\'s league', value=n),
                   table_row, '<onup>%s</onup><onleft>noop</onleft><onright>noop</onright>' % to_tabs, 'vertical',
                   TABLE_W, 1000 - ROW_Y, (TABLE_W, 64))
        + row_list(HIGHLIGHT_ROW, 6, items('hl', HIGHLIGHTS, ('title', 'sub', 'picture', 'percent'),
                                           'No highlights of your teams yet', close_play('hl'), value=n),
                   picture_card(False), row_moves))
    headings = ''.join(label(SAFE_X + x, ROW_Y - 44, w, 36, h, 'silo_badge', DIM, 'right') for x, w, _, h in COLUMNS)
    has = lambda control: 'Control.HasFocus(%d)' % control  # noqa: E731
    item = lambda field: '!String.IsEmpty(ListItem.Property(%s))' % field  # noqa: E731
    reminds = 'String.Contains(ListItem.Property(play),mode=tv_remind)'  # sportshub.remind_url
    keys = (sky_key('◀ ▶', 'Tabs', has(TABS_LIST))
            + sky_key('▼', 'Cards', has(TABS_LIST) + ' + !' + tab_shown(2))
            + sky_key('▼', 'Days', has(TABS_LIST) + ' + ' + tab_shown(2) + ' + ' + days)
            + sky_key('◀ ▶', 'Day', has(DAY_LIST))
            + sky_key('▼', 'Matches', has(DAY_LIST))
            # On TV's OK: watch the channel (on now, or its build-up), else set or remove the reminder.
            + sky_key('OK', 'Watch', has(ON_TV) + ' + !%s + !%s' % (item('empty'), reminds))
            + sky_key('OK', 'Remind me', has(ON_TV) + ' + %s + !%s' % (reminds, item('reminded')))
            + sky_key('OK', 'Remove reminder', has(ON_TV) + ' + %s + %s' % (reminds, item('reminded')))
            + sky_key('OK', 'Match centre', '[%s | %s | %s] + !%s' % (
                has(MATCH_LIST), has(FIXTURE_ROW), has(RESULT_ROW), item('empty')))
            # A live match's channel in Multiview, while the playlist server has it.
            + sky_key('Menu', 'Multiview', '!String.IsEmpty(Window(Home).Property(silokodi.mv.on)) + '
                      '[[%s + String.IsEqual(ListItem.Property(tag),LIVE)] | [%s + %s]]' % (
                          has(ON_TV), has(MATCH_LIST), item('live')))
            + sky_key('OK', 'Play', has(HIGHLIGHT_ROW) + ' + !' + item('empty'))
            + sky_key('Back', 'Close', 'true'))
    return PAGE_XML % {
        'clock': clock(over_picture=False),
        'id': PAGE_ID, 'tabs_list': TABS_LIST, 'bg': BACKGROUND, 'x': SAFE_X, 'dim': DIM, 'text': TEXT,
        'known': known, 'days': days, 'day_list': DAY_LIST, 'first_day': n('day.first'),
        'home_colour': n('next.home_colour'), 'away_colour': n('next.away_colour'),
        'clubs': '!String.IsEmpty(%s)' % n('next.home_colour'), 'no_clubs': 'String.IsEmpty(%s)' % n('next.home_colour'),
        'hero': HERO, 'hero_buttons': hero_buttons,
        'competition': n('next.competition'), 'title': n('next.title'), 'when': n('next.when'),
        'facts': n('next.facts'), 'channel': n('next.channel'), 'heading': n('next.heading'),
        'versus': n('next.versus'), 'playing': '!' + playing_not,
        'on_now': 'String.IsEqual(%s,in)' % n('next.state'),
        'hero_live_badge': live_badge('String.IsEqual(%s,in)' % n('next.state'), indent='                        '),
        'home_badge': n('next.home_badge'), 'away_badge': n('next.away_badge'),
        'tabs': pill_list(TABS_LIST, [name for _, name in ROWS], SAFE_X, 520, tab_moves),
        'rows': rows, 'league': n('table.name'), 'table_shown': tab_shown(5), 'headings': headings,
        'lx': SAFE_X + TABLE_W + 80, 'keys': keys}


PAGE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_sports.py: edit that, not this. Live TV's Sports page. -->
<window id="%(id)d" type="dialog">
    <defaultcontrol always="true">%(tabs_list)d</defaultcontrol>
    <!-- The match days open on today's (or the next); the focus then goes where it belongs. -->
    <onload condition="%(days)s">SetFocus(%(day_list)d,$INFO[%(first_day)s],absolute)</onload>
    <onload condition="%(known)s">SetFocus(%(hero)d)</onload>
    <onload condition="!%(known)s">SetFocus(%(tabs_list)d)</onload>
    <controls>
        <control type="group">
            <animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="160">WindowClose</animation>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="%(bg)s">colors/white.png</texture>
            </control>
            <!-- My team's latest player photo (ESPN's news), darkened; else faint stripes. -->
            <control type="image">
                <width>1920</width><height>1080</height>
                <aspectratio>scale</aspectratio>
                <fadetime>400</fadetime>
                <texture background="true">$INFO[Window(Home).Property(silokodi.hub.backdrop)]</texture>
                <visible>%(no_clubs)s</visible>
            </control>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="D20D0F12">colors/white.png</texture>
                <visible>%(no_clubs)s + !String.IsEmpty(Window(Home).Property(silokodi.hub.backdrop))</visible>
            </control>
            <control type="image">
                <left>680</left><width>1164</width><height>1080</height><!-- the stripes' columns, at 4x -->
                <texture>silo/sports_stripes.png</texture>
                <visible>%(no_clubs)s + String.IsEmpty(Window(Home).Property(silokodi.hub.backdrop))</visible>
            </control>
            <!-- While the hero's match is on: the clubs' colours instead, the home side's from the left and
                 the away side's from the right, gone by the cards. -->
            <control type="group">
                <visible>%(clubs)s</visible>
                <animation effect="fade" start="0" end="100" time="400">Visible</animation>
                <control type="image">
                    <width>1920</width><height>1080</height>
                    <texture colordiffuse="$INFO[%(home_colour)s]">silo/club_home.png</texture>
                </control>
                <control type="image">
                    <width>1920</width><height>1080</height>
                    <texture colordiffuse="$INFO[%(away_colour)s]">silo/club_away.png</texture>
                </control>
            </control>
            <!-- The hero: the next match. -->
            <control type="label">
                <left>%(x)d</left><top>44</top><width>600</width><height>36</height>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>Sports</label>
            </control>%(clock)s
            <control type="group">
                <visible>%(known)s</visible>
                <control type="label">
                    <left>%(x)d</left><top>118</top><width>900</width><height>36</height>
                    <font>silo_meta</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(heading)s]$INFO[%(competition)s,  ·  ]</label>
                </control>
                <control type="label">
                    <left>%(x)d</left><top>158</top><width>900</width><height>84</height>
                    <font>silo_tv_title</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(title)s]</label>
                </control>
                <control type="group">
                    <left>%(x)d</left><top>258</top>
                    <visible>%(on_now)s</visible>%(hero_live_badge)s
                </control>
                <control type="label">
                    <left>%(x)d</left><top>250</top><width>900</width><height>44</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(when)s]</label>
                    <animation effect="slide" end="76,0" time="0" condition="%(on_now)s">Conditional</animation>
                </control>
                <control type="label">
                    <left>%(x)d</left><top>300</top><width>900</width><height>36</height>
                    <font>silo_meta</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(facts)s]</label>
                </control>
                <control type="label">
                    <left>%(x)d</left><top>340</top><width>900</width><height>36</height>
                    <font>silo_meta</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(channel)s]</label>
                </control>
                <control type="grouplist" id="%(hero)d">
                    <left>%(x)d</left><top>414</top><width>1000</width><height>56</height>
                    <orientation>horizontal</orientation>
                    <itemgap>16</itemgap>%(hero_buttons)s
                </control>
                <control type="group">
                    <visible>!%(playing)s</visible>
                    <control type="image">
                        <left>1110</left><top>120</top><width>300</width><height>300</height>
                        <aspectratio>keep</aspectratio>
                        <texture background="true">$INFO[%(home_badge)s]</texture>
                    </control>
                    <control type="label">
                        <left>1410</left><top>120</top><width>100</width><height>300</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_tv_title</font>
                        <textcolor>%(dim)s</textcolor>
                        <label>v</label>
                    </control>
                    <control type="image">
                        <left>1510</left><top>120</top><width>300</width><height>300</height>
                        <aspectratio>keep</aspectratio>
                        <texture background="true">$INFO[%(away_badge)s]</texture>
                    </control>
                </control>
                <!-- On now or just over: the score between the badges. -->
                <control type="group">
                    <visible>%(playing)s</visible>
                    <control type="image">
                        <left>1100</left><top>150</top><width>240</width><height>240</height>
                        <aspectratio>keep</aspectratio>
                        <texture background="true">$INFO[%(home_badge)s]</texture>
                    </control>
                    <control type="label">
                        <left>1340</left><top>120</top><width>240</width><height>300</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_tv_title</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[%(versus)s]</label>
                    </control>
                    <control type="image">
                        <left>1580</left><top>150</top><width>240</width><height>240</height>
                        <aspectratio>keep</aspectratio>
                        <texture background="true">$INFO[%(away_badge)s]</texture>
                    </control>
                </control>
            </control>
            <control type="textbox">
                <left>%(x)d</left><top>200</top><width>900</width><height>140</height>
                <font>silo_row</font>
                <textcolor>%(dim)s</textcolor>
                <label>Add your teams in KodiConnectForSilo's Live TV settings to see their next match, fixtures, results and table here.</label>
                <visible>!%(known)s</visible>
            </control>
            <!-- The tabs, then the shown tab's cards. -->%(tabs)s
            <control type="group">
                <visible>%(table_shown)s</visible>%(headings)s
                <control type="label">
                    <left>%(lx)d</left><top>616</top><width>500</width><height>40</height>
                    <font>silo_meta</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(league)s]</label>
                </control>
            </control>%(rows)s
            <control type="grouplist">
                <left>%(x)d</left><top>1016</top><width>1744</width><height>38</height>
                <orientation>horizontal</orientation>
                <itemgap>12</itemgap>
                <usecontrolcoords>true</usecontrolcoords>%(keys)s
            </control>
        </control>
    </controls>
</window>
"""


def player_slot(side, line, n):
    """One player on the pitch: his number in a disc of his club's colour, his
    card to its left and his goals to its right, his name under it, and who
    came on for him under that."""
    field = lambda f: mc('%s.%d.%d.%s' % (side, line, n, f))  # noqa: E731
    left = (SLOT_W - DISC) // 2
    card = lambda kind, colour: image(left - 22, 2, 16, 22, 'colors/white.png', colour,  # noqa: E731
                                      '\n                    <visible>String.IsEqual(%s,%s)</visible>' % (field('card'), kind))
    return """
                    <control type="group">
                        <width>%(w)d</width><height>%(h)d</height>
                        <visible>!String.IsEmpty(%(name)s)</visible>%(disc)s%(no)s%(cards)s%(goals)s%(label)s%(sub)s
                    </control>""" % {
        'w': SLOT_W, 'h': SLOT_H, 'name': field('name'),
        'disc': image(left, 0, DISC, DISC, 'silo/avatar_mask.png', TEXT)  # its rim, whatever the club's colour
        + image(left + 2, 2, DISC - 4, DISC - 4, 'silo/avatar_mask.png', '$INFO[%s]' % mc(side + '_colour')),
        'no': label(left, 0, DISC, DISC, '$INFO[%s]' % field('no'), 'silo_detail', '$INFO[%s]' % mc(side + '_ink'), 'center'),
        'cards': card('yellow', CARD_YELLOW) + card('red', CARD_RED),
        'goals': label(left + DISC + 4, -4, 90, 32, '$INFO[%s]' % field('goals'), 'silo_detail', TEXT),
        'label': label(0, DISC + 2, SLOT_W, 34, '$INFO[%s]' % field('name'), 'silo_card_sub', TEXT, 'center'),
        'sub': label(0, DISC + 34, SLOT_W, 28, '$INFO[%s]' % field('sub'), 'silo_badge', CAME_ON, 'center')}


def pitch():
    """Both sides in their formations: home from the left (its left wing at
    the top), away from the right (its left wing at the bottom)."""
    line = lambda x, y, w, h: image(PITCH_X + x, PITCH_Y + y, w, h, 'colors/white.png', '59FFFFFF')  # noqa: E731
    box_h, box_w = 320, 180
    top = (PITCH_H - box_h) // 2
    out = (image(PITCH_X, PITCH_Y, PITCH_W, PITCH_H, 'colors/white.png', 'FF2B6A3C')
           + line(0, 0, PITCH_W, 2) + line(0, PITCH_H - 2, PITCH_W, 2) + line(0, 0, 2, PITCH_H)
           + line(PITCH_W - 2, 0, 2, PITCH_H) + line(PITCH_W // 2 - 1, 0, 2, PITCH_H)
           + image(PITCH_X + PITCH_W // 2 - 90, PITCH_Y + PITCH_H // 2 - 90, 180, 180, 'silo/avatar_ring.png', '59FFFFFF')
           + line(0, top, box_w, 2) + line(0, top + box_h, box_w, 2) + line(box_w, top, 2, box_h)
           + line(PITCH_W - box_w, top, box_w, 2) + line(PITCH_W - box_w, top + box_h, box_w, 2)
           + line(PITCH_W - box_w, top, 2, box_h)
           + label(PITCH_X + 20, PITCH_Y + 10, 200, 40, '$INFO[%s]' % mc('home_formation'), 'silo_card_sub', DIM)
           + label(PITCH_X + PITCH_W - 220, PITCH_Y + 10, 200, 40, '$INFO[%s]' % mc('away_formation'), 'silo_card_sub',
                   DIM, 'right'))
    def grouplist(side, line_n, x, visible=None, slides=()):
        """A line's column, its centre x from the side's own goal line (the away
        side's mirrored); slides: (condition, dx), each moving it dx further up
        the pitch at once while its condition holds."""
        centre = x if side == 'home' else PITCH_W - x
        ahead = 1 if side == 'home' else -1
        order = range(1, PER_LINE + 1) if side == 'home' else range(PER_LINE, 0, -1)
        return """
                <control type="grouplist">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <orientation>vertical</orientation>
                    <align>center</align><aligny>center</aligny>
                    <itemgap>0</itemgap>%s%s%s
                </control>""" % (PITCH_X + centre - SLOT_W // 2, PITCH_Y + 9, SLOT_W, PITCH_H - 18,
                                 '\n                    <visible>%s</visible>' % visible if visible else '',
                                 ''.join('\n                    <animation effect="slide" end="%d,0" time="0" '
                                         'condition="%s">Conditional</animation>' % (ahead * dx, condition)
                                         for condition, dx in slides),
                                 ''.join(player_slot(side, line_n, n) for n in order))

    def places(count):
        """Each line's centre with count outfield lines: spread evenly to near halfway."""
        return [480] if count == 1 else [256 + i * 514 // (count - 1) for i in range(count)]
    # The keeper's column, then one column a line, shown while the side has that
    # many lines (matchcentre.py's <side>_lines): at its place with the most
    # lines, slid at once to its place with fewer. (A column for every line of
    # every count was 32 columns, 900 controls, built each time the window opens.)
    for side in ('home', 'away'):
        out += grouplist(side, 0, 84)
        lines = mc(side + '_lines')
        for line_n in range(1, LINES + 1):
            x = places(LINES)[line_n - 1]
            slides = [('String.IsEqual(%s,%d)' % (lines, count), places(count)[line_n - 1] - x)
                      for count in range(line_n, LINES) if places(count)[line_n - 1] != x]
            out += grouplist(side, line_n, x, 'Integer.IsGreaterOrEqual(%s,%d)' % (lines, line_n), slides)
    return out


def legend(visible):
    """What the pitch's marks mean, right of the key hints."""
    out, x = '', 1832
    for text, width, mark in (('Replaced by', 142, 'sub'), ('Red card', 102, CARD_RED), ('Yellow card', 134, CARD_YELLOW),
                              ('Goal', 54, 'goal')):
        x -= width
        out += label(x, 1016, width + 20, 38, text, 'silo_detail', DIM)
        if mark == 'sub':
            x -= 118
            out += label(x, 1016, 110, 38, "63'  Name", 'silo_badge', CAME_ON, 'right')
        elif mark == 'goal':
            x -= 34
            out += label(x, 1016, 34, 38, '⚽', 'silo_detail', TEXT)
        else:
            x -= 26
            out += image(x, 1024, 16, 22, 'colors/white.png', mark)
        x -= 28
    return """
            <control type="group">
                <visible>%s</visible>%s
            </control>""" % (visible, out)


def header_lines(side, align, x, width):
    """Under a side's name: its scorers, then who was sent off, a line each
    while there's any."""
    line = lambda text, value: """
                <control type="label">
                    <width>%d</width><height>34</height>
                    <align>%s</align><aligny>center</aligny>
                    <font>silo_card_sub</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>
                    <visible>!String.IsEmpty(%s)</visible>
                </control>""" % (width, align, TEXT, text, value)  # noqa: E731
    scorers = ''.join(line('$INFO[%s]' % value, value) for value in (mc('%s_scorers.%d' % (side, n)) for n in (1, 2)))
    reds = mc(side + '_reds')
    return """
            <control type="grouplist">
                <left>%d</left><top>150</top><width>%d</width><height>102</height>
                <orientation>vertical</orientation>
                <itemgap>0</itemgap>%s%s
            </control>""" % (x, width, scorers, line('[COLOR %s]■[/COLOR]  $INFO[%s]' % (CARD_RED, reds), reds))


def stat_row(focused):
    del focused
    return """
                    <control type="group">%s%s
                        <control type="progress">
                            <left>420</left><top>25</top><width>420</width><height>10</height>
                            <texturebg colordiffuse="%s">colors/white.png</texturebg>
                            <midtexture colordiffuse="FF262D3A">colors/white.png</midtexture>
                            <info>ListItem.Property(home_rest)</info>
                        </control>
                        <control type="progress">
                            <left>1080</left><top>25</top><width>420</width><height>10</height>
                            <texturebg colordiffuse="FF262D3A">colors/white.png</texturebg>
                            <midtexture colordiffuse="%s">colors/white.png</midtexture>
                            <info>ListItem.Property(away_share)</info>
                        </control>%s
                    </control>""" % (
        label(260, 0, 140, 60, '$INFO[ListItem.Property(home)]', 'silo_meta', TEXT, 'right'),
        label(840, 0, 240, 60, '$INFO[ListItem.Label]', 'silo_card_sub', DIM, 'center'), TEXT, AWAY,
        label(1520, 0, 140, 60, '$INFO[ListItem.Property(away)]', 'silo_meta', TEXT))


def event_row(focused):
    def icons(x):
        return (image(x + 4, 11, 18, 24, 'colors/white.png', CARD_YELLOW,
                      '\n                    <visible>String.IsEqual(ListItem.Property(kind),yellow)</visible>')
                + image(x + 4, 11, 18, 24, 'colors/white.png', CARD_RED,
                        '\n                    <visible>String.IsEqual(ListItem.Property(kind),red)</visible>')
                + image(x, 10, 26, 26, 'silo/sports_hub.png', TEXT,
                        '\n                    <visible>String.IsEqual(ListItem.Property(kind),goal)</visible>')
                + image(x, 10, 26, 26, 'silo/arrow_up.png', 'FF5FCB7A',
                        '\n                    <visible>String.IsEqual(ListItem.Property(kind),sub)</visible>'))
    home = 'String.IsEqual(ListItem.Property(side),home)'
    text = '$INFO[ListItem.Property(text)]'
    return """
                    <control type="group">%s
                        <control type="group">
                            <visible>%s</visible>%s%s
                        </control>
                        <control type="group">
                            <visible>!%s</visible>%s%s
                        </control>%s
                    </control>""" % (
        image(0, 2, 1744, 42, 'silo/pill_20.png', '1AFFFFFF').replace(
            '<texture colordiffuse', '<texture border="20" colordiffuse') if focused else '',
        home, icons(780), label(0, 0, 764, 46, text, 'silo_meta', TEXT, 'right'),
        home, icons(938), label(980, 0, 764, 46, text, 'silo_meta', TEXT),
        label(812, 0, 120, 46, '$INFO[ListItem.Label]', 'silo_card_sub', DIM, 'center'))


def when_set(key):
    return '\n                    <visible>!String.IsEmpty(%s)</visible>' % mc(key)


def chip(x, y, key):
    """A W, D or L chip, as the result cards'."""
    return ''.join(image(x, y, 40, 32, 'silo/badge_solid.png', colour,
                         '\n                    <visible>String.IsEqual(%s,%s)</visible>' % (mc(key), o))
                   .replace('<texture colordiffuse', '<texture border="8" colordiffuse')
                   + label(x, y, 40, 32, o, 'silo_badge', 'FFFFFFFF', 'center',
                           '\n                    <visible>String.IsEqual(%s,%s)</visible>' % (mc(key), o))
                   for o, colour in OUTCOME.items())


def badge_image(x, y, size, key):
    return image(x, y, size, size, '$INFO[%s]' % mc(key), None, '', 'keep').replace(
        '<texture>', '<texture background="true">')


def form_section(visible):
    """Each side's last five results, latest first: the side's own column."""
    out = ''
    for side, x in (('home', SAFE_X), ('away', 1020)):
        out += badge_image(x, TOP + 4, 44, side + '_badge') + label(x + 60, TOP, 700, 52, '$INFO[%s]' % mc(side),
                                                               'silo_meta', TEXT)
        out += label(x + 60, TOP + 38, 700, 32, 'Last five, latest first', 'silo_badge', DIM)
        for n in range(1, 6):
            key = 'form.%s.%d.' % (side, n)
            y = TOP + 100 + (n - 1) * 96
            out += ('\n                <control type="group">%s' % when_set(key + 'opponent')
                    + chip(x, y + 12, key + 'outcome')
                    + label(x + 60, y, 130, 56, '$INFO[%s]' % mc(key + 'date'), 'silo_card_sub', DIM)
                    + label(x + 196, y, 40, 56, '$INFO[%s]' % mc(key + 'where'), 'silo_card_sub', DIM, 'center')
                    + badge_image(x + 250, y + 8, 40, key + 'badge')
                    + label(x + 306, y, 340, 56, '$INFO[%s]' % mc(key + 'opponent'), 'silo_meta', TEXT)
                    + label(x + 652, y, 140, 56, '$INFO[%s]' % mc(key + 'score'), 'silo_meta', TEXT, 'right')
                    + '\n                </control>')
        out += label(x, TOP + 100, 780, 56, 'No recent results', 'silo_meta', DIM, extra=(
            '\n                    <visible>String.IsEmpty(%s)</visible>' % mc('form.%s.1.opponent' % side)))
    return '\n            <control type="group">\n                <visible>%s</visible>%s\n            </control>' % (
        visible, out)


NEWS_COLOURS = (('out', 'FFF09595'), ('doubt', 'FFF3D3A0'))  # out: light red; doubtful: Kodi's selected gold


def news_section(visible):
    """Team news before kick-off (matchcentre.news_values): whether the
    lineups are out, then each side's injured, doubtful and suspended
    players, its own column."""
    out = label(SAFE_X, TOP, 1744, 44, 'Lineups are in: see Lineups', 'silo_meta', TEXT,
                extra='\n                    <visible>!String.IsEmpty(%s)</visible>' % mc('lineups_out'))
    out += label(SAFE_X, TOP, 1744, 44, 'Lineups usually come out about an hour before kick-off', 'silo_meta', DIM,
                 extra='\n                    <visible>String.IsEmpty(%s)</visible>' % mc('lineups_out'))
    for side, x in (('home', SAFE_X), ('away', 1020)):
        out += badge_image(x, TOP + 70, 44, side + '_badge') + label(x + 60, TOP + 66, 700, 52, '$INFO[%s]' % mc(side),
                                                               'silo_meta', TEXT)
        for n in range(1, 9):
            key = 'news.%s.%d.' % (side, n)
            y = TOP + 138 + (n - 1) * 60
            out += ('\n                <control type="group">%s' % when_set(key + 'name')
                    + label(x, y, 240, 48, '$INFO[%s]' % mc(key + 'name'), 'silo_meta', TEXT)
                    + ''.join(label(x + 250, y, 560, 48, '$INFO[%s]' % mc(key + 'text'), 'silo_card_sub', colour,
                                    extra='\n                    <visible>String.IsEqual(%s,%s)</visible>' % (
                                        mc(key + 'status'), status)) for status, colour in NEWS_COLOURS)
                    + '\n                </control>')
        out += label(x, TOP + 138, 780, 48, 'No injuries or suspensions reported', 'silo_meta', DIM, extra=(
            '\n                    <visible>!String.IsEmpty(%s) + String.IsEmpty(%s)</visible>' % (
                mc('news.' + side), mc('news.%s.1.name' % side))))
        out += label(x, TOP + 138, 780, 48, 'Team news is for Premier League clubs', 'silo_meta', DIM, extra=(
            '\n                    <visible>String.IsEmpty(%s)</visible>' % mc('news.' + side)))
    return '\n            <control type="group">\n                <visible>%s</visible>%s\n            </control>' % (
        visible, out)


def meetings_section(visible):
    """The two sides' last meetings, as the result cards, a row each."""
    out = label(SAFE_X, TOP, 1744, 48, '$INFO[%s]' % mc('h2h'), 'silo_meta', DIM)
    for n in range(1, 6):
        key = 'h2h.%d.' % n
        y = TOP + 72 + (n - 1) * 100
        out += ('\n                <control type="group">%s' % when_set(key + 'score')
                + image(SAFE_X, y, 1744, 72, 'silo/pill_20.png', TILE).replace(
                    '<texture colordiffuse', '<texture border="20" colordiffuse')
                + label(SAFE_X + 28, y, 400, 72, '$INFO[%s]' % mc(key + 'line'), 'silo_card_sub', DIM)
                + label(440, y, 400, 72, '$INFO[%s]' % mc(key + 'home'), 'silo_meta', TEXT, 'right')
                + badge_image(856, y + 14, 44, key + 'home_badge')
                + label(900, y, 120, 72, '$INFO[%s]' % mc(key + 'score'), 'silo_meta', TEXT, 'center')
                + badge_image(1020, y + 14, 44, key + 'away_badge')
                + label(1080, y, 420, 72, '$INFO[%s]' % mc(key + 'away'), 'silo_meta', TEXT)
                + '\n                </control>')
    out += label(SAFE_X, TOP + 72, 1744, 56, 'They haven\'t met recently', 'silo_meta', DIM, extra=(
        '\n                    <visible>String.IsEmpty(%s)</visible>' % mc('h2h.1.score')))
    return '\n            <control type="group">\n                <visible>%s</visible>%s\n            </control>' % (
        visible, out)


# The table section's columns: (offset, width, field, heading).
CENTRE_COLUMNS = ((660, 80, 'played', 'P'), (740, 80, 'won', 'W'), (820, 80, 'drawn', 'D'), (900, 80, 'lost', 'L'),
                  (980, 100, 'gd', 'GD'), (1080, 100, 'points', 'Pts'))


def table_section(visible):
    """The league table around the two sides, theirs lit."""
    x, width = 370, 1180
    out = label(x + 140, TOP, 500, 48, '$INFO[%s]' % mc('tbl'), 'silo_card_sub', DIM)
    out += ''.join(label(x + cx, TOP, w, 48, head, 'silo_card_sub', DIM, 'right') for cx, w, _, head in CENTRE_COLUMNS)
    for n in range(1, 7):
        key = 'tbl.%d.' % n
        y = TOP + 64 + (n - 1) * 84
        mine = '!String.IsEmpty(%s)' % mc(key + 'mine')
        out += ('\n                <control type="group">%s' % when_set(key + 'name')
                + image(x, y + 2, width, 56, 'silo/pill_28.png', '26FFFFFF',
                        '\n                    <visible>%s</visible>' % mine).replace(
                    '<texture colordiffuse', '<texture border="28" colordiffuse')
                + label(x, y, 60, 60, '$INFO[%s]' % mc(key + 'rank'), 'silo_meta', DIM, 'right')
                + badge_image(x + 84, y + 10, 40, key + 'badge')
                + label(x + 140, y, 500, 60, '$INFO[%s]' % mc(key + 'name'), 'silo_meta', TEXT)
                + ''.join(label(x + cx, y, w, 60, '$INFO[%s]' % mc(key + field), 'silo_meta',
                                TEXT if field == 'points' else DIM, 'right') for cx, w, field, _ in CENTRE_COLUMNS)
                + '\n                </control>')
    out += label(SAFE_X, TOP + 64, 1744, 56, 'No league table for this competition', 'silo_meta', DIM, extra=(
        '\n                    <visible>String.IsEmpty(%s)</visible>' % mc('tbl.1.name')))
    return '\n            <control type="group">\n                <visible>%s</visible>%s\n            </control>' % (
        visible, out)


def moment_click(n):
    """OK on a timeline row: the match's catch-up from just before it
    (KodiConnectForSilo's moment), for a row with ESPN's time of it."""
    return [('!String.IsEmpty(%s)' % mc('ev.%d.at' % n),
             'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=moment&amp;n=%d)' % n)]


def centre():
    m = mc
    pre = 'String.IsEqual(%s,pre)' % m('state')
    fixture = '!String.IsEmpty(%s)' % m('play')
    goals = '!String.IsEmpty(%s)' % m('goals')  # Goals in a row: the playlist server keeps some of its goals
    shown = lambda name: 'String.IsEqual(Container(%d).ListItem.Label,%s)' % (SECTIONS, name)  # noqa: E731
    # The buttons sit after the sections on their row: Right from the last section, or Up from any.
    to_button = ''.join('<%(way)s condition="%(a)s">SetFocus(%(action)d)</%(way)s>'
                        '<%(way)s condition="!%(a)s + %(g)s">SetFocus(%(goals)d)</%(way)s>' % {
                            'way': way, 'a': fixture, 'g': goals, 'action': ACTION, 'goals': GOALS}
                        for way in ('onup', 'onright'))
    sections = to_button + '<onup condition="!%s + !%s">noop</onup>' \
        '<ondown condition="%s">SetFocus(%d)</ondown><ondown condition="!%s">noop</ondown>' % (
            fixture, goals, shown('Timeline'), TIMELINE, shown('Timeline'))
    down = '<onup>noop</onup><ondown condition="%s">SetFocus(%d)</ondown><ondown condition="!%s">SetFocus(%d)</ondown>' % (
        shown('Timeline'), TIMELINE, shown('Timeline'), SECTIONS)
    # "Remove reminder" needs a longer pill: it grows to the left, from the row's right edge.
    remove = 'String.IsEmpty(%s) + !String.IsEmpty(%s) + String.IsEmpty(%s)' % (m('live'), m('reminded'), m('highlights'))
    action = pill_button(ACTION, '$VAR[SiloCentreAction]', '$VAR[SiloCentreIcon]', [
        ('!String.IsEmpty(%s)' % m('live'), 'Dialog.Close(%d)' % CENTRE_ID),
        ('!String.IsEmpty(%s)' % m('live'), 'Dialog.Close(%d)' % PAGE_ID),
        ('!String.IsEmpty(%s)' % m('live'), 'Dialog.Close(%d)' % HUB_ID),  # opened from the Sports Hub
        'RunPlugin($INFO[%s])' % m('play')], fixture,
        down + '<onleft>SetFocus(%d)</onleft><onright condition="%s">SetFocus(%d)</onright>'
        '<onright condition="!%s">noop</onright>' % (SECTIONS, goals, GOALS, goals), 250,
        wider=(remove, 330), slide=(remove, -80))
    # Goals in a row (KodiConnectForSilo's play_goals closes the Sports windows).
    action += pill_button(GOALS, 'Goals', 'silo/goal_net.png', ['RunPlugin($INFO[%s])' % m('goals_play')], goals,
                          down + '<onright>noop</onright><onleft condition="%s">SetFocus(%d)</onleft>'
                          '<onleft condition="!%s">SetFocus(%d)</onleft>' % (fixture, ACTION, fixture, SECTIONS), 180)
    stats = """
            <control type="list" id="%(id)d">
                <left>0</left><top>%(top)d</top><width>1920</width><height>600</height>
                <visible>%(shown)s</visible>
                <orientation>vertical</orientation>
                <content>%(content)s
                </content>
                <itemlayout width="1920" height="60">%(row)s
                </itemlayout>
                <focusedlayout width="1920" height="60">%(row)s
                </focusedlayout>
            </control>""" % {'id': STATS_LIST, 'top': TOP + 12, 'shown': shown('Stats'), 'row': stat_row(False),
                             'content': items('stat', STATS, ('label', 'home', 'away', 'home_rest', 'away_share'), value=m)}
    timeline = """
            <control type="list" id="%(id)d">
                <left>%(x)d</left><top>%(top)d</top><width>1744</width><height>644</height>
                <visible allowhiddenfocus="true">%(shown)s</visible>
                <orientation>vertical</orientation>
                <onup>SetFocus(%(sections)d)</onup><onleft>noop</onleft><onright>noop</onright>
                <content>%(content)s
                </content>
                <itemlayout width="1744" height="46">%(plain)s
                </itemlayout>
                <focusedlayout width="1744" height="46">
                    <control type="group">
                        <visible>Control.HasFocus(%(id)d)</visible>%(lit)s
                    </control>
                    <control type="group">
                        <visible>!Control.HasFocus(%(id)d)</visible>%(plain)s
                    </control>
                </focusedlayout>
            </control>""" % {'id': TIMELINE, 'x': SAFE_X, 'top': TOP + 4, 'shown': shown('Timeline'), 'sections': SECTIONS,
                             'plain': event_row(False), 'lit': event_row(True),
                             'content': items('ev', EVENTS, ('minute', 'side', 'kind', 'text', 'at'), value=m,
                                              click=moment_click)}
    keys = (sky_key('◀ ▶', 'More about the match', 'Control.HasFocus(%d)' % SECTIONS)
            + sky_key('OK', '$VAR[SiloCentreAction]', 'Control.HasFocus(%d)' % ACTION)
            + sky_key('OK', 'Goals in a row', 'Control.HasFocus(%d)' % GOALS)
            + sky_key('OK', 'Watch from here', 'Control.HasFocus(%d) + !String.IsEmpty(Container(%d).ListItem.Property(at))'
                      % (TIMELINE, TIMELINE))
            + sky_key('Back', 'Sports', 'true'))
    return CENTRE_XML % {
        'clock': clock(over_picture=False),
        'id': CENTRE_ID, 'sections_id': SECTIONS, 'bg': BACKGROUND, 'x': SAFE_X, 'dim': DIM, 'text': TEXT,
        'competition': m('competition'), 'when': m('when'), 'home': m('home'), 'away': m('away'),
        'home_badge': m('home_badge'), 'away_badge': m('away_badge'), 'score': m('score'), 'status': m('status'),
        'venue': m('venue'),
        'pre': pre, 'live_state': 'String.IsEqual(%s,in)' % m('state'),
        'live_badge': live_badge('true', indent='                    '),
        'actions': ACTIONS, 'action': action,
        'sections': pill_list(SECTIONS, [('Team news', pre), ('Lineups', '!' + pre), ('Stats', '!' + pre),
                                         ('Timeline', '!' + pre), 'Form', 'Head to head', 'Table', ('Lineups', pre)],
                              SAFE_X, SECTIONS_Y, sections),
        'lineups': shown('Lineups'), 'more': news_section(shown('Team news')) + form_section(shown('Form'))
        + meetings_section(shown('Head to head'))
        + table_section(shown('Table')), 'has_lineup': '!String.IsEmpty(%s)' % m('home_lineup'), 'pitch': pitch(),
        'legend': legend('%s + !String.IsEmpty(%s) + !%s' % (shown('Lineups'), m('home_lineup'), pre)),
        'home_lines': header_lines('home', 'right', SAFE_X, 552), 'away_lines': header_lines('away', 'left', 1280, 552),
        'actions_y': SECTIONS_Y - 2, 'top': TOP,
        'stats': stats, 'no_stats': '%s + String.IsEmpty(%s)' % (shown('Stats'), m('stat.1.label')),
        'timeline': timeline, 'no_events': '%s + String.IsEmpty(%s)' % (shown('Timeline'), m('ev.1.minute')),
        'keys': keys}


CENTRE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_sports.py: edit that, not this. Live TV's match centre. -->
<window id="%(id)d" type="dialog">
    <defaultcontrol always="true">%(sections_id)d</defaultcontrol>
    <controls>
        <control type="group">
            <animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="160">WindowClose</animation>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="%(bg)s">colors/white.png</texture>
            </control>
            <!-- My team's latest player photo (ESPN's news), darkened; else faint stripes. -->
            <control type="image">
                <width>1920</width><height>1080</height>
                <aspectratio>scale</aspectratio>
                <fadetime>400</fadetime>
                <texture background="true">$INFO[Window(Home).Property(silokodi.hub.backdrop)]</texture>
            </control>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="D20D0F12">colors/white.png</texture>
                <visible>!String.IsEmpty(Window(Home).Property(silokodi.hub.backdrop))</visible>
            </control>
            <control type="image">
                <left>680</left><width>1164</width><height>1080</height><!-- the stripes' columns, at 4x -->
                <texture>silo/sports_stripes.png</texture>
                <visible>String.IsEmpty(Window(Home).Property(silokodi.hub.backdrop))</visible>
            </control>
            <control type="label">
                <left>%(x)d</left><top>44</top><width>800</width><height>36</height>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>Sports  ›  Match centre</label>
            </control>
            <control type="label">
                <left>360</left><top>44</top><width>1200</width><height>36</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>$INFO[%(competition)s]$INFO[%(when)s,  ·  ]$INFO[%(venue)s,  ·  ]</label>
            </control>%(clock)s
            <!-- The teams, the score (else v) and how it stands; under each team its scorers and who was sent off. -->
            <control type="label">
                <left>%(x)d</left><top>84</top><width>552</width><height>64</height>
                <align>right</align><aligny>center</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(home)s]</label>
            </control>
            <control type="image">
                <left>664</left><top>92</top><width>120</width><height>120</height>
                <aspectratio>keep</aspectratio>
                <texture background="true">$INFO[%(home_badge)s]</texture>
            </control>
            <control type="label">
                <left>784</left><top>88</top><width>352</width><height>84</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tv_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(score)s]</label>
                <visible>!%(pre)s</visible>
            </control>
            <control type="label">
                <left>784</left><top>88</top><width>352</width><height>84</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tv_title</font>
                <textcolor>%(dim)s</textcolor>
                <label>v</label>
                <visible>%(pre)s</visible>
            </control>
            <control type="grouplist">
                <left>800</left><top>176</top><width>320</width><height>36</height>
                <orientation>horizontal</orientation>
                <align>center</align>
                <itemgap>10</itemgap>
                <usecontrolcoords>true</usecontrolcoords>
                <control type="group">
                    <width>60</width><height>36</height>
                    <visible>%(live_state)s</visible>
                    <control type="group">
                        <top>4</top>%(live_badge)s
                    </control>
                </control>
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$INFO[%(status)s]</label>
                </control>
            </control>
            <control type="image">
                <left>1136</left><top>92</top><width>120</width><height>120</height>
                <aspectratio>keep</aspectratio>
                <texture background="true">$INFO[%(away_badge)s]</texture>
            </control>
            <control type="label">
                <left>1280</left><top>84</top><width>552</width><height>64</height>
                <align>left</align><aligny>center</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(away)s]</label>
            </control>%(home_lines)s%(away_lines)s
            <!-- A fixture's: Remind me (Remove reminder once set), or Watch while it's on;
                 a finished match's: Highlights, when the playlist server kept them;
                 then Goals in a row, once it keeps any of the match's goals. The list
                 ends 80 past the row's right edge, an empty 64 (and its gap) in it: Kodi
                 cuts the longer Remove reminder at the list's end before it slides left. -->
            <control type="grouplist" id="%(actions)d">
                <left>1132</left><top>%(actions_y)d</top><width>780</width><height>56</height>
                <orientation>horizontal</orientation>
                <itemgap>16</itemgap>
                <align>right</align>%(action)s
                <control type="group">
                    <width>64</width><height>56</height>
                </control>
            </control>%(sections)s
            <!-- Lineups -->
            <control type="group">
                <visible>%(lineups)s + %(has_lineup)s</visible>%(pitch)s
            </control>%(legend)s
            <control type="label">
                <left>%(x)d</left><top>%(top)d</top><width>1744</width><height>60</height>
                <font>silo_row</font>
                <textcolor>%(dim)s</textcolor>
                <label>Lineups show about an hour before kick-off</label>
                <visible>%(lineups)s + !%(has_lineup)s</visible>
            </control>
            <!-- Stats and Timeline -->%(stats)s
            <control type="label">
                <left>%(x)d</left><top>%(top)d</top><width>1744</width><height>60</height>
                <font>silo_row</font>
                <textcolor>%(dim)s</textcolor>
                <label>Stats show once the match starts</label>
                <visible>%(no_stats)s</visible>
            </control>%(timeline)s
            <control type="label">
                <left>%(x)d</left><top>%(top)d</top><width>1744</width><height>60</height>
                <font>silo_row</font>
                <textcolor>%(dim)s</textcolor>
                <label>Goals, cards and substitutions show once the match starts</label>
                <visible>%(no_events)s</visible>
            </control>
            <!-- Form, Head to head, Table -->%(more)s
            <control type="grouplist">
                <left>%(x)d</left><top>1016</top><width>1744</width><height>38</height>
                <orientation>horizontal</orientation>
                <itemgap>12</itemgap>
                <usecontrolcoords>true</usecontrolcoords>%(keys)s
            </control>
        </control>
    </controls>
</window>
"""


def variables():
    out = '    %s\n' % VAR_START
    for control_id in (REMIND, WATCH, PREVIEW, TEAM, ACTION, GOALS):
        out += """    <variable name="SiloSportsButton%(id)d">
        <value condition="Control.HasFocus(%(id)d)">SkylineFocusText</value>
        <value>%(text)s</value>
    </variable>
""" % {'id': control_id, 'text': TEXT}
    out += """    <variable name="SiloSportsRemind">
        <value condition="!String.IsEmpty(%(reminded)s)">Remove reminder</value>
        <value>Remind me</value>
    </variable>
    <variable name="SiloCentreAction">
        <value condition="!String.IsEmpty(%(highlights)s)">Highlights</value>
        <value condition="!String.IsEmpty(%(live)s)">Watch</value>
        <value condition="!String.IsEmpty(%(mc_reminded)s)">Remove reminder</value>
        <value>Remind me</value>
    </variable>
    <variable name="SiloCentreIcon">
        <value condition="!String.IsEmpty(%(highlights)s)">silo/icon_play.png</value>
        <value condition="!String.IsEmpty(%(live)s)">silo/icon_play.png</value>
        <value>silo/bell.png</value>
    </variable>
""" % {'reminded': hub('next.reminded'), 'live': mc('live'), 'mc_reminded': mc('reminded'),
       'highlights': mc('highlights')}
    return out + '    %s\n' % VAR_END


if __name__ == '__main__':
    for window_id, name, build in ((PAGE_ID, 'SiloSports', page), (CENTRE_ID, 'SiloMatchCentre', centre)):
        with open(os.path.join(ROOT, 'xml', 'Custom_%d_%s.xml' % (window_id, name)), 'w', encoding='utf-8') as handle:
            handle.write(build())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), VAR_START, VAR_END, variables(), '</includes>')
    print('Wrote xml/Custom_%d_SiloSports.xml, xml/Custom_%d_SiloMatchCentre.xml and their variables'
          % (PAGE_ID, CENTRE_ID))
