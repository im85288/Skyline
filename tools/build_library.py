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
staying whole. Left from them, a side menu: Sort, Unwatched only, View and
Shuffle (side_menu). The box sets are a row, with the highlighted one's films in a
row under it (box_sets_page). Every list in title order has it: Browse, a genre's titles, a
collection's and the box sets (letter_column, Kodi's own lists' too).

The avatar card's Watchlist, Favorites and History open it too, with
silo.browse.type watchlist, favorites or history and silo.browse.list the
add-on's row: their own grids keep Silo's order (newest first), with no A-Z.
"""
import json
import os
import re
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import list_arrives, has_tagline, length_variable, held, drift, HINT_DIM, LIST_PROBLEM, art_badge_variables, focus_sheen, focus_zoom, outlined_badge, rating_marks, title_art, title_name, watched_mark, BACKGROUND, CAST, PLOT, ROOT, SAFE_X, TEXT, TEXT_DIM, TITLE_DIM, SUB_DIM, GRID_BACKDROP, count_values, count_variable, empty_message, empty_or_problem, spinner, write_section  # noqa: E402
from build_home import ART_H, ART_W, BADGES_TOP, BAR_TEXT, CHEVRON_H, CHEVRON_W, LOGO_FOOT, LOGO_MORE, OPEN_LOGO_W, PLOT_ROOM, POSTER, bar_shade  # noqa: E402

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
            # Silo's box sets (Kodi's movie sets): their own page (box_sets_page), OK opening a box set's.
            'boxsets': ('Box Sets', 62)}
IS_PERSONAL = '!String.IsEmpty(%s)' % LIST
COLS = 6
GRID_X, GRID_TOP = SAFE_X - 6, 252
# Browse's titles start right below the header's line: as many as the screen has room for.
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
SORT_LIST_ID = 71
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
# The side menu (side_menu): its width, its rows, the headings over them and the gap after each part.
MENU_ID, MENU_W, MENU_TOP = 70, 560, 76
MENU_ROW_W, MENU_ROW, MENU_HEAD, MENU_GAP = MENU_W - SAFE_X + 24 - 32, 60, 44, 20

# Browse's views, per kind in Skin.String(silo.view.<kind>): a wall of posters
# (none chosen), to find a title; a hero, as the Movies and Shows pages, to
# look around; or a list with the focused title's details, to read about it.
# Each view has its own path,
# set only while it shows (silo.browse.vpath.<view>): Kodi loads a hidden
# container's path too, and each would hold the whole library.
HERO_ID, LIST_VIEW_ID = 57, 58
VIEW_LIST_ID = 73
# Infuse's Unwatched filter, kept for every Browse list; and the empty page's button, when it leaves none (browse_empty).
UNWATCHED_ID, SHOW_ALL_ID = 74, 72
# Shuffle (KodiConnectForSilo's mode=shuffle), for films and series.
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


def box_set_marks(width, height, indent=16, visible=None):
    """A box set card's marks, as Silo's: BOX SET top left, the film count
    bottom right (KodiConnectForSilo's set art 'silocount')."""
    pad = ' ' * indent
    return '''
%(p)s<control type="group">
%(p)s    <left>6</left><top>6</top>
%(p)s    <visible>%(box)s | String.IsEqual(ListItem.DBType,set)</visible>
%(p)s    <control type="image">
%(p)s        <left>14</left><top>14</top><width>132</width><height>40</height>
%(p)s        <texture border="10" colordiffuse="CC000000">silo/badge_solid.png</texture>
%(p)s    </control>
%(p)s    <control type="label">
%(p)s        <left>14</left><top>14</top><width>132</width><height>40</height>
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
%(p)s</control>''' % {'p': pad, 'box': visible or BOX_SET, 'text': TEXT, 'cw': 126,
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
                                 'box': box_set_marks(POSTER_W, POSTER_H)}


def view_card(focused, control_id, named, kind):
    """A poster in the wall, whose line at the foot names the focused one, or
    in the hero view (named), with its name under it. kind: films and shows
    have a card each, with only the marks that kind can have: a wall draws
    some 36 cards at once while it scrolls, and Kodi asks every part of each
    whether it shows, every frame, which took all of its drawing thread."""
    shows = kind == 'tvshows'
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
                                 'resume': resume_bar(height, width), 'box': '' if shows else box_set_marks(width, height), 'w': width, 'h': height, 'zoom': focus_zoom(lit, 20) if focused else '',
                                 'sheen': focus_sheen(width, height, 'silo/card_poster_mask.png', 'silo/card_poster_rim.png',
                                                      lit, 16) if focused else '',
                                 'watched': watched_mark(width, height, 'silo/card_poster_mask.png',
                                                         '[Integer.IsGreater(ListItem.PlayCount,0) | '
                                                         '[Integer.IsGreater(ListItem.Property(TotalEpisodes),0) + '
                                                         'Integer.IsEqual(ListItem.Property(UnWatchedEpisodes),0)]]' if shows
                                                         else '!%s + Integer.IsGreater(ListItem.PlayCount,0)' % BOX_SET,
                                                         lit if focused else '', 16, left=shows)}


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
    def small(i):
        """A small letter, while list i goes by: every letter, and over the one it's at a disc with that letter in black.
        One question a letter, about one list: 27 letters asking three times about each of the lists, every frame, took
        a wall of posters from 47 frames a second to 39."""
        def label(colour):
            return '''<control type="label">
                        <width>%d</width><height>%d</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_badge</font>
                        <textcolor>%s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>''' % (AZ_W, SMALL_H, colour)
        return '''
                    %(plain)s
                    <control type="group">
                    <visible>String.IsEqual(ListItem.Label,Container(%(i)d).ListItem.SortLetter)</visible>
                    <control type="image">
                        <left>%(x)d</left><width>%(h)d</width><height>%(h)d</height>
                        <texture colordiffuse="%(text)s">silo/avatar_mask.png</texture>
                    </control>
                    %(black)s
                    </control>''' % {'i': i, 'x': (AZ_W - SMALL_H) // 2, 'h': SMALL_H, 'text': TEXT, 'plain': label(TEXT_DIM),
                                     'black': label('FF000000')}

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
    # A list of small letters for each of the page's lists: only the one going by is drawn.
    alphabets = ''.join('''
            <control type="list">
                <visible>Container(%(i)d).Scrolling</visible>
                %(linger)s
                <width>%(w)d</width><height>%(h)d</height>
                <orientation>vertical</orientation>
                <itemlayout width="%(w)d" height="%(sh)d">%(small)s
                </itemlayout>
                <focusedlayout width="%(w)d" height="%(sh)d">%(small)s
                </focusedlayout>
                %(items)s
            </control>''' % {'i': i, 'linger': LINGER, 'w': AZ_W, 'h': 1080 - top, 'sh': SMALL_H, 'small': small(i), 'items': items} for i in lists)
    return shade + '''        <control type="group">
            <visible>%(shown)s</visible>%(moved)s
            <left>%(x)d</left><top>%(top)d</top>
            <width>%(w)d</width><height>%(h)d</height>
            <control type="group">
            <visible>!%(lit)s</visible>%(alphabets)s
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
       'lit': lit, 'alphabets': alphabets, 'lh': LETTER_H, 'resting': resting, 'focused': focused, 'items': items,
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


def panel(control_id, content, right, visible, up='noop', view=None, left='            <onleft>noop</onleft>\n'):
    """A poster grid, or Browse's wall ('grid') or its hero view's posters
    ('hero') as view: content is its <content> element."""
    place = {'gx': GRID_X, 'gy': GRID_TOP, 'gw': COLS * ITEM_W, 'gh': 1080 - GRID_TOP, 'iw': ITEM_W, 'ih': ITEM_H}
    layouts = [('', card(False), card(True, control_id))]
    if view:
        hero = view == 'hero'
        item_h, top = (HERO_ITEM_H, HERO_POSTERS_TOP - CARD_Y) if hero else (WALL_ITEM_H, VIEWS_TOP - CARD_Y)
        cols, item_w = VIEW_COLS[view]
        place = {'gx': SAFE_X - CARD_X, 'gy': top, 'gw': cols * item_w, 'gh': 1080 - top if hero else WALL_ROWS * item_h,
                 'iw': item_w, 'ih': item_h}
        # Both with a condition: Kodi looks for another layout only once the one it has stops applying.
        layouts = [(' condition="String.IsEqual(%s,%s)"' % (TYPE, kind), view_card(False, control_id, hero, kind),
                    view_card(True, control_id, hero, kind)) for kind in ('movies', 'tvshows')]
    cards = ''.join('''            <%(tag)s width="%(w)d" height="%(h)d"%(when)s>%(card)s
            </%(tag)s>
''' % {'tag': tag, 'w': place['iw'], 'h': place['ih'], 'when': layout[0], 'card': layout[n]}
                    for tag, n in (('itemlayout', 1), ('focusedlayout', 2)) for layout in layouts)
    return '''        <control type="panel" id="%(id)d">
            <left>%(gx)d</left><top>%(gy)d</top>
            <width>%(gw)d</width><height>%(gh)d</height>
            <orientation>vertical</orientation>
            <visible>%(visible)s</visible>
            <onright>%(right)s</onright>
%(left)s            <onup>%(up)s</onup>
            <scrolltime tween="cubic" easing="out">280</scrolltime>
            <!-- Details, not Kodi's play or open (KodiConnectForSilo's info page, else Kodi's). -->
            <!-- A box set's card opens the box set (KodiConnectForSilo's page for Kodi's movie set). -->
            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + %(box)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=set&amp;dbid=$INFO[ListItem.SetId])</onclick>
            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + !%(box)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID])</onclick>
            <onclick condition="!System.AddonIsEnabled(plugin.video.kodiconnectforsilo)">Action(Info)</onclick>
%(cards)s            %(content)s
        </control>
''' % dict(place, box=BOX_SET, id=control_id, visible=visible, right=right, content=content, up=up, left=left, cards=cards)


def sort_current(value):
    """The list is sorted by value now (SORT_BY: the kind's chosen sort, or Recently Added's)."""
    return 'String.IsEqual(%s,%s)' % (SORT_BY, KODI_SORT.get(value, value))


def onclicks(clicks, indent=20):
    """<onclick>s for [(condition or None, action)]."""
    return ''.join('\n%s<onclick%s>%s</onclick>' % (' ' * indent, ' condition="%s"' % c if c else '', a) for c, a in clicks)


def moves(tag, actions, indent=20):
    """<tag>s (onleft, onback...) for [(condition or None, action or a control's id)]."""
    return ''.join('%s<%s%s>%s</%s>\n' % (' ' * indent, tag, ' condition="%s"' % c if c else '', a, tag) for c, a in actions)


def sort_items():
    """[(label, properties, clicks, visible)] for the menu's sorts. Choosing a sort applies it and goes back to the
    view's top; the same one again flips it."""
    items = []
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
        # Back to the view's top, and again once the re-sorted list is in
        # (the silo_sort_top timer): Kodi reselects the title that was selected.
        clicks += focus_view('SetFocus(%d,0,absolute)')
        clicks.append((None, 'SetProperty(silo.browse.resort,1,home)'))
        items.append((label, {'sort': KODI_SORT.get(value, value)}, clicks,
                      ' | '.join('String.IsEqual(%s,%s)' % (TYPE, kind) for kind in kinds)))
    return items


def view_items():
    """[(label, properties, clicks, visible)] for the menu's views."""
    items = []
    for label, view, _ in VIEWS:
        clicks = [(None, 'ClearProperty(silo.browse.vpath.%s,home)' % v) for _, v, _ in VIEWS if v != view]
        clicks.append((None, 'SetProperty(silo.browse.vpath.%s,$INFO[%s],home)' % (view, PATH)))
        for kind in KINDS:
            this = 'String.IsEqual(%s,%s)' % (TYPE, kind)
            clicks.append((this, 'Skin.Reset(silo.view.%s)' % kind if view == 'grid' else 'Skin.SetString(silo.view.%s,%s)' % (kind, view)))
        # Focus once its titles are in (silo_browse_view_focus).
        clicks.append((None, 'SetProperty(silo.browse.focusview,view,home)'))
        items.append((label, {'view': view}, clicks, None))
    return items


def menu_list(control_id, top, items, chosen='', value='', arrow=False, up=(), down=(), visible=''):
    """One part of the side menu: a list of its choices, the chosen one ticked (chosen: a condition), a value on the
    right (of the chosen one, if any has a tick) and, arrow, the sort's direction. Right and Back go to the titles."""
    lit = 'Control.HasFocus(%d)' % control_id
    def parts(colour, dim, when):
        def shown(*conditions):
            out = ' + '.join(c for c in conditions + (when,) if c)
            return '\n                            <visible>%s</visible>' % out if out else ''
        out = """
                        <control type="label">
                            <left>62</left><width>%d</width><height>%d</height>
                            <aligny>center</aligny>
                            <font>silo_meta</font>
                            <textcolor>%s</textcolor>
                            <label>$INFO[ListItem.Label]</label>%s
                        </control>""" % (MENU_ROW_W - (240 if value else 86), MENU_ROW, colour, shown())
        if chosen:
            out += """
                        <control type="image">
                            <left>24</left><top>%d</top><width>26</width><height>26</height>
                            <texture colordiffuse="%s">silo/check.png</texture>%s
                        </control>""" % ((MENU_ROW - 26) // 2, colour, shown(chosen))
        if value:
            out += """
                        <control type="label">
                            <right>%d</right><width>140</width><height>%d</height>
                            <align>right</align><aligny>center</aligny>
                            <font>silo_meta</font>
                            <textcolor>%s</textcolor>
                            <label>%s</label>%s
                        </control>""" % (58 if arrow else 26, MENU_ROW, dim, value, shown(chosen))
        if arrow:
            out += """
                        <control type="image">
                            <right>24</right><top>%d</top><width>22</width><height>22</height>
                            <texture colordiffuse="%s">$VAR[SiloSortArrowIcon]</texture>%s
                        </control>""" % ((MENU_ROW - 22) // 2, colour, shown(chosen))
        return out
    # The row in focus is black on the white pill, and drawn as the others while the list hasn't focus.
    focused = """
                        <control type="image">
                            <top>2</top><width>%d</width><height>56</height>
                            <texture border="28" colordiffuse="%s">silo/pill_28.png</texture>
                            <visible>%s</visible>
                        </control>""" % (MENU_ROW_W, TEXT, lit) + parts('FF000000', '8C000000', lit) + parts(TEXT, HINT_DIM, '!' + lit)
    return """
                <control type="list" id="%(id)d">
                    <left>%(x)d</left><top>%(top)d</top><width>%(w)d</width><height>%(h)d</height>
                    <orientation>vertical</orientation>%(visible)s
%(moves)s                    <itemlayout width="%(w)d" height="%(row)d">%(normal)s
                    </itemlayout>
                    <focusedlayout width="%(w)d" height="%(row)d">%(focused)s
                    </focusedlayout>
                    <content>%(items)s
                    </content>
                </control>""" % {
        'id': control_id, 'x': SAFE_X - 24, 'top': top, 'w': MENU_ROW_W, 'h': MENU_ROW * len(items), 'row': MENU_ROW,
        'visible': '\n                    <visible>%s</visible>' % visible if visible else '',
        'moves': (moves('onup', up or [(None, 'noop')]) + moves('ondown', down or [(None, 'noop')])
                  + moves('onleft', [(None, 'noop')]) + moves('onright', to_titles()) + moves('onback', to_titles())),
        'normal': parts(TEXT, HINT_DIM, ''), 'focused': focused,
        'items': ''.join("""
                        <item>
                            <label>%s</label>%s%s%s
                        </item>""" % (label, ''.join('\n                            <property name="%s">%s</property>' % p for p in properties.items()),
                                      onclicks(clicks, 28), '\n                            <visible>%s</visible>' % shown if shown else '')
                         for label, properties, clicks, shown in items)}


def side_menu():
    """Sort, Unwatched only, View and Shuffle, in a panel from the left (Left from the titles: open_menu), as Kodi's
    own lists' (build_browse.py side_menu). It waits off screen, and slides in over the page, dimmed, while it has
    focus. Before 2026-12-29 these were pills on the header's line, reached only from the first row."""
    def head(text, top):
        return """
                <control type="label">
                    <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                    <aligny>center</aligny>
                    <font>silo_badge</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>
                </control>""" % (SAFE_X, top, MENU_ROW_W - 48, MENU_HEAD, HINT_DIM, text)
    part = lambda top, rows: top + MENU_HEAD + rows * MENU_ROW + MENU_GAP  # where the next one starts
    show = part(MENU_TOP, len(SORTS))
    view = part(show, 1)
    shuffle = part(view, len(VIEWS))
    ticked = '[%s]' % ' | '.join('[String.IsEqual(ListItem.Property(view),%s) + %s]' % (v, view_is(v)) for _, v, _ in VIEWS)
    scope = 'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=shuffle&amp;scope=%s)'
    last_sort = [('String.IsEqual(%s,%s)' % (TYPE, kind), 'SetFocus(%d,%d,absolute)' % (SORT_LIST_ID, sorts_of(kind) - 1)) for kind in KINDS]
    shuffles = 'Control.IsVisible(%d)' % SHUFFLE_ID
    lower = (head('SHOW', show)
             + menu_list(UNWATCHED_ID, show + MENU_HEAD, [('Unwatched only', {}, [(None, 'Skin.ToggleSetting(silo.unwatched)')], None)],
                         value='$VAR[SiloBrowseUnwatchedOnly]', up=last_sort, down=[(None, 'SetFocus(%d,0,absolute)' % VIEW_LIST_ID)])
             + head('VIEW', view)
             + menu_list(VIEW_LIST_ID, view + MENU_HEAD, view_items(), chosen=ticked, up=[(None, 'SetFocus(%d)' % UNWATCHED_ID)],
                         down=[(shuffles, 'SetFocus(%d)' % SHUFFLE_ID), ('!' + shuffles, 'noop')])
             # As Netflix's "Play something": a random film not yet watched, or a random show's next episode.
             + menu_list(SHUFFLE_ID, shuffle, [('Shuffle', {}, [('String.IsEqual(%s,%s)' % (TYPE, kind), scope % kind) for kind in KINDS], None)],
                         up=[(None, 'SetFocus(%d,%d,absolute)' % (VIEW_LIST_ID, len(VIEWS) - 1))], visible=SHUFFLE_SHOWN % (TYPE, TYPE, LIST)))
    # Shows have fewer sorts than films: the rest moves up under them.
    fewer = (sorts_of('movies') - sorts_of('tvshows')) * MENU_ROW
    return """        <!-- SIDE MENU -->
        <!-- Sort, Unwatched only, View and Shuffle, from the left (Left from the titles). -->
        <control type="group">
            <visible>!%(personal)s</visible>
            <control type="image">
                <left>%(cx)d</left><top>%(cy)d</top><width>%(cw)d</width><height>%(ch)d</height>
                <texture colordiffuse="%(bar)s">silo/chevron_left.png</texture>
                <visible>%(titles)s</visible>
                <animation effect="fade" start="0" end="100" time="200">Visible</animation>
            </control>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="%(shade)s">colors/white.png</texture>
                <visible>%(open)s</visible>
                <animation effect="fade" start="0" end="100" time="220">Visible</animation>
                <animation effect="fade" start="100" end="0" time="180">Hidden</animation>
            </control>
            <control type="group" id="%(id)d">
                <left>-%(w)d</left>
                <animation effect="slide" end="%(w)d,0" time="220" tween="cubic" easing="out" condition="%(open)s">Conditional</animation>
                <control type="image">
                    <width>%(w)d</width><height>1080</height>
                    <texture colordiffuse="FF1C1F24">colors/white.png</texture>
                </control>%(sort_head)s%(sorts)s
                <control type="group">
                    <animation effect="slide" end="0,-%(fewer)d" time="0" condition="String.IsEqual(%(type)s,tvshows)">Conditional</animation>%(lower)s
                </control>
            </control>
        </control>
        <!-- END SIDE MENU -->
""" % {'personal': IS_PERSONAL, 'cx': (SAFE_X - CHEVRON_H) // 2, 'cy': 540 - CHEVRON_W // 2, 'cw': CHEVRON_H, 'ch': CHEVRON_W, 'bar': BAR_TEXT,
       'titles': ' | '.join('Control.HasFocus(%d)' % i for i in [c for _, _, c in VIEWS] + [SHOW_ALL_ID]), 'shade': '6E' + BACKGROUND[2:],
       'open': MENU_OPEN, 'id': MENU_ID, 'w': MENU_W, 'sort_head': head('SORT', MENU_TOP),
       'sorts': menu_list(SORT_LIST_ID, MENU_TOP + MENU_HEAD, sort_items(), 'String.IsEqual(ListItem.Property(sort),%s)' % SORT_BY,
                          '$VAR[SiloSortDirection]', True, down=[(None, 'SetFocus(%d)' % UNWATCHED_ID)]),
       'fewer': fewer, 'type': TYPE, 'lower': lower}


def sorts_of(kind):
    """How many sorts a kind has."""
    return len([1 for *_, kinds, _ in SORTS if kind in kinds])


def open_menu():
    """[(condition, action)] opening the side menu, on the current sort (its place among the kind's sorts)."""
    return [('String.IsEqual(%s,%s) + %s' % (TYPE, kind, sort_current(value)), 'SetFocus(%d,%d,absolute)' % (SORT_LIST_ID, index))
            for kind in KINDS for index, value in enumerate(v for _, v, _, kinds, _ in SORTS if kind in kinds)]


def to_titles():
    """[(condition, control)] from the side menu to the titles, or to the empty page's button (Kodi leaves nothing
    focused when it's asked to focus an empty list). A control, not a SetFocus: Kodi closes the page after an onback
    that only runs actions."""
    return [('%s + Integer.IsGreater(Container(%d).NumItems,0)' % (view_is(v), c), c) for _, v, c in VIEWS] + [
        ('Control.IsVisible(%d)' % SHOW_ALL_ID, SHOW_ALL_ID)]


def box_set_line(item):
    """A box set's facts, as Silo's box set page: "Box set · 8 movies · 2001 – 2011" (KodiConnectForSilo's set art)."""
    return 'Box set$INFO[%(i)s.Art(set.silocount),  ·  ,]$INFO[%(i)s.Art(set.siloyears),  ·  ,]' % {'i': item}


# A title's facts as the hero's: year, runtime (a film), genre (KodiConnectForSilo's
# first, kept in the library as silogenre), and its age rating.
def facts(item):
    return ('$INFO[%(i)s.Mpaa,,  ·  ]$INFO[%(i)s.Year]$VAR[%(length)s,  ·  ,]'
            '$INFO[%(i)s.Art(silogenre),  ·  ,]' % {'i': item, 'length': LENGTH % VIEW_OF[item]})


# The Box Sets page's films (box_sets_page): the highlighted box set's, by the path in a label of their own.
SETS_ID, SET_FILMS_ID, SET_FILMS_PATH = PERSONAL['boxsets'][1], 63, 6263

# Each view's focused title: its container's, whether that's a box set, and its quality badges' variables
# (SiloLibraryBadge<view>1-3).
FOCUSED = {view: 'Container(%d).ListItem' % control for _, view, control in VIEWS}
FOCUSED_SET = {view: BOX_SET.replace('ListItem.', item + '.') for view, item in FOCUSED.items()}
BADGES = 'SiloLibraryBadge%s'
FOCUSED['films'] = 'Container(%d).ListItem' % SET_FILMS_ID  # a film of the Box Sets page's: in no view, and never a box set
VIEW_OF = {item: view for view, item in FOCUSED.items()}
LENGTH, TAGLINE = 'SiloLibraryLength_%s', 'SiloLibraryTagline_%s'


def focused_variables():
    """Each view's focused title: how long it runs, and its tagline."""
    return ''.join(length_variable(LENGTH % view, item) + '''    <variable name="%s">
        <value condition="!String.IsEmpty(%s.Tagline)">$INFO[%s.Tagline]</value>
        <value>$INFO[%s.Art(silotagline)]</value>
    </variable>
''' % (TAGLINE % view, item, item, item) for view, item in FOCUSED.items())


def tagline_or_cast(view, left, top, width):
    """The focused title's tagline, as Home's hero; without one, who's in it."""
    item, shown = FOCUSED[view], '!%s + ' % FOCUSED_SET[view]
    return (text_line('$VAR[%s]' % (TAGLINE % view), left, top - 3, width, 40, 'silo_plot', TEXT, shown + has_tagline(item))
            + text_line('$INFO[%s.Art(silocast)]' % item, left, top, width, 34, 'silo_detail', CAST,
                        shown + '!' + has_tagline(item)))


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
       tagline_or_cast('hero', SAFE_X, 504 - up, 1200),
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
       tagline_or_cast('list', x, foot + 118, w),
       words('$INFO[%s.Plot]' % item, foot + 166, PLOT, '!' + box),
       words('$INFO[%s.Art(set.silooverview)]' % item, foot + 74, PLOT, box))


def view_controls():
    """The views' artwork and details, and the list view's rows."""
    return """%(backdrops)s%(details)s        <control type="list" id="%(lv)d">
            <left>%(lx)d</left><top>%(gy)d</top><width>%(lvw)d</width><height>%(gh)d</height>
            <orientation>vertical</orientation>
            <visible>!%(personal)s + %(is_list)s</visible>
            <onup>noop</onup><onright>%(az)s</onright>
%(left)s            <scrolltime tween="cubic" easing="out">200</scrolltime>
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
""" % {'box': BOX_SET, 'personal': IS_PERSONAL, 'left': moves('onleft', open_menu(), 12),
       'backdrops': view_backdrops(), 'details': wall_details() + hero_details() + list_details(), 'is_list': view_is('list'),
       'lv': LIST_VIEW_ID, 'lx': SAFE_X - 6, 'gy': VIEWS_TOP, 'lvw': LIST_W, 'gh': LIST_ROWS * LIST_ROW, 'az': to_letters(AZ_ID, LETTER_AT),
       'lrow': LIST_ROW, 'lrow_normal': list_row(False), 'lrow_focused': list_row(True),
       'sort_by': SORT_BY, 'sort_order': SORT_ORDER, 'vpath_list': VPATH % 'list'}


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
    """Shown when Browse's open view has no titles: the library has none yet, or Unwatched only left none, with a
    button that shows them all (it has focus: the titles can't)."""
    empty = '!%s + [%s]' % (IS_PERSONAL, ' | '.join('[%s + !Container(%d).IsUpdating + Integer.IsEqual(Container(%d).NumItems,0)]'
                                                    % (view_is(view), list_id, list_id) for _, view, list_id in VIEWS))
    return empty_message(SAFE_X, GRID_TOP + 20, 1920 - 2 * SAFE_X - AZ_W - 24, '$VAR[SiloBrowseEmpty]',
                         '$VAR[SiloBrowseEmptyHint]', empty) + """
        <control type="button" id="%(id)d">
            <left>%(x)d</left><top>%(y)d</top><width>260</width><height>56</height>
            <label>Show everything</label>
            <font>silo_meta</font>
            <align>center</align><aligny>center</aligny>
            <textcolor>%(text)s</textcolor>
            <focusedcolor>FF000000</focusedcolor>
            <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
            <texturenofocus border="28" colordiffuse="26FFFFFF">silo/pill_28.png</texturenofocus>
            <visible>%(unwatched)s + %(empty)s</visible>
            <onclick>Skin.Reset(silo.unwatched)</onclick>
            <onclick>SetProperty(silo.browse.focusview,top,home)</onclick>
%(left)s            <onright>noop</onright><onup>noop</onup><ondown>noop</ondown>
        </control>
""" % {'id': SHOW_ALL_ID, 'x': SAFE_X, 'y': GRID_TOP + 20 + 116, 'text': TEXT, 'unwatched': UNWATCHED, 'empty': empty,
       'left': moves('onleft', open_menu(), 12)}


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


# The Box Sets page, down the screen: the focused one's name and facts, the box sets, then the highlighted one's
# films, a little smaller, each row with its titles' names. A film's name (its logo) ends higher than a view's.
SETS_TOP, FILMS_TOP, FILM_W, FILM_H = 398, 776, 152, 228
SET_NAME_FOOT, FILM_NAME_FOOT = 250, 284


def set_card(focused, control_id, width, height):
    """A poster in one of the Box Sets page's rows, with its name under it: a box set, or a film with its marks. The
    highlighted box set keeps an outline while its films have focus."""
    film, lit = control_id == SET_FILMS_ID, 'Control.HasFocus(%d)' % control_id
    mask, marks = 'silo/card_poster_mask.png', ''
    if focused:
        marks = focus_sheen(width, height, mask, 'silo/card_poster_rim.png', lit, 16)
    if film:
        marks += (resume_bar(height, width).replace(RESUMABLE, 'Integer.IsGreater(ListItem.PercentPlayed,0)')
                  + watched_mark(width, height, mask, 'Integer.IsGreater(ListItem.PlayCount,0)', lit if focused else '', 16))
    elif focused:
        marks += """
                <control type="image">
                    <left>6</left><top>6</top><width>%d</width><height>%d</height>
                    <texture colordiffuse="%s">silo/card_poster_rim.png</texture>
                    <visible>Control.HasFocus(%d)</visible>
                </control>""" % (width, height, TEXT, SET_FILMS_ID)
    def name(colour, more=''):
        return """
                <control type="label">
                    <left>%d</left><top>%d</top><width>%d</width><height>44</height>
                    <font>silo_card_title</font>
                    <textcolor>%s</textcolor>
                    <label>$INFO[ListItem.Label]</label>%s
                </control>""" % (CARD_X, CARD_Y + height + 14, set_step(width) - 14, colour, more)
    # A long name runs only in the row with the focus.
    shown = '\n                    <visible>%s</visible>'
    names = name(TITLE_DIM) if not focused else (name(TEXT, '\n                    <scroll>true</scroll>' + shown % lit)
                                                 + name(TITLE_DIM if film else TEXT, shown % ('!' + lit)))
    return """
                <control type="group">
                <left>%(x)d</left><top>%(y)d</top><width>%(gw)d</width><height>%(gh)d</height>%(zoom)s
                <control type="image">
                    <left>6</left><top>6</top><width>%(w)d</width><height>%(h)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="%(mask)s" fallback="silo/card_empty.png">$INFO[ListItem.Art(poster)]</texture>
                </control>%(marks)s
                </control>
%(names)s""" % {
                    'x': CARD_X - 6, 'y': CARD_Y - 6, 'gw': width + 12, 'gh': height + 12, 'w': width, 'h': height, 'mask': mask,
                    'marks': marks, 'zoom': focus_zoom(lit, 20) if focused else '', 'names': names}


def set_step(width):
    """From one poster of width to the next in the Box Sets page's rows: spaced as the hero view's."""
    return width + VIEW_COLS['hero'][1] - VIEW_POSTER_W


def box_sets_page():
    """The Box Sets page: the box sets in a row, by name, and under it the highlighted one's films in release order.
    Down goes to the films, OK opening one's page as it does a box set's. Up, or Right from the last, goes to the
    letters. The top of the page is the focused one's: a box set's name, how many films and from when, and what it's
    about; a film's logo, facts and tagline, as in the hero view."""
    here, films, item = is_list('boxsets'), 'Control.HasFocus(%d)' % SET_FILMS_ID, FOCUSED['films']
    chosen = 'Container(%d).ListItem' % SETS_ID
    wide, info = 1920 - 2 * SAFE_X, 'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=%s&amp;dbid=$INFO[ListItem.DBID])'
    on_set, on_film = '!' + films, films
    def art(source, shown):
        return """
            <control type="image">
                <left>%d</left><top>0</top><width>%d</width><height>%d</height>
                <aspectratio>stretch</aspectratio>
                <fadetime>240</fadetime>
                <texture background="true" diffuse="silo/home_open_mask.png">$INFO[%s.Art(fanart)]</texture>
%s%s            </control>""" % (1920 - ART_W, ART_W, ART_H, source, held(16, shown), drift(16, source.replace('.ListItem', '.CurrentItem')))
    def row(control_id, top, width, height, content, clicks, moves):
        return """        <control type="list" id="%(id)d">
            <left>%(x)d</left><top>%(top)d</top><width>%(w)d</width><height>%(h)d</height>
            <orientation>horizontal</orientation>
            <visible>%(here)s</visible>
%(moves)s
            <scrolltime tween="cubic" easing="out">280</scrolltime>
%(clicks)s
            <onclick condition="!System.AddonIsEnabled(plugin.video.kodiconnectforsilo)">Action(Info)</onclick>
            <itemlayout width="%(step)d" height="%(h)d">%(card)s
            </itemlayout>
            <focusedlayout width="%(step)d" height="%(h)d">%(lit)s
            </focusedlayout>
            %(content)s
        </control>
""" % {'id': control_id, 'x': SAFE_X - CARD_X, 'top': top - CARD_Y, 'w': 1920 - SAFE_X + CARD_X, 'h': height + 76, 'here': here,
       'moves': moves, 'clicks': clicks, 'step': set_step(width), 'content': content,
       'card': set_card(False, control_id, width, height), 'lit': set_card(True, control_id, width, height)}
    letters = to_letters(AZ_ID, LETTER_AT)
    open_page = '            <onclick condition="System.AddonIsEnabled(plugin.video.kodiconnectforsilo)">%s</onclick>'
    # The films there are another box set's until the highlighted one's are in. Faded, not hidden: Kodi doesn't load a hidden list.
    stale = '!String.IsEqual(Container(%d).ListItemAbsolute(0).SetId,%s.DBID)' % (SET_FILMS_ID, chosen)
    fade = '<animation effect="fade" start="100" end="0" time="0" condition="%s">Conditional</animation>' % stale
    return """        <!-- HERO BACKDROP -->
        <control type="group">
            <visible>%(here)s</visible>%(set_art)s%(film_art)s%(shade)s
        </control>
        <!-- END HERO BACKDROP -->
        <!-- The Box Sets page: the focused box set or film, over the two rows. -->
        <control type="group">
            <visible>%(here)s + Integer.IsGreater(Container(%(sets)d).NumItems,0)</visible>%(set_name)s%(set_facts)s
            <control type="textbox">
                <left>%(x)d</left><top>%(plot_y)d</top><width>900</width><height>66</height>
                <font>silo_detail</font>
                <textcolor>%(plot)s</textcolor>
                <label>$INFO[%(chosen)s.Art(silooverview)]</label>
                <!-- More than two lines scroll, once there's been time to read them. -->
                <autoscroll delay="8000" time="3000" repeat="8000">true</autoscroll>
                <visible>%(on_set)s</visible>
            </control>%(film_name)s%(film_facts)s%(film_tagline)s%(film_cast)s
            <control type="label">
                <left>%(x)d</left><top>%(row_y)d</top><width>600</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_row</font>
                <textcolor>%(text)s</textcolor>
                <label>Movies</label>
            </control>
            <!-- The highlighted box set's films (in a label: Kodi reads a $VAR in a content path only as the window opens). -->
            <control type="label" id="%(path)d">
                <left>-3000</left><top>0</top><width>10</width><height>10</height>
                <label>$VAR[SiloBoxSetFilms]</label>
            </control>
        </control>
%(set_row)s%(film_row)s""" % {
        'here': here, 'sets': SETS_ID, 'chosen': chosen, 'x': SAFE_X, 'plot': PLOT, 'text': TEXT, 'on_set': on_set, 'path': SET_FILMS_PATH,
        'set_art': art(chosen, on_set), 'film_art': art(item, on_film), 'shade': bar_shade().replace('\n', '\n    '),
        'set_name': title_name('$INFO[%s.Label]' % chosen, SAFE_X, SET_NAME_FOOT, 1500, on_set, 98, 'silo_title'),
        'set_facts': text_line('$INFO[%(i)s.Art(silocount)]$INFO[%(i)s.Art(siloyears),  ·  ,]' % {'i': chosen}, SAFE_X, SET_NAME_FOOT + 10, 1100,
                               visible=on_set),
        'plot_y': SET_NAME_FOOT + 56, 'row_y': FILMS_TOP - 54,
        'film_name': title_art(item, SAFE_X, FILM_NAME_FOOT - 124, OPEN_LOGO_W, 124, '!' + on_film, name={'width': 1500, 'line': 98, 'font': 'silo_title'}),
        'film_facts': view_line(SAFE_X, FILM_NAME_FOOT + 10, wide, facts_label(item) + rating_marks(item, ' ' * 16) + view_badges('films', True), on_film),
        'film_tagline': text_line('$VAR[%s]' % (TAGLINE % 'films'), SAFE_X, FILM_NAME_FOOT + 53, 1200, 40, 'silo_plot', TEXT, on_film + ' + ' + has_tagline(item)),
        'film_cast': text_line('$INFO[%s.Art(silocast)]' % item, SAFE_X, FILM_NAME_FOOT + 56, 1200, 34, 'silo_detail', CAST, on_film + ' + !' + has_tagline(item)),
        'set_row': row(SETS_ID, SETS_TOP, VIEW_POSTER_W, VIEW_POSTER_H,
                       '<content target="videos"%s>$INFO[Window(Home).Property(silo.browse.list.boxsets)]</content>' % BY_TITLE,
                       open_page % (info % 'set'), """            <onleft>noop</onleft>
            <onright>%s</onright>
            <onup>%s</onup>
            <!-- The first film, whichever of another box set's was left. -->
            <ondown condition="Integer.IsGreater(Container(%d).NumItems,0)">SetFocus(%d,0,absolute)</ondown>""" % (letters, letters, SET_FILMS_ID, SET_FILMS_ID)),
        'film_row': row(SET_FILMS_ID, FILMS_TOP, FILM_W, FILM_H,
                        '<content target="videos" sortby="year" sortorder="ascending">$INFO[Control.GetLabel(%d)]</content>' % SET_FILMS_PATH,
                        open_page % (info % 'movie'), """            %s
            <onleft>noop</onleft><onright>noop</onright><ondown>noop</ondown>
            <!-- Back at its first film, for the next time. -->
            <onup>SetFocus(%d,0,absolute)</onup>
            <onup>%d</onup>""" % (fade, SET_FILMS_ID, SETS_ID))}


def arrange(text):
    """The window with the views' backdrop behind everything and the side menu above everything (Kodi draws controls
    in order)."""
    def cut(name, count):
        """The count parts marked name, taken out of text."""
        nonlocal text
        part = r'        <!-- %s -->\n(.*?)        <!-- END %s -->\n' % (name, name)
        found = re.findall(part, text, re.S)
        assert len(found) == count, (name, len(found))
        text = re.sub(part, '', text, flags=re.S)
        return ''.join(found)
    # Browse's, a collection's and the box sets'.
    backdrops, menu = cut('HERO BACKDROP', 3), cut('SIDE MENU', 1)
    start, spinner = '        <!-- PANELS -->\n', '        <!-- A list from KodiConnectForSilo still loading. -->'
    assert text.count(start) == 1 and text.count(spinner) == 1
    return text.replace(start, backdrops).replace(spinner, menu + spinner)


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
        <include>SiloPageColour</include>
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
                       '!%s + %s' % (IS_PERSONAL, view_is('grid')), view='grid', left=moves('onleft', open_menu(), 12))
                 + panel(HERO_ID, '<content target="videos" sortby="$INFO[%s]" sortorder="$INFO[%s]">'
                         '$INFO[%s]$VAR[SiloBrowseFilter_hero]</content>' % (SORT_BY, SORT_ORDER, VPATH % 'hero'), to_letters(AZ_ID, LETTER_AT),
                         '!%s + %s' % (IS_PERSONAL, view_is('hero')), view='hero', left=moves('onleft', open_menu(), 12))
                 + view_controls() + side_menu()
                 # Each grid has its own path (only the open list's is set: Kodi
                 # loads a grid's path even while it is hidden).
                 + ''.join((box_sets_page() if key == 'boxsets' else panel(
                     list_id, '<content target="videos">$INFO[Window(Home).Property(silo.browse.list.%s)]</content>' % key, 'noop', is_list(key)))
                           + empty_note(key, list_id) for key, (_, list_id) in PERSONAL.items())
                 + browse_empty() + silo_list_empty() + collection_controls()})


def browse_count(control_id, condition=''):
    """SiloLibrarySub's values for a view: "1146 titles · Title A–Z"."""
    return count_values('Container(%d).NumItems' % control_id, 'title', condition).replace('</value>', '$VAR[SiloBrowseSet]</value>')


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
%(collection_count)s    <!-- After Browse's count: what the side menu has set. Recently Added's name says its sort. -->
    <variable name="SiloBrowseSet">
        <value condition="%(unwatched)s + !String.IsEmpty(%(recent)s)"> · Unwatched only</value>
        <value condition="!String.IsEmpty(%(recent)s)"></value>
        <value condition="%(unwatched)s"> · Unwatched only · $VAR[SiloSortedBy]</value>
        <value> · $VAR[SiloSortedBy]</value>
    </variable>
    <variable name="SiloSortedBy">
%(sorted_values)s        <value>Title A–Z</value>
    </variable>
    <variable name="SiloSortDirection">
%(direction_values)s        <value>A–Z</value>
    </variable>
    <variable name="SiloSortArrowIcon">
%(arrow_values)s        <value>silo/arrow_up.png</value>
    </variable>
    <!-- The Box Sets page's films: none while the box sets go by, so that Kodi looks up only the one stopped at. -->
    <variable name="SiloBoxSetFilms">
        <value condition="Container(%(sets)d).Scrolling"></value>
        <value condition="String.IsEqual(%(type)s,boxsets)">$INFO[Container(%(sets)d).ListItem.DBID,videodb://movies/sets/,/]</value>
    </variable>
    <variable name="SiloLibraryFanart">
%(fanarts)s        <value condition="String.IsEqual(%(type)s,genres)"></value>
        <value condition="String.IsEqual(%(type)s,collections)">$INFO[Container(56).ListItem.Art(fanart)]</value>
        <value condition="String.IsEqual(%(type)s,collection) + !%(in)s"></value>
        <value condition="String.IsEqual(%(type)s,collection)">$INFO[Container(55).ListItem.Art(fanart)]</value>
%(view_fanarts)s        <value>$INFO[Container(%(grid)d).ListItem.Art(fanart)]</value>
    </variable>
    <!-- end Silo Skyline library -->
''' % {'type': TYPE, 'grid': GRID_ID, 'genre': GENRE, 'in': COLLECTION_IN, 'sets': SETS_ID,
       'recent': RECENT,
       'problem': LIST_PROBLEM, 'fans': FANS_ID,
       'collections_sub': count_values('Container(%d).NumItems' % FANS_ID, 'collection', 'String.IsEqual(%s,collections) + Integer.IsGreater(Container(%d).NumItems,0)' % (TYPE, FANS_ID)) + '        <value condition="String.IsEqual(%s,collections)"></value>\n' % TYPE,
       'genres_sub': count_values('Container(%d).NumItems' % GENRES_ID, 'genre', 'String.IsEqual(%s,genres)' % TYPE),
       'collection_count': count_variable('SiloCollectionCount', 'Container(%d).NumItems' % COLLECTION_ID, 'title'),
       'view_subs': ''.join('        <value condition="%s + Integer.IsEqual(Container(%d).NumItems,0)"></value>\n' % (view_is(v), ctrl) for _, v, ctrl in VIEWS)
       + ''.join(browse_count(ctrl, view_is(v)) for _, v, ctrl in VIEWS[1:]) + browse_count(GRID_ID),
       # The hero and list views draw the backdrop themselves.
       'view_fanarts': ''.join('        <value condition="%s"></value>\n' % view_is(v) for _, v, _ in VIEWS[1:]),
       'personal': ''.join('        <value condition="%s">%s</value>\n' % (is_list(key), title)
                           for key, (title, _) in PERSONAL.items()),
       'subs': ''.join(count_values('Container(%d).NumItems' % list_id, 'box set' if key == 'boxsets' else 'title',
                                    '%s + Integer.IsGreater(Container(%d).NumItems,0)' % (is_list(key), list_id))
                       + '        <value condition="%s"></value>\n' % is_list(key)
                       for key, (_, list_id) in PERSONAL.items()),
       'unwatched': UNWATCHED,
       # "Title A–Z", "Date Added, newest first".
       'sorted_values': ''.join('        <value condition="%s + %s%s">%s</value>\n' % (
           sort_current(value), '' if down else '!', DESCENDING,
           '%s %s' % (label, words[down]) if value == 'title' else '%s, %s first' % (label, words[down].lower()))
                                for label, value, _, _, words in SORTS for down in (0, 1)),
       'arrow_values': '        <value condition="%s">silo/arrow_down.png</value>\n' % DESCENDING,
       'direction_values': ''.join('        <value condition="%s + %s%s">%s</value>\n'
                                   % (sort_current(value), '' if down else '!', DESCENDING, words[down])
                                   for _, value, _, _, words in SORTS for down in (0, 1)),
       'fanarts': ''.join('        <value condition="%s">$INFO[Container(%d).ListItem.Art(fanart)]</value>\n'
                          % (is_list(key), list_id) for key, (_, list_id) in PERSONAL.items() if key != 'boxsets')
       + '        <value condition="%s"></value>\n' % is_list('boxsets')}


def filter_variables():
    """The page's smaller labels, and each view's filter for its list path while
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
        <value condition="%(unwatched)s">Unwatched only is on.</value>
        <value>Titles appear here once Silo adds them to this library.</value>
    </variable>
    <variable name="SiloBrowseUnwatchedOnly">
        <value condition="%(unwatched)s">On</value>
        <value>Off</value>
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
                                    + ''.join(art_badge_variables(BADGES % view, item) for view, item in FOCUSED.items())
                                    + focused_variables(), 1),
                  '</includes>')


TIMER_START, TIMER_END = '    <!-- Silo Skyline library (tools/build_library.py) -->\n', '    <!-- end Silo Skyline library -->\n'
# After a sort change, the grid's top once the re-sorted list is in: a second
# at least (the change reaches the grid on a later frame) and until it has
# stopped updating (a big library takes longer), not a fixed wait.
# Browse, or its copy for a collection's or a genre's titles.
BROWSE_ACTIVE = '[Window.IsActive(%d) | Window.IsActive(%d)]' % (WINDOW_ID, COLLECTION_WINDOW)
# Neither of the two timers below takes focus from the side menu: it waits until that has closed, as asked both when it
# starts and when it ends (the menu can open in between). A view chosen in the menu does close it.
MENU_OPEN = 'ControlGroup(%d).HasFocus' % MENU_ID
MENU_FREE = '[!%s | String.IsEqual(Window(Home).Property(silo.browse.focusview),view)]' % MENU_OPEN
TIMERS = '''    <timer>
        <name>silo_sort_top</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.browse.resort),1) + !%(menu)s</start>
        <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(silo_sort_top),1) + !Container(%(grid)d).IsUpdating + !Container(%(hero)d).IsUpdating + !Container(%(list)d).IsUpdating | %(menu)s | !%(window)s</stop>
%(tops)s        <onstop condition="!%(menu)s">ClearProperty(silo.browse.jump,home)</onstop>
        <onstop condition="!%(menu)s">ClearProperty(silo.browse.resort,home)</onstop>
    </timer>
    <timer>
        <name>silo_browse_view_focus</name>
        <description>Browse's view takes focus once its titles are in, after opening or choosing it (Kodi can't focus an empty list)</description>
        <start reset="true">%(window)s + !String.IsEmpty(Window(Home).Property(silo.browse.focusview)) + %(free)s + [%(ready)s]</start>
        <stop>true</stop>
%(focus)s        <onstop condition="%(free)s">ClearProperty(silo.browse.focusview,home)</onstop>
    </timer>
    <timer>
        <name>silo_browse_empty_focus</name>
        <description>No titles to focus for a second (not still loading): the empty page's button</description>
        <start reset="true">%(window)s + !String.IsEmpty(Window(Home).Property(silo.browse.focusview)) + Control.IsVisible(%(all)d)</start>
        <stop>!%(window)s | !Control.IsVisible(%(all)d) | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(silo_browse_empty_focus),1)</stop>
        <onstop condition="%(window)s + Control.IsVisible(%(all)d)">SetFocus(%(all)d)</onstop>
        <onstop condition="%(window)s + Control.IsVisible(%(all)d)">ClearProperty(silo.browse.focusview,home)</onstop>
    </timer>
''' % {'all': SHOW_ALL_ID, 'menu': MENU_OPEN, 'free': MENU_FREE, 'grid': GRID_ID, 'hero': HERO_ID, 'list': LIST_VIEW_ID, 'window': BROWSE_ACTIVE,
       'ready': ' | '.join('[%s + Integer.IsGreater(Container(%d).NumItems,0) + !Container(%d).IsUpdating]' % (view_is(v), c, c)
                           for _, v, c in VIEWS),
       # A letter chosen in another sort: to its first title instead.
       'tops': ''.join('        <onstop condition="%s + !%s + %s + %sString.IsEmpty(%s)">%s</onstop>\n' % (BROWSE_ACTIVE, MENU_OPEN, c, no, JUMP, a)
                       for no, action in (('', 'SetFocus(%d,0,absolute)'),
                                          ('!', 'NotifyAll(silokodi,jump.%%d.$INFO[%s])' % JUMP))
                       for c, a in focus_view(action)),
       # Not when it has it already (opened with its titles still there): it may have been moved in since.
       'focus': ''.join('        <onstop condition="%s + %s + %s + !Control.HasFocus(%d) + %sString.IsEqual(%s,top)">%s</onstop>\n'
                        % (BROWSE_ACTIVE, MENU_FREE, view_is(view), control, no, 'Window(Home).Property(silo.browse.focusview)', action % control)
                        for no, action in (('!', 'SetFocus(%d)'), ('', 'SetFocus(%d,0,absolute)')) for _, view, control in VIEWS)
       # But Kodi takes a list opened again in another sort to the title it had last, wherever that is now (Recently
       # Added at its oldest): further down than anyone moves in that moment, it goes to its top.
       + ''.join('        <onstop condition="%s + %s + %s + String.IsEqual(%s,top) + Integer.IsGreater(Container(%d).CurrentItem,%d)">'
                 'SetFocus(%d,0,absolute)</onstop>\n' % (BROWSE_ACTIVE, MENU_FREE, view_is(view), 'Window(Home).Property(silo.browse.focusview)',
                                                        control, on_screen, control)
                 for (_, view, control), on_screen in zip(VIEWS, (WALL_ROWS * VIEW_COLS['grid'][0], 2 * VIEW_COLS['hero'][0], LIST_ROWS)))}
# A list from KodiConnectForSilo can still be loading as the window opens, and
# Kodi can't focus an empty list (its onload SetFocus fails and focus is
# lost): focus each one once it has items, unless something of it has focus.
FOCUS_WHEN_LOADED = ([('collections', 56), ('collection', 55), ('genres', GENRES_ID)]
                     + [(key, list_id) for key, (_, list_id) in PERSONAL.items()])
TIMERS += ''.join('''    <timer>
        <name>silo_focus_%(key)s</name>
        <start reset="true">[Window.IsActive(%(window)d) | Window.IsActive(%(other)d)] + !System.HasActiveModalDialog + !Window.IsActive(movieinformation) + String.IsEqual(Window(Home).Property(silo.browse.type),%(key)s) + !String.IsEmpty(Window(Home).Property(silo.browse.list)) + Integer.IsGreater(Container(%(id)d).NumItems,0) + !Control.HasFocus(%(id)d) + !Control.HasFocus(%(az)d)%(films)s%(also)s</start>
        <stop>true</stop>
        <onstop condition="[Window.IsActive(%(window)d) | Window.IsActive(%(other)d)] + !System.HasActiveModalDialog + !Window.IsActive(movieinformation) + !Control.HasFocus(%(id)d)%(also)s%(films)s">SetFocus(%(id)d)</onstop>
    </timer>
''' % {'key': key, 'id': list_id, 'window': WINDOW_ID, 'other': COLLECTION_WINDOW, 'az': AZ_ID,
       # A collection's hero has its Shuffle, which keeps the focus it's given.
       'also': ' + !Control.HasFocus(%d)' % COLLECTION_SHUFFLE_ID if key == 'collection' else '',
       # A box set's films, under the box sets.
       'films': ' + !Control.HasFocus(%d)' % SET_FILMS_ID if key == 'boxsets' else ''}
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
    # Each list's titles move in as the page opens, or as they come.
    body, lists = re.subn(r'\n        <control type="(?:panel|list)" id="(\d+)">', lambda m: m.group(0) + list_arrives(int(m.group(1))), body)
    assert lists >= 11, lists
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
