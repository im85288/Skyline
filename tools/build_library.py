"""Write xml/Custom_1191_SiloLibrary.xml: Silo's Browse for films and series.

    python3 tools/build_library.py

Movies' and Series' Browse (their tab's dropdown) open it with
Window(Home).Property(silo.browse.type) movies or tvshows and
silo.browse.path the library folder to list, as a wall of posters, a hero over
a row of them, or a list with the focused title's details (VIEWS; their rating
is in Silo's art). Selecting a title opens its details page (through
KodiConnectForSilo, as from Home), not Kodi's play-or-open. Right from the
titles, Silo's A-Z, on the selected title's letter (nothing shows of it at
rest; a small one comes up while the titles go by fast); a
letter jumps to its first title (KodiConnectForSilo's jump.py), the list
staying whole. Every list in title order has it: Browse, a genre's titles, a
collection's and the box sets (letter_column, Kodi's own lists' too).

The avatar card's Watchlist, Favorites and History open it too, with
silo.browse.type watchlist, favorites or history and silo.browse.list the
add-on's row: their own grids keep Silo's order (newest first), with no A-Z.
"""
import json
import re
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import held, drift, HINT_DIM, LIST_PROBLEM, art_badge_variables, focus_sheen, focus_zoom, outlined_badge, rating_marks, title_art, title_name, watched_mark, BACKGROUND, CAST, CLOCK_X, PLOT, ROOT, SAFE_X, TEXT, TEXT_DIM, TITLE_DIM, SUB_DIM, GRID_BACKDROP, count_values, count_variable, empty_message, empty_or_problem, spinner, write_section  # noqa: E402
from build_home import ART_H, ART_W, BADGES_TOP, LOGO_FOOT, LOGO_MORE, OPEN_LOGO_W, PLOT_ROOM, POSTER, bar_shade  # noqa: E402

WINDOW_ID = 1191
TYPE = 'Window(Home).Property(silo.browse.type)'
PATH = 'Window(Home).Property(silo.browse.path)'
LIST = 'Window(Home).Property(silo.browse.list)'
GRID_ID, AZ_ID = 50, 60
# Each list has its own grid: Kodi reopens a grid on the title last selected
# in it, so a shared one would open History on a title picked in Favorites.
PERSONAL = {'watchlist': ('Watchlist', 51), 'favorites': ('Favorites', 52), 'history': ('History', 53),
            # Silo's calendar: each started show's next episode (KodiConnectForSilo).
            'comingsoon': ('Coming Soon', 54),
            # Silo's box sets (Kodi's movie sets): OK opens a box set's page.
            'boxsets': ('Box Sets', 62)}
IS_PERSONAL = '!String.IsEmpty(%s)' % LIST
COLS = 6
GRID_X, GRID_TOP = SAFE_X - 6, 252
# Browse's pills (Sort, Shuffle, Show, View) are on the header's line, left of the clock, and its titles start
# below that line: as many as the screen has room for.
SORT_TOP = 60
PILLS_RIGHT = CLOCK_X - 16
VIEW_PILL_W, SHOW_PILL_W, SHUFFLE_W, PILL_GAP = 212, 300, 56, 14
VIEWS_TOP = 152
AZ_W = 96
ITEM_W = (1920 - 2 * SAFE_X - AZ_W - 24) // COLS        # a card and its gap
POSTER_W = ITEM_W - 24
POSTER_H = POSTER_W * 3 // 2
ITEM_H = POSTER_H + 12 + 44 + 34 + 26
LETTERS = ['#'] + [chr(c) for c in range(ord('A'), ord('Z') + 1)]
SMALL_H, LETTER_H = 30, 72
# What shows while the titles go by fast comes in quickly, and stays a second after they stop.
LINGER = ('<animation effect="fade" start="0" end="100" time="160">Visible</animation>\n                '
          '<animation effect="fade" start="100" end="0" time="300" delay="900">Hidden</animation>')

# Silo's Sort (TvLibrarySortOption): (label, Kodi sort, descending first,
# kinds it applies to, Silo's words for ascending and descending). Kept per
# kind in Skin.String(silo.sort.<kind>) and
# Skin.HasSetting(silo.sort.<kind>.desc); choosing the current one flips it.
SORT_ID, SORT_LIST_ID = 70, 71
# The grid's sort: Kodi takes $INFO there, not $VAR, so the window sets these
# from the skin strings when it opens and the Sort list when it changes them.
SORT_BY = 'Window(Home).Property(silo.browse.sort)'
SORT_ORDER = 'Window(Home).Property(silo.browse.order)'
SORTS = [('Title', 'title', False, ('movies', 'tvshows'), ('A–Z', 'Z–A')),
         ('Date Added', 'dateadded', True, ('movies', 'tvshows'), ('Oldest', 'Newest')),
         ('Year', 'year', True, ('movies', 'tvshows'), ('Oldest', 'Newest')),
         ('Rating', 'rating', True, ('movies', 'tvshows'), ('Lowest', 'Highest')),
         ('Runtime', 'runtime', True, ('movies',), ('Shortest', 'Longest')),
         ('Resolution', 'videoresolution', True, ('movies',), ('Lowest', 'Highest'))]
KINDS = ('movies', 'tvshows')
# Opened by Recently Added (build_home.py section_actions): newest first and named so, this visit only.
# The kind's own sort (Skin.String(silo.sort.<kind>)) stays as chosen until another is chosen here.
RECENT = 'Window(Home).Property(silo.browse.recent)'
DESCENDING = 'String.IsEqual(%s,descending)' % SORT_ORDER
# Title sorts by the library's sort title: "A Film" under F, as in Kodi's own lists
# (Kodi's title sort sets only "The" aside).
KODI_SORT = {'title': 'sorttitle'}
SORT_W, SORT_ROW, SORT_HEAD = 440, 64, 58

# Browse's views, per kind in Skin.String(silo.view.<kind>): a wall of posters
# (none chosen), to find a title; a hero, as the Movies and Shows pages, to
# look around; or a list with the focused title's details, to read about it.
# Each view has its own path,
# set only while it shows (silo.browse.vpath.<view>): Kodi loads a hidden
# container's path too, and each would hold the whole library.
HERO_ID, LIST_VIEW_ID = 57, 58
VIEW_ID, VIEW_LIST_ID = 72, 73
# Infuse's Unwatched filter: a pill left of View, kept for every Browse list.
UNWATCHED_ID = 74
# Shuffle (KodiConnectForSilo's mode=shuffle): a round button left of Show, for films and series.
SHUFFLE_ID = 75
SHUFFLE_SHOWN = ('[String.IsEqual(%s,movies) | String.IsEqual(%s,tvshows)] + String.IsEmpty(%s) + '
                 'System.AddonIsEnabled(plugin.video.kodiconnectforsilo)')
UNWATCHED = 'Skin.HasSetting(silo.unwatched)'
# Silo's box sets in the films browse: one of a set's films stands for it, with
# the set's art, as Silo's grouped browse, and the list leaves out the others by
# the tag KodiConnectForSilo gives them (kodidb.py's SET_TAGS). Which film that
# is depends on the list: the set's first by title, or its newest by date
# added; with Unwatched on, of its unwatched films. Only in the plain films
# browse (videodb://movies/titles/, not a genre's): the tags are the whole
# library's, so a genre a set's film isn't in would lose the set's others with
# it. A genre, a set's own folder and Recently Added list every film.
GROUPED = '[String.StartsWith(%s,videodb://movies/titles/) + String.IsEmpty(%s)]' % (PATH, RECENT)
BY_DATE = 'String.IsEqual(%s,dateadded)' % SORT_BY
BOX_SET = '[Integer.IsGreater(ListItem.SetId,0) + %s]' % GROUPED
BOX_SET_MEMBER = 'Silo box set member'
# (conditions, unwatched only, the tag left out) for the films browse, the first that holds.
FOLDS = (([UNWATCHED, BY_DATE], True, BOX_SET_MEMBER + ' unwatched by date added'),
         ([UNWATCHED], True, BOX_SET_MEMBER + ' unwatched'),
         ([BY_DATE], False, BOX_SET_MEMBER + ' by date added'),
         ([], False, BOX_SET_MEMBER))


def library_filter(kind, unwatched, tag=None):
    """Kodi's library filter: titles not watched (a show: not every episode),
    and the films browse without its box sets' other films (tag: FOLDS)."""
    rules = ([{'field': 'playcount', 'operator': 'is', 'value': ['0']}] if unwatched else []) + \
        ([{'field': 'tag', 'operator': 'isnot', 'value': [tag]}] if tag else [])
    rule = {'type': kind, 'rules': {'and': rules}}
    return quote(json.dumps(rule, separators=(',', ':')), safe='')
VIEWS = [('Wall', 'grid', GRID_ID), ('Hero', 'hero', HERO_ID), ('List', 'list', LIST_VIEW_ID)]
VPATH = 'Window(Home).Property(silo.browse.vpath.%s)'
# The wall's and the hero view's posters: Home's size, from margin to margin (the letters come up over the last),
# nine to a row in the wall and eight, spaced about as Home's, in the hero view. (to a row, from one to the next)
VIEW_POSTER_W, VIEW_POSTER_H = POSTER['width'], POSTER['height']
VIEW_COLS = {view: (cols, (1920 - 2 * SAFE_X - VIEW_POSTER_W) // (cols - 1)) for view, cols in (('grid', 9), ('hero', 8))}
# Where a poster is in its place: Kodi cuts a list's cards at its edges, so
# there's room for the focused one to grow.
CARD_X, CARD_Y = 9, 14
# The wall: three rows, all of each to be seen, then the focused title's line.
WALL_ROWS, WALL_ITEM_H, WALL_LINE_TOP = 3, VIEW_POSTER_H + 2 * CARD_Y, 1020
# The hero view: a row of posters with their names, the next one's tops below.
HERO_POSTERS_TOP, HERO_ITEM_H = 624, VIEW_POSTER_H + 76
# The list view: its rows, then the focused title's details from DETAILS_X.
LIST_ROW, LIST_ROWS, LIST_W = 64, 14, 720
DETAILS_X = SAFE_X - 6 + LIST_W + 42
DETAILS_W = 1920 - SAFE_X - AZ_W - 12 - DETAILS_X


def view_is(view, kind=None):
    """Whether Browse shows view (for kind, else for the open kind)."""
    def one(k):
        chosen = 'Skin.String(silo.view.%s)' % k
        this = 'String.IsEmpty(%s)' % chosen if view == 'grid' else 'String.IsEqual(%s,%s)' % (chosen, view)
        return this if kind else '[String.IsEqual(%s,%s) + %s]' % (TYPE, k, this)
    return one(kind) if kind else '[%s]' % ' | '.join(one(k) for k in KINDS)


def show_view(path=None):
    """[(condition, action)]: the open kind's view gets Browse's path (path,
    else Window(Home).Property(silo.browse.path)), the others none."""
    out = []
    for _, view, _ in VIEWS:
        out.append((view_is(view), 'SetProperty(silo.browse.vpath.%s,%s,home)' % (view, path or '$INFO[%s]' % PATH)))
        out.append(('!' + view_is(view), 'ClearProperty(silo.browse.vpath.%s,home)' % view))
    return out


def focus_view(action='SetFocus(%d)'):
    """[(condition, action)] focusing the open view's control."""
    return [(view_is(view), action % control) for _, view, control in VIEWS]


def down_to_titles():
    """Down from the pills above the titles. None there: it stays, as Kodi
    leaves nothing focused when it's asked to focus an empty list."""
    return ''.join('            <ondown condition="%s + Integer.IsGreater(Container(%d).NumItems,0)">SetFocus(%d)</ondown>\n'
                   % (view_is(view), control, control) for _, view, control in VIEWS)


def box_set_marks(width, height, indent=16, visible=None, tag=None):
    """A box set card's marks, as Silo's: BOX SET top left, the film count
    bottom right (KodiConnectForSilo's set art 'silocount'). tag: when BOX SET
    shows, if not always (not on the Box Sets page, where every card is one)."""
    pad = ' ' * indent
    return '''
%(p)s<control type="group">
%(p)s    <left>6</left><top>6</top>
%(p)s    <visible>%(box)s | String.IsEqual(ListItem.DBType,set)</visible>
%(p)s    <control type="image">
%(p)s        <left>14</left><top>14</top><width>132</width><height>40</height>%(tag)s
%(p)s        <texture border="10" colordiffuse="CC000000">silo/badge_solid.png</texture>
%(p)s    </control>
%(p)s    <control type="label">
%(p)s        <left>14</left><top>14</top><width>132</width><height>40</height>%(tag)s
%(p)s        <align>center</align><aligny>center</aligny>
%(p)s        <font>silo_badge</font>
%(p)s        <textcolor>%(text)s</textcolor>
%(p)s        <label>BOX SET</label>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <left>%(cl)d</left><top>%(count_y)d</top><width>%(cw)d</width><height>40</height>
%(p)s        <texture border="10" colordiffuse="CC000000">silo/badge_solid.png</texture>
%(p)s        <visible>!String.IsEmpty(ListItem.Art(set.silocount)) | !String.IsEmpty(ListItem.Art(silocount))</visible>
%(p)s    </control>
%(p)s    <control type="label">
%(p)s        <left>%(cl)d</left><top>%(count_y)d</top><width>%(cw)d</width><height>40</height>
%(p)s        <align>center</align><aligny>center</aligny>
%(p)s        <font>silo_badge</font>
%(p)s        <textcolor>%(text)s</textcolor>
%(p)s        <label>$INFO[ListItem.Art(set.silocount)]$INFO[ListItem.Art(silocount)]</label>
%(p)s    </control>
%(p)s</control>''' % {'p': pad, 'box': visible or BOX_SET, 'text': TEXT, 'tag': '\n%s        <visible>%s</visible>' % (pad, tag) if tag else '', 'cw': 126,
                       'cl': width - 14 - 126, 'count_y': height - 52}


# Where a title was left, as on Home's cards: not on a box set's, which is no one film's.
RESUMABLE = '!%s + Integer.IsGreater(ListItem.PercentPlayed,0)' % BOX_SET


def resume_bar(height, width):
    """How far a poster card's title was watched: along the poster's foot,
    short of its rounded corners, as Home's."""
    return '''
                <control type="progress">
                    <left>22</left><top>%(y)d</top><width>%(w)d</width><height>6</height>
                    <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                    <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                    <info>ListItem.PercentPlayed</info>
                    <visible>%(shown)s</visible>
                </control>''' % {'y': height, 'w': width - 32, 'text': TEXT, 'shown': RESUMABLE}


def card(focused, control_id=GRID_ID):
    """A grid's poster card, with the title and its year under it."""
    lit = 'Control.HasFocus(%d)' % control_id
    zoom = focus_zoom(lit, 20) if focused else ''
    title = '''
                <control type="label">
                    <left>6</left><top>%(ty)d</top><width>%(w)d</width><height>44</height>
                    <font>silo_card_title</font>
                    <textcolor>%(colour)s</textcolor>
                    <label>$VAR[SiloBrowseCardTitle]</label>%(scroll)s
                </control>''' % {'ty': POSTER_H + 18, 'w': POSTER_W, 'colour': TEXT if focused else TITLE_DIM,
                                  'scroll': '\n                    <scroll>true</scroll>' if focused else ''}
    return '''
                <control type="group">%(zoom)s
                <control type="image">
                    <left>6</left><top>6</top><width>%(pw)d</width><height>%(ph)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="silo/card_poster_mask.png" fallback="silo/card_empty.png">$VAR[SiloLibraryPoster]</texture>
                </control>
                <!-- The rating is in Silo's poster art itself (top left). -->
                <!-- Watched: Silo's frosted disc with a white tick, top right. -->%(sheen)s%(resume)s%(watched)s%(box)s%(title)s
                <control type="label">
                    <left>6</left><top>%(yy)d</top><width>%(w)d</width><height>34</height>
                    <font>silo_detail</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$VAR[SiloBrowseCardSub]</label>
                </control>
                </control>''' % {'pw': POSTER_W, 'ph': POSTER_H, 'zoom': zoom, 'title': title,
                                 'sheen': focus_sheen(POSTER_W, POSTER_H, 'silo/card_poster_mask.png', 'silo/card_poster_rim.png',
                                                      lit, 16) if focused else '',
                                 # A box set's card shows no one film's watched state.
                                 'watched': watched_mark(POSTER_W, POSTER_H, 'silo/card_poster_mask.png',
                                                         '!%s + [Integer.IsGreater(ListItem.PlayCount,0) | '
                                                         '[Integer.IsGreater(ListItem.Property(TotalEpisodes),0) + '
                                                         'Integer.IsEqual(ListItem.Property(UnWatchedEpisodes),0)]]' % BOX_SET,
                                                         lit if focused else '', 16, left=True),
                                 'resume': resume_bar(POSTER_H, POSTER_W),
                                 'yy': POSTER_H + 58, 'w': POSTER_W, 'dim': TEXT if focused else SUB_DIM,
                                 'box': box_set_marks(POSTER_W, POSTER_H, tag='![%s]' % is_list('boxsets'))}


def view_card(focused, control_id, named):
    """A poster in the wall, whose line at the foot names the focused one, or
    in the hero view (named), with its name under it."""
    lit = 'Control.HasFocus(%d)' % control_id
    width, height = VIEW_POSTER_W, VIEW_POSTER_H
    name = '''
                <control type="label">
                    <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>44</height>
                    <font>silo_card_title</font>
                    <textcolor>%(colour)s</textcolor>
                    <label>$VAR[SiloBrowseCardTitle]</label>%(scroll)s
                </control>''' % {'x': CARD_X, 'y': CARD_Y + height + 18, 'w': VIEW_COLS['hero'][1] - 14, 'colour': TEXT if focused else TITLE_DIM,
                                  'scroll': '\n                    <scroll>true</scroll>' if focused else ''}
    return '''
                <control type="group">
                <left>%(x)d</left><top>%(y)d</top><width>%(gw)d</width><height>%(gh)d</height>%(zoom)s
                <control type="image">
                    <left>6</left><top>6</top><width>%(w)d</width><height>%(h)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="silo/card_poster_mask.png" fallback="silo/card_empty.png">$VAR[SiloLibraryPoster]</texture>
                </control>%(sheen)s%(resume)s%(watched)s%(box)s
                </control>%(name)s''' % {'x': CARD_X - 6, 'y': CARD_Y - 6, 'gw': width + 12, 'gh': height + 12, 'name': name if named else '',
                                 'resume': resume_bar(height, width), 'box': box_set_marks(width, height), 'w': width, 'h': height, 'zoom': focus_zoom(lit, 20) if focused else '',
                                 'sheen': focus_sheen(width, height, 'silo/card_poster_mask.png', 'silo/card_poster_rim.png',
                                                      lit, 16) if focused else '',
                                 'watched': watched_mark(width, height, 'silo/card_poster_mask.png',
                                                         '!%s + [Integer.IsGreater(ListItem.PlayCount,0) | '
                                                         '[Integer.IsGreater(ListItem.Property(TotalEpisodes),0) + '
                                                         'Integer.IsEqual(ListItem.Property(UnWatchedEpisodes),0)]]' % BOX_SET,
                                                         lit if focused else '', 16, left=True)}


def letter_column(control_id, lists, clicks, shown, top, start, moved=''):
    """Silo's A-Z column, shared by every screen that has one, over the right edge of its titles: nothing at rest;
    the letters while it has focus (Right from the titles); and, while the titles go by fast (a held key), all of
    the alphabet, small, with the place they're at, which stays a moment after (Infuse's). lists: the ids of the
    lists it's for (the one showing is the one it follows); clicks: [(condition, action)] for a letter
    chosen ($INFO[ListItem.Label]); shown: when the screen has it; start: the
    variable (letter_variable) lists' onright opens it with (to_letters);
    moved: an animation for where the column is higher.

    The small letters and the large are a list each, not one that changes its layout:
    Kodi could keep the large ones' layout for its items after the page closed on
    them, and draw them over the small when it opened again."""
    current = '[%s]' % ' | '.join('[Control.IsVisible(%d) + String.IsEqual(ListItem.Label,Container(%d).ListItem.SortLetter)]'
                                  % (i, i) for i in lists)
    lit = 'Control.HasFocus(%d)' % control_id
    fast = ' | '.join('Container(%d).Scrolling' % i for i in lists)
    small = '''
                    <control type="image">
                        <left>%(x)d</left><width>%(h)d</width><height>%(h)d</height>
                        <texture colordiffuse="%(text)s">silo/avatar_mask.png</texture>
                        <visible>%(current)s</visible>
                    </control>''' % {'x': (AZ_W - SMALL_H) // 2, 'h': SMALL_H, 'text': TEXT, 'current': current} + ''.join('''
                    <control type="label">
                        <width>%d</width><height>%d</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_badge</font>
                        <textcolor>%s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                        <visible>%s</visible>
                    </control>''' % (AZ_W, SMALL_H, colour, visible) for colour, visible in (('FF000000', current), (TEXT_DIM, '!' + current)))
    def letter(colour, visible):
        return '''
                    <control type="label">
                        <width>%(w)d</width><height>%(h)d</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_tab</font>
                        <textcolor>%(c)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>%(v)s
                    </control>''' % {'w': AZ_W, 'h': LETTER_H, 'c': colour,
                                     'v': '\n                        <visible>%s</visible>' % visible if visible else ''}
    square = '''
                    <control type="image">
                        <left>12</left><top>6</top><width>%(w)d</width><height>%(h)d</height>
                        <texture border="20" colordiffuse="%(c)s">silo/card_landscape_mask.png</texture>%(v)s
                    </control>'''
    resting = (square % {'w': AZ_W - 24, 'h': LETTER_H - 12, 'c': '33FFFFFF', 'v': '\n                        <visible>%s</visible>' % current}
               + letter(TEXT, current) + letter(TEXT_DIM, '!' + current))
    focused = (square % {'w': AZ_W - 24, 'h': LETTER_H - 12, 'c': TEXT, 'v': ''} + letter('FF000000', ''))
    items = '<content>%s\n                </content>' % ''.join(
        '\n                    <item><label>%s</label></item>' % name for name in LETTERS)
    # The page's colour behind them, for the titles or the picture they're over.
    shade = '''        <control type="group">
            <visible>%(shown)s</visible>
            <control type="image">
                <left>1500</left><top>0</top><width>420</width><height>1080</height>
                <texture flipx="true" colordiffuse="%(colour)s">silo/scrim_side.png</texture>
                <visible>%(lit)s | %(fast)s</visible>
                %(linger)s
            </control>
        </control>
''' % {'shown': shown, 'lit': lit, 'fast': fast, 'colour': 'F2' + BACKGROUND[2:], 'linger': LINGER}
    return shade + '''        <control type="group">
            <visible>%(shown)s</visible>%(moved)s
            <left>%(x)d</left><top>%(top)d</top>
            <width>%(w)d</width><height>%(h)d</height>
            <control type="group">
            <visible>!%(lit)s</visible>
            <control type="list">
                <visible>%(fast)s</visible>
                %(linger)s
                <width>%(w)d</width><height>%(h)d</height>
                <orientation>vertical</orientation>
                <itemlayout width="%(w)d" height="%(sh)d">%(small)s
                </itemlayout>
                <focusedlayout width="%(w)d" height="%(sh)d">%(small)s
                </focusedlayout>
                %(items)s
            </control>
            </control>
            <control type="list" id="%(id)d">
                <visible allowhiddenfocus="true">%(lit)s</visible>
                <width>%(w)d</width><height>%(h)d</height>
                <orientation>vertical</orientation>
%(back)s
                <onright>noop</onright>
%(clicks)s
                <scrolltime tween="cubic" easing="out">200</scrolltime>
                <itemlayout width="%(w)d" height="%(lh)d">%(resting)s
                </itemlayout>
                <focusedlayout width="%(w)d" height="%(lh)d">%(focused)s
                </focusedlayout>
                %(items)s
            </control>
        </control>
''' % {'shown': shown, 'moved': moved, 'x': 1920 - SAFE_X - AZ_W, 'top': top, 'w': AZ_W, 'h': 1080 - top, 'id': control_id,
       'lit': lit, 'fast': fast, 'linger': LINGER, 'sh': SMALL_H, 'lh': LETTER_H, 'small': small, 'resting': resting, 'focused': focused, 'items': items,
       'back': '\n'.join('                <onleft condition="Control.IsVisible(%d)">%d</onleft>' % (i, i) for i in lists),
       'clicks': '\n'.join('                <onclick condition="%s">%s</onclick>' % c for c in clicks)}


def to_letters(control_id, variable):
    """The move into a letter column: on the selected title's letter."""
    return 'SetFocus(%d,$VAR[%s],absolute)' % (control_id, variable)


def letter_variable(name, lists):
    """The place in LETTERS of the selected title's letter, in whichever of lists shows."""
    return '    <variable name="%s">\n%s        <value>0</value>\n    </variable>\n' % (name, ''.join(
        '        <value condition="%s">%d</value>\n' % (' | '.join(
            '[Control.IsVisible(%d) + String.IsEqual(Container(%d).ListItem.SortLetter,%s)]' % (i, i, letter)
            for i in lists), place) for place, letter in enumerate(LETTERS) if place))


# The lists in title order here: Browse's (a genre's titles too) in its three
# views, a collection's titles and the box sets.
LETTER_AT = 'SiloBrowseLetterAt'
JUMP = 'Window(Home).Property(silo.browse.jump)'


FRESH = 'Window(Home).Property(silo.browse.fresh)'


def fresh_start():
    """Opened from a menu, a genre or a collection card (silo.browse.fresh),
    the list starts at its top: Kodi keeps where it was, even for another
    genre's titles. Back from a title or a video keeps the place."""
    lists = [('!%s + %s' % (IS_PERSONAL, view_is(v)), control) for _, v, control in VIEWS] + [
        (is_list(key), control) for key, control in [('collections', FANS_ID), ('collection', COLLECTION_ID), ('genres', GENRES_ID)]
        + [(key, control) for key, (_, control) in PERSONAL.items()]]
    return ''.join('    <onload condition="!String.IsEmpty(%s) + %s">SetFocus(%d,0,absolute)</onload>\n' % (FRESH, c, i)
                   for c, i in lists)


def library_letters():
    """Browse's A-Z column. Sorted otherwise, a letter sorts by title first
    and jumps once that's in (the silo_sort_top timer)."""
    views = [control for _, _, control in VIEWS]
    lists = views + [COLLECTION_ID, PERSONAL['boxsets'][1]]
    jump = 'NotifyAll(silokodi,jump.%d.$INFO[ListItem.Label])'
    clicks = [('Control.IsVisible(%d) + String.IsEqual(%s,%s)' % (i, SORT_BY, KODI_SORT['title']), jump % i) for i in views]
    clicks += [('Control.IsVisible(%d)' % i, jump % i) for i in lists if i not in views]
    other = '[%s] + !String.IsEqual(%s,%s)' % (' | '.join('Control.IsVisible(%d)' % i for i in views), SORT_BY, KODI_SORT['title'])
    for kind in KINDS:
        this = '%s + String.IsEqual(%s,%s)' % (other, TYPE, kind)
        clicks += [(this, 'Skin.SetString(silo.sort.%s,title)' % kind), (this, 'Skin.Reset(silo.sort.%s.desc)' % kind)]
    clicks += [(other, action) for action in (
        'ClearProperty(silo.browse.recent,home)',
        'SetProperty(silo.browse.jump,$INFO[ListItem.Label],home)', 'SetProperty(silo.browse.order,ascending,home)',
        'SetProperty(silo.browse.sort,%s,home)' % KODI_SORT['title'], 'SetProperty(silo.browse.resort,1,home)')]
    clicks += [('Control.IsVisible(%d) + !String.IsEqual(%s,%s)' % (i, SORT_BY, KODI_SORT['title']), 'SetFocus(%d)' % i) for i in views]
    shown = ' | '.join('[Control.IsVisible(%d) + Integer.IsGreater(Container(%d).NumItems,0)%s]' % (
        i, i, ' + ' + COLLECTION_IN if i == COLLECTION_ID else '') for i in lists)
    return '        <!-- Silo\'s A-Z: a letter jumps to its first title. -->\n' + letter_column(
        AZ_ID, lists, clicks, shown, GRID_TOP, LETTER_AT,
        # Beside Browse's views, which start higher than the other lists.
        '\n            <animation effect="slide" end="0,%d" time="0" condition="!%s">Conditional</animation>' % (VIEWS_TOP - GRID_TOP, IS_PERSONAL))


def panel(control_id, content, right, visible, up='noop', view=None, left='<onleft>noop</onleft>'):
    """A poster grid, or Browse's wall ('grid') or its hero view's posters
    ('hero') as view: content is its <content> element."""
    place = {'gx': GRID_X, 'gy': GRID_TOP, 'gw': COLS * ITEM_W, 'gh': 1080 - GRID_TOP, 'iw': ITEM_W, 'ih': ITEM_H}
    cards = {'card': card(False), 'card_focused': card(True, control_id)}
    if view:
        hero = view == 'hero'
        item_h, top = (HERO_ITEM_H, HERO_POSTERS_TOP - CARD_Y) if hero else (WALL_ITEM_H, VIEWS_TOP - CARD_Y)
        cols, item_w = VIEW_COLS[view]
        place = {'gx': SAFE_X - CARD_X, 'gy': top, 'gw': cols * item_w, 'gh': 1080 - top if hero else WALL_ROWS * item_h,
                 'iw': item_w, 'ih': item_h}
        cards = {'card': view_card(False, control_id, hero), 'card_focused': view_card(True, control_id, hero)}
    return '''        <control type="panel" id="%(id)d">
            <left>%(gx)d</left><top>%(gy)d</top>
            <width>%(gw)d</width><height>%(gh)d</height>
            <orientation>vertical</orientation>
            <visible>%(visible)s</visible>
            <onright>%(right)s</onright>
            %(left)s
            <onup>%(up)s</onup>
            <scrolltime tween="cubic" easing="out">280</scrolltime>
            <!-- Details, not Kodi's play or open (KodiConnectForSilo's info page, else Kodi's). -->
            <!-- A box set's card opens the box set (KodiConnectForSilo's page for Kodi's movie set). -->
            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + %(box)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=set&amp;dbid=$INFO[ListItem.SetId])</onclick>
            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + !%(box)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID])</onclick>
            <onclick condition="!System.AddonIsEnabled(plugin.video.kodiconnectforsilo)">Action(Info)</onclick>
            <itemlayout width="%(iw)d" height="%(ih)d">%(card)s
            </itemlayout>
            <focusedlayout width="%(iw)d" height="%(ih)d">%(card_focused)s
            </focusedlayout>
            %(content)s
        </control>
''' % dict(place, box=BOX_SET, id=control_id, visible=visible, right=right, content=content, up=up, left=left, **cards)


def sort_current(value):
    """The list is sorted by value now (SORT_BY: the kind's chosen sort, or Recently Added's)."""
    return 'String.IsEqual(%s,%s)' % (SORT_BY, KODI_SORT.get(value, value))


def sort_controls():
    """Silo's Sort button above the grid and its list, which OK opens (Down
    goes to the titles). Choosing a sort applies it and goes back to the
    grid's top."""
    items = ''
    for label, value, desc, kinds, _ in SORTS:
        clicks = []
        for kind in kinds:
            this = 'String.IsEqual(%s,%s)' % (TYPE, kind)
            same, other = '%s + %s' % (this, sort_current(value)), '%s + !%s' % (this, sort_current(value))
            # The same sort again flips it. Kodi checks every condition of a
            # click before it runs any of its actions, so all of them see the
            # old sort, whatever their order.
            clicks += [(same + ' + ' + DESCENDING, 'Skin.Reset(silo.sort.%s.desc)' % kind),
                       (same + ' + !' + DESCENDING, 'Skin.SetBool(silo.sort.%s.desc)' % kind),
                       (same + ' + ' + DESCENDING, 'SetProperty(silo.browse.order,ascending,home)'),
                       (same + ' + !' + DESCENDING, 'SetProperty(silo.browse.order,descending,home)'),
                       (other, ('Skin.SetBool(silo.sort.%s.desc)' if desc else 'Skin.Reset(silo.sort.%s.desc)') % kind),
                       (other, 'SetProperty(silo.browse.order,%s,home)' % ('descending' if desc else 'ascending')),
                       (other, 'SetProperty(silo.browse.sort,%s,home)' % KODI_SORT.get(value, value)),
                       (this, 'Skin.SetString(silo.sort.%s,%s)' % (kind, value))]
        clicks.append((None, 'ClearProperty(silo.browse.recent,home)'))  # a sort chosen: plain Browse from here
        # Back to the grid's top, and again once the re-sorted list is in
        # (the silo_sort_top timer): Kodi reselects the title that was selected.
        clicks += focus_view('SetFocus(%d,0,absolute)')
        clicks.append((None, 'SetProperty(silo.browse.resort,1,home)'))
        items += '''
                <item>
                    <label>%s</label>
                    <property name="sort">%s</property>%s
                    <visible>%s</visible>
                </item>''' % (label, KODI_SORT.get(value, value), ''.join(
            '\n                    <onclick%s>%s</onclick>' % (' condition="%s"' % c if c else '', a) for c, a in clicks),
            ' | '.join('String.IsEqual(%s,%s)' % (TYPE, kind) for kind in kinds))
    def row(focused):
        # The chosen sort's row has Silo's tick, and its direction (a word and
        # an arrow) on the right. A condition compares with another info label as it is.
        chosen = 'String.IsEqual(ListItem.Property(sort),%s)' % SORT_BY
        # The focused row is black on the white pill only while the list has
        # focus: with the Sort button focused it is drawn as the others.
        lit = 'Control.HasFocus(%d)' % SORT_LIST_ID
        def parts(colour, dim, visible):
            both = lambda c: '<visible>%s</visible>' % ' + '.join(x for x in (c, visible) if x)
            return '''
                    <control type="image">
                        <left>22</left><top>%(iy)d</top><width>26</width><height>26</height>
                        <texture colordiffuse="%(colour)s">silo/check.png</texture>
                        %(v_chosen)s
                    </control>
                    <control type="label">
                        <left>62</left><width>%(lw)d</width><height>%(row)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(colour)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                        %(v)s
                    </control>
                    <control type="label">
                        <right>56</right><width>140</width><height>%(row)d</height>
                        <align>right</align><aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(dim)s</textcolor>
                        <label>$VAR[SiloSortDirection]</label>
                        %(v_chosen)s
                    </control>
                    <control type="image">
                        <right>22</right><top>%(ay)d</top><width>22</width><height>22</height>
                        <texture colordiffuse="%(colour)s">$VAR[SiloSortArrowIcon]</texture>
                        %(v_chosen)s
                    </control>''' % {'iy': (SORT_ROW - 26) // 2, 'ay': (SORT_ROW - 22) // 2, 'lw': SORT_W - 260,
                                     'row': SORT_ROW, 'colour': colour, 'dim': dim, 'v': both(''),
                                     'v_chosen': both(chosen)}
        if not focused:
            return parts(TEXT, HINT_DIM, '')
        return '''
                    <control type="image">
                        <left>4</left><top>4</top><width>%(w)d</width><height>%(h)d</height>
                        <texture border="%(r)d" colordiffuse="%(text)s">silo/pill_%(r)d.png</texture>
                        <visible>%(lit)s</visible>
                    </control>''' % {'w': SORT_W - 40, 'h': SORT_ROW - 8, 'r': (SORT_ROW - 8) // 2, 'text': TEXT, 'lit': lit} \
            + parts('FF000000', '8C000000', lit) + parts(TEXT, HINT_DIM, '!' + lit)
    # OK opens the list on the current sort (its place among the sorts the
    # kind offers).
    open_list = ''
    for kind in ('movies', 'tvshows'):
        offered = [value for _, value, _, kinds, _ in SORTS if kind in kinds]
        for index, value in enumerate(offered):
            condition = 'String.IsEqual(%s,%s) + %s' % (TYPE, kind, sort_current(value))
            open_list += '            <onclick condition="%s">SetFocus(%d,%d,absolute)</onclick>\n' % (condition, SORT_LIST_ID, index)
    open_list += down_to_titles()
    # The card fits the kind's sorts (Series has fewer than Movies).
    frames = ''.join('''
            <control type="image">
                <width>%(w)d</width><height>%(h)d</height>
                <texture border="24" colordiffuse="F21C1F24">silo/card_landscape_mask.png</texture>
                <visible>String.IsEqual(%(type)s,%(kind)s)</visible>
            </control>''' % {'w': SORT_W, 'type': TYPE, 'kind': kind,
                            'h': SORT_HEAD + 16 + SORT_ROW * len([1 for *_, kinds, _ in SORTS if kind in kinds])}
                     for kind in KINDS)
    # Silo's Sort button, "Sort · Title" and the direction, dimmed: as wide as
    # its words, ending where Shuffle begins.
    right = PILLS_RIGHT - VIEW_PILL_W - SHOW_PILL_W - SHUFFLE_W - 3 * PILL_GAP
    return '''        <!-- PILLS -->
        <!-- Silo's Sort: a pill above the titles, its list below it. -->
        <control type="grouplist">
            <left>%(px)d</left><top>%(top)d</top><width>520</width><height>56</height>
            <orientation>horizontal</orientation>
            <align>right</align>
            <!-- Here, not on the button: Kodi takes a group list's sideways moves from the list. -->
            <onleft>noop</onleft>
            <onright condition="Control.IsVisible(%(shuffle)d)">%(shuffle)d</onright>
            <onright condition="!Control.IsVisible(%(shuffle)d)">%(unwatched)d</onright>
            <visible>!%(personal)s</visible>
        <control type="button" id="%(pill)d">
            <width>auto</width><height>56</height>
            <label>Sort · $VAR[SiloSortLabel]$VAR[SiloSortPillDirection]</label>
            <font>silo_meta</font>
            <textoffsetx>28</textoffsetx>
            <aligny>center</aligny>
            <textcolor>%(text)s</textcolor>
            <focusedcolor>FF000000</focusedcolor>
            <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
            <texturenofocus border="28" colordiffuse="26FFFFFF">silo/pill_28.png</texturenofocus>
            <visible>!%(personal)s</visible>
%(open_list)s            <onup>noop</onup>
        </control>
        </control>
        <!-- END PILLS -->
        <!-- DROPDOWN -->
        <control type="group">
            <left>%(x)d</left><top>%(ly)d</top>
            <visible>Control.HasFocus(%(pill)d) | Control.HasFocus(%(list)d)</visible>
            <!-- There, but not drawn, while the pill has focus: Kodi can't focus a hidden list. -->
            <animation effect="fade" start="100" end="0" time="140" condition="!Control.HasFocus(%(list)d)">Conditional</animation>%(frames)s
            <control type="label">
                <left>28</left><top>16</top><width>%(lw)d</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_badge</font>
                <textcolor>%(hint)s</textcolor>
                <label>SORT BY</label>
            </control>
            <control type="list" id="%(list)d">
                <left>16</left><top>%(head)d</top><width>%(lw)d</width><height>%(lh)d</height>
                <orientation>vertical</orientation>
                <onup>%(pill)d</onup><onback>%(pill)d</onback>
                <onleft>noop</onleft><onright>noop</onright><ondown>noop</ondown>
                <itemlayout width="%(lw)d" height="%(row)d">%(normal)s
                </itemlayout>
                <focusedlayout width="%(lw)d" height="%(row)d">%(focused)s
                </focusedlayout>
                <content>%(items)s
                </content>
            </control>
        </control>
        <!-- END DROPDOWN -->
''' % {'hint': HINT_DIM, 'shuffle': SHUFFLE_ID, 'pill': SORT_ID, 'list': SORT_LIST_ID, 'x': right - SORT_W, 'px': right - 520, 'top': SORT_TOP, 'text': TEXT,
       'personal': IS_PERSONAL, 'ly': SORT_TOP + 68, 'frames': frames, 'head': SORT_HEAD,
       'lw': SORT_W - 32, 'lh': len(SORTS) * SORT_ROW, 'row': SORT_ROW, 'normal': row(False), 'focused': row(True),
       'items': items, 'open_list': open_list, 'unwatched': UNWATCHED_ID}


def box_set_line(item):
    """A box set's facts, as Silo's box set page: "Box set · 8 movies · 2001 – 2011" (KodiConnectForSilo's set art)."""
    return 'Box set$INFO[%(i)s.Art(set.silocount),  ·  ,]$INFO[%(i)s.Art(set.siloyears),  ·  ,]' % {'i': item}


# A title's facts as the hero's: year, runtime (a film), genre (KodiConnectForSilo's
# first, kept in the library as silogenre), and its age rating.
def facts(item):
    return ('$INFO[%(i)s.Mpaa,,  ·  ]$INFO[%(i)s.Year]$INFO[%(i)s.Duration(mins),  ·  , min]'
            '$INFO[%(i)s.Art(silogenre),  ·  ,]' % {'i': item})


# Each view's focused title: its container's, whether that's a box set, and its quality badges' variables
# (SiloLibraryBadge<view>1-3).
FOCUSED = {view: 'Container(%d).ListItem' % control for _, view, control in VIEWS}
FOCUSED_SET = {view: BOX_SET.replace('ListItem.', item + '.') for view, item in FOCUSED.items()}
BADGES = 'SiloLibraryBadge%s'


def view_shown(view):
    return '!%s + %s' % (IS_PERSONAL, view_is(view))


def text_line(label, left, top, width, height=40, font='silo_meta', colour=TEXT_DIM, visible=None):
    return """
            <control type="label">
                <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                <aligny>center</aligny>
                <font>%s</font>
                <textcolor>%s</textcolor>
                <label>%s</label>%s
            </control>""" % (left, top, width, height, font, colour, label,
                              '\n                <visible>%s</visible>' % visible if visible else '')


def view_badges(view, gap_first=False, indent=' ' * 16):
    """The focused title's quality badges for a horizontal grouplist (4K, DOLBY VISION, ATMOS), outlined as the
    hero's on Home. gap_first: something comes before them in it."""
    return ''.join(outlined_badge('$VAR[%s%d]' % (BADGES % view, n), '!String.IsEmpty(%s.Art(silobadge%d))' % (FOCUSED[view], n),
                                  indent=indent).replace('<width>auto</width>', '%s<top>2</top><width>auto</width>' % (
                                      '<left>12</left>' if n > 1 or gap_first else ''), 1) for n in (1, 2, 3))


def view_line(left, top, width, content, visible):
    """A line of the focused title's facts, marks or badges: each control beside the last (its left is the gap)."""
    return """
            <control type="grouplist">
                <left>%d</left><top>%d</top><width>%d</width><height>40</height>
                <orientation>horizontal</orientation>
                <usecontrolcoords>true</usecontrolcoords>
                <visible>%s</visible>%s
            </control>""" % (left, top, width, visible, content)


def facts_label(item, left=0):
    return """
                <control type="label">
                    <left>%d</left><width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%s</textcolor>
                    <label>%s   </label>
                </control>""" % (left, TEXT_DIM, facts(item))


def view_art(view, picture, mask):
    """A view's artwork, as Home's (build_home.hero_art): at full strength from the top right corner, held while the
    titles scroll, then a slow drift. 16:9 like the picture, so that Kodi draws it whole."""
    return """
            <control type="image">
                <left>%d</left><top>0</top><width>%d</width><height>%d</height>
                <aspectratio>stretch</aspectratio>
                <fadetime>240</fadetime>
                <texture background="true" diffuse="silo/%s">$VAR[%s]</texture>
%s%s            </control>""" % (1920 - ART_W, ART_W, ART_H, mask, picture, held(16, view_is(view)),
                                 drift(16, 'Container(%d).CurrentItem' % dict((v, c) for _, v, c in VIEWS)[view]))


def view_backdrops():
    """The hero and list views' artwork, behind the header (arrange), whose line stays readable over it (Home's shade)."""
    return """        <!-- HERO BACKDROP -->
        <control type="group">
            <visible>!%s + [%s | %s]</visible>%s%s%s
        </control>
        <!-- END HERO BACKDROP -->
""" % (IS_PERSONAL, view_is('hero'), view_is('list'), view_art('hero', 'SiloBrowseHeroFanart', 'home_open_mask.png'),
       view_art('list', 'SiloBrowseListFanart', 'browse_list_mask.png'), bar_shade().replace('\n', '\n    '))


def wall_details():
    """The wall's focused title along the foot: its name, facts, ratings and badges."""
    item, box = FOCUSED['grid'], FOCUSED_SET['grid']
    def name(label):
        return """
                <control type="label">
                    <width max="600">auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_tab</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>
                    <scroll>true</scroll>
                </control>""" % (TEXT, label)
    width = 1920 - 2 * SAFE_X
    return """        <!-- The wall's line: the focused title (or box set). -->
        <control type="group">
            <visible>%s</visible>%s%s
        </control>
""" % (view_shown('grid'),
       view_line(SAFE_X, WALL_LINE_TOP, width, name('$INFO[%s.Label]' % item) + facts_label(item, 24)
                 + rating_marks(item, ' ' * 16) + view_badges('grid', True), '!' + box),
       view_line(SAFE_X, WALL_LINE_TOP, width, name('$INFO[%s.Set]' % item) + facts_label(item, 24).replace(
           facts(item) + '   ', box_set_line(item)), box))


def hero_details():
    """The hero view's focused title at Home's places, as its Movies page: logo, facts, cast and badges, and no plot
    (its page has it). The logo is a little lower, for the header."""
    item, box = FOCUSED['hero'], FOCUSED_SET['hero']
    foot, up = LOGO_FOOT + LOGO_MORE, PLOT_ROOM - LOGO_MORE
    name = {'width': 1100, 'line': 98, 'font': 'silo_title'}
    return """        <!-- The hero view: the focused title over a row of posters. -->
        <control type="group">
            <visible>%s</visible>%s%s%s%s%s%s
        </control>
""" % (view_shown('hero'), title_art(item, SAFE_X, foot - 230, OPEN_LOGO_W, 230, box, name=name),
       title_name('$INFO[%s.Set]' % item, SAFE_X, foot, shown=box, **name),
       text_line(box_set_line(item), SAFE_X, foot + 16, 1100, visible=box),
       view_line(SAFE_X, foot + 16, 1300, facts_label(item) + rating_marks(item, ' ' * 16), '!' + box),
       text_line('$INFO[%s.Art(silocast)]' % item, SAFE_X, 504 - up, 1000, 34, 'silo_detail', CAST, '!' + box),
       view_line(SAFE_X, BADGES_TOP - up - 2, 1000, view_badges('hero'), '!' + box))


def list_details():
    """The list view's focused title, right of the titles and over its artwork: logo, facts, ratings and badges, cast
    and all of its plot. A box set: its name, facts and overview."""
    item, box = FOCUSED['list'], FOCUSED_SET['list']
    x, w, foot = DETAILS_X, DETAILS_W, 588
    def words(label, top, colour, visible):
        return """
            <control type="textbox">
                <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                <font>silo_detail</font>
                <textcolor>%s</textcolor>
                <label>%s</label>
                <!-- The few longer ones scroll, once there's been time to read the start. -->
                <autoscroll delay="8000" time="3000" repeat="8000">true</autoscroll>
                <visible>%s</visible>
            </control>""" % (x, top, w, VIEWS_TOP + LIST_ROWS * LIST_ROW - top, colour, label, visible)
    return """        <!-- The list view's details: the focused title's (or box set's). -->
        <control type="group">
            <visible>%s</visible>%s%s%s%s%s%s%s%s
        </control>
""" % (view_shown('list'), title_art(item, x, foot - 170, 640, 170, box, name={'width': w}),
       title_name('$INFO[%s.Set]' % item, x, foot, w, box),
       text_line(facts(item), x, foot + 16, w, visible='!' + box), text_line(box_set_line(item), x, foot + 16, w, visible=box),
       view_line(x, foot + 62, w, rating_marks(item, ' ' * 16) + view_badges('list', True), '!' + box),
       text_line('$INFO[%s.Art(silocast)]' % item, x, foot + 118, w, 34, 'silo_detail', CAST, '!' + box),
       words('$INFO[%s.Plot]' % item, foot + 166, PLOT, '!' + box),
       words('$INFO[%s.Art(set.silooverview)]' % item, foot + 74, PLOT, box))


def view_controls():
    """The View pill (the last on the header's line), its list, the Show and
    Shuffle pills left of it, and the views' artwork and details."""
    pick = ''
    for label, view, control in VIEWS:
        clicks = [(c, a) for c, a in [(None, 'ClearProperty(silo.browse.vpath.%s,home)' % v) for _, v, _ in VIEWS if v != view]]
        clicks.append((None, 'SetProperty(silo.browse.vpath.%s,$INFO[%s],home)' % (view, PATH)))
        for kind in KINDS:
            this = 'String.IsEqual(%s,%s)' % (TYPE, kind)
            clicks.append((this, 'Skin.Reset(silo.view.%s)' % kind if view == 'grid' else 'Skin.SetString(silo.view.%s,%s)' % (kind, view)))
        # Focus once its titles are in (silo_browse_view_focus).
        clicks.append((None, 'SetProperty(silo.browse.focusview,1,home)'))
        pick += """
                <item>
                    <label>%s</label>
                    <property name="view">%s</property>%s
                </item>""" % (label, view, ''.join('\n                    <onclick%s>%s</onclick>' % (
                    ' condition="%s"' % c if c else '', a) for c, a in clicks))
    chosen = '[%s]' % ' | '.join('[String.IsEqual(ListItem.Property(view),%s) + %s]' % (v, view_is(v)) for _, v, _ in VIEWS)
    lit = 'Control.HasFocus(%d)' % VIEW_LIST_ID
    def row(focused):
        def parts(colour, visible):
            v = ' + '.join(x for x in (visible,) if x)
            return """
                    <control type="image">
                        <left>22</left><top>%(iy)d</top><width>26</width><height>26</height>
                        <texture colordiffuse="%(c)s">silo/check.png</texture>
                        <visible>%(chosen)s%(v2)s</visible>
                    </control>
                    <control type="label">
                        <left>62</left><width>200</width><height>%(row)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(c)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>%(v1)s
                    </control>""" % {'iy': (SORT_ROW - 26) // 2, 'c': colour, 'chosen': chosen, 'row': SORT_ROW,
                                     'v2': ' + ' + v if v else '', 'v1': '\n                        <visible>%s</visible>' % v if v else ''}
        if not focused:
            return parts(TEXT, '')
        return """
                    <control type="image">
                        <left>4</left><top>4</top><width>%(w)d</width><height>%(h)d</height>
                        <texture border="28" colordiffuse="%(text)s">silo/pill_28.png</texture>
                        <visible>%(lit)s</visible>
                    </control>""" % {'w': VIEW_W - 40, 'h': SORT_ROW - 8, 'text': TEXT, 'lit': lit} \
            + parts('FF000000', lit) + parts(TEXT, '!' + lit)
    # The pills from the right: View, Show, Shuffle (then Sort, sort_controls).
    view_x = 1920 - PILLS_RIGHT
    show_x = view_x + VIEW_PILL_W + PILL_GAP
    shuffle_x = show_x + SHOW_PILL_W + PILL_GAP
    # OK on the pill opens the list on the current view.
    open_list = ''.join('            <onclick condition="%s">SetFocus(%d,%d,absolute)</onclick>\n' % (view_is(v), VIEW_LIST_ID, n)
                        for n, (_, v, _) in enumerate(VIEWS)) + down_to_titles()
    return """        <!-- PILLS -->
        <!-- Browse's views: a View pill on Sort's line, at its end, and its
             list below it, as Sort's. -->
        <control type="button" id="%(pill)d">
            <right>%(px)d</right><top>%(top)d</top>
            <width>%(pw)d</width><height>56</height>
            <label>View · $VAR[SiloBrowseViewLabel]</label>
            <font>silo_meta</font>
            <align>center</align><aligny>center</aligny>
            <textcolor>%(text)s</textcolor>
            <focusedcolor>FF000000</focusedcolor>
            <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
            <texturenofocus border="28" colordiffuse="26FFFFFF">silo/pill_28.png</texturenofocus>
            <visible>!%(personal)s</visible>
%(open_list)s            <onleft>%(unwatched)d</onleft><onright>noop</onright><onup>noop</onup>
        </control>
        <!-- Unwatched only (Infuse): a toggle left of View; Down goes to the titles. -->
        <control type="button" id="%(unwatched)d">
            <right>%(ux)d</right><top>%(top)d</top>
            <width>%(uw)d</width><height>56</height>
            <label>Show · $VAR[SiloBrowseShowLabel]</label>
            <font>silo_meta</font>
            <align>center</align><aligny>center</aligny>
            <textcolor>%(text)s</textcolor>
            <focusedcolor>FF000000</focusedcolor>
            <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
            <texturenofocus border="28" colordiffuse="26FFFFFF">silo/pill_28.png</texturenofocus>
            <visible>!%(personal)s</visible>
            <onclick>Skin.ToggleSetting(silo.unwatched)</onclick>
%(unwatched_down)s            <onleft condition="Control.IsVisible(%(shuffle)d)">%(shuffle)d</onleft>
            <onleft condition="!Control.IsVisible(%(shuffle)d)">%(sort)d</onleft>
            <onright>%(pill)d</onright><onup>noop</onup>
        </control>
        <!-- Shuffle, as Netflix's "Play something": a random film not yet watched,
             or a random show's next episode. -->
        <control type="button" id="%(shuffle)d">
            <right>%(shx)d</right><top>%(top)d</top>
            <width>%(shw)d</width><height>56</height>
            <label />
            <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
            <texturenofocus border="28" colordiffuse="26FFFFFF">silo/pill_28.png</texturenofocus>
            <visible>%(shuffle_shown)s</visible>
            <onclick condition="String.IsEqual(%(type)s,movies)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=shuffle&amp;scope=movies)</onclick>
            <onclick condition="String.IsEqual(%(type)s,tvshows)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=shuffle&amp;scope=tvshows)</onclick>
%(unwatched_down)s            <onleft>%(sort)d</onleft><onright>%(unwatched)d</onright><onup>noop</onup>
        </control>
        <control type="image">
            <right>%(shxi)d</right><top>%(shiy)d</top><width>28</width><height>28</height>
            <texture colordiffuse="FF000000">silo/icon_shuffle.png</texture>
            <visible>%(shuffle_shown)s + Control.HasFocus(%(shuffle)d)</visible>
        </control>
        <control type="image">
            <right>%(shxi)d</right><top>%(shiy)d</top><width>28</width><height>28</height>
            <texture colordiffuse="%(text)s">silo/icon_shuffle.png</texture>
            <visible>%(shuffle_shown)s + !Control.HasFocus(%(shuffle)d)</visible>
        </control>
        <!-- END PILLS -->
        <!-- DROPDOWN -->
        <control type="group">
            <right>%(px)d</right><top>%(ly)d</top><width>%(vw)d</width>
            <visible>Control.HasFocus(%(pill)d) | Control.HasFocus(%(list)d)</visible>
            <!-- There, but not drawn, while the pill has focus: Kodi can't focus a hidden list. -->
            <animation effect="fade" start="100" end="0" time="140" condition="!Control.HasFocus(%(list)d)">Conditional</animation>
            <control type="image">
                <width>%(vw)d</width><height>%(fh)d</height>
                <texture border="24" colordiffuse="F21C1F24">silo/card_landscape_mask.png</texture>
            </control>
            <control type="label">
                <left>28</left><top>16</top><width>%(lw)d</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_badge</font>
                <textcolor>%(hint)s</textcolor>
                <label>VIEW</label>
            </control>
            <control type="list" id="%(list)d">
                <left>16</left><top>%(head)d</top><width>%(lw)d</width><height>%(lh)d</height>
                <orientation>vertical</orientation>
                <onup>%(pill)d</onup><onback>%(pill)d</onback>
                <onleft>noop</onleft><onright>noop</onright><ondown>noop</ondown>
                <itemlayout width="%(lw)d" height="%(row)d">%(normal)s
                </itemlayout>
                <focusedlayout width="%(lw)d" height="%(row)d">%(focused)s
                </focusedlayout>
                <content>%(items)s
                </content>
            </control>
        </control>
        <!-- END DROPDOWN -->
%(backdrops)s%(details)s        <control type="list" id="%(lv)d">
            <left>%(lx)d</left><top>%(gy)d</top><width>%(lvw)d</width><height>%(gh)d</height>
            <orientation>vertical</orientation>
            <visible>!%(personal)s + %(is_list)s</visible>
            <onup>%(sort)d</onup><onright>%(az)s</onright><onleft>noop</onleft>
            <scrolltime tween="cubic" easing="out">200</scrolltime>
            <!-- A box set's card opens the box set (KodiConnectForSilo's page for Kodi's movie set). -->
            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + %(box)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=set&amp;dbid=$INFO[ListItem.SetId])</onclick>
            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + !%(box)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID])</onclick>
            <onclick condition="!System.AddonIsEnabled(plugin.video.kodiconnectforsilo)">Action(Info)</onclick>
            <itemlayout width="%(lvw)d" height="%(lrow)d">%(lrow_normal)s
            </itemlayout>
            <focusedlayout width="%(lvw)d" height="%(lrow)d">%(lrow_focused)s
            </focusedlayout>
            <content target="videos" sortby="$INFO[%(sort_by)s]" sortorder="$INFO[%(sort_order)s]">$INFO[%(vpath_list)s]$VAR[SiloBrowseFilter_list]</content>
        </control>
""" % {'hint': HINT_DIM, 'box': BOX_SET, 'list': VIEW_LIST_ID, 'pill': VIEW_ID, 'px': view_x, 'pw': VIEW_PILL_W, 'top': SORT_TOP,
       'unwatched': UNWATCHED_ID, 'ux': show_x, 'uw': SHOW_PILL_W,
       'shuffle': SHUFFLE_ID, 'shuffle_shown': SHUFFLE_SHOWN % (TYPE, TYPE, LIST), 'type': TYPE,
       'shw': SHUFFLE_W, 'shx': shuffle_x, 'shxi': shuffle_x + 14, 'shiy': SORT_TOP + 14,
       'unwatched_down': down_to_titles(),
       'ly': SORT_TOP + 68, 'open_list': open_list, 'fh': SORT_HEAD + 16 + SORT_ROW * len(VIEWS), 'head': SORT_HEAD,
       'text': TEXT, 'personal': IS_PERSONAL, 'sort': SORT_ID, 'vw': VIEW_W, 'lw': VIEW_W - 32,
       'lh': SORT_ROW * len(VIEWS), 'row': SORT_ROW, 'normal': row(False), 'focused': row(True), 'items': pick,
       'backdrops': view_backdrops(), 'details': wall_details() + hero_details() + list_details(), 'is_list': view_is('list'),
       'lv': LIST_VIEW_ID, 'lx': SAFE_X - 6, 'gy': VIEWS_TOP, 'lvw': LIST_W, 'gh': LIST_ROWS * LIST_ROW, 'az': to_letters(AZ_ID, LETTER_AT),
       'lrow': LIST_ROW, 'lrow_normal': list_row(False), 'lrow_focused': list_row(True),
       'sort_by': SORT_BY, 'sort_order': SORT_ORDER, 'vpath_list': VPATH % 'list'}


VIEW_W = 300  # the View list's card


def list_row(focused):
    """A row of the list view: the title, its year on the right (a box set:
    its name and film count, as its card); the focused row black on the white
    pill while it has focus."""
    lit = 'Control.HasFocus(%d)' % LIST_VIEW_ID
    def parts(colour, dim, visible):
        v = '\n                    <visible>%s</visible>' % visible if visible else ''
        also = ' + ' + visible if visible else ''
        # The title, shorter where the bar follows it (Kodi can't fit a label's width to another control).
        return ''.join("""
                <control type="label">
                    <left>28</left><width>%d</width><height>%d</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%s</textcolor>
                    <label>$VAR[SiloBrowseCardTitle]</label>
                    <visible>%s</visible>
                </control>""" % (width, LIST_ROW, colour, shown + also)
                       for width, shown in ((LIST_W - 280, RESUMABLE), (LIST_W - 190, '![%s]' % RESUMABLE))) + """
                <control type="label">
                    <right>28</right><width>140</width><height>%(row)d</height>
                    <align>right</align><aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(d)s</textcolor>
                    <label>$VAR[SiloBrowseListYear]</label>%(v)s
                </control>
                <!-- Where it was left, before the year. -->
                <control type="progress">
                    <right>112</right><top>%(bar)d</top><width>100</width><height>6</height>
                    <texturebg colordiffuse="%(back)s">colors/white.png</texturebg>
                    <midtexture colordiffuse="%(c)s">colors/white.png</midtexture>
                    <info>ListItem.PercentPlayed</info>
                    <visible>%(shown)s</visible>
                </control>""" % {'row': LIST_ROW, 'c': colour, 'd': dim, 'v': v, 'bar': (LIST_ROW - 6) // 2,
                                 'back': '33000000' if colour.endswith('000000') else '33FFFFFF',
                                 'shown': RESUMABLE + also}
    if not focused:
        return parts(TITLE_DIM, SUB_DIM, '')
    return """
                <control type="image">
                    <left>4</left><top>4</top><width>%(w)d</width><height>%(h)d</height>
                    <texture border="%(r)d" colordiffuse="%(text)s">silo/pill_%(r)d.png</texture>
                    <visible>%(lit)s</visible>
                </control>""" % {'w': LIST_W - 8, 'h': LIST_ROW - 8, 'r': (LIST_ROW - 8) // 2, 'text': TEXT, 'lit': lit} \
        + parts('FF000000', '8C000000', lit) + parts(TEXT, TEXT_DIM, '!' + lit)


BY_TITLE = ' sortby="%s" sortorder="ascending"' % KODI_SORT['title']


def is_list(key):
    return 'String.IsEqual(%s,%s) + %s' % (TYPE, key, IS_PERSONAL)


# What an empty personal list says: (heading, hint).
EMPTY_NOTES = {'comingsoon': ('Nothing coming up', 'No new episodes of your shows in the next two weeks.'),
               'boxsets': ('No box sets yet', "Silo groups a library's movies into box sets once they're turned on for it.")}
EMPTY_NOTE = ('Nothing here yet', 'Add titles from Silo and they appear here.')


def empty_note(key, list_id):
    """Shown when a personal list has nothing in it."""
    heading, hint = EMPTY_NOTES.get(key, EMPTY_NOTE)
    # The box sets are Kodi's own list; the others KodiConnectForSilo asks Silo for.
    message = empty_message if key == 'boxsets' else empty_or_problem
    return message(SAFE_X, GRID_TOP + 20, 1920 - 2 * SAFE_X, heading, hint,
                         '%s + !Container(%d).IsUpdating + Integer.IsEqual(Container(%d).NumItems,0)'
                         % (is_list(key), list_id, list_id)) + '\n'


def silo_list_empty():
    """Shown when Silo's collections, or one collection's titles, aren't there: none, or no answer."""
    return ''.join(empty_or_problem(SAFE_X, top, 1920 - 2 * SAFE_X, heading, '',
                                    '%s + !Container(%d).IsUpdating + Integer.IsEqual(Container(%d).NumItems,0)'
                                    % (is_list(key), list_id, list_id)) + '\n'
                   for key, list_id, top, heading in (
                       ('collections', FANS_ID, GRID_TOP + 20, 'No collections yet'),
                       # Its titles start under its hero.
                       ('collection', COLLECTION_ID, GRID_TOP + COLLECTION_HERO_DROP + 20, 'Nothing in this collection')))


def browse_empty():
    """Shown when Browse's open view has no titles: Unwatched left none, or
    the library has none yet."""
    empty = ' | '.join('[%s + !Container(%d).IsUpdating + Integer.IsEqual(Container(%d).NumItems,0)]'
                       % (view_is(view), list_id, list_id) for _, view, list_id in VIEWS)
    return empty_message(SAFE_X, GRID_TOP + 20, 1920 - 2 * SAFE_X - AZ_W - 24, '$VAR[SiloBrowseEmpty]',
                         '$VAR[SiloBrowseEmptyHint]', '!%s + [%s]' % (IS_PERSONAL, empty)) + '\n'



# Silo's collections, here rather than in Kodi's library window (where OK
# plays): silo.browse.type collections shows the fan cards (silo.browse.list.collections,
# KodiConnectForSilo's mode=collections); one chosen, or one from Home's Collections
# row, is type collection: its titles by name, OK opening details. A card opens its collection in a window of its
# own (COLLECTION_WINDOW, this window again), so Kodi's Back returns to the
# cards: Back in a window always closes it, whatever a control's onback does.
FANS_ID, COLLECTION_ID = 56, 55
# The library's genres as Silo's chips (silo.browse.type genres, the list in
# silo.browse.list.genres, the kind in silo.browse.genrekind). One chosen opens
# its titles in COLLECTION_WINDOW, as a collection does, with Browse's sorts and
# views (silo.browse.genre its name).
GENRES_ID = 59
GENRE = 'Window(Home).Property(silo.browse.genre)'
COLLECTION_WINDOW = 1193


# One collection's page, as Silo's from 2026-11: its backdrop edge to edge
# behind a "Collection" eyebrow, the name in the hero's type, its size and
# Shuffle as the primary pill. The posters sit under it while their first
# row has focus, and rise to the top (the hero fading) from the second on.
# The backdrop follows the focused poster, as the page's does below the hero.
COLLECTION_SHUFFLE_ID = 77
COLLECTION_HERO_DROP = 300


# Opened after another collection, the grid still has that one's titles until
# its own are in: each carries its collection's address (KodiConnectForSilo).
# They're not drawn, nor opened by OK, meanwhile. Not hidden: Kodi doesn't load
# a hidden list's new path.
COLLECTION_IN = ('String.IsEqual(Container(%d).ListItemAbsolute(0).Property(silo.collection.path),'
                 'Window(Home).Property(silo.browse.list.collection))' % COLLECTION_ID)


def collection_hero(is_one):
    on_top = '[Control.HasFocus(%d) | !Integer.IsGreater(Container(%d).CurrentItem,%d) | !%s]' % (
        COLLECTION_SHUFFLE_ID, COLLECTION_ID, COLS, COLLECTION_IN)
    shown = '%s + %s' % (is_one, on_top)
    backdrop = '''        <!-- HERO BACKDROP -->
        <control type="group">
            <visible>%(shown)s + %(in)s</visible>
            <animation effect="fade" start="0" end="100" time="320">Visible</animation>
            <animation effect="fade" start="100" end="0" time="200">Hidden</animation>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                <aspectratio>scale</aspectratio>
                <fadetime>240</fadetime>
                <!-- The focused poster's (the last focused while Shuffle has focus). -->
                <texture background="true" diffuse="silo/hero_mask.png">$INFO[Container(%(grid)d).ListItem.Art(fanart)]</texture>
                <!-- Held while the grid scrolls; then a slow drift, which comes to rest. -->
%(held)s%(drift)s            </control>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>320</height>
                <texture flipy="true" colordiffuse="CCFFFFFF">silo/scrim_bottom.png</texture>
            </control>
        </control>
        <!-- END HERO BACKDROP -->
''' % {'shown': shown, 'grid': COLLECTION_ID, 'in': COLLECTION_IN, 'held': held(16),
       'drift': drift(16, 'Container(%d).CurrentItem' % COLLECTION_ID)}
    pill = ''
    for lit in (True, False):
        state = ('' if lit else '!') + 'Control.HasFocus(%d)' % COLLECTION_SHUFFLE_ID
        colour = 'FF000000' if lit else TEXT
        pill += '''
                <control type="image">
                    <left>22</left><top>14</top><width>28</width><height>28</height>
                    <texture colordiffuse="%(c)s">silo/icon_shuffle.png</texture>
                    <visible>%(state)s</visible>
                </control>
                <control type="label">
                    <left>62</left><width>120</width><height>56</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(c)s</textcolor>
                    <label>Shuffle</label>
                    <visible>%(state)s</visible>
                </control>''' % {'c': colour, 'state': state}
    text = '''        <!-- One collection's hero: eyebrow, name, size and Shuffle. -->
        <control type="group">
            <visible>%(shown)s</visible>
            <animation effect="fade" start="0" end="100" time="320">Visible</animation>
            <animation effect="fade" start="100" end="0" time="200">Hidden</animation>
            <control type="label">
                <left>%(x)d</left><top>250</top><width>1200</width><height>30</height>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>COLLECTION</label>
            </control>
            <control type="label">
                <left>%(x)d</left><top>278</top><width>1500</width><height>100</height>
                <aligny>center</aligny>
                <font>silo_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window(Home).Property(silo.browse.title)]</label>
            </control>
            <control type="label">
                <left>%(x)d</left><top>382</top><width>1200</width><height>40</height>
                <font>silo_meta</font>
                <textcolor>%(dim)s</textcolor>
                <label>$VAR[SiloCollectionCount]</label>
                <visible>%(in)s</visible>
            </control>
            <control type="group">
                <left>%(x)d</left><top>442</top>
                <visible>System.AddonIsEnabled(plugin.video.kodiconnectforsilo)</visible>
                <control type="button" id="%(id)d">
                    <width>200</width><height>56</height>
                    <label></label>
                    <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
                    <texturenofocus border="28" colordiffuse="33FFFFFF">silo/pill_28.png</texturenofocus>
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=shuffle&amp;scope=collection)</onclick>
                    <ondown>%(grid)d</ondown>
                    <onup>noop</onup><onleft>noop</onleft><onright>noop</onright>
                </control>%(pill)s
            </control>
        </control>
''' % {'shown': shown, 'x': SAFE_X, 'dim': TEXT_DIM, 'text': TEXT, 'grid': COLLECTION_ID,
       'id': COLLECTION_SHUFFLE_ID, 'pill': pill, 'in': COLLECTION_IN}
    slide = ('\n            <!-- Under the hero while on its first row. -->'
             '\n            <animation effect="slide" end="0,%d" time="280" tween="cubic" easing="out" '
             'condition="%s">Conditional</animation>' % (COLLECTION_HERO_DROP, shown))
    return backdrop + text, slide


def collection_controls():
    from build_browse import fan_card, FAN_W, FAN_H, FAN_GAP
    is_fans, is_one = is_list('collections'), is_list('collection')
    grid = panel(COLLECTION_ID, '<content target="videos"%s>$INFO[Window(Home).Property(silo.browse.list.collection)]'
                 '</content>' % BY_TITLE, to_letters(AZ_ID, LETTER_AT), is_one,
                 up=str(COLLECTION_SHUFFLE_ID))
    hero, slide = collection_hero(is_one)
    marker = '<visible>%s</visible>' % is_one
    assert marker in grid
    # Chosen from the Collections page, a collection opens in the other window: this
    # one's grid asked for it too, as it was leaving, and Kodi can crash running the
    # add-on twice at once.
    there = ('\n            <visible>Window.Is(%d) | !String.IsEqual(Window(Home).Property(silo.browse.from),collections)</visible>'
             % COLLECTION_WINDOW)
    slide += ('\n            <animation effect="fade" start="100" end="0" time="0" condition="!%s">Conditional</animation>'
              % COLLECTION_IN)
    grid = hero + grid.replace(marker, marker + there + slide, 1).replace('<onclick condition="', '<onclick condition="%s + ' % COLLECTION_IN)
    # Kodi plays the title when no onclick's condition holds.
    first = '            <onclick condition="'
    grid = grid.replace(first, '            <onclick condition="!%s">noop</onclick>\n' % COLLECTION_IN + first, 1)
    from build_browse import chip, CHIP_W, CHIP_H, CHIP_GAP
    genres = '''        <control type="panel" id="%(id)d">
            <left>%(gx)d</left><top>%(gy)d</top>
            <width>%(gw)d</width><height>%(gh)d</height>
            <orientation>vertical</orientation>
            <visible>%(visible)s</visible>
            <scrolltime tween="cubic" easing="out">240</scrolltime>
            <onclick>SetProperty(silo.browse.from,genres,home)</onclick>
            <onclick>SetProperty(silo.browse.genre,$INFO[ListItem.Label],home)</onclick>
            <onclick>SetProperty(silo.browse.path,$INFO[ListItem.FolderPath],home)</onclick>
            <onclick>ClearProperty(silo.browse.list,home)</onclick>
            <onclick>SetProperty(silo.browse.type,$INFO[Window(Home).Property(silo.browse.genrekind)],home)</onclick>
            <onclick>SetProperty(silo.browse.fresh,1,home)</onclick>
            <onclick>ActivateWindow(%(window)d)</onclick>
            <itemlayout width="%(iw)d" height="%(ih)d">%(chip)s
            </itemlayout>
            <focusedlayout width="%(iw)d" height="%(ih)d">%(chip_focused)s
            </focusedlayout>
            <content target="videos" sortby="label" sortorder="ascending">$INFO[Window(Home).Property(silo.browse.list.genres)]</content>
        </control>
''' % {'id': GENRES_ID, 'gx': GRID_X, 'gy': GRID_TOP, 'gw': 1920 - 2 * SAFE_X, 'gh': 1080 - GRID_TOP,
       'visible': is_list('genres'), 'window': COLLECTION_WINDOW, 'iw': CHIP_W + CHIP_GAP, 'ih': CHIP_H + CHIP_GAP,
       'chip': chip(False, GENRES_ID), 'chip_focused': chip(True, GENRES_ID)}
    return genres + grid + '''        <control type="panel" id="%(fans)d">
            <left>%(gx)d</left><top>%(gy)d</top>
            <width>%(fw)d</width><height>%(gh)d</height>
            <orientation>vertical</orientation>
            <visible>%(is_fans)s</visible>
            <scrolltime tween="cubic" easing="out">280</scrolltime>
            <onclick>SetProperty(silo.browse.from,collections,home)</onclick>
            <onclick>SetProperty(silo.browse.title,$INFO[ListItem.Label],home)</onclick>
            <onclick>SetProperty(silo.browse.list.collection,$INFO[ListItem.FolderPath],home)</onclick>
            <onclick>SetProperty(silo.browse.list,$INFO[ListItem.FolderPath],home)</onclick>
            <onclick>SetProperty(silo.browse.type,collection,home)</onclick>
            <!-- These cards' own list is put by until Back: Kodi loads a window's hidden lists as it opens. -->
            <onclick>SetProperty(silo.browse.back,$INFO[Window(Home).Property(silo.browse.list.collections)],home)</onclick>
            <onclick>ClearProperty(silo.browse.list.collections,home)</onclick>
            <onclick>SetProperty(silo.browse.fresh,1,home)</onclick>
            <onclick>ActivateWindow(%(collection_window)d)</onclick>
            <itemlayout width="%(iw)d" height="%(ih)d">%(fan)s
            </itemlayout>
            <focusedlayout width="%(iw)d" height="%(ih)d">%(fan_focused)s
            </focusedlayout>
            <content target="videos">$INFO[Window(Home).Property(silo.browse.list.collections)]</content>
        </control>
''' % {'gy': GRID_TOP, 'gh': 1080 - GRID_TOP, 'fans': FANS_ID, 'gx': GRID_X,
       'fw': 3 * (FAN_W + FAN_GAP), 'is_fans': is_fans, 'iw': FAN_W + FAN_GAP, 'ih': FAN_H + FAN_GAP,
       'fan': fan_card(False, FANS_ID), 'fan_focused': fan_card(True, FANS_ID),
       'collection_window': COLLECTION_WINDOW}


def arrange(text):
    """The window with the hero's backdrop behind everything, the Sort and View pills above the letters' shade, and
    their lists above everything (Kodi draws controls in order)."""
    backdrops = re.findall(r'        <!-- HERO BACKDROP -->\n(.*?)        <!-- END HERO BACKDROP -->\n', text, re.S)
    dropdowns = re.findall(r'        <!-- DROPDOWN -->\n(.*?)        <!-- END DROPDOWN -->\n', text, re.S)
    text = re.sub(r'        <!-- (HERO BACKDROP|DROPDOWN) -->\n.*?        <!-- END \1 -->\n', '', text, flags=re.S)
    pills = re.findall(r'        <!-- PILLS -->\n(.*?)        <!-- END PILLS -->\n', text, re.S)
    text = re.sub(r'        <!-- PILLS -->\n.*?        <!-- END PILLS -->\n', '', text, flags=re.S)
    frame, start = "        <!-- The page's name and the clock", '        <!-- PANELS -->\n'
    assert len(pills) == 2 and text.count(frame) == 1 and text.count(start) == 1
    text = text.replace(start, ''.join(backdrops), 1).replace(frame, ''.join(pills) + frame, 1)
    spinner = '        <!-- A list from KodiConnectForSilo still loading. -->'
    return text.replace(spinner, ''.join(dropdowns) + spinner, 1)


def build():
    return arrange('''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_library.py: edit that, not this. -->
<window id="%(window)d">
    <!-- Back from a trailer started from an info page (Kodi leaves it playing): stop it, which reopens the page. -->
    <!-- A video left playing behind the menus (Back from the player, a trailer's
         page, or Live TV left from the guide): stopped, as in Silo's apps, since
         these pages cover the screen and there's no way back to it. Kodi saves
         where it stopped; the TV guide keeps Live TV playing in its preview. -->
    <onload condition="Player.HasVideo">PlayerControl(Stop)</onload>
    <defaultcontrol always="true">%(grid)d</defaultcontrol>
%(onload)s
    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <include>SiloPage</include>
        <!-- The focused title's artwork, faint behind the grid. -->
        <control type="image">
            <left>576</left><top>0</top><width>1344</width><height>756</height>
            <aspectratio>stretch</aspectratio>
            <fadetime>240</fadetime>
            <texture background="true" colordiffuse="%(backdrop)s" diffuse="silo/hero_mask.png">$VAR[SiloLibraryFanart]</texture>
%(held)s        </control>
        <!-- PANELS -->
%(panels)s%(letters)s        <!-- The page's name and the clock, over the views' artwork and the letters' shade. -->
        <include content="SiloFrame">
            <param name="title">$VAR[SiloLibraryTitle]</param>
            <param name="sub">$VAR[SiloLibrarySub]</param>
        </include>
        <!-- A list from KodiConnectForSilo still loading. -->%(spinner)s
        <!-- A trailer from an info page: its cover (Includes_SiloFrame.xml). -->
        <include>SiloTrailerCover</include>
    </controls>
</window>
''' % {'backdrop': GRID_BACKDROP, 'held': held(12), 'window': WINDOW_ID, 'grid': GRID_ID, 'background': BACKGROUND, 
       'letters': library_letters(),
       'spinner': spinner(' | '.join('[%s + Container(%d).IsUpdating]' % (condition, list_id) for condition, list_id in
                                     [(is_list('collections'), FANS_ID),
                                      ('%s + !%s' % (is_list('collection'), COLLECTION_IN), COLLECTION_ID)]
                                     + [(is_list(key), list_id) for key, (_, list_id) in PERSONAL.items()]
                                     + [('!%s + %s + Integer.IsEqual(Container(%d).NumItems,0)' % (IS_PERSONAL, view_is(v), c), c) for _, v, c in VIEWS])),
       'onload': fresh_start() + ''.join('    <onload condition="String.IsEqual(%s,%s)">SetProperty(silo.browse.sort,%s,home)</onload>\n'
                         '    <onload condition="String.IsEqual(%s,%s) + !String.IsEmpty(Skin.String(silo.sort.%s)) + '
                         '!String.IsEqual(Skin.String(silo.sort.%s),title)">'
                         'SetProperty(silo.browse.sort,$INFO[Skin.String(silo.sort.%s)],home)</onload>\n'
                         '    <onload condition="String.IsEqual(%s,%s) + Skin.HasSetting(silo.sort.%s.desc)">'
                         'SetProperty(silo.browse.order,descending,home)</onload>\n'
                         '    <onload condition="String.IsEqual(%s,%s) + !Skin.HasSetting(silo.sort.%s.desc)">'
                         'SetProperty(silo.browse.order,ascending,home)</onload>\n'
                         % (TYPE, kind, KODI_SORT['title'], TYPE, kind, kind, kind, kind, TYPE, kind, kind, TYPE, kind, kind)
                         for kind in ('movies', 'tvshows'))
                 # Recently Added's own, over the kind's chosen sort.
                 + '    <onload condition="!String.IsEmpty(%s)">SetProperty(silo.browse.sort,dateadded,home)</onload>\n'
                 '    <onload condition="!String.IsEmpty(%s)">SetProperty(silo.browse.order,descending,home)</onload>\n'
                 % (RECENT, RECENT)
                 + ''.join('    <onload condition="%s">SetFocus(%d)</onload>\n' % (is_list(key), list_id)
                         for key, (_, list_id) in PERSONAL.items())
                 + '    <onload condition="%s">SetFocus(%d)</onload>\n' % (is_list('collections'), FANS_ID)
                 + '    <onload condition="%s">SetFocus(%d)</onload>\n' % (is_list('collection'), COLLECTION_ID)
                 + '    <onload condition="%s">SetFocus(%d)</onload>\n' % (is_list('genres'), GENRES_ID)
                 # The open view loads Browse's path (the others none), and
                 # takes focus once its titles are in (silo_browse_view_focus).
                 + ''.join('    <onload condition="%s">%s</onload>\n' % (c, a) for c, a in show_view())
                 + '    <onload condition="!%s">SetProperty(silo.browse.focusview,1,home)</onload>\n'
                 '    <onload condition="!%s + !String.IsEmpty(%s)">SetProperty(silo.browse.focusview,top,home)</onload>\n'
                 '    <onload>ClearProperty(silo.browse.fresh,home)</onload>\n' % (IS_PERSONAL, IS_PERSONAL, FRESH),
       'panels': panel(GRID_ID, '<content target="videos" sortby="$INFO[%s]" sortorder="$INFO[%s]">'
                       '$INFO[%s]$VAR[SiloBrowseFilter_grid]</content>' % (SORT_BY, SORT_ORDER, VPATH % 'grid'), to_letters(AZ_ID, LETTER_AT),
                       '!%s + %s' % (IS_PERSONAL, view_is('grid')), str(SORT_ID), view='grid')
                 + panel(HERO_ID, '<content target="videos" sortby="$INFO[%s]" sortorder="$INFO[%s]">'
                         '$INFO[%s]$VAR[SiloBrowseFilter_hero]</content>' % (SORT_BY, SORT_ORDER, VPATH % 'hero'), to_letters(AZ_ID, LETTER_AT),
                         '!%s + %s' % (IS_PERSONAL, view_is('hero')), str(SORT_ID), view='hero')
                 + sort_controls() + view_controls()
                 # Each grid has its own path (only the open list's is set: Kodi
                 # loads a grid's path even while it is hidden).
                 + ''.join(panel(list_id, '<content target="videos"%s>$INFO[Window(Home).Property(silo.browse.list.%s)]'
                                 '</content>' % (BY_TITLE if key == 'boxsets' else '', key),
                                 to_letters(AZ_ID, LETTER_AT) if key == 'boxsets' else 'noop', is_list(key))
                           + empty_note(key, list_id) for key, (_, list_id) in PERSONAL.items())
                 + browse_empty() + silo_list_empty() + collection_controls()})


VARIABLES = '''
    <!-- Silo Skyline library (tools/build_library.py) -->
    <variable name="SiloLibraryTitle">
%(personal)s        <value condition="String.IsEqual(%(type)s,collections)">Collections</value>
        <value condition="String.IsEqual(%(type)s,genres)">Genres</value>
        <value condition="!String.IsEmpty(%(genre)s)">$INFO[%(genre)s]</value>
        <value condition="String.IsEqual(%(type)s,collection)">Collections</value>
        <value condition="String.IsEqual(%(type)s,tvshows) + !String.IsEmpty(%(recent)s)">Recently Added Shows</value>
        <value condition="String.IsEqual(%(type)s,tvshows)">Shows</value>
        <value condition="!String.IsEmpty(%(recent)s)">Recently Added Movies</value>
        <value>Movies</value>
    </variable>
    <variable name="SiloLibrarySub">
%(subs)s        <value condition="String.IsEqual(%(type)s,collections) + !String.IsEmpty(%(problem)s) + Integer.IsEqual(Container(%(fans)d).NumItems,0)"></value>
%(collections_sub)s%(genres_sub)s        <value condition="String.IsEqual(%(type)s,collection)"></value>
%(view_subs)s    </variable>
%(collection_count)s    <variable name="SiloSortLabel">
%(label_values)s        <value>Title</value>
    </variable>
    <variable name="SiloSortDirection">
%(direction_values)s        <value>A–Z</value>
    </variable>
    <!-- Not on Recently Added: its own name says so, and takes the pill's room. -->
    <variable name="SiloSortPillDirection">
        <value condition="!String.IsEmpty(%(recent)s)"></value>
        <value condition="Control.HasFocus(%(pill)d)">  [COLOR 8C000000]$VAR[SiloSortDirection][/COLOR]</value>
        <value>  [COLOR %(hint)s]$VAR[SiloSortDirection][/COLOR]</value>
    </variable>
    <variable name="SiloSortArrowIcon">
%(arrow_values)s        <value>silo/arrow_up.png</value>
    </variable>
    <variable name="SiloLibraryFanart">
%(fanarts)s        <value condition="String.IsEqual(%(type)s,genres)"></value>
        <value condition="String.IsEqual(%(type)s,collections)">$INFO[Container(56).ListItem.Art(fanart)]</value>
        <value condition="String.IsEqual(%(type)s,collection) + !%(in)s"></value>
        <value condition="String.IsEqual(%(type)s,collection)">$INFO[Container(55).ListItem.Art(fanart)]</value>
%(view_fanarts)s        <value>$INFO[Container(%(grid)d).ListItem.Art(fanart)]</value>
    </variable>
    <variable name="SiloBrowseViewLabel">
%(view_labels)s        <value>%(first_view)s</value>
    </variable>
    <!-- end Silo Skyline library -->
''' % {'hint': HINT_DIM, 'type': TYPE, 'grid': GRID_ID, 'genre': GENRE, 'in': COLLECTION_IN,
       'recent': RECENT,
       'problem': LIST_PROBLEM, 'fans': FANS_ID,
       'collections_sub': count_values('Container(%d).NumItems' % FANS_ID, 'collection', 'String.IsEqual(%s,collections) + Integer.IsGreater(Container(%d).NumItems,0)' % (TYPE, FANS_ID)) + '        <value condition="String.IsEqual(%s,collections)"></value>\n' % TYPE,
       'genres_sub': count_values('Container(%d).NumItems' % GENRES_ID, 'genre', 'String.IsEqual(%s,genres)' % TYPE),
       'collection_count': count_variable('SiloCollectionCount', 'Container(%d).NumItems' % COLLECTION_ID, 'title'),
       'view_subs': ''.join('        <value condition="%s + Integer.IsEqual(Container(%d).NumItems,0)"></value>\n' % (view_is(v), ctrl) for _, v, ctrl in VIEWS)
       + ''.join(count_values('Container(%d).NumItems' % ctrl, 'title', view_is(v)) for _, v, ctrl in VIEWS[1:])
       + count_values('Container(%d).NumItems' % GRID_ID, 'title'),
       # The hero and list views draw the backdrop themselves.
       'first_view': VIEWS[0][0],
       'view_labels': ''.join('        <value condition="%s">%s</value>\n' % (view_is(v), label)
                              for label, v, _ in VIEWS[1:]),
       'view_fanarts': ''.join('        <value condition="%s"></value>\n' % view_is(v) for _, v, _ in VIEWS[1:]),
       'personal': ''.join('        <value condition="%s">%s</value>\n' % (is_list(key), title)
                           for key, (title, _) in PERSONAL.items()),
       'subs': ''.join(count_values('Container(%d).NumItems' % list_id, 'box set' if key == 'boxsets' else 'title',
                                    '%s + Integer.IsGreater(Container(%d).NumItems,0)' % (is_list(key), list_id))
                       + '        <value condition="%s"></value>\n' % is_list(key)
                       for key, (_, list_id) in PERSONAL.items()),
       'label_values': ''.join('        <value condition="%s">%s</value>\n' % (sort_current(value), label)
                               for label, value, _, _, _ in SORTS if value != 'title'),
       'arrow_values': '        <value condition="%s">silo/arrow_down.png</value>\n' % DESCENDING,
       'direction_values': ''.join('        <value condition="%s + %s%s">%s</value>\n'
                                   % (sort_current(value), '' if down else '!', DESCENDING, words[down])
                                   for _, value, _, _, words in SORTS for down in (0, 1)),
       'pill': SORT_ID,
       'fanarts': ''.join('        <value condition="%s">$INFO[Container(%d).ListItem.Art(fanart)]</value>\n'
                          % (is_list(key), list_id) for key, (_, list_id) in PERSONAL.items())}


def filter_variables():
    """The Show pill's label, and each view's filter for its list path while
    Unwatched is on, and for the films browse (GROUPED: its box sets' other
    films left out): Kodi's filter option, '&' when the path has a query."""
    out = '''    <!-- A grid card's line under its title: its own (Coming Soon's date and
         episode, KodiConnectForSilo's silo.caption), else its year. -->
    <variable name="SiloBrowseCardSub">
        <value condition="%(box)s">$INFO[ListItem.Art(set.siloyears)]</value>
        <value condition="String.IsEqual(ListItem.DBType,set)">$INFO[ListItem.Art(siloyears)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.caption))">$INFO[ListItem.Property(silo.caption)]</value>
        <value>$INFO[ListItem.Year]</value>
    </variable>
    <variable name="SiloBrowseCardTitle">
        <value condition="%(box)s">$INFO[ListItem.Set]</value>
        <value>$INFO[ListItem.Label]</value>
    </variable>
    <variable name="SiloLibraryPoster">
        <value condition="%(box)s + !String.IsEmpty(ListItem.Art(set.poster))">$INFO[ListItem.Art(set.poster)]</value>
        <value>$INFO[ListItem.Art(poster)]</value>
    </variable>
    <variable name="SiloBrowseHeroFanart">
        <value condition="%(hero_box)s + !String.IsEmpty(Container(%(hero_id)d).ListItem.Art(set.fanart))">$INFO[Container(%(hero_id)d).ListItem.Art(set.fanart)]</value>
        <value>$INFO[Container(%(hero_id)d).ListItem.Art(fanart)]</value>
    </variable>
    <!-- The list view's: a box set's row has its film count where a film has its
         year, and its details the set's backdrop, as the hero's. -->
    <variable name="SiloBrowseListYear">
        <value condition="%(box)s">$INFO[ListItem.Art(set.silocount)]</value>
        <value>$INFO[ListItem.Year]</value>
    </variable>
    <variable name="SiloBrowseListFanart">
        <value condition="%(list_box)s + !String.IsEmpty(Container(%(list_id)d).ListItem.Art(set.fanart))">$INFO[Container(%(list_id)d).ListItem.Art(set.fanart)]</value>
        <value>$INFO[Container(%(list_id)d).ListItem.Art(fanart)]</value>
    </variable>
    <!-- Browse with no titles to show (browse_empty): why, and what to do. -->
    <variable name="SiloBrowseEmpty">
        <value condition="%(unwatched)s">Nothing unwatched here</value>
        <value>No titles here</value>
    </variable>
    <variable name="SiloBrowseEmptyHint">
        <value condition="%(unwatched)s">Set Show to All to see everything.</value>
        <value>Titles appear here once Silo adds them to this library.</value>
    </variable>
    <variable name="SiloBrowseShowLabel">
        <value condition="%(unwatched)s">Unwatched</value>
        <value>All</value>
    </variable>
''' % {'unwatched': UNWATCHED, 'box': BOX_SET, 'hero_id': HERO_ID, 'list_id': LIST_VIEW_ID,
       'hero_box': BOX_SET.replace('ListItem.', 'Container(%d).ListItem.' % HERO_ID),
       'list_box': BOX_SET.replace('ListItem.', 'Container(%d).ListItem.' % LIST_VIEW_ID)}
    for _, view, _ in VIEWS:
        path = VPATH % view
        out += '    <variable name="SiloBrowseFilter_%s">\n' % view
        # The films browse leaves out its box sets' other films (FOLDS); Unwatched
        # lists every title not watched anywhere else.
        cases = ([('tvshows', ['String.IsEqual(%s,tvshows)' % TYPE, UNWATCHED], True, None)]
                 + [('movies', [GROUPED] + conditions, unwatched, tag) for conditions, unwatched, tag in FOLDS]
                 + [('movies', [UNWATCHED], True, None)])
        for kind, conditions, unwatched, tag in cases:
            for joiner, has_query in (('&amp;', True), ('?', False)):
                # Not before the page has its path: Kodi would ask for a bare
                # "?filter=..." and log GetDirectory errors (seen on a 89,000-film library).
                parts = conditions + ['!String.IsEmpty(%s)' % path,
                                      ('' if has_query else '!') + 'String.Contains(%s,?)' % path]
                out += '        <value condition="%s">%sfilter=%s</value>\n' % (
                    ' + '.join(parts), joiner, library_filter(kind, unwatched, tag))
        out += '    </variable>\n'
    return out


def add_variables():
    start, end = '    <!-- Silo Skyline library (tools/build_library.py) -->', '    <!-- end Silo Skyline library -->'
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), start, end,
                  VARIABLES.replace(start + '\n', start + '\n' + filter_variables()
                                    + letter_variable(LETTER_AT, [c for _, _, c in VIEWS] + [COLLECTION_ID, PERSONAL['boxsets'][1]])
                                    + ''.join(art_badge_variables(BADGES % view, item) for view, item in FOCUSED.items()), 1),
                  '</includes>')


TIMER_START, TIMER_END = '    <!-- Silo Skyline library (tools/build_library.py) -->\n', '    <!-- end Silo Skyline library -->\n'
# After a sort change, the grid's top once the re-sorted list is in: a second
# at least (the change reaches the grid on a later frame) and until it has
# stopped updating (a big library takes longer), not a fixed wait.
# Browse, or its copy for a collection's or a genre's titles.
BROWSE_ACTIVE = '[Window.IsActive(%d) | Window.IsActive(%d)]' % (WINDOW_ID, COLLECTION_WINDOW)
TIMERS = '''    <timer>
        <name>silo_sort_top</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.browse.resort),1)</start>
        <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(silo_sort_top),1) + !Container(%(grid)d).IsUpdating + !Container(%(hero)d).IsUpdating + !Container(%(list)d).IsUpdating | !%(window)s</stop>
%(tops)s        <onstop>ClearProperty(silo.browse.jump,home)</onstop>
        <onstop>ClearProperty(silo.browse.resort,home)</onstop>
    </timer>
    <timer>
        <name>silo_browse_view_focus</name>
        <description>Browse's view takes focus once its titles are in, after opening or choosing it (Kodi can't focus an empty list)</description>
        <start reset="true">%(window)s + !String.IsEmpty(Window(Home).Property(silo.browse.focusview)) + [[%(is_grid)s + Integer.IsGreater(Container(%(grid)d).NumItems,0)] | [%(is_hero)s + Integer.IsGreater(Container(%(hero)d).NumItems,0)] | [%(is_list)s + Integer.IsGreater(Container(%(list)d).NumItems,0)]]</start>
        <stop>true</stop>
%(focus)s        <onstop>ClearProperty(silo.browse.focusview,home)</onstop>
    </timer>
''' % {'grid': GRID_ID, 'hero': HERO_ID, 'list': LIST_VIEW_ID, 'window': BROWSE_ACTIVE,
       'is_grid': view_is('grid'), 'is_hero': view_is('hero'), 'is_list': view_is('list'),
       # A letter chosen in another sort: to its first title instead.
       'tops': ''.join('        <onstop condition="%s + %s + %sString.IsEmpty(%s)">%s</onstop>\n' % (BROWSE_ACTIVE, c, no, JUMP, a)
                       for no, action in (('', 'SetFocus(%d,0,absolute)'),
                                          ('!', 'NotifyAll(silokodi,jump.%%d.$INFO[%s])' % JUMP))
                       for c, a in focus_view(action)),
       # Not when it has it already (opened with its titles still there): it may have been moved in since.
       'focus': ''.join('        <onstop condition="%s + %s + !Control.HasFocus(%d) + %sString.IsEqual(%s,top)">%s</onstop>\n'
                        % (BROWSE_ACTIVE, view_is(view), control, no, 'Window(Home).Property(silo.browse.focusview)', action % control)
                        for no, action in (('!', 'SetFocus(%d)'), ('', 'SetFocus(%d,0,absolute)')) for _, view, control in VIEWS)}
# A list from KodiConnectForSilo can still be loading as the window opens, and
# Kodi can't focus an empty list (its onload SetFocus fails and focus is
# lost): focus each one once it has items, unless something of it has focus.
FOCUS_WHEN_LOADED = ([('collections', 56), ('collection', 55), ('genres', GENRES_ID)]
                     + [(key, list_id) for key, (_, list_id) in PERSONAL.items()])
TIMERS += ''.join('''    <timer>
        <name>silo_focus_%(key)s</name>
        <start reset="true">[Window.IsActive(%(window)d) | Window.IsActive(%(other)d)] + !System.HasActiveModalDialog + !Window.IsActive(movieinformation) + String.IsEqual(Window(Home).Property(silo.browse.type),%(key)s) + !String.IsEmpty(Window(Home).Property(silo.browse.list)) + Integer.IsGreater(Container(%(id)d).NumItems,0) + !Control.HasFocus(%(id)d) + !Control.HasFocus(%(az)d)%(also)s</start>
        <stop>true</stop>
        <onstop condition="[Window.IsActive(%(window)d) | Window.IsActive(%(other)d)] + !System.HasActiveModalDialog + !Window.IsActive(movieinformation) + !Control.HasFocus(%(id)d)%(also)s">SetFocus(%(id)d)</onstop>
    </timer>
''' % {'key': key, 'id': list_id, 'window': WINDOW_ID, 'other': COLLECTION_WINDOW, 'az': AZ_ID,
       # A collection's hero has its Shuffle, which keeps the focus it's given.
       'also': ' + !Control.HasFocus(%d)' % COLLECTION_SHUFFLE_ID if key == 'collection' else ''}
                  for key, list_id in FOCUS_WHEN_LOADED)


def add_timers():
    write_section(os.path.join(ROOT, 'xml', 'Timers.xml'), TIMER_START, TIMER_END, TIMER_START + TIMERS + TIMER_END, '</timers>')


BODY_INCLUDE = 'SiloLibraryWindowBody'


def write_shared_body(text):
    """text (the window) with its controls in BODY_INCLUDE: Browse and its
    copy for a collection's or a genre's titles (COLLECTION_WINDOW) have the
    same controls, so xml/Includes_SiloLibrary.xml holds them once and each
    window keeps only its own window-level tags."""
    start, end = '    <controls>\n', '    </controls>\n</window>\n'
    assert text.count(start) == 1 and text.endswith(end)
    head, body = text.split(start)
    body = body[:-len(end)]
    with open(os.path.join(ROOT, 'xml', 'Includes_SiloLibrary.xml'), 'w', encoding='utf-8') as handle:
        handle.write('<?xml version="1.0" encoding="UTF-8"?>\n<!-- Generated by tools/build_library.py: edit that, not this. '
                     'Browse\'s controls, shared by Custom_%d_SiloLibrary.xml and Custom_%d_SiloCollection.xml. -->\n'
                     '<includes>\n    <include name="%s">\n%s    </include>\n</includes>\n'
                     % (WINDOW_ID, COLLECTION_WINDOW, BODY_INCLUDE, body))
    path = os.path.join(ROOT, 'xml', 'Includes.xml')
    includes = open(path, encoding='utf-8').read()
    if '<include file="Includes_SiloLibrary.xml" />' not in includes:
        anchor = '\t<include file="Includes_SiloFrame.xml" />\n'
        assert anchor in includes
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(includes.replace(anchor, anchor + '\t<include file="Includes_SiloLibrary.xml" />\n', 1))
    return head + start + '        <include>%s</include>\n' % BODY_INCLUDE + end


if __name__ == '__main__':
    text = write_shared_body(build())
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloLibrary.xml' % WINDOW_ID), 'w', encoding='utf-8') as handle:
        handle.write(text)
    # The collection a card opened, over the cards; leaving it shows the cards again.
    back = '\n'.join('    <onunload condition="String.IsEqual(Window(Home).Property(silo.browse.from),collections)">%s</onunload>'
                     % action for action in ('SetProperty(silo.browse.type,collections,home)',
                                             'SetProperty(silo.browse.list.collections,$INFO[Window(Home).Property(silo.browse.back)],home)',
                                             'SetProperty(silo.browse.list,$INFO[Window(Home).Property(silo.browse.back)],home)'))
    # A genre's titles, over the genres; leaving them shows the genres again.
    back += '\n' + '\n'.join('    <onunload condition="String.IsEqual(Window(Home).Property(silo.browse.from),genres)">%s</onunload>'
                             % action for action in ('ClearProperty(silo.browse.genre,home)',
                                                     'SetProperty(silo.browse.type,genres,home)',
                                                     'SetProperty(silo.browse.list,$INFO[Window(Home).Property(silo.browse.list.genres)],home)'))
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloCollection.xml' % COLLECTION_WINDOW), 'w', encoding='utf-8') as handle:
        handle.write(text.replace('<window id="%d">' % WINDOW_ID, '<window id="%d">\n%s' % (COLLECTION_WINDOW, back), 1))
    add_variables()
    add_timers()
    print('Wrote xml/Custom_%d_SiloLibrary.xml, its variables in xml/Variables.xml and its timer in xml/Timers.xml'
          % WINDOW_ID)
