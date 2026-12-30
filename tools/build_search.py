"""Write Skyline's search: the page (xml/Custom_1190_SiloSearch.xml) and the
keys it lays out (xml/Includes_SiloSearch.xml, for DialogKeyboard.xml).

    python3 tools/build_search.py

The menu bar's Search opens the page with the keys on the left and, as each
letter is typed, the films, shows and box sets it finds on the right, then
titles to request. Right (or OK on a recent search) goes into them, the keys go
and the rows take the whole page; Left from their first card, or OK on the
words above them, brings the keys back. Back leaves, from either.

The keys are Kodi's own keyboard (window virtualkeyboard), so a USB keyboard and
a phone type here too: while the page is open DialogKeyboard.xml takes this
file's layout in place of the usual one. It is a dialog Kodi waits for, so it
holds only the keys and the recent searches; the page behind has the rows.

What it finds comes from KodiConnectForSilo's finder.py, which follows the words
and publishes each row's list (small mistakes forgiven, best match first).
Without the add-on: Kodi's own filter, once the keys have gone.
"""
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_home import POSTER, card_layout  # noqa: E402
from skyline_common import (arrives, held, empty_message, spinner, BACKGROUND, HINT_DIM, ROOT, SAFE_X, TEXT, TEXT_DIM,  # noqa: E402
                            GRID_BACKDROP, MOVES, write_section)

WINDOW_ID = 1190
KCS = 'System.AddonIsEnabled(plugin.video.kodiconnectforsilo)'
# The page's words once the keys have gone. Emptied as they open: still empty after, the viewer pressed Back.
QUERY = 'Skin.String(silo.search)'
KEYS = 'Window.IsActive(virtualkeyboard)'
TYPED = 'Control.GetLabel(312).index(1)'  # the keyboard's text field, as it is typed
PILL_ID, AFTER_ID, REST_ID, RECENT_ID = 100, 110, 111, 1210


def published(name):
    return 'Window(Home).Property(silokodi.search.%s)' % name


# (list id, row title, finder.py's list, Kodi's own library without the add-on)
ROWS = [(201, 'Movies', 'movies', ('videodb://movies/titles/', 'movies')),
        (202, 'Shows', 'shows', ('videodb://tvshows/titles/', 'tvshows')),
        (204, 'Box Sets', 'sets', None),
        (203, 'Request', 'requests', None)]
FIELD_TOP = 158
ROWS_TOP = 230
# Two rows fit below the words; the others scroll into view.
ROW_H = 420
ROWS_H = 2 * ROW_H + 8  # the focused card is a little larger; the next row's title stays out of sight
KEY_W, KEY_H, KEYS_ACROSS, KEYS_MOST = 64, 62, 10, 13
KEYS_W = KEY_W * KEYS_ACROSS
KEYS_W_CLOSE = (KEYS_W - KEY_W) // (KEYS_MOST - 1)  # from one key to the next with every column shown
KEYS_TOP = 252
KEYS_GAP = 72  # between the keys and the rows


def shown(row):
    """Whether a row has something to show."""
    _, _, name, library = row
    here = '!String.IsEmpty(%s)' % published(name)
    return '[%s | [!%s + !String.IsEmpty(%s)]]' % (here, KCS, QUERY) if library else here


ANY = '[%s]' % ' | '.join(shown(row) for row in ROWS)
ANSWERED = 'String.IsEqual(%s,%s)' % (published('words'), QUERY)


def first_row(tag, rows, indent, also='', argument=''):
    """Moves to the first of these rows that has something, one line each."""
    out = ''
    for index, row in enumerate(rows):
        condition = ' + '.join(c for c in [also, shown(row)] + ['!' + shown(before) for before in rows[:index]] if c)
        out += '\n%s<%s condition="%s">SetFocus(%d%s)</%s>' % (' ' * indent, tag, condition, row[0], argument, tag)
    return out


def filtered(path, kind):
    """The library folder filtered to titles containing the words: Kodi's own search."""
    marker = 'SILOQUERY'
    rules = {'type': kind, 'order': {'method': 'sorttitle', 'direction': 'ascending'},
             'rules': {'and': [{'field': 'title', 'operator': 'contains', 'value': [marker]}]}}
    return path + '?xsp=' + quote(json.dumps(rules, separators=(',', ':')), safe='').replace(marker, '$INFO[%s]' % QUERY)


# ----- the keys -----


def into_results(tag, words, indent, condition=''):
    """Take the words (an infolabel's) and close the keys: the page goes on with them (AFTER_ID)."""
    pad = ' ' * indent
    attribute = ' condition="%s"' % condition if condition else ''
    return ('\n%(p)s<%(t)s%(c)s>Skin.SetString(silo.search,$ESCINFO[%(w)s])</%(t)s>'
            '\n%(p)s<%(t)s%(c)s>Dialog.Close(virtualkeyboard)</%(t)s>') % {'p': pad, 't': tag, 'c': attribute, 'w': words}


# Into the rows only when there are some; without the add-on they come after.
CAN_LEAVE = '!String.IsEmpty(%s) + [%s | !%s]' % (TYPED, ANY, KCS)
RIGHT = into_results('onright', TYPED, 20, CAN_LEAVE)
KEY_LOOK = '''
                    <height>%(h)d</height>
                    <font>font32</font>
                    <textcolor>%(text)s</textcolor><focusedcolor>SkylineFocusText</focusedcolor>
                    <align>center</align><aligny>center</aligny>
                    <texturefocus border="18" colordiffuse="SkylineFocus">silo/pill_18.png</texturefocus>''' % {'h': KEY_H, 'text': TEXT}
NO_TILE = '\n                    <texturenofocus />'
TILE = '\n                    <texturenofocus border="18" colordiffuse="14FFFFFF">silo/pill_18.png</texturenofocus>'
# Kodi's English layouts end their rows with signs no search needs; another language's have letters there.
MORE_KEYS = '!String.StartsWith(Control.GetLabel(309),English)'
HAS_RECENT = '!String.IsEmpty(%s)' % published('recent')
LAYOUTS = '!String.IsEmpty(%s)' % published('layouts')  # more than one keyboard layout is chosen in Kodi


def key(row, column):
    """One key, placed by itself: in a row Kodi arranges, Right from the last one shown goes to the hidden one after it."""
    number = 100 + 20 * row + column
    below = 32 if column < 5 else 8 if column < 8 else 308
    after = number + 1 if column < KEYS_MOST - 1 else None
    moves = '\n                <onup>%s</onup>' % (number - 20 if row else 'noop')
    if row < 3:
        moves += ('\n                <ondown condition="Control.IsVisible(%(n)d)">%(n)d</ondown>'
                  '\n                <ondown condition="!Control.IsVisible(%(n)d)">%(below)d</ondown>') % {'n': number + 20, 'below': below}
    else:
        moves += '\n                <ondown>%d</ondown>' % below
    moves += '\n                <onleft>%s</onleft>' % (number - 1 if column else 'noop')
    if after:
        moves += '\n                <onright condition="Control.IsVisible(%d)">%d</onright>' % (after, after)
    moves += into_results('onright', TYPED, 16, CAN_LEAVE + (' + !Control.IsVisible(%d)' % after if after else ''))
    closer = '\n                <animation effect="slide" end="-%d,0" time="0" condition="%s">Conditional</animation>' % (
        column * (KEY_W - KEYS_W_CLOSE), MORE_KEYS) if column else ''
    return '''
            <control type="button" id="%d">
                <left>%d</left><top>%d</top>
                <width>%d</width>%s%s%s%s%s
            </control>''' % (number, column * KEY_W, KEYS_TOP - FIELD_TOP + row * KEY_H, KEY_W, KEY_LOOK.replace('\n    ', '\n'),
                             NO_TILE.replace('\n    ', '\n'), closer, moves,
                             '\n                <visible>%s</visible>' % MORE_KEYS if column >= KEYS_ACROSS else '')


def last_row():
    """Space, delete and clear."""
    down = ''
    for condition, target in ((LAYOUTS, '309'), ('!%s + %s' % (LAYOUTS, HAS_RECENT), str(RECENT_ID)),
                              ('!%s + !%s' % (LAYOUTS, HAS_RECENT), 'noop')):
        down += '\n                    <ondown condition="%s">%s</ondown>' % (condition, target)
    out = ''
    for number, label, width, above in ((32, 'Space', 316, 162), (8, None, 156, 166), (308, 'Clear', 156, 168)):
        up = ''.join('\n                    <onup condition="%s">%d</onup>' % (condition, target) for condition, target in (
            ('Control.IsVisible(%d)' % above, above), ('!Control.IsVisible(%d)' % above, above - 20)))
        icon = '' if label else '''
                    <textureradioonfocus colordiffuse="SkylineFocusText">icons/keyboard/backspace.png</textureradioonfocus>
                    <textureradioonnofocus colordiffuse="%(c)s">icons/keyboard/backspace.png</textureradioonnofocus>
                    <textureradioofffocus colordiffuse="SkylineFocusText">icons/keyboard/backspace.png</textureradioofffocus>
                    <textureradiooffnofocus colordiffuse="%(c)s">icons/keyboard/backspace.png</textureradiooffnofocus>
                    <radioposx>%(x)d</radioposx><radiowidth>40</radiowidth><radioheight>28</radioheight>''' % {
                        'c': TEXT, 'x': (width - 40) // 2}
        out += '''
                <control type="%s" id="%d">
                    <width>%d</width>%s%s
                    <label>%s</label>%s%s%s
                </control>''' % ('button' if label else 'radiobutton', number, width, KEY_LOOK.replace('font32', 'silo_meta'),
                                 TILE, label or '', icon, up, down)
    return '''
            <control type="grouplist">
                <top>%d</top>
                <width>%d</width><height>%d</height>
                <orientation>horizontal</orientation>
                <itemgap>6</itemgap>
                <onleft>noop</onleft>%s%s
            </control>''' % (KEYS_TOP - FIELD_TOP + 4 * KEY_H + 8, KEYS_W, KEY_H, RIGHT.replace('\n    ', '\n'), out)


def recent_line(focused):
    lit = 'Control.HasFocus(%d)' % RECENT_ID
    label = '''
                            <control type="image">
                                <left>22</left><top>14</top><width>26</width><height>26</height>
                                <texture colordiffuse="%(c)s">silo/menu_history.png</texture>
                                <visible>%(v)sString.IsEmpty(ListItem.Property(silo.forget))</visible>
                            </control>
                            <control type="label">
                                <left>66</left><width>%(w)d</width><height>54</height>
                                <aligny>center</aligny>
                                <font>silo_meta</font>
                                <textcolor>%(c)s</textcolor>
                                <label>$INFO[ListItem.Label]</label>%(only)s
                            </control>'''
    width = KEYS_W - 66 - 24
    if not focused:
        return label % {'c': TEXT_DIM, 'v': '', 'w': width, 'only': ''}
    return ('''
                            <control type="image">
                                <width>%d</width><height>54</height>
                                <texture border="26" colordiffuse="SkylineFocus">silo/pill_26.png</texture>
                                <visible>%s</visible>
                            </control>''' % (KEYS_W, lit)
            + label % {'c': 'SkylineFocusText', 'v': lit + ' + ', 'w': width, 'only': '\n                                <visible>%s</visible>' % lit}
            + label % {'c': TEXT_DIM, 'v': '!%s + ' % lit, 'w': width, 'only': '\n                                <visible>!%s</visible>' % lit})


def keys():
    chosen = 'Container(%d).ListItem.' % RECENT_ID
    search = 'String.IsEmpty(%sProperty(silo.forget))' % chosen
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_search.py: edit that, not this. -->
<includes>
    <!-- Kodi's keyboard as DialogKeyboard.xml lays it out over the search page: its own ids, so Kodi
         names and handles the keys. No capitals or accents: the search takes a letter for either. -->
    <include name="SiloSearchKeys">
        <control type="group">
            <left>%(x)d</left><top>%(top)d</top>
            <animation type="WindowOpen" condition="%(moves)s">
                <effect type="fade" start="0" end="100" time="200" />
                <effect type="slide" start="-60,0" end="0,0" time="260" tween="cubic" easing="out" />
            </animation>
            <animation type="WindowClose">
                <effect type="fade" start="100" end="0" time="140" />
            </animation>
            <!-- What's typed, where the page has it once the keys have gone. -->
            <control type="image">
                <width>%(w)d</width><height>64</height>
                <texture border="30" colordiffuse="26FFFFFF">silo/pill.png</texture>
            </control>
            <control type="image">
                <left>24</left><top>16</top><width>32</width><height>32</height>
                <texture colordiffuse="%(dim)s">icons/search.png</texture>
            </control>
            <control type="group">
                <control type="edit" id="312">
                    <left>76</left><width>%(field_w)d</width><height>64</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor><focusedcolor>%(text)s</focusedcolor>
                    <texturefocus /><texturenofocus />
                </control>
            </control>
            <control type="label">
                <left>90</left><width>%(field_w)d</width><height>64</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>%(hint)s</textcolor>
                <label>Search movies and shows</label>
                <visible>String.IsEmpty(%(typed)s)</visible>
            </control>%(rows)s%(last)s
            <control type="grouplist">
                <top>%(under)d</top>
                <width>%(w)d</width><height>%(under_h)d</height>
                <orientation>vertical</orientation>
                <itemgap>0</itemgap>
                <!-- Kodi names it after the layout, and changes to the next one chosen in its settings. -->
                <control type="button" id="309">
                    <width>%(w)d</width><height>54</height>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor><focusedcolor>SkylineFocusText</focusedcolor>
                    <align>center</align><aligny>center</aligny>
                    <texturefocus border="18" colordiffuse="SkylineFocus">silo/pill_18.png</texturefocus>
                    <texturenofocus border="18" colordiffuse="14FFFFFF">silo/pill_18.png</texturenofocus>
                    <onup>32</onup>
                    <ondown condition="%(has_recent)s">%(recent)d</ondown>
                    <ondown condition="!%(has_recent)s">noop</ondown>
                    <onleft>noop</onleft>%(right)s
                    <visible>%(layouts)s</visible>
                </control>
                <control type="group">
                    <height>%(recent_h)d</height>
                    <visible>%(has_recent)s</visible>
                    <control type="label">
                        <left>22</left><top>16</top><width>400</width><height>40</height>
                        <aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>%(hint)s</textcolor>
                        <label>Recent</label>
                    </control>
                    <!-- The one highlighted has its titles on the right (finder.py's typed). -->
                    <control type="list" id="%(recent)d">
                        <top>62</top>
                        <width>%(w)d</width><height>%(list_h)d</height>
                        <orientation>vertical</orientation>
                        <scrolltime tween="cubic" easing="out">200</scrolltime>
                        <onleft>noop</onleft>%(list_right)s
                        <onup condition="%(layouts)s">309</onup>
                        <onup condition="!%(layouts)s">32</onup>
                        <ondown>noop</ondown>%(list_click)s
                        <onclick condition="!%(search)s">NotifyAll(silokodi,search.forget)</onclick>
                        <onclick condition="!%(search)s">SetFocus(32)</onclick>
                        <itemlayout width="%(w)d" height="54">%(line)s
                        </itemlayout>
                        <focusedlayout width="%(w)d" height="54">%(line_focused)s
                        </focusedlayout>
                        <content>$INFO[%(recent_file)s]</content>
                    </control>
                </control>
            </control>
        </control>
    </include>
</includes>
''' % {'x': SAFE_X, 'top': FIELD_TOP, 'w': KEYS_W, 'moves': MOVES, 'dim': TEXT_DIM, 'text': TEXT, 'hint': HINT_DIM, 'typed': TYPED,
       'field_w': KEYS_W - 76 - 24, 'rows': ''.join(key(row, column) for row in range(4) for column in range(KEYS_MOST)), 'last': last_row(),
       'under': KEYS_TOP - FIELD_TOP + 5 * KEY_H + 16, 'under_h': 1080 - KEYS_TOP - 5 * KEY_H - 16 - 20,
       'has_recent': HAS_RECENT, 'recent': RECENT_ID, 'right': RIGHT, 'layouts': LAYOUTS, 'recent_h': 62 + 6 * 54, 'list_h': 6 * 54,
       'search': search, 'recent_file': published('recent'), 'line': recent_line(False), 'line_focused': recent_line(True),
       'list_right': into_results('onright', chosen + 'Label', 24, search),
       'list_click': into_results('onclick', chosen + 'Label', 24, search)}


# ----- the page -----


def open_keys(tag, indent, condition=''):
    """The keys again. Nothing on the page keeps the focus meanwhile, or its card would look chosen;
    what comes after waits for Kodi's keyboard to close."""
    attribute = ' condition="%s"' % condition if condition else ''
    return ''.join('\n%s<%s%s>%s</%s>' % (' ' * indent, tag, attribute, action, tag)
                   for action in ('SetFocus(%d)' % REST_ID, 'Skin.SetString(silo.search)', 'SetFocus(%d)' % AFTER_ID))


def row_xml(index):
    list_id, title, name, library = row = ROWS[index]
    above, below = ROWS[:index][::-1], ROWS[index + 1:]
    moves = first_row('onup', above, 20) + first_row('ondown', below, 20)
    moves += '\n                    <onup%s>%d</onup>' % (
        ' condition="%s"' % ' + '.join('!' + shown(other) for other in above) if above else '', PILL_ID)
    item_w, item_h = POSTER['width'] + POSTER['gap'], POSTER['height'] + 12 + 76
    path = '$VAR[SiloSearch%s]' % title if library else '$INFO[%s]' % published(name)
    return '''
                <control type="group">
                    <height>%(row_h)d</height>
                    <visible>%(shown)s</visible>
                    <control type="label">
                        <left>%(x)d</left>
                        <width>1000</width><height>46</height>
                        <font>silo_row</font>
                        <textcolor>%(text)s</textcolor>
                        <label>%(title)s$INFO[Container(%(id)d).NumItems,  ·  ,]</label>
                        <visible>Integer.IsGreater(Container(%(id)d).NumItems,0)</visible>
                    </control>
                    <control type="list" id="%(id)d">
                        <!-- Its own condition as well: Kodi doesn't load a list it finds in a hidden group. -->
                        <visible>%(shown)s</visible>
                        <left>%(lx)d</left><top>56</top>
                        <width>%(lw)d</width><height>%(item_h)d</height>
                        <orientation>horizontal</orientation>
                        <scrolltime tween="cubic" easing="out">280</scrolltime>%(keys)s
                        <onclick condition="!String.IsEmpty(ListItem.Property(home.type))">NotifyAll(silokodi,search.picked.$INFO[ListItem.Property(home.type)].$INFO[ListItem.Property(home.dbid)])</onclick>
                        <!-- Through KodiConnectForSilo, so the page has Silo's details and More Like This, as from Home. -->
                        <onclick condition="!String.IsEmpty(ListItem.Property(home.request.tmdb))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=request_info&amp;type=$INFO[ListItem.Property(home.request.type)]&amp;tmdb=$INFO[ListItem.Property(home.request.tmdb)])</onclick>
                        <onclick condition="!String.IsEmpty(ListItem.Property(home.type)) + String.IsEmpty(ListItem.Property(home.request.tmdb))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.Property(home.type)]&amp;dbid=$INFO[ListItem.Property(home.dbid)])</onclick>
                        <onclick condition="String.IsEmpty(ListItem.Property(home.type))">Action(Info)</onclick>%(moves)s
                        <content target="videos">%(path)s</content>
                        <itemlayout width="%(item_w)d" height="%(item_h)d">%(normal)s
                        </itemlayout>
                        <focusedlayout width="%(item_w)d" height="%(item_h)d">%(focused)s
                        </focusedlayout>
                    </control>
                </control>''' % {'row_h': ROW_H, 'id': list_id, 'x': SAFE_X, 'text': TEXT, 'title': title, 'shown': shown(row),
                                 'lx': SAFE_X - 6, 'lw': 1920 - SAFE_X + 6, 'item_h': item_h, 'item_w': item_w, 'path': path,
                                 'keys': open_keys('onleft', 24), 'moves': moves.replace('\n', '\n    '),
                                 'normal': card_layout(POSTER, False), 'focused': card_layout(POSTER, True, list_id)}


WAITED = '!String.IsEmpty(%s) + [%s | !%s]' % (QUERY, ANSWERED, KCS)


def timer():
    """The rows are there for words that came with their Done (AFTER_ID), or two seconds have passed without them."""
    return '''    %s
    <timer>
        <name>silo_search_rows</name>
        <description>Focus the first title found once the search has answered (tools/build_search.py)</description>
        <start reset="true">Window.IsActive(%d) + Control.HasFocus(%d) + !String.IsEmpty(%s)</start>
        <stop>!Control.HasFocus(%d) | %s | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(silo_search_rows),2)</stop>%s
        <onstop condition="Control.HasFocus(%d) + !%s">SetFocus(%d)</onstop>
    </timer>
    %s
''' % (START, WINDOW_ID, AFTER_ID, QUERY, AFTER_ID, ANSWERED, first_row('onstop', ROWS, 8, 'Control.HasFocus(%d)' % AFTER_ID),
       AFTER_ID, ANY, PILL_ID, END)


def build():
    words = published('words')
    none = '!%s + !String.IsEmpty(%s)' % (ANY, words)
    settled = '!String.IsEmpty(%s)' % published('settled')
    fresh = '[String.IsEmpty(%s) | Window.Previous(home)]' % QUERY
    clear = ''.join('\n    <onload condition="%s">ClearProperty(silokodi.search.%s,home)</onload>' % (fresh, name)
                    for name in ['words', 'settled'] + [row[2] for row in ROWS])
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_search.py: edit that, not this. -->
<window id="%(window)d">
    <!-- Back from a trailer started from an info page (Kodi leaves it playing): stop it, which reopens the page. -->
    <!-- A video left playing behind the menus (Back from the player, a trailer's
         page, or Live TV left from the guide): stopped, as in Silo's apps, since
         these pages cover the screen and there's no way back to it. Kodi saves
         where it stopped; the TV guide keeps Live TV playing in its preview. -->
    <onload condition="Player.HasVideo">PlayerControl(Stop)</onload>
    <!-- KodiConnectForSilo's finder.py follows the words for as long as the page is open. -->
    <onload>NotifyAll(silokodi,search.open)</onload>
    <!-- Opened from Home, a new search; come back to (a title played from here has ended), the same one. -->
    <onload condition="%(fresh)s">Skin.Reset(silo.search)</onload>%(clear)s
    <onload condition="%(fresh)s">Skin.SetString(silo.search)</onload>
    <onload>SetFocus(%(after)d)</onload>
    <!-- Left for Home: opened from anywhere, the next search is a new one. -->
    <onunload condition="Window.Next(home)">Skin.Reset(silo.search)</onunload>
    <defaultcontrol always="true">%(rest)d</defaultcontrol>
    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
        </control>
        <!-- The focused title's artwork, faint in the top right. -->
        <control type="image">
            <!-- 16:9 like the artwork, so Kodi draws it whole: cropped to fit,
                 the fade mask no longer lines up and the left edge shows. -->
            <left>576</left><top>0</top>
            <width>1344</width><height>756</height>
            <aspectratio>stretch</aspectratio>
            <fadetime>240</fadetime>
            <texture background="true" colordiffuse="%(backdrop)s" diffuse="silo/hero_mask.png">$INFO[Container.ListItem.Property(home.art.fanart)]$INFO[Container.ListItem.Art(fanart)]</texture>
%(held)s        </control>
        <!-- The shared frame (tools/build_frame.py). -->
        <include content="SiloFrame">
            <param name="title">Search</param>
        </include>

        <!-- Where the focus waits while the keys have it. -->
        <control type="button" id="%(rest)d">
            <left>-10</left><width>1</width><height>1</height>
            <texturefocus /><texturenofocus />
        </control>
        <!-- The keys have gone: into the first row, onto the words when they found nothing, or away
             when there are none (Back on the keys). A phone sends its words and Done at once, before
             the rows are there: the focus stays until they are (Timers.xml, silo_search_rows). -->
        <control type="button" id="%(after)d">
            <left>-10</left><width>1</width><height>1</height>
            <texturefocus /><texturenofocus />
            <onfocus condition="String.IsEmpty(%(query)s)">Action(Back)</onfocus>%(after_moves)s
            <onfocus condition="%(answered)s + !%(any)s">SetFocus(%(pill)d)</onfocus>
        </control>

        <!-- The words, with the keys away: OK brings those back. -->
        <control type="group">
            <left>%(x)d</left><top>%(field_top)d</top>
            <visible>!%(keys)s + !String.IsEmpty(%(query)s)</visible>
            <control type="button" id="%(pill)d">
                <width>%(keys_w)d</width><height>64</height>
                <label />
                <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                <texturenofocus border="30" colordiffuse="26FFFFFF">silo/pill.png</texturenofocus>%(again)s%(again_left)s%(pill_down)s
            </control>
            <control type="image">
                <left>24</left><top>16</top>
                <width>32</width><height>32</height>
                <texture colordiffuse="FF000000">icons/search.png</texture>
                <visible>Control.HasFocus(%(pill)d)</visible>
            </control>
            <control type="image">
                <left>24</left><top>16</top>
                <width>32</width><height>32</height>
                <texture colordiffuse="%(dim)s">icons/search.png</texture>
                <visible>!Control.HasFocus(%(pill)d)</visible>
            </control>
            <control type="label">
                <left>82</left><width>%(words_w)d</width><height>64</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>FF000000</textcolor>
                <label>$INFO[%(query)s]</label>
                <visible>Control.HasFocus(%(pill)d)</visible>
            </control>
            <control type="label">
                <left>82</left><width>%(words_w)d</width><height>64</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(query)s]</label>
                <visible>!Control.HasFocus(%(pill)d)</visible>
            </control>
        </control>

        <!-- What it found: beside the keys, then across the page. -->
        <control type="group">
            <animation effect="slide" start="0,0" end="%(shift)d,0" time="260" tween="cubic" easing="out" condition="%(keys)s">Conditional</animation>%(start)s%(empty)s%(spinner)s
            <control type="grouplist">
                <top>%(rows_top)d</top>
                <width>1920</width><height>%(rows_h)d</height>
                <orientation>vertical</orientation>
                <itemgap>0</itemgap>
                <scrolltime tween="cubic" easing="out">300</scrolltime>%(arrives)s%(rows)s
            </control>
        </control>
        <!-- A trailer from an info page: its cover (Includes_SiloFrame.xml). -->
        <include>SiloTrailerCover</include>
    </controls>
</window>
''' % {'window': WINDOW_ID, 'fresh': fresh, 'clear': clear, 'after': AFTER_ID, 'rest': REST_ID, 'background': BACKGROUND,
       'backdrop': GRID_BACKDROP, 'held': held(12), 'query': QUERY, 'any': ANY, 'pill': PILL_ID, 'x': SAFE_X, 'field_top': FIELD_TOP,
       'after_moves': first_row('onfocus', ROWS, 12, WAITED), 'answered': WAITED, 'keys': KEYS, 'keys_w': KEYS_W, 'text': TEXT,
       'dim': TEXT_DIM, 'words_w': KEYS_W - 82 - 24, 'again': open_keys('onclick', 16), 'again_left': open_keys('onleft', 16),
       'pill_down': first_row('ondown', ROWS, 16), 'shift': KEYS_W + KEYS_GAP,
       'start': empty_message(SAFE_X, ROWS_TOP, 1000, 'Type a few letters', 'Titles show here as you type. Small spelling mistakes are fine.',
                              '%s + String.IsEmpty(%s) + %s' % (KEYS, words, KCS), 12),
       'empty': empty_message(SAFE_X, ROWS_TOP, 1000, 'No titles match "$INFO[%s]"' % words, 'Try fewer words, or check the spelling.',
                              '%s + %s' % (none, settled), 12),
       'spinner': spinner('%s + !%s' % (none, settled), cx=SAFE_X + 500, cy=ROWS_TOP + 160, indent=12),
       'rows_top': ROWS_TOP, 'rows_h': ROWS_H, 'arrives': arrives(indent=16),
       'rows': ''.join(row_xml(index) for index in range(len(ROWS)))}


START, END = '<!-- Silo Skyline search (tools/build_search.py) -->', '<!-- end Silo Skyline search -->'


def variables():
    """The rows KodiConnectForSilo publishes, or Kodi's own filter without it."""
    out = ['\n    %s' % START]
    for _, title, name, library in ROWS:
        if library:
            out.append('''    <variable name="SiloSearch%s">
        <value condition="%s">$INFO[%s]</value>
        <value condition="!String.IsEmpty(%s)">%s</value>
    </variable>''' % (title, KCS, published(name), QUERY, filtered(*library)))
    return '\n'.join(out + ['    %s\n' % END])


if __name__ == '__main__':
    for name, text in (('Custom_%d_SiloSearch.xml' % WINDOW_ID, build()), ('Includes_SiloSearch.xml', keys())):
        with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
            handle.write(text)
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), START, END, variables(), '</includes>')
    write_section(os.path.join(ROOT, 'xml', 'Timers.xml'), START, END, timer(), '</timers>')
    print('Wrote xml/Custom_%d_SiloSearch.xml, its keys in xml/Includes_SiloSearch.xml, its rows in xml/Variables.xml and its timer in xml/Timers.xml' % WINDOW_ID)
