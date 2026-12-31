"""Write xml/Home.xml: the Silo TV apps' Skyline home for Kodi.

    python3 tools/build_home.py

Layout (Silo TV's 960-unit grid doubled to 1920x1080):
- a top menu bar: Silo, then Search, Home, a tab per library type, Settings;
- the focused title's artwork crisp in the top right, fading toward the left
  and bottom (media/silo/home_open_mask.png);
- a marquee bottom-left of it: clear logo or title, a meta line, and on the
  pages that aren't Silo's libraries two lines of plot; it never takes focus;
- a band of rows below that owns all focus, filled from the pages and rows
  KodiConnectForSilo publishes as Home window properties (silo.*).
"""
import os
import re
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from build_music import IS_PLAYING, NOW, now_playing
from skyline_common import (FULL_DROP, FULL_LATE, FULL_LATE_WAIT, FULL_TIME, arrives, has_tagline, length_values, held, BACKGROUND, BADGE_OUTLINE, CAST, CLOCK_W, HERO_META, HINT_DIM, PAGE_CLOCK_Y, PLOT, clock, RATING_SHOWN, ROOT, RT_MARKS,
                            SAFE_X, SUB_DIM, TEXT, TEXT_DIM, TITLE_DIM, art_badge_values, dv_values,
                            empty_message, episodes_left, focus_sheen, focus_zoom, outlined_badge, spinner, watched_disc,
                            watched_veil, write_section,
                            YOUTUBE_TV)

# Pages with a tab in the bar, then 'custom': the rows of an item of the viewer's own.
TABBED = ('home', 'movies', 'series', 'requests', 'tv', 'recents', 'music')
PAGES = TABBED + ('custom',)
TAB_LABELS = {'home': 'Home', 'movies': 'Movies', 'series': 'Shows', 'requests': 'Requests', 'tv': 'TV',
              'recents': 'Recents', 'music': 'Music'}
MAX_ROWS = 12
# The viewer's own items in the bar (KodiConnectForSilo's menu.py, edited on build_menu.py's page): how many, and
# rows on an item's page. The bar's room beside the built-in buttons fits one shown by its name (custom_button_max:
# 124 px with every built-in button showing) or two shown as icons (CUSTOM_ICON_W); more fit with a tab hidden,
# else the bar scrolls to them.
CUSTOM_SLOTS = 2
WIDGETS = 6
CUSTOM_ICON_W = 58
CUSTOM_IDS = list(range(9031, 9031 + CUSTOM_SLOTS))
TV_TAB = 9006  # Live TV's page (the fifth tab), when Kodi has TV channels
assert TV_TAB == 9002 + TABBED.index('tv')
# Recents (Sky OS 2.0's): what you were watching (catch-up, kept highlights,
# Silo titles), your channels and the places you opened (KodiConnectForSilo's
# recents.py), when the add-on has it. An icon left of Home, as Sky's tab:
# with its label the bar no longer fits a custom item beside the other buttons.
RECENTS_TAB = 9002 + TABBED.index('recents')
HIDE_RECENTS = 'SkylineHideRecentsTab'
RECENTS_SHOWN = '!String.IsEmpty(Window(Home).Property(silo.recents.1.path)) + !Skin.HasSetting(%s)' % HIDE_RECENTS
# Music: the music add-on's rows (KodiConnectForSilo's musicrows.py), when it's installed. An icon after the custom items, beside Cameras.
MUSIC_TAB = 9002 + TABBED.index('music')
HIDE_MUSIC = 'SkylineHideMusicTab'
MUSIC_THERE = '!String.IsEmpty(Window(Home).Property(silo.music.there))'
MUSIC_SHOWN = MUSIC_THERE + ' + !Skin.HasSetting(%s)' % HIDE_MUSIC
TAB_ICONS = {'recents': 'silo/menu_history.png', 'music': 'silo/bar_music.png'}  # tabs drawn as an icon, not their label
# Tabs the viewer can hide in Skyline's settings, giving their room to the custom items.
HIDE_TV, HIDE_REQUESTS = 'SkylineHideTvTab', 'SkylineHideRequestsTab'
HIDE_MOVIES, HIDE_SHOWS = 'SkylineHideMoviesTab', 'SkylineHideShowsTab'
# YouTube: a bar button, not a page. It opens the YouTube add-on's own TV
# interface (version 8+, laid out like the YouTube TV app), when the add-on is on.
YOUTUBE_TAB = 9013  # after the tabs' ids (9002 + TABBED's index)
HIDE_YOUTUBE = 'SkylineHideYouTubeTab'
YOUTUBE_LABEL = 'YouTube'
YOUTUBE_SHOWN = YOUTUBE_TV + ' + !Skin.HasSetting(%s)' % HIDE_YOUTUBE
# Cameras: an icon button beside Settings (build_cameras.py's page, 1185), when
# KodiConnectForSilo has a camera server's cameras.
CAMERAS_TAB = 9014
HIDE_CAMERAS = 'SkylineHideCamerasTab'
CAMERAS_THERE = '!String.IsEmpty(Window(Home).Property(silokodi.cam.count))'
CAMERAS_SHOWN = CAMERAS_THERE + ' + !Skin.HasSetting(%s)' % HIDE_CAMERAS
# Home: an icon button beside Cameras (build_house.py's panel, 1178), when
# KodiConnectForSilo's camera server answers with the house's values.
HOUSE_TAB = 9012
HIDE_HOUSE = 'SkylineHideHouseTab'
HOUSE_THERE = '!String.IsEmpty(Window(Home).Property(silokodi.house.on))'
HOUSE_SHOWN = HOUSE_THERE + ' + !Skin.HasSetting(%s)' % HIDE_HOUSE
# The bar's buttons that can be moved (the Customise menu page), in their usual order: Recents before Home, as Sky's; the
# viewer's own items (own1, own2) after YouTube. KodiConnectForSilo's barorder.py has the same list.
BAR_USUAL = ('recents', 'home', 'movies', 'series', 'requests', 'tv', 'youtube') + tuple(
    'own%d' % (slot + 1) for slot in range(CUSTOM_SLOTS)) + ('music', 'cameras', 'house')
BAR_IDS = dict([(page, 9002 + TABBED.index(page)) for page in TABBED] + [('own%d' % (slot + 1), CUSTOM_IDS[slot]) for slot in range(CUSTOM_SLOTS)],
               youtube=YOUTUBE_TAB, cameras=CAMERAS_TAB, house=HOUSE_TAB)
BAR_PLACE = 9100  # the group in each place of the bar: +1 to 12, whichever button it holds; +0 Search's, then Settings' and Power's
BAR_LOADED = 'silo.bar.%d'  # which button Home's bar has there, as SkylineBar<n> was when it loaded
BAR_KEPT_PLACES = {9001: BAR_PLACE, 9009: BAR_PLACE + len(BAR_USUAL) + 1, 9010: BAR_PLACE + len(BAR_USUAL) + 2}
HOME_CARDS = 20   # cards in a published row (KodiConnectForSilo rows.CARDS): each adds ~9 ms to Home's load
# Pages whose rows are KodiConnectForSilo's published cards.
PUBLISHED_PAGES = ('home', 'movies', 'series', 'requests', 'tv', 'recents', 'music')
# Home's, Movies' and Series' first rows are published cards written into
# Home.xml (at hand the moment the page opens); the rest are playlist files
# KodiConnectForSilo writes (row()), which Kodi lists in a few ms. Published
# cards cost Home's load at Kodi's start (Home stays loaded), and more than
# in proportion: Kodi took 6 s with four rows a page on a TV box, 16 s with
# all 34. Through the plugin instead, each row was a Python run: Movies' and
# Series' pages took 2-3 s to fill, Home's lower rows 8 s.
PUBLISHED_ROWS = {'home': 4, 'movies': 4, 'series': 4}
HOME_ROWS = 18  # Silo's Home rows (its admin's choice)
POSTER_ONLY = ('requests',)  # Silo's request rows are all posters
# Cards per published row: every slot is parsed as the skin loads (on a SHIELD,
# 2,200 slots took 25 s; Home's 600, 1 s), so other pages show fewer.
PAGE_CARDS = {'home': HOME_CARDS, 'movies': HOME_CARDS, 'series': HOME_CARDS}
OTHER_CARDS = 12
HOME_CARD_FIELDS = ('type', 'dbid', 'card.title', 'card.sub', 'card.wide_sub', 'hero.title', 'hero.meta',
                    'hero.facts', 'rating.imdb', 'rating.tmdb', 'rating.rtcritic',
                    'hero.detail', 'hero.tagline', 'plot', 'mpaa', 'badge1', 'badge2', 'badge3', 'dv', 'tint', 'percent', 'playcount',
                    'episodes_left', 'new', 'left', 'dismiss', 'rank', 'place', 'art.poster', 'art.landscape', 'art.still', 'art.fanart', 'art.clearlogo', 'request.type', 'request.tmdb',
                    'status.tint',
                    'request.library', 'request.state', 'request.more', 'request.logo', 'request.from', 'request.to',
                    'tv.play', 'tv.logo')
# The fields a page's cards can have, written into Home.xml for every slot:
# only Requests' cards carry a request or its status, and Requests' rows are
# all posters (no wide caption or art). Each unused field cost every Home card.
# Only the TV page's cards carry a channel (tv.*, KodiConnectForSilo's tvrows.py
# and iplayer.py), and only its channel logo reads hero.meta (SiloTvLogo).
TV_ONLY = ('tv.', 'hero.meta')
PAGE_FIELDS = {
    'home': tuple(f for f in HOME_CARD_FIELDS if not f.startswith(('request.', 'status.') + TV_ONLY)),
    # A library's rows: no request, chart rank or TV channel.
    'movies': tuple(f for f in HOME_CARD_FIELDS if not f.startswith(('request.', 'status.') + TV_ONLY)
                    and f not in ('rank', 'place')),
    'requests': tuple(f for f in HOME_CARD_FIELDS if not f.startswith(TV_ONLY)
                      and f not in ('card.wide_sub', 'hero.tagline', 'art.landscape', 'art.still', 'episodes_left', 'new', 'left',
                                    'dismiss', 'rank', 'place')),
    # The TV page's cards (KodiConnectForSilo's tvrows.py): a match or a
    # channel, what OK does (tv.play), how far through it is, and its
    # picture's tint (the playlist server's), for the backdrop's wash.
    'tv': ('type', 'card.title', 'card.sub', 'card.wide_sub', 'hero.title', 'hero.meta', 'hero.facts', 'hero.detail', 'plot',
           'percent', 'left', 'tint',
           'art.landscape', 'art.fanart', 'tv.play', 'tv.logo', 'tv.recent', 'tv.tag',
           # an iPlayer Continue watching card's programme: its menu's Remove (KodiConnectForSilo)
           'tv.iplayer',
           # an iPlayer card Kodi has played: the watched tick (KodiConnectForSilo's iplayer.watched)
           'playcount'),
}
PAGE_FIELDS['series'] = PAGE_FIELDS['movies']
# Recents' cards (KodiConnectForSilo's recents.py): the TV page's, a Silo
# title's type, dbid and dismiss (for its card menu), and the hero's buttons:
# the first's label (Resume, Watch, Open; tv.play is what it does), From the
# beginning's action and Remove's. A Silo title's hero is Home's: its logo,
# age rating, tagline or detail line (when it aired, who's in it), quality badges
# and ratings; the others' detail line says when they were last watched or opened.
# hero.ends: when it would end, resumed now (OK plays it from here).
PAGE_FIELDS['recents'] = ('type', 'dbid', 'dismiss', 'card.title', 'card.sub', 'card.wide_sub', 'hero.title',
                          'hero.facts', 'hero.ends', 'hero.detail', 'hero.tagline', 'plot', 'percent', 'left', 'tint',
                          'art.landscape', 'art.fanart', 'art.clearlogo', 'mpaa', 'badge1', 'badge2', 'badge3', 'dv', 'rating.imdb', 'rating.tmdb',
                          'rating.rtcritic', 'tv.play', 'tv.logo', 'tv.recent', 'tv.tag', 'tv.icon', 'recents.verb',
                          'recents.start', 'recents.remove',
                          # A place's own preview (recents.py place_preview, place_previews here), and
                          # hero.kind 'house': the Home page's sky as the hero's picture (HOUSE_HERO).
                          'place.kind', 'place.badge1', 'place.badge2', 'place.score', 'hero.kind')
# Music's cards: a cover, what OK opens (music.path, a page of the add-on's) or plays (music.play), and the page's colour.
PAGE_FIELDS['music'] = ('type', 'card.title', 'card.sub', 'hero.title', 'hero.facts', 'art.poster', 'tint', 'music.path', 'music.play')
# Pages drawn as the TV page: its cards (LANDSCAPE_TV), the channel's logo
# above a smaller title, and their own buttons under the hero.
TV_LOOK_PAGES = ('tv', 'recents')
# Rows a page can show; Requests has the profile's requests on the way, Silo's Discover rows (six
# title rows, then Studios, Networks and Genres) and the requests in the library, and every slot costs
# Home.xml size.
# Silo's libraries have 6 rows each: fewer slots keep Home.xml quick to load.
# TV: KodiConnectForSilo's Recent channels, up to six guide groups (Freeview and Match day
# both fit on a match day), Coming up live, Catch up and My teams. Recents: Pick Up Where
# You Left Off, Channels and Places.
PAGE_ROWS = {'home': HOME_ROWS, 'movies': 8, 'series': 8, 'requests': 12, 'tv': 15, 'recents': 3, 'music': 7, 'custom': WIDGETS}


def published(page, slot):
    """Whether a page's row slot holds published cards, not a path to load."""
    return page in PUBLISHED_PAGES and slot <= PUBLISHED_ROWS.get(page, slot)


def rows_of(page):
    return PAGE_ROWS.get(page, MAX_ROWS)
LOOKAHEAD = 4  # rows a move may skip over when they are empty


def lookahead(page):
    """LOOKAHEAD, but all of a custom item's rows: any of its widgets may be empty."""
    return WIDGETS if page == 'custom' else LOOKAHEAD


BAR_TOP = 56
ROWS_TOP = 592             # row titles sit where Silo's do (Silo TV, October 2026)
HERO_ROOM = 80             # the rows slide down this far while Recents' hero buttons have focus
ART_W, ART_H = 1600, 900   # the hero's artwork, from the top right corner (hero_art)
# The hero's logo, its foot at LOGO_FOOT whatever its height. Narrower than the plot: the artwork is brighter up there.
LOGO_W, LOGO_H, LOGO_FOOT = 760, 215, 360
# With no plot (IsSiloArtHero) half its room goes to the logo, a fifth larger from the same top; the name and the info line
# are that much lower, and the cast and the badges as much higher.
PLOT_ROOM = 80
LOGO_MORE = PLOT_ROOM // 2
OPEN_LOGO_W, OPEN_LOGO_H = 900, LOGO_H + LOGO_MORE
BADGES_TOP = 548
# The hero's buttons in the badges' place: Home's, Movies' and Shows' (no plot), and Recents' under one.
HERO_BUTTONS_TOP, RECENTS_BUTTONS_TOP = BADGES_TOP - PLOT_ROOM + LOGO_MORE + 4, 554
# As in Silo, the row band shows the focused row and a sliver of the next
# row's title, never its cards. Each row is the band's full height with its
# content in the top ROW_PITCH, and rows overlap by the rest (a negative
# item gap): Kodi scrolls a grouplist just far enough to show the focused
# row whole, which puts it at the top and the next title, all of it, in the
# last 54 px (just below a poster row's captions; Silo shows half of it).
BAND_H = 1080 - ROWS_TOP
ROW_PITCH = BAND_H - 54
# Cards sit this far below their row's title: closer than Silo's (96), for the next title's room.
CARDS_TOP = 68

# Cards as Silo TV draws them: dense posters (88x132 units) and backdrops
# (180x101), each with a title and a second line beneath.
POSTER = {'name': 'Poster', 'width': 176, 'height': 264, 'gap': 40, 'mask': 'silo/card_poster_mask.png', 'rim': 'silo/card_poster_rim.png',
          'art': '$VAR[SiloPosterArt]', 'sub': '$VAR[SiloCardYear]', 'radius': 18}
LANDSCAPE = {'name': 'Landscape', 'width': 360, 'height': 202, 'gap': 40, 'mask': 'silo/card_landscape_mask.png', 'rim': 'silo/card_landscape_rim.png',
             'art': '$VAR[SiloLandscapeArt]', 'sub': '$VAR[SiloCardEpisode]', 'radius': 20,
             # As Silo's web app: a third line, and the show's name always bright.
             'status': '$VAR[SiloCardStatus]', 'bright': True}
# The TV page's card (KodiConnectForSilo's tvrows.py): the landscape card with
# a channel's parts (the playing channel's video, its logo, LIVE or UPCOMING).
# Only the TV page's cards carry a channel (home.tv.*), so other rows' cards
# leave those parts out: Kodi copies a row's layout for every card it draws.
# A TV card is always a published card, so it has no New Episode tab or
# Kodi resume bar either.
LANDSCAPE_TV = dict(LANDSCAPE, name='LandscapeTv', tv=True)
# Music's: a square cover, as tall as a poster.
COVER = {'name': 'Cover', 'width': 264, 'height': 264, 'gap': 32, 'mask': 'silo/card_square_mask.png', 'rim': 'silo/card_square_rim.png'}
# A grid's poster (the request browse page): six to a row, as Browse's.
GRID_POSTER = dict(POSTER, name='GridPoster', width=256, height=384)
# A ranked row's card (Netflix's Top 10): a numeral, then the poster.
CAPTION_H = 76             # title and second line under a card
WATCHED = 'Integer.IsGreater(ListItem.PlayCount,0) | !String.IsEmpty(ListItem.Property(home.playcount))'
RANKED = '[!String.IsEmpty(ListItem.Property(home.rank)) | !String.IsEmpty(ListItem.Property(silo.rank))]'
# A ranked card has no New Episode tab, so its numeral is always in one place.
NEW_EPISODE = '[!String.IsEmpty(ListItem.Property(home.new)) | !String.IsEmpty(ListItem.Property(silo.new))] + !' + RANKED
NEW_H = 30


def new_tag(card, indent=24):
    """Netflix's New Episode tab across a landscape card's foot: a show you've
    started with an episode you haven't watched that aired this week
    (KodiConnectForSilo's silo.new). A poster says it under its title instead
    (SiloCardYear), so its own next-episode banner shows."""
    pad = ' ' * indent
    return '''
%(p)s<control type="group">
%(p)s    <left>%(x)d</left><top>%(y)d</top>
%(p)s    <visible>%(visible)s</visible>
%(p)s    <!-- Outlined, as the hero's 4K and Dolby Vision badges, over a
%(p)s         faint dark fill so it reads on bright artwork. -->
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <texture border="8" colordiffuse="8C000000">silo/badge_solid.png</texture>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <texture border="8" colordiffuse="%(outline)s">silo/badge_outline.png</texture>
%(p)s    </control>
%(p)s    <control type="label">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <align>center</align><aligny>center</aligny>
%(p)s        <font>silo_badge</font>
%(p)s        <textcolor>%(text)s</textcolor>
%(p)s        <label>NEW EPISODE</label>
%(p)s    </control>
%(p)s</control>''' % {'outline': BADGE_OUTLINE, 'p': pad, 'x': 16, 'y': 6 + card['height'] - 10 - NEW_H, 'w': card['width'] - 20, 'h': NEW_H,
                       'visible': NEW_EPISODE, 'text': TEXT}


RANK = '$INFO[ListItem.Property(home.rank)]$INFO[ListItem.Property(silo.rank)]'



def rank_numeral(card, indent=24):
    """Netflix's Top 10: the title's place in a ranked row (KodiConnectForSilo's
    rank), a big numeral in the poster's bottom-left corner, in the same
    place on every card (a ranked card has no New Episode tab)."""
    pad = ' ' * indent
    return '''
%(p)s<control type="label">
%(p)s    <left>16</left><top>%(y)d</top>
%(p)s    <width>%(w)d</width><height>110</height>
%(p)s    <aligny>bottom</aligny>
%(p)s    <font>silo_rank</font>
%(p)s    <textcolor>FFEDEDED</textcolor>
%(p)s    <shadowcolor>E6000000</shadowcolor>
%(p)s    <label>%(rank)s</label>
%(p)s    <visible>%(ranked)s</visible>
%(p)s</control>''' % {'p': pad, 'y': 6 + card['height'] - 110 - 16, 'w': card['width'], 'rank': RANK, 'ranked': RANKED}


# Fonts (Inter, as the Silo apps use); Font.xml gets these between markers.
FONTS = [  # name, file, size, and line spacing when not Kodi's
    ('silo_tab', 'Inter-SemiBold.ttf', 30),
    ('silo_row', 'Inter-Bold.ttf', 34),
    ('silo_title', 'Inter-Bold.ttf', 76),
    ('silo_osd_title', 'Inter-Bold.ttf', 46),  # the player's episode or film title
    ('silo_song', 'Inter-Bold.ttf', 40),  # a song's, an album's or a playlist's name, on two lines (build_music.py)
    ('silo_tv_title', 'Inter-Bold.ttf', 60),  # the TV page's hero: a match's long title, on two lines
    # silo_tv_title in a textbox (YouTube's hero): a textbox draws only whole lines at the font's height,
    # which at Kodi's spacing cut the second line's descenders ("Biggest").
    ('silo_tv_title_spaced', 'Inter-Bold.ttf', 60, 1.1),
    ('silo_meta', 'Inter-Medium.ttf', 28),
    ('silo_plot', 'Inter-Regular.ttf', 28),
    ('silo_detail', 'Inter-Medium.ttf', 24),
    ('silo_bio', 'Inter-Regular.ttf', 25),  # a person's biography, as Silo's Apple TV app
    ('silo_badge', 'Inter-SemiBold.ttf', 20),
    ('silo_card_title', 'Inter-SemiBold.ttf', 26),
    ('silo_card_sub', 'Inter-Medium.ttf', 24),
    # silo_card_title for a title cut at two lines: a textbox draws the start of the line after the last it holds,
    # and at Kodi's spacing a g on the second line and the top of a | on the third leave no row between them.
    ('silo_card_title_spaced', 'Inter-SemiBold.ttf', 26, 1.15),
    ('silo_wordmark', 'Inter-Bold.ttf', 44),
    ('silo_mono', 'NotoMono-Regular.ttf', 21),  # System info's columns (build_frame.py)
    ('silo_key', 'Inter-Medium.ttf', 40),
    ('silo_lyric', 'Inter-SemiBold.ttf', 38),  # a song's words (build_music.py), and the line being sung
    ('silo_lyric_sung', 'Inter-Bold.ttf', 46),
    ('silo_rank', 'Inter-Bold.ttf', 96),  # a Top 10 row's numerals (Netflix)
    # The YouTube add-on's own windows (version 8: its TV interface and its player
    # overlay) take a skin's font named youtube_<role> for each of their roles, else
    # the nearest by size; Skyline's Inter files carry no bold style, so name them.
    ('youtube_hero_title', 'Inter-Bold.ttf', 50),
    ('youtube_hero_plot', 'Inter-Regular.ttf', 27),
    ('youtube_screen_title', 'Inter-Bold.ttf', 27),
    ('youtube_row_title', 'Inter-Bold.ttf', 33),
    ('youtube_tile_title', 'Inter-SemiBold.ttf', 25),
    ('youtube_tile_meta', 'Inter-Medium.ttf', 23),
    ('youtube_rail', 'Inter-SemiBold.ttf', 30),
    ('youtube_badge', 'Inter-SemiBold.ttf', 20),
    ('youtube_title', 'Inter-Bold.ttf', 30),
    ('youtube_meta', 'Inter-Medium.ttf', 28),
    ('youtube_tab', 'Inter-SemiBold.ttf', 30),
    ('youtube_item_title', 'Inter-SemiBold.ttf', 27),
    ('youtube_item_meta', 'Inter-Medium.ttf', 24),
    ('youtube_item_text', 'Inter-Regular.ttf', 27),
]


def prop(name):
    return 'Window(Home).Property(%s)' % name


def page_visible(page):
    current = prop('silo.page')
    if page == 'home':
        return '[String.IsEmpty(%s) | String.IsEqual(%s,home)]' % (current, current)
    return 'String.IsEqual(%s,%s)' % (current, page)


def list_id(page_index, slot, landscape):
    return 5000 + 100 * page_index + (50 if landscape else 0) + slot


def styles(page):
    """A row slot's lists: a poster and a landscape list (only the one for the
    row's style shows, so only its path loads), or, for published cards, one
    list that draws either style. Published cards are written into Home.xml,
    so a second list doubled what Kodi parses as the skin loads."""
    return (False,) if page in PUBLISHED_PAGES else (False, True)


def home_waiting(row):
    """Home before a row has focus, showing its published row `row`'s first
    card (row 1's, or row 2's when row 1 has none)."""
    condition = ('String.IsEmpty(%s) + [String.IsEqual(%s,home) | String.IsEmpty(%s)] + Integer.IsGreater(%s,0)'
                 % (prop('silo.row'), prop('silo.page'), prop('silo.page'), prop('silo.home.%d.cards' % row)))
    return condition if row == 1 else condition + ' + !Integer.IsGreater(%s,0)' % prop('silo.home.1.cards')


def waiting_rows():
    """[(condition, list id)]: on a page other than Home, before any row has
    had focus, the hero shows the selected item of the page's first loaded
    row (Kodi gives a list's item without focus), not a black hero. The
    first showing one: Requests' first is the requests on the way, often none,
    and Kodi gives no item for a hidden list."""
    out = []
    for index, page in enumerate(PAGES):
        if page == 'home':
            continue
        # Each stands aside for the page's rows before it: an expression ORs
        # them all (HasSiloHeroTmdb showed a later row's rating mark beside an
        # episode's empty one), while a variable takes the first that holds.
        before = []
        for slot in (1, 2):
            for landscape in styles(page):
                target = list_id(index, slot, landscape)
                ready = '%s + Integer.IsGreater(Container(%d).NumItems,0)' % (shown(target), target)
                out.append(('String.IsEmpty(%s) + %s + %s%s' % (
                    prop('silo.row'), page_visible(page), ready, ''.join(' + ![%s]' % b for b in before)), target))
                before.append(ready)
    return out


def card_layout(card, focused, control_id=None, near=None):
    """A row's card: the shared include from Includes_SiloCards.xml (a
    focused card is told its list's id), which keeps Home.xml small. near:
    when the card's artwork shows (rows_near), else always."""
    if not focused:
        if near:
            return ('\n                    <include content="SiloCard%s"><param name="near" value="%s" /></include>'
                    % (card['name'], near))
        return '\n                    <include>SiloCard%s</include>' % card['name']
    return ('\n                    <include content="SiloCardFocused%s"><param name="id" value="%d" /></include>'
            % (card['name'], control_id))


def published_item(prefix, page):
    """One card slot of a published row: its page's fields from the Home window."""
    return ('\n                        <item><label>$INFO[Window(Home).Property(%s.label)]</label>' % prefix +
            ''.join('<property name="home.%s">$INFO[Window(Home).Property(%s.%s)]</property>' % (field, prefix, field)
                    for field in PAGE_FIELDS.get(page, HOME_CARD_FIELDS)) +
            '<visible>!String.IsEmpty(Window(Home).Property(%s.type))</visible></item>' % prefix)


def write_card_includes():
    """The card includes every row (Home, Search, More Like This) uses."""
    includes = ''.join('''
    <include name="SiloCard%(name)s">
        <param name="near" default="true" />
        <definition>%(normal)s
        </definition>
    </include>
    <include name="SiloCardFocused%(name)s">
        <param name="id" />
        <param name="near" default="true" />
        <definition>%(focused)s
        </definition>
    </include>''' % {'name': card['name'], 'normal': card_body(card, False, near='$PARAM[near]'),
                     'focused': card_body(card, True, near='$PARAM[near]')}
                       for card in (POSTER, LANDSCAPE, LANDSCAPE_TV, GRID_POSTER)) + '''
    <include name="SiloCardBrand">%s
    </include>
    <include name="SiloCardFocusedBrand">
        <param name="id" />
        <definition>%s
        </definition>
    </include>
    <include name="SiloCardCover">
        <param name="near" default="true" />
        <definition>%s
        </definition>
    </include>
    <include name="SiloCardFocusedCover">
        <param name="id" />
        <definition>%s
        </definition>
    </include>''' % (brand_body(False), brand_body(True), cover_body(False), cover_body(True))
    with open(os.path.join(ROOT, 'xml', 'Includes_SiloCards.xml'), 'w') as handle:
        handle.write('<?xml version="1.0" encoding="UTF-8"?>\n<!-- Generated by tools/build_home.py: Silo\'s cards, '
                     'shared by every row. -->\n<includes>%s\n</includes>\n' % includes)
    path = os.path.join(ROOT, 'xml', 'Includes.xml')
    text = open(path).read()
    if 'Includes_SiloCards.xml' not in text:
        text = text.replace('\t<include file="Includes_Home.xml" />',
                            '\t<include file="Includes_Home.xml" />\n\t<include file="Includes_SiloCards.xml" />', 1)
        with open(path, 'w') as handle:
            handle.write(text)


# A TV card showing its channel's logo hides the picture slot: the slot's
# grey placeholder isn't masked, and showed as white corners round the tile.
# A Recents place drawing its own preview (place.kind: no picture, no logo) hides it too.
NO_TV_LOGO = ('[!String.IsEmpty(ListItem.Property(home.art.landscape)) | [String.IsEmpty(ListItem.Property(home.tv.logo))'
              ' + String.IsEmpty(ListItem.Property(home.place.kind))]]')


def tv_logo(card, near=None):
    """A TV page card with no picture (KodiConnectForSilo's tvrows.py): its
    channel's logo, centred on a dark tile at the logo's own shape; cropped
    to fill a landscape card, a logo is a mess."""
    shown = ('!String.IsEmpty(ListItem.Property(home.tv.logo)) + String.IsEmpty(ListItem.Property(home.art.landscape))'
             ' + String.IsEmpty(ListItem.Property(home.tv.icon))')
    # A Recents place with nothing of its own to show (KodiConnectForSilo's tv.icon):
    # its icon big in the middle of a tile of its colour (tint), not the corner badge.
    badge = ('!String.IsEmpty(ListItem.Property(home.tv.logo)) + !String.IsEmpty(ListItem.Property(home.art.landscape))'
             ' + String.IsEmpty(ListItem.Property(home.tv.icon))')
    place = '!String.IsEmpty(ListItem.Property(home.tv.icon))'
    if near:
        shown += ' + ' + near
        badge += ' + ' + near
        place += ' + ' + near
    # The playing channel's card plays it (Sky Stream's Recent channels), the logo over it.
    playing = TV_CARD_PLAYING % TV_PAGE
    video = '''
                        <control type="videowindow">
                            <left>6</left><top>6</top>
                            <width>%d</width><height>%d</height>
                            <visible>%s</visible>
                        </control>''' % (card['width'], card['height'], playing)
    # Kodi can't round a video window: its corners are covered with the page as it
    # is there, the page's colour and over it the tint wash at its strength under
    # the row (tint_wash.png: about 58 left, 79 right), so the card stays rounded.
    r = 20
    for corner, x, y, side in (('tl', 6, 6, 'left'), ('tr', 6 + card['width'] - r, 6, 'right'),
                               ('bl', 6, 6 + card['height'] - r, 'left'),
                               ('br', 6 + card['width'] - r, 6 + card['height'] - r, 'right')):
        video += '''
                        <control type="image">
                            <left>%(x)d</left><top>%(y)d</top><width>%(r)d</width><height>%(r)d</height>
                            <texture colordiffuse="%(bg)s">silo/video_corner_%(c)s.png</texture>
                            <visible>%(playing)s</visible>
                        </control>
                        <control type="image">
                            <left>%(x)d</left><top>%(y)d</top><width>%(r)d</width><height>%(r)d</height>
                            <texture colordiffuse="$VAR[SiloHeroTint]">silo/video_corner_wash_%(side)s_%(c)s.png</texture>
                            <visible>%(playing)s + $EXP[HasSiloTint]</visible>
                        </control>''' % {'x': x, 'y': y, 'r': r, 'c': corner, 'side': side, 'bg': BACKGROUND,
                                         'playing': playing}
    return video + '''
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" colordiffuse="FF24262B">colors/white.png</texture>
                            <visible>%(shown)s</visible>
                        </control>
                        <control type="image">
                            <left>%(lx)d</left><top>%(ly)d</top>
                            <width>%(lw)d</width><height>%(lh)d</height>
                            <texture background="true">$INFO[ListItem.Property(home.tv.logo)]</texture>
                            <aspectratio>keep</aspectratio>
                            <visible>%(shown)s</visible>
                        </control>
                        <!-- With a picture, the channel's logo at its top left, straight on the
                             picture with no tag behind it, as Sky OS 2.0's. -->
                        <control type="image">
                            <left>20</left><top>18</top><width>%(blw)d</width><height>%(blh)d</height>
                            <texture background="true">$INFO[ListItem.Property(home.tv.logo)]</texture>
                            <aspectratio>keep</aspectratio>
                            <visible>%(badge)s</visible>
                        </control>
                        <!-- A Recents place: a tile of its colour, its white icon over it. -->
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" colordiffuse="$INFO[ListItem.Property(home.tint)]">silo/place_tile.png</texture>
                            <visible>%(place)s</visible>
                        </control>
                        <control type="image">
                            <left>%(px)d</left><top>%(py)d</top>
                            <width>%(pw)d</width><height>%(ph)d</height>
                            <texture background="true">$INFO[ListItem.Property(home.tv.icon)]</texture>
                            <aspectratio>keep</aspectratio>
                            <visible>%(place)s</visible>
                        </control>''' % {'w': card['width'], 'h': card['height'], 'mask': card['mask'], 'shown': shown,
                                        'place': place, 'px': 6 + card['width'] * 3 // 10, 'py': 6 + card['height'] // 4,
                                        'pw': card['width'] * 2 // 5, 'ph': card['height'] // 2,
                                        'lx': 6 + card['width'] // 4, 'ly': 6 + card['height'] // 5,
                                        'lw': card['width'] // 2, 'lh': card['height'] * 3 // 5,

                                        'blw': card['width'] * 3 // 10 - 12, 'blh': card['height'] // 5 - 8,
                                        'badge': badge} + tv_tags(card, near) + place_previews(card, near)


def place_previews(card, near=None):
    """A Recents place's own preview (KodiConnectForSilo's place.kind): 'match',
    the two sides' badges and the score on the place's tile. (The Home place's
    hero is the Home page's sky: HOUSE_HERO.)"""
    w, h = card['width'], card['height']
    kind = 'String.IsEqual(ListItem.Property(home.place.kind),%s)'

    def visible(*conditions):
        return ' + '.join(c for c in conditions + ((near,) if near else ()) if c)

    def image(left, top, width, height, texture, mask, condition, colour=''):
        return '''
                        <control type="image">
                            <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                            <texture background="true" diffuse="silo/%s"%s>%s</texture>
                            <aspectratio>scale</aspectratio>
                            <visible>%s</visible>
                        </control>''' % (left, top, width, height, mask, colour, texture, condition)
    out = '''
                        <!-- A Recents place's preview: a match. -->'''
    match = visible(kind % 'match')
    # The badges near the sides, the score whole between them ('2 – 1' in silo_osd_title: about 100 px).
    size, centre = h * 2 // 5, w * 19 // 100
    out += image(6, 6, w, h, 'silo/place_tile.png', 'card_landscape_mask.png', match,
                 ' colordiffuse="$INFO[ListItem.Property(home.tint)]"')
    for left, n in ((6 + centre - size // 2, 1), (6 + w - centre - size // 2, 2)):
        out += '''
                        <control type="image">
                            <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                            <texture background="true">$INFO[ListItem.Property(home.place.badge%d)]</texture>
                            <aspectratio>keep</aspectratio>
                            <visible>%s</visible>
                        </control>''' % (left, 6 + (h - size) // 2, size, size, n, match)
    return out + '''
                        <control type="label">
                            <left>%d</left><top>6</top><width>%d</width><height>%d</height>
                            <font>silo_osd_title</font>
                            <textcolor>%s</textcolor>
                            <align>center</align><aligny>center</aligny>
                            <label>$INFO[ListItem.Property(home.place.score)]</label>
                            <visible>%s</visible>
                        </control>''' % (6 + centre + size // 2, w - 2 * centre - size, h, TEXT, match)


# Sky OS 2.0's tags in a TV page card's caption (KodiConnectForSilo's tv.tag):
# LIVE in Sky's red while it's on, UPCOMING in grey before; on Recents, where
# a programme comes from: CATCH UP in blue, HIGHLIGHTS (kept ones) in green,
# iPLAYER (the BBC account's Continue watching) in iPlayer's pink.
TV_TAGS = (('LIVE', 'FFE0262F', 60), ('UPCOMING', 'E65F636B', 118), ('CATCH UP', 'E62C6BD3', 118),
           ('HIGHLIGHTS', 'E6208F57', 136), ('iPLAYER', 'E6F54997', 104))


def tv_tags(card, near=None):
    """The card's tag (TV_TAGS: LIVE, UPCOMING...) at the start of its caption's second
    line, before the time, as Sky OS 2.0's ("LIVE Started at 10.30am");
    the line slides over by the tag (TV_TAG_SHIFT)."""
    return ''.join('''
                        <control type="group">
                            <left>%(x)d</left><top>%(y)d</top>
                            <visible>String.IsEqual(ListItem.Property(home.tv.tag),%(label)s)%(near)s</visible>
                            <control type="image">
                                <width>%(w)d</width><height>30</height>
                                <texture border="8" colordiffuse="%(fill)s">silo/badge_solid.png</texture>
                            </control>
                            <control type="label">
                                <width>%(w)d</width><height>30</height>
                                <align>center</align><aligny>center</aligny>
                                <font>silo_badge</font>
                                <textcolor>FFFFFFFF</textcolor>
                                <label>%(label)s</label>
                            </control>
                        </control>''' % {'x': 6, 'y': card['height'] + 54 + 1, 'label': label, 'fill': fill, 'w': w,
                                        'near': ' + ' + near if near else ''} for label, fill, w in TV_TAGS)


def tv_tag_subs(label_xml, width):
    """A caption's second line for each tag (TV_TAGS): starting after the tag
    and as much narrower, so it ends where the card does; the plain line
    shows only on a card with no tag."""
    out = label_xml.replace('<label>', '<visible>String.IsEmpty(ListItem.Property(home.tv.tag))</visible>\n                            <label>', 1)
    for label, _, w in TV_TAGS:
        moved = label_xml.replace('<left>6</left>', '<left>%d</left>' % (6 + w + 10), 1)
        moved = moved.replace('<width>%d</width>' % width, '<width>%d</width>' % (width - w - 10), 1)
        out += moved.replace('<label>', '<visible>String.IsEqual(ListItem.Property(home.tv.tag),%s)</visible>\n                            <label>' % label, 1)
    return out


def card_body(card, focused, control_id='$PARAM[id]', near=None):
    # Kodi draws every row's selected item with this layout, focused or
    # not: only the row that has focus lifts its card.
    zoom = focus_zoom('Control.HasFocus(%s)' % control_id) if focused else ''
    # Silo dims a card's title until the card has focus.
    title_visible = title_focused = sub_focused = ''
    if focused:
        title_visible = '\n                            <visible>!Control.HasFocus(%s)</visible>' % control_id
        title_focused = '''
                        <control type="label">
                            <left>6</left><top>%(t1)d</top>
                            <width>%(w)d</width><height>34</height>
                            <font>silo_card_title</font>
                            <textcolor>%(text)s</textcolor>
                            <label>$VAR[SiloCardTitle]</label>
                            <!-- Cut short like the others, not scrolled: the hero above has the whole title. -->
                            <visible>Control.HasFocus(%(id)s)</visible>
                        </control>''' % {'t1': card['height'] + 20, 'w': card['width'], 'text': TEXT, 'id': control_id}
        sub_focused = '''
                        <control type="label">
                            <left>6</left><top>%(t2)d</top>
                            <width>%(w)d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(text)s</textcolor>
                            <label>%(sub)s</label>
                            <visible>Control.HasFocus(%(id)s)</visible>
                        </control>''' % {'t2': card['height'] + 54, 'w': card['width'], 'text': TEXT, 'sub': card['sub'],
                                         'id': control_id}
        if card.get('tv'):
            sub_focused = tv_tag_subs(sub_focused, card['width'])
    body = '''
                    <control type="group">%(zoom)s
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture background="true" diffuse="%(mask)s" fallback="silo/card_empty.png">%(art)s</texture>
                            <aspectratio>scale</aspectratio>%(near)s
                        </control>%(logo)s
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s">silo/card_scrim.png</texture>
                        </control>%(no_art)s%(dim)s%(resume)s
                        <control type="progress">
                            <left>%(px)d</left><top>%(pt)d</top>
                            <width>%(pw)d</width><height>6</height>
                            <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                            <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                            <info>ListItem.Property(home.percent)</info>
                            <visible>!String.IsEmpty(ListItem.Property(home.percent))</visible>
                        </control>%(sheen)s%(watched)s
                        <control type="label">
                            <left>6</left><top>%(t1)d</top>
                            <width>%(w)d</width><height>34</height>
                            <font>silo_card_title</font>
                            <textcolor>%(title_color)s</textcolor>
                            <label>$VAR[SiloCardTitle]</label>%(title_visible)s
                        </control>%(title_focused)s
                        <control type="label">
                            <left>6</left><top>%(t2)d</top>
                            <width>%(w)d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(sub_dim)s</textcolor>
                            <label>%(sub)s</label>%(title_visible)s
                        </control>%(sub_focused)s%(status)s
                    </control>''' % {'zoom': zoom, 'w': card['width'], 'h': card['height'], 'mask': card['mask'],
                                    'art': card['art'], 'title_color': TEXT if card.get('bright') else TITLE_DIM,
                                    'title_visible': title_visible,
                                    'status': '''
                        <control type="label">
                            <left>6</left><top>%d</top>
                            <width>%d</width><height>32</height>
                            <font>silo_card_sub</font>
                            <textcolor>%s</textcolor>
                            <label>%s</label>
                        </control>''' % (card['height'] + 86, card['width'], SUB_DIM, card['status']) if card.get('status') else '',
                                    # When the artwork shows (the includes' near, rows_near).
                                    'near': '\n                            <visible>%s</visible>' % ' + '.join(
                                        c for c in (near, NO_TV_LOGO if card.get('tv') else '') if c)
                                    if near or card.get('tv') else '',
                                    # Only on the TV page's card (LANDSCAPE_TV).
                                    'logo': tv_logo(card, near) if card.get('tv') else '',
                                    # Kodi's own resume point: an item Kodi lists (a published card has home.percent).
                                    'resume': '' if card.get('tv') else '''
                        <control type="progress">
                            <left>%(px)d</left><top>%(pt)d</top>
                            <width>%(pw)d</width><height>6</height>
                            <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                            <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                            <info>ListItem.PercentPlayed</info>
                            <visible>Integer.IsGreater(ListItem.PercentPlayed,0)</visible>
                        </control>''' % {'px': 6 + card['radius'], 'pt': card['height'],
                                         'pw': card['width'] - 2 * card['radius'], 'text': TEXT},
                                    'title_focused': title_focused, 'sub_focused': sub_focused,
                                    # On the card's bottom edge, short of the rounded corners
                                    # (Kodi can't clip a progress bar to the card's mask).
                                    'px': 6 + card['radius'], 'pt': card['height'], 'pw': card['width'] - 2 * card['radius'],
                                    'text': TEXT, 'sub_dim': SUB_DIM, 'sub': card['sub'],
                                    't1': card['height'] + 20, 't2': card['height'] + 54,
                                    'sheen': focus_sheen(card['width'], card['height'], card['mask'], card['rim'],
                                                         'Control.HasFocus(%s)' % control_id) if focused else '',
                                    # From the poster's left: <right> is the item's edge, gap included.
                                    'watched': watched_disc(6 + card['width'] - 10 - 40, 16, WATCHED)
                                               + (episodes_left(6 + card['width'] - 10, 16)
                                                  if card['name'] not in ('Landscape', 'LandscapeTv') else '')
                                               + (new_tag(card) if card['name'] == 'Landscape' else '')
                                               + (rank_numeral(card) if card['name'] == 'Poster' else ''),
                                    'no_art': no_art_card(card) + request_tags(card),
                                    # Drawn under the card's other parts: not watched_mark whole.
                                    'dim': watched_veil(card['width'], card['height'], card['mask'], WATCHED,
                                                        'Control.HasFocus(%s)' % control_id if focused else '')}
    if card.get('tv'):
        # The caption's unfocused second line, as the focused one: after its tag.
        start = body.index('<label>%s</label>' % card['sub'])
        open_at = body.rindex('<control type="label">', 0, start)
        close_at = body.index('</control>', start) + len('</control>')
        body = body[:open_at] + tv_tag_subs(body[open_at:close_at], card['width']).lstrip() + body[close_at:]
    return body


def request_tags(card):
    """Silo's tag on a Requests poster, at its top left: LIBRARY when the
    title is in the library, else its state (Requested, Queued...): one tag,
    as LIBRARY already says it's available. A published card's or a plugin item's."""
    if card['name'] not in ('Poster', 'GridPoster'):
        return ''
    def tag(label, visible, fill, ink, top, width):
        # A fixed pill and a label, not an auto-width button: Kodi sized
        # those only while their row had focus, leaving an empty pill.
        return '''
                        <control type="group">
                            <left>14</left><top>%(top)d</top>
                            <visible>%(visible)s</visible>
                            <control type="image">
                                <width>%(w)d</width><height>30</height>
                                <texture border="8" colordiffuse="%(fill)s">silo/badge_solid.png</texture>
                            </control>
                            <control type="label">
                                <width>%(w)d</width><height>30</height>
                                <align>center</align><aligny>center</aligny>
                                <font>silo_badge</font>
                                <textcolor>%(ink)s</textcolor>
                                <label>%(label)s</label>
                            </control>
                        </control>''' % {'label': label, 'visible': visible, 'fill': fill, 'ink': ink, 'top': top, 'w': width}
    # Kodi doesn't read a $VAR in a visible condition: the properties themselves.
    library = '[!String.IsEmpty(ListItem.Property(home.request.library)) | !String.IsEmpty(ListItem.Property(silo.request.library))]'
    state = '[!String.IsEmpty(ListItem.Property(home.request.state)) | !String.IsEmpty(ListItem.Property(silo.request.status))]'
    state_label = '$INFO[ListItem.Property(home.request.state)]$INFO[ListItem.Property(silo.request.status)]'
    return (tag('LIBRARY', library, 'CC16181C', TEXT, 14, 96) +
            tag(state_label, state + ' + !' + library, 'F2EDEDED', 'FF101010', 14, 124))


# Silo's Studios, Networks and Genres cards: a wide tile with the brand's logo
# (TMDB's, in white) on Silo's dark blue, or a genre's name on its colours.
BRAND = {'name': 'Brand', 'width': 360, 'height': 180, 'gap': 40, 'mask': 'silo/card_landscape_mask.png',
         'rim': 'silo/card_landscape_rim.png', 'radius': 20}


def brand_body(focused, control_id='$PARAM[id]'):
    card = BRAND
    lit = 'Control.HasFocus(%s)' % control_id
    return '''
                    <control type="group">%(zoom)s
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" colordiffuse="FF1E293B">colors/white.png</texture>
                            <visible>String.IsEmpty(ListItem.Property(home.request.from))</visible>
                        </control>
                        <!-- A genre: its two colours, the second fading in from the right. -->
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" colordiffuse="$INFO[ListItem.Property(home.request.from)]">colors/white.png</texture>
                            <visible>!String.IsEmpty(ListItem.Property(home.request.from))</visible>
                        </control>
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" flipx="true" colordiffuse="$INFO[ListItem.Property(home.request.to)]">silo/scrim_side.png</texture>
                            <visible>!String.IsEmpty(ListItem.Property(home.request.to))</visible>
                        </control>
                        <control type="image">
                            <left>%(lx)d</left><top>%(ly)d</top>
                            <width>%(lw)d</width><height>%(lh)d</height>
                            <aspectratio>keep</aspectratio>
                            <texture background="true">$INFO[ListItem.Property(home.request.logo)]</texture>
                        </control>
                        <control type="label">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_row</font>
                            <textcolor>%(text)s</textcolor>
                            <label>$INFO[ListItem.Property(home.card.title)]</label>
                            <visible>String.IsEmpty(ListItem.Property(home.request.logo))</visible>
                        </control>%(sheen)s
                    </control>''' % {'zoom': focus_zoom(lit) if focused else '', 'w': card['width'], 'h': card['height'],
                                    'mask': card['mask'], 'text': TEXT, 'lx': 6 + 40, 'ly': 6 + 36,
                                    'lw': card['width'] - 80, 'lh': card['height'] - 72,
                                    'sheen': focus_sheen(card['width'], card['height'], card['mask'], card['rim'], lit)
                                    if focused else ''}


def cover_body(focused, control_id='$PARAM[id]'):
    """Music's card: the cover with its name and artist under it, or a coloured tile with its name on it (Search,
    Charts...: the add-on gives them no picture)."""
    card, lit = COVER, 'Control.HasFocus(%s)' % control_id
    picture = 'ListItem.Property(home.art.poster)'

    def words(top, height, font, colour, field, when):
        return '''
                        <control type="label">
                            <left>6</left><top>%d</top>
                            <width>%d</width><height>%d</height>
                            <font>%s</font>
                            <textcolor>%s</textcolor>
                            <label>$INFO[ListItem.Property(home.%s)]</label>
                            <visible>%s</visible>
                        </control>''' % (top, card['width'], height, font, colour, field, ' + '.join(
                            c for c in (when, '!String.IsEmpty(%s)' % picture) if c))
    captions = ''.join(words(card['height'] + 20, 34, 'silo_card_title', title, 'card.title', when)
                       + words(card['height'] + 54, 32, 'silo_card_sub', sub, 'card.sub', when)
                       for title, sub, when in (((TITLE_DIM, SUB_DIM, '!' + lit), (TEXT, TEXT, lit)) if focused
                                                else ((TITLE_DIM, SUB_DIM, ''),)))
    return '''
                    <control type="group">%(zoom)s
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" colordiffuse="$INFO[ListItem.Property(home.tint)]">colors/white.png</texture>
                            <visible>String.IsEmpty(%(picture)s)</visible>
                        </control>
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <texture diffuse="%(mask)s" colordiffuse="1AFFFFFF">colors/white.png</texture>
                        </control>
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <aspectratio>scale</aspectratio>
                            <texture background="true" diffuse="%(mask)s">$INFO[%(picture)s]</texture>%(near)s
                        </control>
                        <control type="label">
                            <left>22</left><top>6</top>
                            <width>%(tw)d</width><height>%(h)d</height>
                            <align>center</align><aligny>center</aligny>
                            <wrapmultiline>true</wrapmultiline>
                            <font>silo_tab</font>
                            <textcolor>%(text)s</textcolor>
                            <label>$INFO[ListItem.Property(home.card.title)]</label>
                            <visible>String.IsEmpty(%(picture)s)</visible>
                        </control>%(sheen)s%(captions)s
                    </control>''' % {'zoom': focus_zoom(lit) if focused else '', 'w': card['width'], 'h': card['height'],
                                    'tw': card['width'] - 32, 'mask': card['mask'], 'text': TEXT, 'picture': picture, 'captions': captions,
                                    'near': '' if focused else '\n                            <visible>$PARAM[near]</visible>',
                                    'sheen': focus_sheen(card['width'], card['height'], card['mask'], card['rim'], lit)
                                    if focused else ''}


# OK on Music's card. A page opens with its cover, name and colour there at once (build_music.py's PAGE_KNOWN),
# while the add-on lists its songs. $ESCINFO: a name may hold a comma or a quote.
# A station started over a queue would stop with the queue's song: Kodi, so that goes first.
MUSIC_CLICKS = ''.join('\n                    <onclick condition="!String.IsEmpty(ListItem.Property(home.music.%s))%s">%s</onclick>' % (
    kind, ' + Player.HasAudio' if 'Stop' in action else '', action) for kind, action in [
    ('path', 'SetProperty(silokodi.music.page.%s,$ESCINFO[ListItem.Property(home.%s)],home)' % pair) for pair in (
        ('path', 'music.path'), ('title', 'hero.title'), ('artist', 'card.sub'), ('art', 'art.poster'), ('tint', 'tint'), ('sub', 'none'))] + [
    ('path', 'ActivateWindow(music,$ESCINFO[ListItem.Property(home.music.path)],return)'),
    ('play', 'SetProperty(silokodi.music.open,$ESCINFO[ListItem.Property(home.music.play)],home)'),
    ('play', 'PlayerControl(Stop)'),
    ('play', 'PlayMedia($ESCINFO[ListItem.Property(home.music.play)])')])


def no_art_card(card):
    """A poster with no art at all: Silo's card colour with the title on it,
    in place of the grey a missing picture leaves."""
    if card['name'] not in ('Poster', 'GridPoster'):
        return ''
    return '''
                        <control type="group">
                            <visible>$EXP[SiloNoPosterArt]</visible>
                            <control type="image">
                                <left>6</left><top>6</top>
                                <width>%(w)d</width><height>%(h)d</height>
                                <texture diffuse="%(mask)s" colordiffuse="FF262A31">colors/white.png</texture>
                            </control>
                            <control type="textbox">
                                <left>22</left><top>22</top>
                                <width>%(tw)d</width><height>%(th)d</height>
                                <align>center</align><aligny>center</aligny>
                                <font>silo_card_title</font>
                                <textcolor>%(dim)s</textcolor>
                                <label>$VAR[SiloCardTitle]</label>
                            </control>
                        </control>''' % {'w': card['width'], 'h': card['height'], 'mask': card['mask'],
                                         'tw': card['width'] - 32, 'th': card['height'] - 32, 'dim': TEXT_DIM}


def shown(target):
    """Whether a control is showing. Rows use their own rules ($EXP): Kodi
    stops refreshing Control.IsVisible() for lists inside a hidden group, so
    a Home row kept answering visible after leaving the Home page."""
    if 5000 <= target < 6000:
        return '$EXP[SiloRow%d]' % target
    return 'Control.IsVisible(%d)' % target


def row_rules(page, page_index, slot, landscape):
    key = 'silo.%s.%d' % (page, slot)
    lid = list_id(page_index, slot, landscape)
    # The list for the row's style (a published page's one list draws either).
    style = '' if page in PUBLISHED_PAGES else ' + ' + (
        ('String.IsEqual(%s,landscape)' if landscape else '!String.IsEqual(%s,landscape)') % prop(key + '.style'))
    if published(page, slot):
        # Published cards: the row shows when KodiConnectForSilo has cards for
        # it. Not the list's item count: Kodi doesn't evaluate a hidden list's
        # items, so the row would wait for the page's loading flag. Its one
        # list draws either style (styles()).
        return '%s + !String.IsEmpty(%s) + Integer.IsGreater(%s,0)' % (
            page_visible(page), prop(key + '.path'), prop(key + '.cards'))
    # Empty rows hide, as in Silo; Kodi still loads a list hidden this way.
    # silo.<page>.loading (KodiConnectForSilo) keeps rows shown while they load:
    # Kodi never loads a hidden list whose path changed.
    return ('%s + !String.IsEmpty(%s)%s + [Integer.IsGreater(Container(%d).NumItems,0) | Container(%d).IsUpdating'
            ' | String.IsEqual(%s,1)]' % (page_visible(page), prop(key + '.path'), style, lid, lid,
                                         prop('silo.%s.loading' % page)))


def first_visible(action, candidates, indent='                    '):
    """<action> tags that focus the first candidate showing. Kodi runs every
    tag whose condition holds, so each excludes the ones before it."""
    out = ''
    for index, target in enumerate(candidates):
        condition = ' + '.join([shown(target)] + ['!' + shown(k) for k in candidates[:index]])
        out += '\n%s<%s condition="%s">SetFocus(%d)</%s>' % (indent, action, condition, target, action)
    return out


def page_rows(page_index, slots):
    return [list_id(page_index, slot, landscape) for slot in slots for landscape in styles(PAGES[page_index])]


def moves(page_index, slot):
    """Up and down to the nearest row that is showing (empty rows hide), and
    up from the top row to the menu bar. Kodi doesn't move focus between
    lists in groups inside a grouplist, so each row names its neighbours."""
    # Look a few rows ahead: enough to skip empty rows without bloating the XML.
    ahead = lookahead(PAGES[page_index])
    down = page_rows(page_index, range(slot + 1, min(rows_of(PAGES[page_index]), slot + ahead) + 1))
    if PAGES[page_index] in COLLECTION_PAGES:
        down.append(collection_id(page_index))
    up = page_rows(page_index, range(slot - 1, max(0, slot - ahead), -1))
    out = first_visible('ondown', down) + first_visible('onup', up)
    # The top row goes up to the current page's tab (a button: focusing the
    # bar's grouplist itself leaves left and right with nowhere to go).
    above = ' + '.join('!' + shown(k) for k in up)
    target = '%d' % (9002 + page_index) if PAGES[page_index] in TABBED else '$INFO[%s]' % prop('silo.custom.button')
    # Kodi runs every onup whose condition holds.
    if PAGES[page_index] in HERO_PAGES:
        # The hero's Play and More info, then the tab above them.
        ups = [(' + '.join(c for c in (above, '$EXP[HasSiloHeroTitle]') if c), '%d' % HERO_PLAY),
               (' + '.join(c for c in (above, '!$EXP[HasSiloHeroTitle]') if c), target)]
    elif PAGES[page_index] == 'tv':
        # Watch and Guide (tv_hero), then the TV tab above them.
        ups = [(above, '%d' % TV_WATCH)]
    elif PAGES[page_index] == 'recents':
        # Resume, From the beginning and Remove (recents_hero), then the tab.
        ups = [(above, '%d' % RECENTS_PLAY)]
    elif PAGES[page_index] == 'music':
        # What's playing (playing_pill), then the tab above it.
        ups = [(' + '.join(c for c in (above, IS_PLAYING) if c), '%d' % NOW),
               (' + '.join(c for c in (above, '![%s]' % IS_PLAYING) if c), target)]
    else:
        ups = [(above, target)]
    for condition, to in ups:
        out += '\n                    <onup%s>SetFocus(%s)</onup>' % (' condition="%s"' % condition if condition else '', to)
    # Back goes to the page's tab, as in Silo, by way of the page's first row:
    # that scrolls the rows' grouplist back to the top, else the next page
    # opened from the bar showed its rows from this row's position down.
    return out + back_to_tab(page_index, target)


def back_to_tab(page_index, target):
    first = range(1, min(lookahead(PAGES[page_index]), rows_of(PAGES[page_index])) + 1)
    return first_visible('onback', page_rows(page_index, first)) + '\n                    <onback>SetFocus(%s)</onback>' % target


ROW_CLICKS = '''
                    <!-- A TV page card (KodiConnectForSilo's tvrows.py): play the match or
                         channel, choose among a match's channels, or set its reminder. -->
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.tv.play))">SetProperty(silo.tv.fromcard,1,home)</onclick>
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.tv.play))">RunPlugin($INFO[ListItem.Property(home.tv.play)])</onclick>
                    <!-- A title Silo can request opens with Silo's full details. -->
                    <onclick condition="!String.IsEmpty(ListItem.Property(silo.request.tmdb)) + System.AddonIsEnabled(plugin.video.kodiconnectforsilo)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=request_info&amp;type=$INFO[ListItem.Property(silo.request.type)]&amp;tmdb=$INFO[ListItem.Property(silo.request.tmdb)])</onclick>
                    <!-- A published card opens its info page through KodiConnectForSilo:
                         a title Silo can request, its request page. -->
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.request.tmdb))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=request_info&amp;type=$INFO[ListItem.Property(home.request.type)]&amp;tmdb=$INFO[ListItem.Property(home.request.tmdb)])</onclick>
                    <!-- A studio, network or genre tile: Silo's browse page. -->
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.request.more))">SetProperty(silo.rbrowse.row,$INFO[ListItem.Property(home.request.more)],home)</onclick>
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.request.more))">SetProperty(silo.rbrowse.title,$INFO[ListItem.Property(home.hero.title)],home)</onclick>
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.request.more))">ActivateWindow(1197)</onclick>
                    <onclick condition="!String.IsEmpty(ListItem.Property(home.type)) + String.IsEmpty(ListItem.Property(home.tv.play)) + String.IsEmpty(ListItem.Property(home.request.tmdb)) + String.IsEmpty(ListItem.Property(home.request.more))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.Property(home.type)]&amp;dbid=$INFO[ListItem.Property(home.dbid)])</onclick>
                    <!-- A library title from one of Kodi's own lists (Movies' and Series'
                         Recently Added...) opens through KodiConnectForSilo too, so its page
                         has the same facts, badges, trailers and More Like This. -->
                    <onclick condition="String.IsEmpty(ListItem.Property(home.type)) + String.IsEmpty(ListItem.Property(home.tv.play)) + String.IsEmpty(ListItem.Property(silo.request.tmdb)) + System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + %(library)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID])</onclick>
                    <onclick condition="String.IsEmpty(ListItem.Property(home.type)) + String.IsEmpty(ListItem.Property(home.tv.play)) + [String.IsEmpty(ListItem.Property(silo.request.tmdb)) | !System.AddonIsEnabled(plugin.video.kodiconnectforsilo)] + ![System.AddonIsEnabled(plugin.video.kodiconnectforsilo) + %(library)s]">Action(Info)</onclick>''' % {
    'library': '[String.IsEqual(ListItem.DBType,movie) | String.IsEqual(ListItem.DBType,tvshow) | '
               'String.IsEqual(ListItem.DBType,episode)] + Integer.IsGreater(ListItem.DBID,0)'}


FIRST_ROWS = 3  # a page's rows drawn before any has focus


def rows_near(page_index, slot):
    """When a row's cards show their artwork: its row within one above or two
    below the focused one (the first rows before any has focus). Kodi keeps
    a laid-out card's picture, and every row is laid out (off screen too):
    Home's 18 rows held 165 MB more than this on a SHIELD, which a 4K film
    starting then needed. A row's titles still load, so moves stay quick."""
    ids = page_rows(page_index, [k for k in range(slot - 2, slot + 2) if 1 <= k <= rows_of(PAGES[page_index])])
    terms = ['String.IsEqual(%s,%d)' % (prop('silo.row'), i) for i in ids]
    if slot <= FIRST_ROWS:
        terms.insert(0, 'String.IsEmpty(%s)' % prop('silo.row'))
    return '[%s]' % ' | '.join(terms)


# Pages whose rows have Silo's row type (KodiConnectForSilo's sync.py): only
# their rows can be Continue Watching; Requests', TV's and custom rows have none.
TYPED_PAGES = ('home', 'movies', 'series')


def row(page, page_index, slot, landscape):
    card = LANDSCAPE if landscape else POSTER
    key = 'silo.%s.%d' % (page, slot)
    rules = '$EXP[SiloRow%d]' % list_id(page_index, slot, landscape)
    # KodiConnectForSilo publishes each row's path under its style (the slot has
    # a poster and a landscape list, so only the list that shows loads), empty
    # until the page has been viewed, and with a refresh token it changes when
    # it writes the library, which reloads the row. An empty path keeps Kodi
    # from trying the row too early: a list whose load failed never retries.
    # Kodi reads a $VAR in a content path only once, so this must stay $INFO.
    path = '$INFO[%s]' % prop(key + ('.landscape' if landscape else '.poster'))
    if page in PUBLISHED_PAGES:
        # A row past the published ones: KodiConnectForSilo writes its cards
        # to a playlist file (#KODIPROP lines give its items the published
        # cards' home.* properties), which Kodi lists itself. Through the
        # plugin, a row was a Python run: Home's lower rows filled one at a
        # time, 8 s on a TV box, and Movies' and Series' took 1-2 s.
        path = '$INFO[%s]' % prop(key + '.file')
    if page == 'custom':
        # A row of the viewer's own: Kodi's library as it is; add-on lists and
        # folders through KodiConnectForSilo's custom_row (kept listed in the
        # background), the row's own path after it so each path is its own listing.
        path = '$INFO[%s]$INFO[%s,plugin://plugin.video.kodiconnectforsilo/?custom_row=%d&amp;p=,]' % (
            prop(key + '.native'), prop(key + '.cached'), slot)
    # Home's, Movies', Series' and Requests' rows: the cards KodiConnectForSilo
    # publishes, in Silo's order, so a row draws at once (no plugin, no
    # Python) and keeps Silo's ranking. A custom page's rows are any
    # Kodi path, so they load as they are, and open in the window they belong to.
    content = '<content target="%s">%s</content>' % (
        '$INFO[%s]' % prop(key + '.target') if page == 'custom' else 'videos', path)
    if page != 'custom' and page not in PUBLISHED_PAGES:
        # A Kodi library row (Movies' and Series' Recently Added, say) comes
        # in its sort from KodiConnectForSilo: Kodi ignores a videodb path's own
        # order, and sorts before it cuts the row to its limit. Empty for a
        # plugin row, which keeps its order. browse="never": no "More..." item
        # after the limit (Kodi 20+ adds one by default), as Silo's rows end.
        content = ('<content target="videos" sortby="$INFO[%s]" sortorder="$INFO[%s]" limit="$INFO[%s]" '
                   'browse="never">%s</content>') % (
            prop(key + '.sort'), prop(key + '.order'), prop(key + '.limit'), path)
    if page in POSTER_ONLY and landscape:
        content = '<content></content>'  # never shown: no slots to parse
    elif published(page, slot):
        # Written out, not an include with a parameter: Kodi expands those
        # slowly as the skin loads (thousands of them took 25 s on a SHIELD).
        content = '<content>%s\n                    </content>' % ''.join(
            published_item('silo.%s.%d.%d' % (page, slot, card), page)
            for card in range(1, PAGE_CARDS.get(page, OTHER_CARDS) + 1))
    near = rows_near(page_index, slot)
    shown = rules
    if published(page, slot) and page != 'home' and slot <= FIRST_ROWS:
        # Kodi fills static cards' values at most once a second, and a list's first second starts when it is
        # first shown (loading Home doesn't start it: Kodi has drawn no frame yet). A page's first opening was
        # empty for that second: no artwork, titles or posters. So its first rows are shown, with no cards yet,
        # from Home's load until KodiConnectForSilo publishes, and their second is over before anyone opens it.
        shown = '%s | [!String.IsEmpty(%s) + String.IsEmpty(%s)]' % (rules, prop('silo.startup'), prop('silo.home.count'))
    def layouts(card, condition=''):
        # A row away from focus (rows_near) lays its cards out empty, same
        # size: Kodi processes every row of the grouplist each frame, off
        # screen too, and the full cards of Home's lower rows kept a 4K GUI
        # redrawing ~18 times a second with nothing changing (a third of a
        # core on a TV box). The list still loads and takes focus, so moves
        # and empty-row skipping are unchanged; focus makes the row near, and
        # Kodi swaps a list's layouts when the one in use stops matching.
        width, height = card['width'] + card['gap'], card['height'] + 12 + CAPTION_H
        def pair(when, item, focused):
            size = 'width="%d" height="%d" condition="%s"' % (width, height, when)
            return ('\n                    <itemlayout %s>%s\n                    </itemlayout>'
                    '\n                    <focusedlayout %s>%s\n                    </focusedlayout>'
                    % (size, item, size, focused))
        own = '[%s] + ' % condition if condition else ''
        return (pair(own + '!' + near, '', '')
                + pair(own + near, card_layout(card, False, near=near),
                       card_layout(card, True, list_id(page_index, slot, landscape))))
    if page == 'requests':
        # Poster rows, and Silo's Studios, Networks and Genres rows of tiles.
        brand = 'String.IsEqual(%s,brand)' % prop(key + '.style')
        item_layouts = layouts(BRAND, brand) + layouts(POSTER, '!' + brand)
        item_h = max(c['height'] for c in (POSTER, BRAND)) + 12 + CAPTION_H
    elif page == 'music':
        item_layouts = layouts(COVER)
        item_h = COVER['height'] + 12 + CAPTION_H
    elif page in TV_LOOK_PAGES:
        # Every TV row is landscape (KodiConnectForSilo's sync.py), of the TV
        # page's own cards (Recents' too); the list keeps the height it had with both styles.
        item_layouts = layouts(LANDSCAPE_TV)
        item_h = max(c['height'] for c in (POSTER, LANDSCAPE)) + 12 + CAPTION_H
    elif page in PUBLISHED_PAGES and page not in POSTER_ONLY:
        # One list for either style: Kodi picks the item layout by condition.
        # A ranked row's cards are posters with their numerals: a card's
        # layout is kept once picked, so ranking shows by the card's rank.
        wide = 'String.IsEqual(%s,landscape)' % prop(key + '.style')
        item_layouts = layouts(LANDSCAPE, wide) + layouts(POSTER, '!' + wide)
        item_h = max(c['height'] for c in (POSTER, LANDSCAPE)) + 12 + CAPTION_H
    else:
        item_layouts = layouts(card)
        item_h = card['height'] + 12 + CAPTION_H
    title = '''
                <control type="label">
                    <left>%(x)d</left><top>0</top>
                    <width>1500</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(title)s]</label>%(visible)s
                </control>'''
    header = title % {'x': SAFE_X, 'text': TEXT, 'title': prop(key + '.title'), 'visible': ''}
    if page in TYPED_PAGES:
        continuing = 'String.IsEqual(%s,continue_watching)' % prop(key + '.type')
        header = '''
                <!-- Silo marks Continue Watching with a play icon before its title. -->
                <control type="image">
                    <left>%(x)d</left><top>9</top>
                    <width>28</width><height>28</height>
                    <texture colordiffuse="%(text)s">silo/play_circle.png</texture>
                    <visible>%(continuing)s</visible>
                </control>''' % {'x': SAFE_X, 'text': TEXT, 'continuing': continuing} + ''.join(
            title % {'x': x, 'text': TEXT, 'title': prop(key + '.title'),
                     'visible': '\n                    <visible>%s</visible>' % visible}
            for x, visible in ((SAFE_X, '!' + continuing), (SAFE_X + 42, continuing)))
    return '''
            <control type="group">
                <height>%(group_h)d</height>
                <visible>%(shown)s</visible>%(header)s
                <control type="list" id="%(id)d">
                    <visible>%(shown)s</visible>
                    <left>%(lx)d</left><top>%(cards_top)d</top>
                    <width>%(lw)d</width><height>%(item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
                    <preloaditems>2</preloaditems>
%(clicks)s
                    <onfocus>SetProperty(silo.row,%(id)d,home)</onfocus>%(moves)s
                    %(content)s%(layouts)s
                </control>
            </control>''' % {
        'group_h': BAND_H, 'shown': shown, 'header': header,
        'cards_top': CARDS_TOP, 'id': list_id(page_index, slot, landscape), 'lx': SAFE_X - 6, 'lw': 1920 - SAFE_X + 6, 'item_h': item_h,
        'moves': moves(page_index, slot), 'content': content, 'layouts': item_layouts,
        # A custom item's widgets are any Kodi list: OK does what Kodi does
        # (plays an item, opens a folder). Silo's rows open details.
        'clicks': '' if page == 'custom' else MUSIC_CLICKS if page == 'music' else ROW_CLICKS}


# The bar over any picture: near-white names on a soft shade (bar_shade), and no dimming while focus is in the
# rows (Silo's 70% of 70% left a name at 1.7:1 over a bright picture; 3.8:1 and up like this).
BAR_TEXT = 'EBEDEDED'  # its names and icons: 92%
BAR_CURRENT = '40FFFFFF'  # the pill of the page showing: 25%
SHADE_H = 230  # the shade's height (make_textures.bar_shade)
# Every button of the bar: Search, those that can be moved, Settings, Power, profile.
BAR_BUTTONS = [9001] + [BAR_IDS[name] for name in BAR_USUAL] + [9009, 9010, 9011]


def in_place(n, name):
    """Whether the bar's nth place (from 1) holds the button. The skin setting SkylineBar<n> names the one there; one not
    set is its usual button's. A moved button keeps its id, so what names a tab (its rows' Up, Back, a sub menu) finds it."""
    held = 'Skin.String(SkylineBar%d,%s)' % (n, name)
    return '[%s | !Skin.String(SkylineBar%d)]' % (held, n) if BAR_USUAL[n - 1] == name else held


# The includes of the bar's movable buttons, each with the button's name after it: on Home, on the YouTube screen, and
# their room alone (custom_chevron).
BAR_ON_HOME, BAR_ON_YOUTUBE, BAR_SPACES = 'SiloBar', 'SiloBarYouTube', 'SiloBarRoom'


def bar_loaded():
    """Home's <onload>: the order its bar was put together in, for bar_moved."""
    return ''.join('    <onload>SetProperty(%s,$INFO[Skin.String(SkylineBar%d)],home)</onload>\n' % (BAR_LOADED % n, n)
                   for n in range(1, len(BAR_USUAL) + 1))


def bar_moved():
    """A button has been moved since Home last loaded: Kodi loads it again when it's next opened, which holds the page
    before it for some seconds on a TV box (build_working.py has a message for that)."""
    return ' | '.join('!String.IsEqual(%s,Skin.String(SkylineBar%d))' % (prop(BAR_LOADED % n), n)
                      for n in range(1, len(BAR_USUAL) + 1))


def bar_places(kind, indent=12):
    """The bar's movable buttons in the viewer's order: each place takes, of every button's include (bar_includes),
    the one whose condition holds. Kodi settles that as the window loads, so the rest cost nothing after; and it loads
    the window again when it's next opened with a condition changed, so a move on the Customise menu page shows then."""
    out, pad = '', '\n' + ' ' * indent
    for n in range(1, len(BAR_USUAL) + 1):
        for name in BAR_USUAL:
            out += pad + '<include content="%s_%s" condition="%s">' % (kind, name, in_place(n, name))
            if kind != BAR_SPACES:
                out += ''.join(pad + '    <param name="%s" value="%d" />' % pair for pair in (
                    ('place', BAR_PLACE + n), ('left', BAR_PLACE + n - 1), ('right', BAR_PLACE + n + 1)))
            out += pad + '</include>'
    return out


def bar_moves(control_id, down=None, menu=None):
    """Left, right and down for a bar button. down: the button's own Down (a tab's sub-menu), in place of the rows."""
    # Leaving a button opens its dropdown again next time (Back closed it).
    clear = 'ClearProperty(silo.drop.closed,home)'
    out = ''.join('\n                    <%s>%s</%s>' % (a, clear, a) for a in ('onleft', 'onright'))
    if menu:
        # Back on the button closes its open dropdown, as in Silo; when it is
        # closed, Back does what it always did, and Down goes to the rows.
        out += close_on_back(menu)
        closed = 'String.IsEqual(%s,%d)' % (prop('silo.drop.closed'), menu)
        out += only_when(bar_down('                    '), closed)
        out += '\n                    <ondown condition="!%s">%s</ondown>' % (closed, down)
    else:
        out += ('\n                    <ondown>%s</ondown>' % down) if down else bar_down('                    ')
    # Kodi checks every condition of a key's actions before it runs any of
    # them, so this can go anywhere: the moves above still see Back's close.
    out += '\n                    <ondown>%s</ondown>' % clear
    # Numbers, not SetFocus: from a hidden control Kodi goes on to that one's own neighbour (a group's, which the bar gives
    # it by id, so each has one), and hidden buttons are passed.
    # Those that can be moved name the places beside them (bar_places), whichever button is there.
    last = BAR_PLACE + len(BAR_USUAL)
    left, right = {9001: (None, BAR_PLACE + 1), 9009: (last, 9010), 9010: (9009, 9011), 9011: (9010, None)}.get(
        control_id, ('$PARAM[left]', '$PARAM[right]'))
    for action, target in (('onleft', left), ('onright', right)):
        out += '\n                    <%s>%s</%s>' % (action, target, action) if target else ''
    return out


def only_when(actions, condition):
    """Actions (<ondown> and the like) that also need condition."""
    return re.sub(r'<(on\w+)( condition="([^"]*)")?>',
                  lambda m: '<%s condition="%s%s">' % (m.group(1), condition,
                                                       ' + [%s]' % m.group(3) if m.group(3) else ''),
                  actions)


def close_on_back(menu):
    shown = '!String.IsEqual(%s,%d)' % (prop('silo.drop.closed'), menu)
    return '\n                    <onback condition="%s">SetProperty(silo.drop.closed,%d,home)</onback>' % (shown, menu)


# Silo's library sections for a page (TvLibraryPill.set): its tab's sub menu
# (sub_menus). Collections are the page's libraries' collections, linked by
# KodiConnectForSilo.
SECTIONS = {
    # As Silo's Apple TV app: Browse, its newest-first Recently Added, Genres
    # (Kodi's genre list) and Collections.
    'movies': [('Browse', 'videodb://movies/titles/'), ('Recently Added', None),
               ('Genres', 'videodb://movies/genres/'),
               # Silo's box sets (Kodi's movie sets, from KodiConnectForSilo), each opening its page.
               ('Box Sets', 'videodb://movies/sets/'),
               ('Collections', '$INFO[Window(Home).Property(silo.movies.collections)]')],
    'series': [('Browse', 'videodb://tvshows/titles/'), ('Recently Added', None),
               ('Genres', 'videodb://tvshows/genres/'), ('Coming Soon', None),
               ('Collections', '$INFO[Window(Home).Property(silo.series.collections)]')],
}
BAR_GAP = 8


def tab_width(page):
    return 60 if page in TAB_ICONS else name_width(TAB_LABELS[page])


def name_width(name):
    return 48 + 17 * len(name)


YOUTUBE_WIDTH = name_width(YOUTUBE_LABEL)


# The bar's span: from just after the mark to just before the clock (left of
# the avatar; its time is ~90 px of its 160): centred over the whole width up
# to the avatar, a full bar ran under the clock.
BAR_LEFT, BAR_RIGHT = SAFE_X + 52 + 24, 1920 - SAFE_X - 64 - 20 - 100


def custom_button_max():
    """The bar's room left beside every built-in button, for the first item's
    name (CUSTOM_SLOTS): shared between two, no name fitted once Recents and
    Home were in the bar. Each button's gap is counted with it, the item's own too."""
    # Search, the tabs (Recents and TV among them), YouTube, Cameras, Home, Settings and Power.
    widths = [60] + [tab_width(page) for page in TABBED] + [YOUTUBE_WIDTH, 60, 60, 60, 60]
    return BAR_RIGHT - BAR_LEFT - sum(widths) - BAR_GAP * len(widths)


def custom_width():
    """The widest an item's name may be: with Requests or YouTube out of the bar, their room is a name's. With both
    in it a long name shows cut short instead (custom_tab_variables)."""
    return custom_button_max() + min(YOUTUBE_WIDTH, tab_width('requests')) + BAR_GAP


def bar_shade():
    """The page's colour over the artwork's top, fading out below the bar: its names read over a bright picture
    with no edge to see. Behind the page's text. Wider than the screen: its outermost columns, stretched this far,
    blend into nothing, which left a dark square in the corner of a bright picture."""
    return '''
        <!-- The shade behind the bar (bar_shade). -->
        <control type="image">
            <left>-280</left><top>0</top><width>2480</width><height>%d</height>
            <texture colordiffuse="%s">silo/bar_shade.png</texture>
        </control>''' % (SHADE_H, BACKGROUND)


DROP_W, DROP_ROW = 460, 64  # Silo's dropdown under a bar button (the avatar's card)
# The hero's Play and More info, as Netflix's: Up from the top row of Home,
# Movies or Series reaches them (in the badges' place); they act on the hero's
# title (KodiConnectForSilo). Up again: the page's tab.
HERO_BUTTONS, HERO_PLAY, HERO_INFO = 4800, 4801, 4802
TV_BUTTONS, TV_WATCH = 4820, 4810  # the TV page's Watch (what's playing, full screen) and Guide
# Recents' Resume (or the card's Watch, Open), From the beginning and Remove (recents_hero).
RECENTS_BUTTONS, RECENTS_PLAY, RECENTS_START, RECENTS_REMOVE = 4830, 4831, 4832, 4833
# With them focused, a film's or show's artwork fills the screen, as its own page opens on it (build_info.py): the
# rows go down out of the way, the text by FULL_DROP, and the buttons come up under the badges, FULL_BUTTONS lower
# than in their place, level with that page's. A moment later (FULL_WAIT, in ms): two presses, to the tabs, pass it by.
FULL = '$EXP[IsSiloHeroFull]'
FULL_WAIT, FULL_BUTTONS = 150, 62
FULL_ART = 4806  # the label that holds the artwork's address: with none there's nothing to fill the screen with
# Home's property telling a title's page that its artwork fills the screen already (More info).
FROM_FULL_NAME = 'silo.from_full'
FROM_FULL = 'Window(Home).Property(%s)' % FROM_FULL_NAME
# The title's colour over the full-screen artwork's shade, as strong as on its own page (its silo.tint.base). Kodi
# asks for a texture's colour on behalf of the window on top, and that page opens over this one: so it's kept in a
# property, by the buttons, as they get focus and as they step to another title.
FULL_TINT = 'silo.full_tint'
SET_FULL_TINT = 'SetProperty(%s,$VAR[SiloHeroTint],home)' % FULL_TINT
FULL_TINT_STRENGTH = 42  # %
# The pages whose top row has them above it, and whose hero has no plot: the artwork speaks, and a title's page has
# the rest. A film's or show's card on Recents has none either; its channels and places, with no page of their own,
# do (IsSiloArtHero).
HERO_PAGES = ('home', 'movies', 'series')


DROP_DWELL = 250  # ms a bar button holds focus before its dropdown opens
DROPDOWNS = []    # (shown condition, list id) of every dropdown built, for the dim behind them


def dropdown_dim():
    """Silo's scrim behind an open dropdown: the page darkens to 55% (Kodi
    can't blur) while one is open and Back hasn't closed it, under the bar."""
    open_ = ' | '.join('[[%s] + !String.IsEqual(%s,%d)]' % (shown, prop('silo.drop.closed'), list_id)
                       for shown, list_id in DROPDOWNS)
    return '''
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="8C000000">colors/white.png</texture>
            <visible>%s</visible>
            <animation effect="fade" start="0" end="100" time="150" delay="%d">Visible</animation>
            <animation effect="fade" start="100" end="0" time="150">Hidden</animation>
        </control>''' % (open_, DROP_DWELL)


def dropdown(x, list_id, back, content, shown, rows, header, head_h):
    """Silo's dropdown under a bar button (the avatar's card): header, head_h
    tall (the profile), over the entries (icon and label, the focused one a
    white pill), as Silo's Apple TV app. It shows while the button or the
    dropdown has focus (Kodi can't focus a hidden control, so it's there
    whenever its button is); Up from the first entry and Back return to the
    button, Down past the last closes it and goes to the rows."""
    DROPDOWNS.append((shown, list_id))
    def entry(focused):
        lit = 'Control.HasFocus(%d)' % list_id
        def body(colour, visible):
            return '''
                    <control type="image">
                        <left>24</left><top>%(it)d</top><width>22</width><height>22</height>
                        <texture colordiffuse="%(colour)s">$VAR[SiloDropIcon]</texture>%(v)s
                    </control>
                    <control type="label">
                        <left>%(lx)s</left><width>%(lw)d</width><height>%(h)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(colour)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>%(v)s
                    </control>''' % {'it': (DROP_ROW - 22) // 2, 'colour': colour, 'v': visible, 'h': DROP_ROW,
                                 'lx': 62, 'lw': DROP_W - 100}
        if not focused:
            return body(TEXT, '')
        on, off = '\n                        <visible>%s</visible>' % lit, '\n                        <visible>!%s</visible>' % lit
        return ('''
                    <control type="image">
                        <left>4</left><top>4</top><width>%d</width><height>%d</height>
                        <texture border="28" colordiffuse="%s">silo/pill_28.png</texture>%s
                    </control>''' % (DROP_W - 40, DROP_ROW - 8, TEXT, on) + body('FF000000', on) + body(TEXT, off))
    frame = '''
            <control type="group">
                <control type="image">
                    <width>%(w)d</width><height>%(h)d</height>
                    <texture border="24" colordiffuse="F21C1F24">silo/card_landscape_mask.png</texture>
                </control>
            </control>''' % {'w': DROP_W, 'h': head_h + rows * DROP_ROW + 16}
    return '''
        <control type="group">
            <left>%(x)d</left><top>%(top)d</top>
            <visible>%(shown)s</visible>
            <!-- It opens once the tab has held focus a moment (Silo's 250 ms
                 dwell), so sweeping across the bar doesn't flash every menu. -->
            <animation effect="fade" start="0" end="100" time="180" delay="%(dwell)d">Visible</animation>
            <animation effect="zoom" start="96" end="100" center="%(cx)d,0" time="180" delay="%(dwell)d" tween="cubic" easing="out">Visible</animation>
            <!-- Back closes it, as in Silo: faded out rather than hidden, since
                 Kodi can't focus a hidden control (Down opens it again). -->
            <animation effect="fade" start="100" end="0" time="120" condition="String.IsEqual(%(closed)s,%(id)d)">Conditional</animation>
%(frame)s%(header)s
            <control type="list" id="%(id)d">
                <left>16</left><top>%(head_h)d</top><width>%(liw)d</width><height>%(lh)d</height>
                <orientation>vertical</orientation>
                <onup>%(back)s</onup>
                <onback>SetProperty(silo.drop.closed,%(id)d,home)</onback>
                <onback>%(back)s</onback>
                <onleft>noop</onleft><onright>noop</onright>
                <!-- Down past the last entry: closed, and on to the page's rows. -->
                <ondown>SetProperty(silo.drop.closed,%(id)d,home)</ondown>%(to_rows)s
                <itemlayout width="%(liw)d" height="%(row)d">%(normal)s
                </itemlayout>
                <focusedlayout width="%(liw)d" height="%(row)d">%(focused)s
                </focusedlayout>
                <content>%(content)s
                </content>
            </control>
        </control>''' % {'x': x, 'top': BAR_TOP + 76, 'shown': shown, 
                         'closed': prop('silo.drop.closed'), 'id': list_id, 'liw': DROP_W - 32, 'lh': rows * DROP_ROW, 'back': back,
                         'row': DROP_ROW, 'normal': entry(False), 'focused': entry(True), 'content': content, 'frame': frame,
                         'to_rows': bar_down('                '), 'dwell': DROP_DWELL, 'cx': DROP_W // 2,
                         'head_h': head_h, 'header': header}


# A dropdown entry's icon: one chosen in the menu editor (siloIcon), the
# section's own, else a plain list mark (a play mark read as "plays it").
DROP_ICON = '''    <variable name="SiloDropIcon">
        <value condition="!String.IsEmpty(ListItem.Property(siloIcon))">$INFO[ListItem.Property(siloIcon)]</value>
        <value condition="String.StartsWith(ListItem.Icon,silo/)">$INFO[ListItem.Icon]</value>
        <value>silo/menu_default.png</value>
    </variable>
'''


COLLECTION_KEYS = ('collections', 'collection', 'genres')
# Browse opened from a menu starts at its list's top, not where it was left (build_library.py's fresh_start).
BROWSE_FRESH = 'SetProperty(silo.browse.fresh,1,home)'


def browse_clear():
    """Every Browse list path (Kodi loads a hidden grid's path too)."""
    return (['ClearProperty(silo.browse.list.%s,home)' % key for key in PERSONAL_KEYS + COLLECTION_KEYS]
            + ['ClearProperty(silo.browse.genre,home)', 'ClearProperty(silo.browse.recent,home)'])


def collections_actions(path):
    return (['SetProperty(silo.browse.type,collections,home)'] + browse_clear()
            + ['SetProperty(silo.browse.list,%s,home)' % path, 'SetProperty(silo.browse.list.collections,%s,home)' % path,
               BROWSE_FRESH, 'ActivateWindow(1191)'])


def collection_actions(path, title):
    """One collection in Browse: Back closes the window (it wasn't opened from the cards)."""
    return (['SetProperty(silo.browse.type,collection,home)', 'ClearProperty(silo.browse.from,home)'] + browse_clear()
            + ['SetProperty(silo.browse.title,%s,home)' % title, 'SetProperty(silo.browse.list,%s,home)' % path,
               'SetProperty(silo.browse.list.collection,%s,home)' % path, BROWSE_FRESH, 'ActivateWindow(1191)'])


def section_actions(page, label, path):
    """What choosing one of a tab's sections does (sub_menus)."""
    if label in ('Browse', 'Recently Added'):
        # Silo's Browse: Silo Skyline's own grid (tools/build_library.py);
        # Recently Added is the same grid newest first, for this visit only
        # (silo.browse.recent): the sort chosen in Browse stays as it is.
        kind = 'movies' if page == 'movies' else 'tvshows'
        newest = ['SetProperty(silo.browse.recent,1,home)'] if label == 'Recently Added' else []
        return (['SetProperty(silo.browse.type,%s,home)' % kind, 'ClearProperty(silo.browse.list,home)']
                + browse_clear() + newest
                + ['SetProperty(silo.browse.path,videodb://%s/titles/,home)' % kind, BROWSE_FRESH, 'ActivateWindow(1191)'])
    if label == 'Collections':
        # Silo's collections in Skyline's Browse window (OK opens details).
        return collections_actions(path)
    if label == 'Genres':
        # The library's genres as Silo's chips in Skyline's Browse window; one
        # opens its titles there too (tools/build_library.py), not in Kodi's.
        kind = 'movies' if page == 'movies' else 'tvshows'
        return (['SetProperty(silo.browse.type,genres,home)', 'ClearProperty(silo.browse.from,home)'] + browse_clear()
                + ['SetProperty(silo.browse.genrekind,%s,home)' % kind, 'SetProperty(silo.browse.list,%s,home)' % path,
                   'SetProperty(silo.browse.list.genres,%s,home)' % path, BROWSE_FRESH, 'ActivateWindow(1191)'])
    if label == 'Coming Soon':
        # Silo's calendar, as Apple TV's Upcoming: each show you've started
        # with its next episode's date, in Skyline's Browse window.
        path = '%s?mode=widget&amp;section=comingsoon' % PLUGIN_URL
        return (['SetProperty(silo.browse.type,comingsoon,home)', 'ClearProperty(silo.browse.from,home)',
                 'SetProperty(silo.browse.list,%s,home)' % path,
                 'SetProperty(silo.browse.list.comingsoon,%s,home)' % path]
                + ['ClearProperty(silo.browse.list.%s,home)' % other for other in PERSONAL_KEYS + COLLECTION_KEYS
                   if other != 'comingsoon']
                + [BROWSE_FRESH, 'ActivateWindow(1191)'])
    if label == 'Box Sets':
        # The movie sets in Skyline's Browse window, as a grid of their own.
        return (['SetProperty(silo.browse.type,boxsets,home)', 'ClearProperty(silo.browse.from,home)',
                 'SetProperty(silo.browse.list,%s,home)' % path,
                 'SetProperty(silo.browse.list.boxsets,%s,home)' % path]
                + ['ClearProperty(silo.browse.list.%s,home)' % other for other in PERSONAL_KEYS + COLLECTION_KEYS
                   if other != 'boxsets']
                + [BROWSE_FRESH, 'ActivateWindow(1191)'])


# A tab's sections as its sub menu: a chevron over the focused tab says there is one, Up puts it in the bar's
# place, and Down or Back brings the bar back. Movies and Series have one (TV's Guide is a hero button,
# tv_hero, and Requests is all on its page: the bar's Search finds titles to request), and so has a custom
# item with a submenu (CUSTOM_SUB). Movies and Series end with a Collections row of fan cards, the biggest
# eight then See all.
SUB_PAGES = ('movies', 'series')
REQUEST_BROWSE = 1197  # Silo's request browse page: a studio's, network's or genre's titles
COLLECTION_PAGES = ('movies', 'series')
SUB_MENUS = 4600  # the group they are all in
SUB_OPEN = 'ControlGroup(%d).HasFocus()' % SUB_MENUS
CUSTOM_SUB = 4650  # the first item's submenu; its entries' buttons are its id times ten and on, as a tab's
CUSTOM_SUB_W = 300  # an entry: Kodi can't centre a chevron in one as wide as its name
CUSTOM_SUB_MAX = 8  # KodiConnectForSilo's menu.ENTRIES: four fit the bar's room, the rest scroll in
CHEVRON_W, CHEVRON_H = 40, 24
CHEVRON_ROOM = 32  # above the bar's buttons, for their chevron: 6 px clear of them
SUB_SLIDE = 44  # the bar and the sub menu each move this far as they change places
COLLECTION_SLOT = 49  # the Collections row's list id slot (list_id)


def sub_id(page_index):
    return SUB_MENUS + page_index


def collection_id(page_index):
    return list_id(page_index, COLLECTION_SLOT, False)


def chevron(left, top, visible, up=True):
    """The sign that there is more above a tab (its sub menu) or, up=False, below (the bar)."""
    return '''
                <control type="image">
                    <left>%d</left><top>%d</top>
                    <width>%d</width><height>%d</height>
                    <texture%s colordiffuse="%s">silo/chevron_up.png</texture>
                    <visible>%s</visible>
                    <animation effect="fade" start="0" end="100" time="200">Visible</animation>
                </control>''' % (left, top, CHEVRON_W, CHEVRON_H, '' if up else ' flipy="true"', BAR_TEXT, visible)


def sub_motion(shown):
    """A sub menu in the bar's place: down into it as it opens, back up as it closes. Kodi can't focus a hidden
    control unless told to."""
    return '''
                <visible allowhiddenfocus="true">%(shown)s</visible>
                <animation effect="fade" start="0" end="100" time="200">Visible</animation>
                <animation effect="slide" start="0,-%(slide)d" end="0,0" time="240" tween="cubic" easing="out">Visible</animation>
                <animation effect="fade" start="100" end="0" time="160">Hidden</animation>
                <animation effect="slide" start="0,0" end="0,-%(slide)d" time="200" tween="cubic" easing="in">Hidden</animation>''' % {
        'shown': shown, 'slide': SUB_SLIDE}


def sub_menus():
    """The tabs' sub menus (SUB_PAGES) and a custom item's."""
    return '''
        <control type="group" id="%d">%s%s
        </control>''' % (SUB_MENUS, ''.join(sub_menu(PAGES.index(page), page) for page in SUB_PAGES),
                          ''.join(custom_sub_menu(slot) for slot in range(CUSTOM_SLOTS)))


def sub_button(control_id, tab_id, width, label, clicks, left, right, visible=''):
    """A sub menu's button: as the bar's, with the chevron that says the bar is below it. visible is its group's alone:
    Kodi doesn't work out what shows inside a closed sub menu, and a button that wasn't there when Home loaded would
    refuse the focus that opens it."""
    visible = '\n                    <visible>%s</visible>' % visible if visible else ''
    return '''
                <control type="group" id="%(group)d">
                    <width>%(w)d</width><height>60</height>%(visible)s
                    <control type="button" id="%(id)d">
                        <width>%(w)d</width><height>60</height>
                        <label>%(label)s</label>
                        <font>silo_tab</font>
                        <align>center</align><aligny>center</aligny>
                        <textoffsetx>20</textoffsetx>
                        <textcolor>%(dim)s</textcolor>
                        <focusedcolor>FF000000</focusedcolor>
                        <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                        <texturenofocus />%(clicks)s
                        %(left)s%(right)s
                        <ondown>SetFocus(%(tab)d)</ondown>
                        <onback>SetFocus(%(tab)d)</onback>
                    </control>%(chevron)s
                </control>''' % {
        'group': control_id + 1000, 'id': control_id, 'w': width, 'label': label, 'dim': BAR_TEXT, 'text': TEXT,
        'clicks': clicks, 'tab': tab_id, 'left': left, 'right': right, 'visible': visible,
        'chevron': chevron((width - CHEVRON_W) // 2, 70, 'Control.HasFocus(%d)' % control_id, up=False)}


def sub_list(gid, name, buttons):
    """A sub menu: its buttons in the bar's place, centred where the bar's are."""
    return '''
            <!-- %(name)s sub menu. -->
            <control type="grouplist" id="%(gid)d">
                <left>%(x)d</left><top>%(top)d</top>
                <width>%(w)d</width><height>%(h)d</height>
                <orientation>horizontal</orientation>
                <align>center</align>
                <itemgap>%(gap)d</itemgap>%(motion)s%(buttons)s
            </control>''' % {'name': name, 'gid': gid, 'x': BAR_LEFT, 'top': BAR_TOP + 2, 'w': BAR_RIGHT - BAR_LEFT,
                             'h': 70 + CHEVRON_H, 'gap': BAR_GAP, 'motion': sub_motion('ControlGroup(%d).HasFocus()' % gid),
                             'buttons': buttons}


def sub_menu(index, page):
    """A tab's: its sections."""
    gid, tab_id = sub_id(index), 9002 + index
    buttons = ''
    for number, (label, path) in enumerate(SECTIONS[page]):
        control_id = gid * 10 + number
        # Another page's tab stops a channel playing on the TV page; so does its sub menu.
        clicks = '\n                        <onclick condition="%s">PlayerControl(Stop)</onclick>' % TV_PREVIEWING
        clicks += ''.join('\n                        <onclick>%s</onclick>' % a for a in section_actions(page, label, path))
        buttons += sub_button(
            control_id, tab_id, 60 + 17 * len(label), label, clicks,
            '<onleft>%s</onleft>' % ('SetFocus(%d)' % (control_id - 1) if number else 'noop'),
            '<onright>%s</onright>' % ('SetFocus(%d)' % (control_id + 1) if number < len(SECTIONS[page]) - 1 else 'noop'))
    return sub_list(gid, "%s: its tab's" % TAB_LABELS[page], buttons)


def custom_sub_id(slot):
    return CUSTOM_SUB + slot


def custom_sub_menu(slot):
    """An item of the viewer's own: its submenu's entries, each running what was chosen for it."""
    gid = custom_sub_id(slot)
    buttons = ''
    for number in range(CUSTOM_SUB_MAX):
        control_id = gid * 10 + number
        name, action = (custom_prop(slot, 'sub.%d.%s' % (number + 1, field)) for field in ('name', 'action'))
        clicks = '\n                        <onclick condition="%s">PlayerControl(Stop)</onclick>' % TV_PREVIEWING
        clicks += '\n                        <onclick>$INFO[%s]</onclick>' % action
        last = number == CUSTOM_SUB_MAX - 1
        buttons += sub_button(
            control_id, CUSTOM_IDS[slot], CUSTOM_SUB_W, '$INFO[%s]' % name, clicks,
            '<onleft>%s</onleft>' % ('SetFocus(%d)' % (control_id - 1) if number else 'noop'),
            '<onright>noop</onright>' if last else
            '<onright condition="!String.IsEmpty(%(name)s)">SetFocus(%(next)d)</onright>'
            '<onright condition="String.IsEmpty(%(name)s)">noop</onright>' % {
                'next': control_id + 1, 'name': custom_prop(slot, 'sub.%d.name' % (number + 2))},
            '!String.IsEmpty(%s)' % name)
    return sub_list(gid, "An item of the viewer's own: its", buttons)


def collection_rule(page, page_index):
    # Shown whenever the page's libraries have collections (KodiConnectForSilo
    # publishes the path only then): Kodi never loads a hidden list.
    return '%s + !String.IsEmpty(%s)' % (page_visible(page), prop('silo.%s.collections' % page))


def collection_row(page, page_index):
    """The page's Collections row: Silo's fan cards, then See all."""
    cid = collection_id(page_index)
    slots = range(rows_of(page), 0, -1)
    up = page_rows(page_index, slots)
    above = ' + '.join('!' + shown(k) for k in up)
    moves = first_visible('onup', up)
    moves += '\n                    <onup condition="%s">SetFocus(%d)</onup>' % (above, 9002 + page_index)
    moves += back_to_tab(page_index, '%d' % (9002 + page_index))
    item_w, item_h = FAN_CARD_W + 40, FAN_CARD_H + 12 + 24
    return '''
            <control type="group">
                <height>%(group_h)d</height>
                <visible>$EXP[SiloRow%(id)d]</visible>
                <control type="label">
                    <left>%(x)d</left><top>0</top>
                    <width>1500</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>Collections</label>
                </control>
                <control type="list" id="%(id)d">
                    <visible>$EXP[SiloRow%(id)d]</visible>
                    <left>%(lx)d</left><top>%(cards_top)d</top>
                    <width>%(lw)d</width><height>%(item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
%(clicks)s
                    <onfocus>SetProperty(silo.row,%(id)d,home)</onfocus>%(moves)s
                    <content target="videos">$INFO[%(path)s,,&amp;top=8]</content>
                    <itemlayout width="%(item_w)d" height="%(item_h)d">%(normal)s
                    </itemlayout>
                    <focusedlayout width="%(item_w)d" height="%(item_h)d">%(focused)s
                    </focusedlayout>
                </control>
            </control>''' % {'group_h': BAND_H, 'id': cid, 'x': SAFE_X, 'text': TEXT, 'lx': SAFE_X - 6,
                             'lw': 1920 - SAFE_X + 6, 'cards_top': CARDS_TOP, 'moves': moves,
                             'path': prop('silo.%s.collections' % page), 'item_w': item_w, 'item_h': item_h,
                             'normal': fan_row_card(False, cid), 'focused': fan_row_card(True, cid),
                             'clicks': ''.join('\n                    <onclick condition="%s">%s</onclick>' % (c, a)
                                               for c, actions in (('String.IsEqual(ListItem.Property(silo.see_all),true)',
                                                                   collections_actions('$INFO[%s]' % prop('silo.%s.collections' % page))),
                                                                  ('!String.IsEqual(ListItem.Property(silo.see_all),true)',
                                                                   collection_actions('$INFO[ListItem.FolderPath]', '$INFO[ListItem.Label]')))
                                               for a in actions)}


FAN_CARD_W, FAN_CARD_H = 430, 234


def fan_row_card(focused, list_id_):
    """A Collections row card: Silo's fan card (430x234), or See all."""
    lit = 'Control.HasFocus(%d)' % list_id_
    see_all = 'String.IsEqual(ListItem.Property(silo.see_all),true)'
    minis = ''
    for number, x, angle in ((3, 112, 7), (1, 20, -8), (2, 66, -1)):
        minis += '''
                        <control type="image">
                            <left>%(x)d</left><top>%(y)d</top><width>104</width><height>156</height>
                            <aspectratio>scale</aspectratio>
                            <texture background="true" diffuse="silo/card_poster_mask.png" fallback="silo/card_empty.png">$INFO[ListItem.Property(silo.fan%(n)d)]</texture>
                            <animation effect="rotate" end="%(a)d" center="auto" time="0" condition="true">Conditional</animation>
                            <visible>!String.IsEmpty(ListItem.Property(silo.fan%(n)d))</visible>
                        </control>''' % {'x': x, 'y': (FAN_CARD_H - 156) // 2 + 6, 'n': number, 'a': -angle}
    zoom = focus_zoom(lit, 20) if focused else ''
    return '''
                    <control type="group">%(zoom)s
                        <control type="image">
                            <left>6</left><top>6</top><width>%(w)d</width><height>%(h)d</height>
                            <texture border="24" colordiffuse="FF1E2024">silo/card_landscape_mask.png</texture>
                        </control>
                        <control type="group">
                            <visible>!%(see_all)s</visible>%(minis)s
                            <control type="textbox">
                                <left>240</left><top>40</top><width>180</width><height>110</height>
                                <font>silo_card_title</font>
                                <textcolor>%(text)s</textcolor>
                                <label>$INFO[ListItem.Label]</label>
                            </control>
                            <control type="label">
                                <left>240</left><top>%(cy)d</top><width>180</width><height>30</height>
                                <font>silo_badge</font>
                                <textcolor>%(hint)s</textcolor>
                                <label>[UPPERCASE]$VAR[SiloCardCount][/UPPERCASE]</label>
                            </control>
                        </control>
                        <control type="label">
                            <left>6</left><top>6</top><width>%(w)d</width><height>%(h)d</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_row</font>
                            <textcolor>%(text)s</textcolor>
                            <label>$INFO[ListItem.Label]  ›</label>
                            <visible>%(see_all)s</visible>
                        </control>
                    </control>''' % {'hint': HINT_DIM, 'zoom': zoom, 'w': FAN_CARD_W, 'h': FAN_CARD_H, 'minis': minis, 'text': TEXT,
                                     'cy': FAN_CARD_H - 54, 'see_all': see_all}


AVATAR_MENU = 9211
PLUGIN_URL = 'plugin://plugin.video.kodiconnectforsilo/'
# The avatar card's lists. Each has its own grid in Browse with its own path
# (silo.browse.list.<key>); only the open one's is set, since Kodi loads a
# grid's path even while the grid is hidden.
PERSONAL_KEYS = ('watchlist', 'favorites', 'history', 'comingsoon', 'boxsets')


def avatar_menu():
    """Silo's profile menu: a card under the avatar, shown while it has focus;
    Down or OK goes in. Switch Profile is Kodi's own profile switch when Kodi
    has profiles, else KodiConnectForSilo's switch of the Silo profile."""
    def personal(key):
        path = '%s?mode=widget&amp;section=%s' % (PLUGIN_URL, key)
        return (['SetProperty(silo.browse.type,%s,home)' % key,
                 'SetProperty(silo.browse.list,%s,home)' % path, 'SetProperty(silo.browse.list.%s,%s,home)' % (key, path)]
                + ['ClearProperty(silo.browse.list.%s,home)' % other for other in PERSONAL_KEYS + COLLECTION_KEYS
                   if other != key]
                + [BROWSE_FRESH, 'ActivateWindow(1191)'])
    entries = [
        ('Switch Profile', 'profile', [('Integer.IsGreater(System.ProfileCount,1)', 'System.LogOff'),
                                       ('!Integer.IsGreater(System.ProfileCount,1)', 'RunPlugin(%s?mode=profile)' % PLUGIN_URL)]),
        ('Watchlist', 'watchlist', personal('watchlist')),
        ('Favorites', 'favorites', personal('favorites')),
        ('History', 'history', personal('history')),
        ('Silo Settings', 'settings', ['ActivateWindow(Videos,%s,return)' % PLUGIN_URL]),  # the bar's Settings is Kodi's
        ('Sign out', 'signout', ['RunPlugin(%s?mode=signout)' % PLUGIN_URL]),
    ]
    items = ''
    for label, icon, actions in entries:
        clicks = ''.join('\n                        <onclick condition="%s">%s</onclick>' % a if isinstance(a, tuple)
                         else '\n                        <onclick>%s</onclick>' % a for a in actions)
        items += '''
                    <item>
                        <label>%s</label>
                        <icon>silo/menu_%s.png</icon>%s
                    </item>''' % (label, icon, clicks)
    # Silo's profile header: the picture (or initial), the name and the
    # server's host in mono, over a hairline.
    has_picture = '!String.IsEmpty(%s)' % prop('silo.avatar')
    header = '''
            <control type="image">
                <left>28</left><top>22</top><width>56</width><height>56</height>
                <texture colordiffuse="33FFFFFF">silo/avatar_mask.png</texture>
                <visible>!%(has_picture)s</visible>
            </control>
            <control type="label">
                <left>28</left><top>22</top><width>56</width><height>56</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(initial)s]</label>
                <visible>!%(has_picture)s</visible>
            </control>
            <control type="image">
                <left>28</left><top>22</top><width>56</width><height>56</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" diffuse="silo/avatar_mask.png">$INFO[%(picture)s]</texture>
                <visible>%(has_picture)s</visible>
            </control>
            <control type="label">
                <left>100</left><top>20</top><width>%(lw)d</width><height>34</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(name)s]</label>
            </control>
            <control type="label">
                <left>100</left><top>52</top><width>%(lw)d</width><height>28</height>
                <aligny>center</aligny>
                <font>silo_mono</font>
                <textcolor>%(hint)s</textcolor>
                <label>$INFO[%(server)s]</label>
            </control>
            <control type="image">
                <left>28</left><top>98</top><width>%(rule)d</width><height>2</height>
                <texture colordiffuse="1AFFFFFF">colors/white.png</texture>
            </control>''' % {'hint': HINT_DIM, 'has_picture': has_picture, 'text': TEXT, 'initial': prop('silo.profile_initial'),
                             'picture': prop('silo.avatar'), 'name': prop('silo.profile_name'),
                             'server': prop('silo.server'), 'lw': DROP_W - 128, 'rule': DROP_W - 56}
    return dropdown(1920 - SAFE_X - DROP_W, AVATAR_MENU, 'SetFocus(9011)', items,
                    'Control.HasFocus(9011) | Control.HasFocus(%d)' % AVATAR_MENU, len(entries), header, 110)


def tab_shown(page):
    """When the page's tab is in the bar: '' for always."""
    if page == 'home':
        return ''
    if page == 'tv':  # Live TV's page: when Kodi has TV channels, not one of Silo's pages
        return 'PVR.HasTVChannels + !Skin.HasSetting(%s)' % HIDE_TV
    if page == 'recents':  # KodiConnectForSilo's page, not one of Silo's
        return RECENTS_SHOWN
    if page == 'music':
        return MUSIC_SHOWN
    return '%s + !Skin.HasSetting(%s)' % (page_there(page), {'movies': HIDE_MOVIES, 'series': HIDE_SHOWS, 'requests': HIDE_REQUESTS}[page])


def page_there(page):
    """Whether Silo has the page (KodiConnectForSilo), its tab hidden or not."""
    return 'String.Contains(%s,%s)' % (prop('silo.pages'), page)


def tab(control_id, page, page_index):
    visible = tab_shown(page) and '\n                <visible>%s</visible>' % tab_shown(page)
    # An icon tab (TAB_ICONS): its icon in the pill, black when focused, as icon_tab's.
    icon = ''.join('''
                <control type="image">
                    <left>14</left><top>14</top>
                    <width>32</width><height>32</height>
                    <texture colordiffuse="%s">%s</texture>
                    <visible>%sControl.HasFocus(%d)</visible>
                </control>''' % (colour, TAB_ICONS[page], focus, control_id)
                   for colour, focus in (('FF000000', ''), (BAR_TEXT, '!'))) if page in TAB_ICONS else ''
    # The group's id is its place's: Left and Right go by those (bar_moves).
    return '''
            <control type="group" id="$PARAM[place]">
                <top>%(room)d</top><width>%(width)d</width><height>60</height>%(visible)s
                <control type="image">
                    <width>%(width)d</width><height>60</height>
                    <texture border="30" colordiffuse="%(current)s">silo/pill.png</texture>
                    <visible>%(selected)s + !Control.HasFocus(%(id)d)</visible>
                </control>
                <control type="button" id="%(id)d">%(visible)s
                    <width>%(width)d</width><height>60</height>
                    <label>%(label)s</label>
                    <font>silo_tab</font>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(dim)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus />
%(preview_off)s                    <onclick>SetProperty(silo.page,%(page)s,home)</onclick>%(preview_on)s
                    <onclick>ClearProperty(silo.row,home)</onclick>%(moves)s
%(focus_rows)s%(sub)s
                </control>%(icon)s%(chevron)s
            </control>''' % {'room': CHEVRON_ROOM, 'width': tab_width(page),
                            # Its sub menu, and the chevron that says so.
                            'sub': '\n                    <onup>SetFocus(%d)</onup>' % (sub_id(page_index) * 10) if page in SUB_PAGES else '',
                            'chevron': chevron((tab_width(page) - CHEVRON_W) // 2, 2 - CHEVRON_ROOM, 'Control.HasFocus(%d)' % control_id)
                            if page in SUB_PAGES else '', 'visible': visible, 'icon': icon,
                            'selected': page_visible(page), 'id': control_id,
                            'label': '' if page in TAB_ICONS else TAB_LABELS[page],
                            'dim': BAR_TEXT, 'text': TEXT, 'page': page, 'current': BAR_CURRENT,
                            'moves': bar_moves(control_id),
                            # OK on the page already showing goes into its rows. On another page's
                            # tab these don't apply (Kodi checks a click's conditions before
                            # it sets the page, and the rows are hidden until drawn): the
                            # first-row timer takes focus there, which ClearProperty(silo.row)
                            # starts. The YouTube screen's bar presses a tab whose page is set.
                            'focus_rows': first_visible('onclick', page_rows(page_index, range(1, min(LOOKAHEAD, rows_of(PAGES[page_index])) + 1))),
                            # The TV page's preview: the TV tab starts the last channel
                            # watched (KodiConnectForSilo), any other tab stops it.
                            'preview_off': '' if page == 'tv' else
                            '                    <onclick condition="%s">PlayerControl(Stop)</onclick>\n' % TV_PREVIEWING,
                            # Unless Settings > Plays on opening says otherwise (TV_AUTOPLAY_LAST).
                            'preview_on': '\n                    <onclick condition="!Player.HasMedia + %s">'
                            'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_preview)</onclick>' % TV_AUTOPLAY_LAST
                            if page == 'tv' else ''}


def youtube_tab():
    """YouTube: OK opens the YouTube add-on's TV interface, its own window
    (Back returns here). A Live TV preview behind the TV page is stopped first."""
    return '''
            <control type="group" id="$PARAM[place]">
                <top>%(room)d</top><width>%(width)d</width><height>60</height>
                <visible>%(shown)s</visible>
                <control type="button" id="%(id)d">
                    <visible>%(shown)s</visible>
                    <width>%(width)d</width><height>60</height>
                    <label>%(label)s</label>
                    <font>silo_tab</font>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(dim)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus />
                    <onclick condition="%(previewing)s">PlayerControl(Stop)</onclick>
                    <onclick>ClearProperty(%(leave)s,home)</onclick>
                    <onclick>ClearProperty(%(leaving)s,home)</onclick>
                    <onclick>ClearProperty(%(returned)s,home)</onclick>
                    <onclick>RunPlugin(plugin://plugin.video.youtube/tv/)</onclick>%(moves)s
                </control>
            </control>''' % {'room': CHEVRON_ROOM, 'id': YOUTUBE_TAB, 'width': YOUTUBE_WIDTH,
                            'shown': YOUTUBE_SHOWN, 'label': YOUTUBE_LABEL, 'dim': BAR_TEXT, 'text': TEXT,
                            'previewing': TV_PREVIEWING, 'moves': bar_moves(YOUTUBE_TAB),
                            'leave': YOUTUBE_LEAVE, 'leaving': YOUTUBE_LEAVING, 'returned': YOUTUBE_RETURNED}



# The YouTube screen (the add-on's window, laid out by build_youtube.py) shows this bar too, YouTube's tab
# lit. Its buttons can't act on Home from there: one names itself in this property and puts the focus on the
# add-on's menu, which then sends Back (build_youtube.py): the add-on closes its window on Back in its menu.
# (Sent with the click, Back reached the add-on before the click's own Select: closed by the Back, the add-on
# took the Select for a skin reload and opened the window again.)
# Home, shown again, presses the button.
YOUTUBE_LEAVE = 'silo.youtube.leave'
# The item (its place, from 1; 'power' for the power button) whose settings were opened from the bar, on Back from
# them (build_menu.py).
MENU_BACK = 'silo.menu.back'
# Back in the add-on's menu goes up to the bar, as on Skyline's pages: the menu's <onback> sets this and focuses
# the bar; the add-on, seeing Back away from its menu, focuses its menu again, whose <onfocus> then goes on to
# the bar (build_youtube.py). Back on the bar focuses the menu, where the add-on's Back closes the window.
YOUTUBE_TO_BAR = 'silo.youtube.tobar'
# Set while the YouTube screen has been sent Back to leave (youtube_leave_timers): one Back at a time.
YOUTUBE_LEAVING = 'silo.youtube.leaving'
# The button pressed on Home's return from the YouTube screen, for youtube_return_timer's check.
YOUTUBE_RETURNED = 'silo.youtube.returned'
YOUTUBE_RETRY = 2  # seconds before leaving sends Back again, should the screen still show
YOUTUBE_RAIL, YOUTUBE_ROW = 100, 200  # the add-on's menu and focused row (build_youtube.py)


def youtube_page_of(control_id):
    """The page a button of the bar opens (a tab's, or a custom item's), else None."""
    if 9002 <= control_id < 9002 + len(TABBED):
        return PAGES.index(TABBED[control_id - 9002])
    return PAGES.index('custom') if control_id in CUSTOM_IDS else None


def youtube_return():
    """Home's <onload>: back from the YouTube screen's bar, press the button chosen there: focus it and
    send Select to Home (10000), as OK would. SendClick only tells the window, not the button's onclick;
    and while Home loads Kodi's active window is still the YouTube screen closing, so Home is named.
    Kodi restores Home's focus (<defaultcontrol always="true">) after these: a tab chosen there has set
    its page already (youtube_bar), so that lands on the page's first row. youtube_return_timer checks."""
    leave = prop(YOUTUBE_LEAVE)
    out = ''
    for control_id in BAR_BUTTONS:
        if control_id == YOUTUBE_TAB:
            continue
        chosen = 'String.IsEqual(%s,%d)' % (leave, control_id)
        out += ('    <onload condition="%s">SetFocus(%d)</onload>\n'
                '    <onload condition="%s">Action(Select,10000)</onload>\n' % (chosen, control_id, chosen))
    # Cleared at once: Home runs its <onload> each time it shows again, so a window the button
    # opened (Search, Settings) would open again as it closed.
    shown = '!String.IsEmpty(%s)' % leave
    return out + ('    <onload condition="%s">SetProperty(%s,$INFO[%s],home)</onload>\n'
                  '    <onload condition="%s">ClearProperty(%s,home)</onload>\n'
                  % (shown, YOUTUBE_RETURNED, leave, shown, YOUTUBE_LEAVE))


def youtube_return_timer():
    """A skin timer (xml/Timers.xml), once Home is up after the YouTube screen: should focus have landed
    on a row of another page than the one chosen (Kodi restores Home's focus after its <onload>, to the
    first row showing then: Movies' Collections row while its other rows waited, say), press the tab
    again. silo.row set elsewhere keeps the first-row timer from running, and rows away from it draw
    blank cards. Timers run about twice a second, so the <onload> press does the work, not this."""
    returned = prop(YOUTUBE_RETURNED)
    actions = ''
    for control_id in BAR_BUTTONS:
        index = youtube_page_of(control_id)
        if index is None:
            continue
        wrong = ('String.IsEqual(%s,%d) + !String.IsEmpty(%s) + !String.StartsWith(%s,%d)'
                 % (returned, control_id, prop('silo.row'), prop('silo.row'), 50 + index))
        actions += ('        <onstop condition="%s">SetFocus(%d)</onstop>\n'
                    '        <onstop condition="%s">Action(Select,10000)</onstop>\n' % (wrong, control_id, wrong))
    return ('    <timer>\n'
            '        <name>silo_youtube_return</name>\n'
            '        <description>Back from the YouTube screen\'s bar: the chosen page\'s rows have focus (tools/build_home.py)</description>\n'
            '        <start>Window.IsActive(home) + !String.IsEmpty(%s)</start>\n'
            '        <stop>true</stop>\n%s'
            '        <onstop>ClearProperty(%s,home)</onstop>\n'
            '    </timer>\n' % (returned, actions, YOUTUBE_RETURNED))


def menu_onload():
    """Home's <onload>: back from the menu page, opened by holding OK on an item in the bar: on that item again. A
    deleted or hidden one leaves the focus where Home puts it."""
    return ''.join('    <onload condition="String.IsEqual(%s,%d) + %s">SetFocus(%d)</onload>\n'
                   % (prop(MENU_BACK), slot + 1, custom_shown(slot), control_id) for slot, control_id in enumerate(CUSTOM_IDS)) \
        + '    <onload condition="String.IsEqual(%s,power)">SetFocus(9010)</onload>\n' % prop(MENU_BACK) \
        + '    <onload>ClearProperty(%s,home)</onload>\n' % MENU_BACK


def youtube_leave_timers():
    """Skin timers (xml/Timers.xml), the fallback for closing the YouTube screen once a button on its
    bar chose something on Home (YOUTUBE_LEAVE): the button puts focus on the add-on's menu, whose
    <onfocus> sends Back (build_youtube.py), which closes the screen. The <onfocus> marks its Back
    (YOUTUBE_LEAVING); a timer sends one when none was sent, or again should the screen still show
    YOUTUBE_RETRY seconds on: one at a time, as a second Back reaching the closed screen opens it again.
    Not the timer alone: timers run about twice a second and need two runs, so leaving took a second.
    Its start condition reads YOUTUBE_LEAVE, so the menu tests it with a condition of its own
    (build_youtube.py LEAVING_NOW): sharing this one's, the menu now and then had its stale answer."""
    leave, leaving = prop(YOUTUBE_LEAVE), prop(YOUTUBE_LEAVING)
    return ('    <timer>\n'
            '        <name>silo_youtube_leave</name>\n'
            '        <description>Close the YouTube screen for the button chosen on its bar (tools/build_home.py)</description>\n'
            '        <start>Window.IsActive(youtube-tv.xml) + Control.HasFocus(%d) + !String.IsEmpty(%s) + String.IsEmpty(%s)</start>\n'
            '        <stop>true</stop>\n'
            '        <onstop>SetProperty(%s,1,home)</onstop>\n'
            '        <onstop>Action(Back)</onstop>\n'
            '    </timer>\n'
            '    <timer>\n'
            '        <name>silo_youtube_leaving</name>\n'
            '        <description>Let silo_youtube_leave send Back again, should the screen still show (tools/build_home.py)</description>\n'
            '        <start reset="true">!String.IsEmpty(%s)</start>\n'
            '        <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(silo_youtube_leaving),%d)</stop>\n'
            '        <onstop>ClearProperty(%s,home)</onstop>\n'
            '    </timer>\n' % (YOUTUBE_RAIL, leave, leaving, YOUTUBE_LEAVING, leaving, YOUTUBE_RETRY, YOUTUBE_LEAVING))


def youtube_button(name):
    """One of the bar's buttons on the YouTube screen, YouTube's lit; or Search, Settings, Power and the profile, by id.
    OK on another closes the YouTube screen and presses it on Home; Down goes to the rows."""
    def moves(control_id):
        kept = [line for line in bar_moves(control_id).split('\n')
                if line.strip() and '<ondown' not in line and '<onback' not in line]
        return '\n' + '\n'.join(kept) + '\n                    <ondown>SetFocus(%d)</ondown>' % YOUTUBE_ROW + close_back()

    def close_back():
        # Back on the bar: focus the add-on's menu, so that the add-on, given the same Back, finds it there and
        # closes its window. Only that one Back: one more after the window closed makes the add-on open it again
        # (its skin-reload check, 8.0.0~beta16+).
        return '\n                    <onback>SetFocus(%d)</onback>' % YOUTUBE_RAIL

    def leave(control_id, page=None):
        # A tab sets its page before the window closes: Home, shown again, focuses its rows
        # (<defaultcontrol always="true">) before it has drawn a page the tab's press changes, so
        # it would focus the old page's first row, and the hero would show that row's title.
        # Not silo.row, which the tab's press on Home clears (youtube_return): as Home shows again,
        # Kodi picks each list's card layout anew (rows_near) but keeps the cards it laid out, and
        # redraws them only when a layout's condition changes while Home is up. Cleared here, a row
        # away when Home closed kept its blank cards: Recents' first row, after its YouTube card.
        early = ('SetProperty(silo.page,%s,home)' % page,) if page else ()
        return ''.join('\n                    <onclick>%s</onclick>' % action for action in early + (
            'SetProperty(%s,%d,home)' % (YOUTUBE_LEAVE, control_id), 'SetFocus(%d)' % YOUTUBE_RAIL))

    def text_tab(control_id, label, width, visible, lit, page=None):
        return '''
            <control type="group" id="$PARAM[place]">
                <width>%(width)d</width><height>60</height>%(visible)s
                <control type="image">
                    <width>%(width)d</width><height>60</height>
                    <texture border="30" colordiffuse="%(current)s">silo/pill.png</texture>
                    <visible>%(lit)s + !Control.HasFocus(%(id)d)</visible>
                </control>
                <control type="button" id="%(id)d">%(visible)s
                    <width>%(width)d</width><height>60</height>
                    <label>%(label)s</label>
                    <font>silo_tab</font>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(dim)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus />%(clicks)s%(moves)s
                </control>
            </control>''' % {'id': control_id, 'width': width, 'label': label,
                              'visible': '\n                <visible>%s</visible>' % visible if visible else '',
                              'lit': 'true' if lit else 'false', 'current': BAR_CURRENT, 'dim': BAR_TEXT, 'text': TEXT,
                              'clicks': '\n                    <onclick>SetFocus(%d)</onclick>' % YOUTUBE_ROW if lit
                              else leave(control_id, page), 'moves': moves(control_id)}

    def icon(control_id, texture, page=None):
        return re.sub(r'\n\s*<onclick>.*?</onclick>(\n\s*<on(left|right|down|back)[^\n]*)*', '',
                      icon_tab(control_id, texture, 'noop'), flags=re.S).replace(
            '<texturenofocus />', '<texturenofocus />%s%s' % (leave(control_id, page), moves(control_id)))

    kept = {control_id: texture for control_id, texture, _ in BAR_KEPT}
    if name in kept:
        return icon(name, kept[name])
    if name == 'youtube':
        return text_tab(YOUTUBE_TAB, YOUTUBE_LABEL, YOUTUBE_WIDTH, YOUTUBE_SHOWN, True)
    if name in TABBED:
        visible = tab_shown(name)
        if name not in TAB_ICONS:
            return text_tab(BAR_IDS[name], TAB_LABELS[name], tab_width(name), visible, False, name)
        button = icon(BAR_IDS[name], TAB_ICONS[name], name)
        return only_shown(button, visible) if visible else button
    if name in ('cameras', 'house'):
        texture, shown = {'cameras': ('silo/camera_icon.png', CAMERAS_SHOWN), 'house': ('silo/house_icon.png', HOUSE_SHOWN)}[name]
        return only_shown(icon(BAR_IDS[name], texture), shown)
    if name == 9011:
        profile = avatar()
        profile = re.sub(r'<onclick>SetFocus\(%d,0,absolute\)</onclick>.*?(\n\s*</control>)' % AVATAR_MENU,
                         lambda m: leave(9011).lstrip() + moves(9011) + m.group(1), profile, count=1, flags=re.S)
        return re.sub(r'\n\s*<!-- Its card has focus.*?</control>', '', profile, count=1, flags=re.S)
    return custom_buttons(CUSTOM_IDS.index(BAR_IDS[name]), leave(BAR_IDS[name]), moves(BAR_IDS[name]),
                          '\n                <ondown>SetFocus(%d)</ondown>%s' % (YOUTUBE_ROW, close_back()), 0)


def youtube_bar():
    """Home's bar for the YouTube screen: the same buttons where Home has them."""
    buttons = youtube_button(9001) + bar_places(BAR_ON_YOUTUBE) + youtube_button(9009) + youtube_button(9010)
    profile = youtube_button(9011)
    return '''
        <!-- Skyline's bar (tools/build_home.py, youtube_bar), YouTube's tab lit. -->
        <control type="grouplist" id="9000">
            <left>%(bar_left)d</left><top>58</top>
            <width>%(bar_w)d</width><height>60</height>
            <orientation>horizontal</orientation>
            <align>center</align>
            <itemgap>%(gap)d</itemgap>
            <ondown>SetFocus(%(row)d)</ondown>%(buttons)s
        </control>%(profile)s''' % {'gap': BAR_GAP, 'row': YOUTUBE_ROW, 'buttons': buttons,
                                       'bar_left': BAR_LEFT, 'bar_w': BAR_RIGHT - BAR_LEFT,
                                       'profile': profile}

TV_PAGE = 'String.IsEqual(Window(Home).Property(silo.page),tv)'
# Settings > Home > Plays on opening (Skin.SelectBool): none set is the last channel.
TV_AUTOPLAY_LAST = '!Skin.HasSetting(SkylineTvAutoplayWatch) + !Skin.HasSetting(SkylineTvAutoplayOff)'
TV_RESTART = 4812  # the TV hero's Start over
# The channel playing has catch-up (KodiConnectForSilo's tv.playing_archive).
TV_ARCHIVE = 'String.IsEqual(Window(Home).Property(silokodi.tv.playing_archive),1)'
# A Live TV channel playing behind the TV page: Home doesn't stop it, and
# leaving the TV page for another tab does.
TV_PREVIEWING = 'VideoPlayer.Content(LiveTV) + ' + TV_PAGE
# It plays as the page's backdrop, where the other pages show a title's art.
TV_PLAYING = TV_PAGE + ' + Player.HasVideo'
TV_GUIDE = 4811
TV_SPORTS = 4813  # the TV hero's Sports: the Sports Hub, full screen (Skyline's window 1184)
TV_MULTIVIEW = 4814  # the TV hero's Multiview: two to four channels at once (window 1179, build_multiview.py)
# The hero tells what's playing until a card has focus (then that card's).
TV_HERO_PLAYING = '%s + [ControlGroup(%d).HasFocus() | String.IsEmpty(Window(Home).Property(silo.row))]' % (
    TV_PLAYING, TV_BUTTONS)
# The title without the guide's live mark (KodiConnectForSilo's), as the cards'.
TV_HERO = {'SiloTvLogo': '$INFO[Player.Icon]',
           'SiloTitle': '$INFO[Window(Home).Property(silokodi.tv.playing_title)]',
           'SiloHeroFacts': '$INFO[VideoPlayer.ChannelName]$INFO[VideoPlayer.StartTime,  ·  ,]$INFO[VideoPlayer.EndTime, – ,]',
           'SiloPlot': '$INFO[Window(Home).Property(silokodi.tv.playing_plot)]', 'SiloDetail': '', 'SiloLogoArt': '',
           # The programme's picture (KodiConnectForSilo's): the channel itself plays in
           # its Recent channels card (tv_logo), as Sky Stream's.
           'SiloHeroArt': '$INFO[Window(Home).Property(silokodi.tv.banner_picture)]'}
# A TV card whose channel is the one playing (KodiConnectForSilo's tv.playing_id).
TV_CARD_PLAYING = ('VideoPlayer.Content(LiveTV) + %s + !String.IsEmpty(ListItem.Property(home.tv.recent)) + '
                   'String.IsEqual(ListItem.Property(home.tv.recent),Window(Home).Property(silokodi.tv.playing_id))')


def hero_pill(control_id, label, icon, clicks, width, moves, visible=None):
    """A hero button as Play and More info: an icon and a label in a pill,
    lit when focused. clicks: [(condition or None, action)]; moves: its
    <onup>... tags (and any <onfocus>); visible: when it shows, if not always."""
    lit = 'Control.HasFocus(%d)' % control_id
    return '''
                <control type="group">
                    <width>%(w)d</width><height>56</height>%(visible)s
                    <control type="button" id="%(id)d">
                        <width>%(w)d</width><height>56</height>
                        <label />
                        <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
                        <texturenofocus border="28" colordiffuse="33FFFFFF">silo/pill_28.png</texturenofocus>%(clicks)s%(moves)s
                    </control>
                    <control type="image">
                        <left>26</left><top>15</top><width>26</width><height>26</height>
                        <texture colordiffuse="FF000000">%(icon)s</texture>
                        <visible>%(lit)s</visible>
                    </control>
                    <control type="image">
                        <left>26</left><top>15</top><width>26</width><height>26</height>
                        <texture colordiffuse="%(text)s">%(icon)s</texture>
                        <visible>!%(lit)s</visible>
                    </control>
                    <control type="label">
                        <left>66</left><width>%(lw)d</width><height>56</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>FF000000</textcolor>
                        <label>%(label)s</label>
                        <visible>%(lit)s</visible>
                    </control>
                    <control type="label">
                        <left>66</left><width>%(lw)d</width><height>56</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(text)s</textcolor>
                        <label>%(label)s</label>
                        <visible>!%(lit)s</visible>
                    </control>
                </control>''' % {'visible': '\n                    <visible>%s</visible>' % visible if visible else '', 'id': control_id, 'w': width, 'lw': width - 80, 'text': TEXT, 'icon': icon,
                             'label': label, 'lit': lit, 'moves': moves,
                             'clicks': ''.join('\n                        <onclick%s>%s</onclick>' % (
                                 ' condition="%s"' % c if c else '', a) for c, a in clicks)}


def hero_pill_moves(up, down_page, left, right, back):
    down = first_visible('ondown', page_rows(PAGES.index(down_page), range(1, rows_of(down_page) + 1)),
                         '                        ')
    return ('\n                        <onup>SetFocus(%d)</onup>%s'
            '\n                        <onleft>%s</onleft><onright>%s</onright>'
            '\n                        <onback>SetFocus(%d)</onback>' % (up, down, left, right, back))


def tv_hero():
    """The TV page's hero buttons, where the other pages' Play and More info
    sit: Watch (what's playing, full screen; else the last channel watched),
    Start over (Apple TV's: the playing programme from its start, where its
    channel has catch-up), Guide, Sports (the Sports Hub, full screen:
    KodiConnectForSilo's sports_hub&full=1) and Multiview (two to four
    channels at once: Skyline's window 1179, KodiConnectForSilo's multiview.py)."""
    on_now = 'Window(Home).Property(silo.tv.1.1.tv.play)'  # Recent channels' first: the last channel watched (tvrows.ROWS)
    restart = '%s + VideoPlayer.Content(LiveTV) + %s' % (TV_PLAYING, TV_ARCHIVE)
    # Left and Right step over Start over when it's hidden.
    watch_moves = hero_pill_moves(TV_TAB, 'tv', 'noop', 'noop', TV_TAB) + (
        '\n                        <onright condition="%s">SetFocus(%d)</onright>'
        '\n                        <onright condition="!%s">SetFocus(%d)</onright>'
        # Settings > Plays on opening: When Watch is chosen.
        '\n                        <onfocus condition="Skin.HasSetting(SkylineTvAutoplayWatch) + !Player.HasVideo">'
        'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_preview)</onfocus>'
        % (restart, TV_RESTART, '[%s]' % restart, TV_GUIDE))
    guide_moves = hero_pill_moves(TV_TAB, 'tv', 'noop', 'SetFocus(%d)' % TV_SPORTS, TV_TAB) + (
        '\n                        <onleft condition="%s">SetFocus(%d)</onleft>'
        '\n                        <onleft condition="!%s">SetFocus(%d)</onleft>'
        % (restart, TV_RESTART, '[%s]' % restart, TV_WATCH))
    watch = hero_pill(TV_WATCH, 'Watch', 'silo/icon_play.png',
                      [('Player.HasVideo', 'ActivateWindow(fullscreenvideo)'),
                       ('!Player.HasVideo + !String.IsEmpty(%s)' % on_now, 'RunPlugin($INFO[%s])' % on_now)],
                      190, watch_moves)
    # The catch-up stream is already playing: seek it to the programme's start
    # (the mini guide's Start over), full screen.
    again = hero_pill(TV_RESTART, 'Start over', 'silo/start_over.png',
                      [(None, 'PVR.SeekPercentage(0)'), (None, 'ActivateWindow(fullscreenvideo)')], 250,
                      hero_pill_moves(TV_TAB, 'tv', 'SetFocus(%d)' % TV_WATCH, 'SetFocus(%d)' % TV_GUIDE, TV_TAB),
                      visible=restart)
    guide = hero_pill(TV_GUIDE, 'Guide', 'silo/menu_browse.png', [(None, 'ActivateWindow(TVGuide)')],
                      190, guide_moves)
    sports = hero_pill(TV_SPORTS, 'Sports', 'silo/sports_hub.png',
                       [(None, 'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=sports_hub&amp;full=1)')],
                       200, hero_pill_moves(TV_TAB, 'tv', 'SetFocus(%d)' % TV_GUIDE, 'SetFocus(%d)' % TV_MULTIVIEW, TV_TAB))
    # Only when the IPTV playlist server has Multiview (the add-on asks it: silokodi.mv.on); Right
    # from Sports onto it while it's hidden stays on Sports.
    multiview = hero_pill(TV_MULTIVIEW, 'Multiview', 'silo/multiview.png', [(None, 'ActivateWindow(1179)')],
                          236, hero_pill_moves(TV_TAB, 'tv', 'SetFocus(%d)' % TV_SPORTS, 'noop', TV_TAB),
                          visible='!String.IsEmpty(Window(Home).Property(silokodi.mv.on))')
    # Its rows couldn't be built (the playlist server away): from when they are, at the buttons' right.
    stale = '''
        <control type="label">
            <right>%d</right><top>%d</top><width>560</width><height>56</height>
            <align>right</align><aligny>center</aligny>
            <font>silo_detail</font>
            <textcolor>%s</textcolor>
            <label>$INFO[Window(Home).Property(silokodi.tv.stale)]</label>
            <visible>%s</visible>
        </control>''' % (SAFE_X, 516, HINT_DIM, page_visible('tv'))
    return stale + '''
        <!-- The TV page's Watch, Start over, Guide, Sports and Multiview (Up from its top row),
             shown (Multiview when the playlist server has it): 16 px under the description (424-500), 20 px above
             the row titles (592), where 540 left them touching. -->
        <control type="grouplist" id="%(id)d">
            <left>%(x)d</left><top>516</top>
            <width>1300</width><height>56</height>
            <orientation>horizontal</orientation>
            <itemgap>14</itemgap>
            <visible>%(tv)s</visible>%(watch)s%(again)s%(guide)s%(sports)s%(multiview)s
        </control>''' % {'id': TV_BUTTONS, 'x': SAFE_X, 'tv': TV_PAGE, 'watch': watch, 'again': again, 'guide': guide,
                         'sports': sports, 'multiview': multiview}


RECENTS_PAGE = 'String.IsEqual(Window(Home).Property(silo.page),recents)'
# The TV page and Recents: the marquee's channel logo and its smaller title. Recents' Silo titles have
# Home's (IsSiloRecentsTitle), and only the TV page leaves out the cast line (its buttons sit there).
TV_LOOK = '[%s | %s]' % (TV_PAGE, RECENTS_PAGE)


def recents_rows():
    """Recents' rows' lists (all published, as the TV page's)."""
    return page_rows(PAGES.index('recents'), range(1, rows_of('recents') + 1))


def recents_card(field):
    """[(condition, info)]: the home.<field> of the card the hero shows (the
    focused card of the row last focused; before a row has had focus, the
    first loaded row's, as the hero's own waiting_rows), where that card has one."""
    rows = recents_rows()
    has = '!String.IsEmpty(Container(%d).ListItem.Property(home.%s))'
    info = 'Container(%d).ListItem.Property(home.%s)'
    return ([('String.IsEqual(%s,%d) + %s' % (prop('silo.row'), row_id, has % (row_id, field)), info % (row_id, field))
             for row_id in rows]
            + [('%s + %s' % (waiting, has % (row_id, field)), info % (row_id, field))
               for waiting, row_id in waiting_rows() if row_id in rows])


def recents_hero():
    """Recents' hero buttons, as Home's Play and More info: Up from the top
    row shows them in the badges' place: for a Silo title where Home has them,
    else lower, under the plot (the rows slide down HERO_ROOM). The card's own first
    (Resume a programme, kept highlights or a Silo title where it stopped,
    Watch a channel, Open a place: KodiConnectForSilo's recents.verb, doing
    its tv.play), From the beginning where the card has it, and Remove (gone
    from Recents; a Silo title leaves Silo's Continue Watching too)."""
    start = '$EXP[HasSiloRecentsStart]'
    counts = [prop('silo.recents.%d.cards' % slot) for slot in range(1, rows_of('recents') + 1)]
    # Remove on the only card left goes up to the tab: the buttons hide with it.
    last = ' | '.join('[String.IsEqual(%s,%d) + String.IsEqual(%s,1)%s]' % (
        prop('silo.row'), row_id, counts[slot], ''.join(' + !Integer.IsGreater(%s,0)' % other
                                                       for other in counts if other != counts[slot]))
        for slot, row_id in enumerate(recents_rows()))
    clicks = lambda field: [(c, 'RunPlugin($INFO[%s])' % info) for c, info in recents_card(field)]
    # As Home's buttons, the title's colour for its full-screen artwork.
    moves = lambda left, right: (hero_pill_moves(RECENTS_TAB, 'recents', left, right, RECENTS_TAB)
                                 + '\n                        <onfocus>%s</onfocus>' % SET_FULL_TINT)
    play = hero_pill(RECENTS_PLAY, '$VAR[SiloRecentsVerb]', 'silo/icon_play.png', clicks('tv.play'), 190,
                     moves('noop', 'noop') + (
                         '\n                        <onright condition="%s">SetFocus(%d)</onright>'
                         '\n                        <onright condition="!%s">SetFocus(%d)</onright>'
                         % (start, RECENTS_START, start, RECENTS_REMOVE)))
    again = hero_pill(RECENTS_START, 'From the beginning', 'silo/start_over.png', clicks('recents.start'), 350,
                      moves('SetFocus(%d)' % RECENTS_PLAY, 'SetFocus(%d)' % RECENTS_REMOVE), visible=start)
    remove = hero_pill(RECENTS_REMOVE, 'Remove', 'silo/close.png',
                       clicks('recents.remove') + [('[%s]' % last, 'SetFocus(%d)' % RECENTS_TAB)], 200,
                       moves('noop', 'noop') + (
                           '\n                        <onleft condition="%s">SetFocus(%d)</onleft>'
                           '\n                        <onleft condition="!%s">SetFocus(%d)</onleft>'
                           % (start, RECENTS_START, start, RECENTS_PLAY)))
    return """
        <!-- Recents' Resume, From the beginning and Remove (Up from its top row), as Home's Play and
             More info: in the badges' place while they have focus, 16 px under the cast line. A Silo title has no
             plot: they are where Home's are, under its full-screen artwork. -->
        <control type="grouplist" id="%(id)d">
            <left>%(x)d</left><top>%(top)d</top>
            <width>1300</width><height>56</height>
            <animation effect="slide" end="0,%(up)d" time="0" condition="$EXP[IsSiloRecentsTitle]">Conditional</animation>
            <orientation>horizontal</orientation>
            <itemgap>14</itemgap>
            %(drop)s%(shown)s%(play)s%(again)s%(remove)s
        </control>""" % {'drop': full_move('slide', '0,0', '0,%d' % FULL_DROP), 'shown': full_buttons(RECENTS_BUTTONS, 12), 'id': RECENTS_BUTTONS, 'x': SAFE_X, 'top': RECENTS_BUTTONS_TOP, 'up': HERO_BUTTONS_TOP - RECENTS_BUTTONS_TOP, 'play': play, 'again': again, 'remove': remove}


def recents_empty():
    """Recents with nothing in it yet, or a spinner before KodiConnectForSilo
    has first built it (a row's count is empty until then)."""
    counts = [prop('silo.recents.%d.cards' % slot) for slot in range(1, rows_of('recents') + 1)]
    return (empty_message(SAFE_X, 300, 1300, 'Nothing here yet',
                          'What you watch, the channels you tune to and the places you open show up here.',
                          '%s + %s' % (RECENTS_PAGE, ' + '.join('String.IsEqual(%s,0)' % c for c in counts)))
            + spinner('%s + String.IsEmpty(%s)' % (RECENTS_PAGE, counts[0]), cy=ROWS_TOP + 160))


def music_empty():
    """Music before its rows have come for the first time: a spinner. (Signed out, there's a card that says so.)"""
    return spinner('%s + !Integer.IsGreater(%s,0)' % (page_visible('music'), prop('silo.music.1.cards')), cy=ROWS_TOP + 160)


def playing_pill():
    """What's playing, under the avatar: Right from the avatar, or on Music's page Up from its top row."""
    on_music = page_visible('music')
    moves = ''.join('\n                <%s%s>%s</%s>' % move for move in [
        (key, ' condition="%s%s"' % (no, on_music), 'SetFocus(%d)' % target, key)
        for key in ('onup', 'onback') for no, target in (('', MUSIC_TAB), ('!', 9011))])
    return ('\n        <!-- What is playing (build_music.py). -->' + now_playing(
        1920 - SAFE_X, BAR_TOP + 88, NOW, moves + bar_down('                '), [(on_music, MUSIC_TAB), ('!' + on_music, 9011)],
        'Control.HasFocus(9011) | Control.HasFocus(%d)' % AVATAR_MENU))


def recents_variables():
    """Recents' first hero button's label (the card's Resume, Watch or
    Open), when it would end, and whether its From the beginning shows."""
    return ('    <variable name="SiloRecentsVerb">\n%s    </variable>\n'
            '    <variable name="SiloHeroEnds">\n%s    </variable>\n'
            '    <expression name="HasSiloRecentsStart">%s</expression>\n'
            '    <expression name="IsSiloRecentsTitle">%s + [%s]</expression>\n'
            '    <expression name="IsSiloHouseHero">%s + [%s]</expression>\n' % (
                ''.join('        <value condition="%s">$INFO[%s]</value>\n' % (c, info)
                        for c, info in recents_card('recents.verb')),
                ''.join('        <value condition="%s">$INFO[%s]</value>\n' % (c, info)
                        for c, info in recents_card('hero.ends')),
                ' | '.join('[%s]' % c for c, _ in recents_card('recents.start')),
                RECENTS_PAGE, ' | '.join('[%s]' % c for c, _ in recents_card('dbid')),
                RECENTS_PAGE, ' | '.join('[%s + String.IsEqual(%s,house)]' % (c, info)
                                         for c, info in recents_card('hero.kind'))))


# The Home place's hero on Recents (its card's hero.kind 'house', IsSiloHouseHero): the Home page's sky, the
# weather now (build_house.py's media/silo/sky), as the backdrop a title's picture would be (SiloHeroArt's
# first choice there).
HOUSE_SKY = 'Window(Home).Property(silokodi.house.sky)'
HOUSE_HERO = ('$EXP[IsSiloHouseHero] + !String.IsEmpty(%s)' % HOUSE_SKY, '$INFO[%s,silo/sky/,.jpg]' % HOUSE_SKY)


def full_move(effect, start, end, easing='inout'):
    """An animation on the way to the full-screen artwork (FULL), played backwards as it's left. All take the same
    time, as the title page's (build_info.rest_move)."""
    return ('<animation effect="%s" start="%s" end="%s"%s delay="%d" time="%d" tween="cubic" easing="%s" condition="%s">Conditional</animation>'
            % (effect, start, end, ' center="1920,0"' if effect == 'zoom' else '', FULL_WAIT, FULL_TIME, easing, FULL))


def full_buttons(group_id, pad=16):
    """A hero's buttons: there while they have focus. With the full-screen artwork they come in under the badges:
    lower before they show, and until they've gone, so never across the badges."""
    return ('\n%(p)s<animation effect="slide" start="0,0" end="0,%(low)d" time="%(wait)d" tween="cubic" easing="out" condition="%(full)s">Conditional</animation>'
            '\n%(p)s<animation effect="fade" start="0" end="100" delay="%(wait)d" time="240" condition="%(full)s">Visible</animation>'
            '\n%(p)s<animation effect="fade" start="100" end="0" time="120">Hidden</animation>'
            '\n%(p)s<visible allowhiddenfocus="true">ControlGroup(%(id)d).HasFocus()</visible>') % {
                'p': ' ' * pad, 'low': FULL_BUTTONS, 'wait': FULL_WAIT, 'full': FULL, 'id': group_id}


def hero_buttons():
    """Play (resume or the next episode) and More info for the hero's title."""
    plugin = 'plugin://plugin.video.kodiconnectforsilo/'
    item = 'type=$VAR[SiloHeroType]&amp;dbid=$VAR[SiloHeroDbid]'
    row = '$INFO[%s]' % prop('silo.row')
    # Up: the showing page's tab.
    ups = '\n'.join('                        <onup condition="%s">SetFocus(%d)</onup>' % (
        page_visible(page), 9002 + PAGES.index(page)) for page in HERO_PAGES)

    # Left on Play and Right on More info step the hero through the row's
    # titles (the row's selection moves; focus stays), as Disney+'s and Apple
    # TV's heroes; Down then lands on the title shown. A row's ends stop it.
    step = 'Control.Move(%s,%%d)' % row
    sides = {HERO_PLAY: (step % -1, 'SetFocus(%d)' % HERO_INFO), HERO_INFO: ('SetFocus(%d)' % HERO_PLAY, step % 1)}

    def button(control_id, label, icon, action, width):
        lit = 'Control.HasFocus(%d)' % control_id
        return '''
                <control type="group" id="%(group)d">
                    <width>%(w)d</width><height>56</height>
                    <control type="button" id="%(id)d">
                        <width>%(w)d</width><height>56</height>
                        <label />
                        <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
                        <texturenofocus border="28" colordiffuse="33FFFFFF">silo/pill_28.png</texturenofocus>
                        <onclick>%(action)s</onclick>
%(ups)s
                        <onleft>%(left)s</onleft><onright>%(right)s</onright>
                        <%(steps)s>%(tint)s</%(steps)s>
                        <ondown>SetFocus(%(row)s)</ondown>
                        <onback>SetFocus(%(row)s)</onback>
                        <onfocus>%(tint)s</onfocus>
                    </control>
                    <control type="image">
                        <left>26</left><top>15</top><width>26</width><height>26</height>
                        <texture colordiffuse="FF000000">%(icon)s</texture>
                        <visible>%(lit)s</visible>
                    </control>
                    <control type="image">
                        <left>26</left><top>15</top><width>26</width><height>26</height>
                        <texture colordiffuse="%(text)s">%(icon)s</texture>
                        <visible>!%(lit)s</visible>
                    </control>
                    <control type="label">
                        <left>66</left><width>%(lw)d</width><height>56</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>FF000000</textcolor>
                        <label>%(label)s</label>
                        <visible>%(lit)s</visible>
                    </control>
                    <control type="label">
                        <left>66</left><width>%(lw)d</width><height>56</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(text)s</textcolor>
                        <label>%(label)s</label>
                        <visible>!%(lit)s</visible>
                    </control>
                </control>''' % {'group': control_id + 100, 'id': control_id, 'w': width, 'lw': width - 80, 'text': TEXT,
                                     'action': action, 'row': row, 'icon': icon, 'label': label, 'lit': lit,
                                     'left': sides[control_id][0], 'right': sides[control_id][1], 'ups': ups,
                                     'steps': 'onleft' if control_id == HERO_PLAY else 'onright', 'tint': SET_FULL_TINT}
    return '''
            <!-- The hero's Play and More info (Up from the top row of Home, Movies or Series), under the badges
                 (in their place for a title with no artwork: the rows stay then). -->
            <control type="grouplist" id="%(id)d">
                <top>%(top)d</top>
                <width>1000</width><height>56</height>
                <orientation>horizontal</orientation>
                <itemgap>14</itemgap>%(shown)s%(play)s%(info)s
            </control>''' % {'id': HERO_BUTTONS, 'top': HERO_BUTTONS_TOP, 'shown': full_buttons(HERO_BUTTONS),
                         'play': button(HERO_PLAY, '$VAR[SiloHeroPlayLabel]', 'silo/icon_play.png',
                                        'RunPlugin(%s?mode=playitem&amp;%s)' % (plugin, item), 200),  # fits Resume
                         'info': button(HERO_INFO, 'More info', 'silo/icon_info.png',
                                        'RunPlugin(%s?mode=info&amp;%s)' % (plugin, item), 230).replace(
                                            '<onclick>', '<onclick condition="%s">SetProperty(%s,1,home)</onclick>'
                                            '\n                        <onclick>' % (FULL, FROM_FULL_NAME), 1)}


def icon_tab(control_id, icon, action):
    return '''
            <control type="group" id="%(group)s">
                <top>%(room)d</top>
                <width>60</width><height>60</height>
                <control type="button" id="%(id)d">
                    <width>60</width><height>60</height>
                    <label />
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus />
                    <onclick>%(action)s</onclick>%(moves)s
                </control>
                <control type="image">
                    <left>14</left><top>14</top>
                    <width>32</width><height>32</height>
                    <texture colordiffuse="FF000000">%(icon)s</texture>
                    <visible>Control.HasFocus(%(id)d)</visible>
                </control>
                <control type="image">
                    <left>14</left><top>14</top>
                    <width>32</width><height>32</height>
                    <texture colordiffuse="%(dim)s">%(icon)s</texture>
                    <visible>!Control.HasFocus(%(id)d)</visible>
                </control>
            </control>''' % {'room': CHEVRON_ROOM, 'id': control_id, 'text': TEXT, 'action': action,
                            'group': BAR_KEPT_PLACES.get(control_id, '$PARAM[place]'), 'icon': icon, 'dim': BAR_TEXT,
                            'moves': bar_moves(control_id)}


def only_shown(button, condition):
    """An icon button (icon_tab) shown only when condition holds. On the group, so the bar closes up, and on the
    button in it: Kodi takes one in a hidden group for visible, and the bar's moves would stop on it, unseen."""
    return button.replace('<width>60</width><height>60</height>',
                          '<width>60</width><height>60</height>\n                <visible>%s</visible>' % condition, 2)


def avatar():
    """The profile's avatar at the bar's right edge, as in Silo: its picture,
    or its initial in a circle; its card (avatar_menu) drops under it."""
    has_picture = '!String.IsEmpty(%s)' % prop('silo.avatar')
    return '''
        <control type="group">
            <left>%(left)d</left><top>%(top)d</top>
            <width>64</width><height>64</height>
            <visible>!String.IsEmpty(%(name)s)</visible>
            <control type="button" id="9011">
                <visible>!String.IsEmpty(%(name)s)</visible>
                <width>64</width><height>64</height>
                <label />
                <texturefocus />
                <texturenofocus />
                <onclick>SetFocus(%(menu)d,0,absolute)</onclick>%(moves)s
                <onright condition="%(playing)s">SetFocus(%(pill)d)</onright>
            </control>
            <control type="image">
                <left>4</left><top>4</top>
                <width>56</width><height>56</height>
                <texture colordiffuse="33FFFFFF">silo/avatar_mask.png</texture>
                <visible>!%(has_picture)s</visible>
            </control>
            <control type="label">
                <left>4</left><top>4</top>
                <width>56</width><height>56</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(initial)s]</label>
                <visible>!%(has_picture)s</visible>
            </control>
            <control type="image">
                <left>4</left><top>4</top>
                <width>56</width><height>56</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" diffuse="silo/avatar_mask.png">$INFO[%(picture)s]</texture>
                <visible>%(has_picture)s</visible>
            </control>
            <control type="image">
                <width>64</width><height>64</height>
                <texture colordiffuse="%(text)s">silo/avatar_ring.png</texture>
                <visible>Control.HasFocus(9011)</visible>
            </control>
            <!-- Its card has focus: a faint ring, as a tab's "selected" pill. -->
            <control type="image">
                <width>64</width><height>64</height>
                <texture colordiffuse="66FFFFFF">silo/avatar_ring.png</texture>
                <visible>Control.HasFocus(%(menu)d)</visible>
            </control>
        </control>
        <!-- The time, left of the avatar (Skin settings' Look > Clock, on unless switched off). -->
        <control type="group">%(clock)s
        </control>''' % {'playing': IS_PLAYING, 'pill': NOW, 'left': 1920 - SAFE_X - 64, 'top': BAR_TOP, 'name': prop('silo.profile_name'),
                         'clock': clock(1920 - SAFE_X - 64 - 20 - CLOCK_W, PAGE_CLOCK_Y),
                         'moves': bar_moves(9011, 'SetFocus(%d,0,absolute)' % AVATAR_MENU, AVATAR_MENU), 'menu': AVATAR_MENU, 'has_picture': has_picture, 'text': TEXT,
                         'initial': prop('silo.profile_initial'), 'picture': prop('silo.avatar')}


def custom_prop(slot, field):
    """A value of one of the viewer's own items (KodiConnectForSilo's menu.py)."""
    return prop('silokodi.menu.%d.%s' % (slot + 1, field))


def custom_shown(slot):
    return '!String.IsEmpty(%s) + String.IsEmpty(%s)' % (custom_prop(slot, 'name'), custom_prop(slot, 'hidden'))


def custom_buttons(slot, clicks, icon_moves, name_moves, top, icon_chevron='', nofocus=None):
    """An item's button, as its icon or its name: controls with the one id, of which Kodi takes the one showing.
    Never two by its name: neighbours in the bar with the one id are each other's Left and Right, so no way past.
    By its name it's a child of the bar, as only that can be as wide as its text; Kodi points a bar's children
    left and right at their neighbours itself (passing hidden ones), but not a button inside a group (icon_moves)."""
    control_id = CUSTOM_IDS[slot]
    icon = custom_prop(slot, 'icon')
    top = '<top>%d</top>' % top if top else ''
    values = {'id': control_id, 'w': CUSTOM_ICON_W, 'top': top, 'dim': BAR_TEXT, 'text': TEXT,
              'name': custom_label(slot), 'max_w': custom_width(), 'clicks': clicks,
              'as_name': '%s + String.IsEmpty(%s)' % (custom_shown(slot), icon),
              'as_icon': '%s + !String.IsEmpty(%s)' % (custom_shown(slot), icon),
              'nofocus': '<texturenofocus border="30" colordiffuse="%s">silo/pill.png</texturenofocus>' % nofocus
              if nofocus else '<texturenofocus />',
              'icon_moves': icon_moves, 'name_moves': name_moves, 'chevron': icon_chevron}
    values['pictures'] = ''.join('''
                <control type="image">
                    <left>%d</left><top>14</top>
                    <width>32</width><height>32</height>
                    <texture colordiffuse="%s">$INFO[%s]</texture>
                    <visible>%sControl.HasFocus(%d)</visible>
                </control>''' % ((CUSTOM_ICON_W - 32) // 2, colour, icon, focus, control_id)
                                 for colour, focus in (('FF000000', ''), (BAR_TEXT, '!')))
    return '''
            <control type="group" id="$PARAM[place]">
                %(top)s<width>%(w)d</width><height>60</height>
                <visible>%(as_icon)s</visible>
                <control type="button" id="%(id)d">
                    <visible>%(as_icon)s</visible>
                    <width>%(w)d</width><height>60</height>
                    <label />
                    <texturefocus border="29" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    %(nofocus)s%(clicks)s%(icon_moves)s
                </control>%(pictures)s%(chevron)s
            </control>
            <control type="button" id="%(id)d">
                <visible>%(as_name)s</visible>
                %(top)s<width max="%(max_w)d">auto</width><height>60</height>
                <label>$VAR[%(name)s]</label>
                <font>silo_tab</font>
                <textoffsetx>24</textoffsetx>
                <align>center</align><aligny>center</aligny>
                <textcolor>%(dim)s</textcolor>
                <focusedcolor>FF000000</focusedcolor>
                <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                %(nofocus)s%(clicks)s%(name_moves)s
            </control>''' % values


# A row of an item's page, as KodiConnectForSilo's menu.py hands it over (its ROW_FIELDS).
CUSTOM_ROW_FIELDS = ('title', 'path', 'native', 'cached', 'style', 'target')


def custom_item(slot):
    """One of the viewer's own items, as a tab. One with rows opens them (the 'custom' page); one that is only
    a submenu opens that, as Up does for any with one; else it runs what was chosen for it."""
    control_id = CUSTOM_IDS[slot]
    rows, entries = ('!String.IsEmpty(%s)' % custom_prop(slot, field) for field in ('rows', 'entries'))
    action = custom_prop(slot, 'action')
    clicks = [('!%s + !%s + !String.IsEmpty(%s)' % (rows, entries, action), '$INFO[%s]' % action),
              ('!%s + %s' % (rows, entries), 'SetFocus(%d)' % (custom_sub_id(slot) * 10)),
              ('%s + %s' % (rows, TV_PREVIEWING), 'PlayerControl(Stop)'),
              (rows, 'SetProperty(silo.page,custom,home)'), (rows, 'ClearProperty(silo.row,home)'),
              (rows, 'SetProperty(silo.custom.button,%d,home)' % control_id)]
    # The page's rows, read from the item opened. $ESCINFO: a path may hold a comma or a quote.
    clicks += [(rows, 'SetProperty(silo.custom.%d.%s,$ESCINFO[%s],home)' % (
        n, field, custom_prop(slot, 'row.%d.%s' % (n, field)))) for n in range(1, WIDGETS + 1) for field in CUSTOM_ROW_FIELDS]
    # Until each row has loaded or found nothing (KodiConnectForSilo's service clears it): SiloRow's rules.
    clicks.append((rows, 'SetProperty(silo.custom.loading,1,home)'))
    clicks = ''.join('\n                    <onclick condition="%s">%s</onclick>' % click for click in clicks)
    clicks += '\n                    <onup condition="%s">SetFocus(%d)</onup>' % (entries, custom_sub_id(slot) * 10)
    return custom_buttons(slot, clicks, bar_moves(control_id), bar_down('                    '), CHEVRON_ROOM,
                              chevron((CUSTOM_ICON_W - CHEVRON_W) // 2, 2 - CHEVRON_ROOM,
                                      'Control.HasFocus(%d) + %s' % (control_id, entries)),
                              '$VAR[SiloCustomTab%d]' % control_id)


def bar_room(tabs):
    """The width of each button, unseen, with the chevron in an own item's place while that has focus."""
    out = ''
    for child in ElementTree.fromstring('<tabs>%s</tabs>' % tabs):
        shown = [visible.text for visible in child.findall('visible')]
        control_id = next(int(button.get('id')) for button in child.iter('control') if button.get('type') == 'button')
        if control_id not in CUSTOM_IDS:
            out += '''
            <control type="group"><width>%s</width><height>%d</height>%s</control>''' % (
                child.findtext('width'), CHEVRON_H, ''.join('<visible>%s</visible>' % escape(text) for text in shown))
            continue
        slot = CUSTOM_IDS.index(control_id)
        has_chevron = 'Control.HasFocus(%d) + !String.IsEmpty(%s)' % (control_id, custom_prop(slot, 'entries'))
        when = ' + '.join('[%s]' % text for text in shown)
        out += chevron(0, 0, '%s + %s' % (when, has_chevron)) + '''
            <control type="button">
                <visible>%s + ![%s]</visible>
                <width max="%s">auto</width><height>%d</height>
                <label>$VAR[%s]</label>
                <font>silo_tab</font>
                <textoffsetx>24</textoffsetx>
                <textcolor>00FFFFFF</textcolor><disabledcolor>00FFFFFF</disabledcolor>
                <texturefocus /><texturenofocus />
                <enable>false</enable>
            </control>''' % (escape(when), has_chevron, child.find('width').get('max'),
                              CHEVRON_H, custom_label(slot))
    return out


BAR_KEPT = (9001, 'icons/search.png', 'ActivateWindow(1190)'), (9009, 'icons/settings.png', 'ActivateWindow(Settings)'), (
    # Estuary keeps the power menu on its home screen; this replaces it.
    9010, 'icons/power.png', 'ActivateWindow(ShutdownMenu)')  # always in the bar, where they are


def bar_button(name):
    """One of the bar's movable buttons on Home."""
    if name in TABBED:
        return tab(BAR_IDS[name], name, TABBED.index(name))
    if name == 'youtube':
        return youtube_tab()
    if name == 'cameras':
        return only_shown(icon_tab(CAMERAS_TAB, 'silo/camera_icon.png', 'ActivateWindow(1185)'), CAMERAS_SHOWN)
    if name == 'house':
        return only_shown(icon_tab(HOUSE_TAB, 'silo/house_icon.png', 'ActivateWindow(1178)'), HOUSE_SHOWN)
    return custom_item(CUSTOM_IDS.index(BAR_IDS[name]))


def bar_includes():
    """xml/Includes_SiloBar.xml: every movable button, for bar_places to put in its place."""
    out = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_home.py: edit that, not this. -->
<includes>
    <!-- Home loads again for its bar when it's next opened (bar_moved). -->
    <expression name="SiloBarMoved">%s</expression>
    <!-- The bar's buttons that can be moved, each for whichever place it's in (bar_places). -->''' % bar_moved()
    for name in BAR_USUAL:
        button = bar_button(name)
        for kind, body in ((BAR_ON_HOME, button), (BAR_ON_YOUTUBE, youtube_button(name)), (BAR_SPACES, bar_room(button))):
            params = '' if kind == BAR_SPACES else '''
        <param name="place">0</param>
        <param name="left">0</param>
        <param name="right">0</param>'''
            out += '''
    <include name="%s_%s">%s
        <definition>%s
        </definition>
    </include>''' % (kind, name, params, body)
    return out + '\n</includes>\n'


def custom_chevron():
    """The chevron over an item with a submenu shown by its name: it's as wide as that, which only Kodi knows, so
    nothing can be centred in it. But the bar is centred, so the item's middle depends on its neighbours' widths
    alone: this is the bar again, unseen, with the chevron in the focused item's place. Right while the bar's buttons
    fit its room (one too full for it scrolls instead)."""
    search, settings, power = (bar_room(icon_tab(*kept)) for kept in BAR_KEPT)
    out = search + bar_places(BAR_SPACES) + settings + power
    return '''
        <!-- A custom item's chevron, over its middle: the bar's widths again, unseen (custom_chevron). -->
        <control type="grouplist">
            <left>%d</left><top>%d</top>
            <width>%d</width><height>%d</height>
            <orientation>horizontal</orientation>
            <usecontrolcoords>true</usecontrolcoords>
            <align>center</align>
            <itemgap>%d</itemgap>%s
        </control>''' % (BAR_LEFT, BAR_TOP + 4 - CHEVRON_ROOM, BAR_RIGHT - BAR_LEFT, CHEVRON_H, BAR_GAP, out)


def custom_label(slot):
    """The variable with an item's name in the bar."""
    return 'SiloCustomName%d' % CUSTOM_IDS[slot]


def custom_tab_variables():
    """A custom item's name in the bar, cut short (KodiConnectForSilo's menu.py) while every tab leaves it no more
    room; and its faint pill while its page shows, as the tabs'."""
    out = ''
    for slot, control_id in enumerate(CUSTOM_IDS):
        out += ('    <variable name="%s">\n'
                '        <value condition="%s + %s + !String.IsEmpty(%s)">$INFO[%s]</value>\n'
                '        <value>$INFO[%s]</value>\n    </variable>\n' % (
                    custom_label(slot), tab_shown('requests'), YOUTUBE_SHOWN, custom_prop(slot, 'short'),
                    custom_prop(slot, 'short'), custom_prop(slot, 'name')))
        out += ('    <variable name="SiloCustomTab%d">\n'
                '        <value condition="String.IsEqual(%s,custom) + String.IsEqual(%s,%d)">%s</value>\n'
                '        <value>00FFFFFF</value>\n    </variable>\n' % (control_id, prop('silo.page'),
                                                                        prop('silo.custom.button'), control_id, BAR_CURRENT))
    return out


def bar_down(indent='            '):
    """Down from the bar: the first row showing, on whichever page is shown
    (only one page's rows are ever visible), as Netflix's and Infuse's: the
    content first; a tab's sub menu is the other way (sub_menus)."""
    # The Sign in button by its own condition: Control.IsVisible is true for a control in a hidden group.
    return '\n%s<ondown condition="%s">SetFocus(%d)</ondown>' % (indent, sign_in_shown(), SIGN_IN) + ''.join(first_visible('ondown', page_rows(index, range(1, min(lookahead(PAGES[index]), rows_of(PAGES[index])) + 1)), indent)
                   for index in range(len(PAGES)))


def hero_badge(label, height):
    """The hero's outlined badge, shown while its variable (Has<name>) has a value."""
    return outlined_badge(label, '$EXP[%s]' % label.replace('$VAR[', 'Has').rstrip(']'), height,
                          note="Silo's Apple TV badge: an outline only.")


PRELOAD = 8  # KodiConnectForSilo's silokodi.preload.1-8
PRELOAD_GROUP = 9190  # KodiConnectForSilo's rows.PRELOAD_GROUP


def preload():
    """KodiConnectForSilo's pictures for cards about to change (a finished
    episode's next one in Continue Watching): drawn here, invisibly, before
    the card switches to them. Kodi shares a loaded picture between images
    with the same address, so the card shows the new one at once instead of
    the old one while it loads (the rows' slots keep their image controls)."""
    images = ''.join('''
            <control type="image">
                <left>%d</left>
                <top>0</top>
                <width>2</width>
                <height>2</height>
                <texture background="true" colordiffuse="00FFFFFF">$INFO[Window(Home).Property(silokodi.preload.%d)]</texture>
                <visible>!String.IsEmpty(Window(Home).Property(silokodi.preload.%d))</visible>
            </control>''' % (2 * (n - 1), n, n) for n in range(1, PRELOAD + 1))
    # Movies' and Shows' first title's logo, so that it is there as the page opens: it came in after the row's posters.
    # The artwork takes 33 MB at 4K, so only the page's whose tab is focused is loaded: ready by the time OK opens it.
    images += ''.join('''
            <control type="image">
                <left>%d</left>
                <top>0</top>
                <width>2</width>
                <height>2</height>
                <texture background="true" colordiffuse="00FFFFFF">$INFO[Window(Home).Property(silo.%s.1.1.art.clearlogo)]</texture>
            </control>''' % (2 * (PRELOAD + n), page) for n, page in enumerate(('movies', 'series')))
    images += '''
            <control type="image">
                <left>%d</left>
                <top>0</top>
                <width>2</width>
                <height>2</height>
                <texture background="true" colordiffuse="00FFFFFF">$VAR[SiloAheadArt]</texture>
                <visible>%s</visible>
            </control>''' % (2 * (PRELOAD + 2), ' | '.join('Control.HasFocus(%d)' % (9002 + TABBED.index(page)) for page in HERO_PAGES))
    return '''
        <!-- Pictures loaded ahead of a card change (KodiConnectForSilo's silokodi.preload.N;
             it preloads only while this group, PRELOAD_GROUP, is there). -->
        <control type="group" id="%d">%s
        </control>''' % (PRELOAD_GROUP, images)


def ahead_art():
    """The artwork a focused tab's page would open with: its first row's selected card's, or its first card's while
    the page hasn't been shown (a list's values are filled as it shows)."""
    out = '    <variable name="SiloAheadArt">\n'
    for page in HERO_PAGES:
        focused = 'Control.HasFocus(%d)' % (9002 + TABBED.index(page))
        first = 'Container(%d).ListItem.Property(home.%%s)' % page_rows(PAGES.index(page), (1,))[0]
        out += ('        <value condition="%s + !String.IsEmpty(%s)">$INFO[%s]</value>\n        <value condition="%s">$INFO[%s]</value>\n'
                % (focused, first % 'art.fanart', first % 'art.fanart', focused, prop('silo.%s.1.1.art.fanart' % page)))
    return out + '    </variable>\n'


def hero_logo():
    """The title's logo, over its info line: larger on the pages without a plot. A control's size can't change, so
    there is one for each; Kodi loads nothing for the hidden one."""
    return ''.join('''
            <control type="image">
                <top>%d</top>
                <width>%d</width><height>%d</height>
                <visible>%s$EXP[IsSiloArtHero]</visible>
                <aspectratio align="left" aligny="bottom">keep</aspectratio>
                <fadetime>240</fadetime>
                <texture background="true">$VAR[SiloLogoArt]</texture>
            </control>''' % (LOGO_FOOT - LOGO_H, width, height, no)
                   for width, height, no in ((OPEN_LOGO_W, OPEN_LOGO_H, ''), (LOGO_W, LOGO_H, '!')))


def hero_art():
    """The focused title's artwork, crisp at the top right, fading left and down: further across beside a plot
    (home_mask) than on the pages without one (home_open_mask). A mask can't change on a control that shows, so
    there is one for each; Kodi loads nothing for the hidden one. By page, not by card: changing from one to the
    other dims the picture for a moment, so all of Recents has the first, its films and shows too.

    With the hero's buttons focused (FULL) it grows to the whole screen, as a title's own page opens: the picture
    without a mask comes in over the same one with (FULL_LATE), and the page's colour where the text is (info_shade)."""
    def art(diffuse, shown, pad):
        return """
%(p)s<control type="image">
%(p)s    <!-- 16:9 like the artwork, so Kodi draws it whole: cropped to fit,
%(p)s         the fade mask no longer lines up and the left edge shows. -->
%(p)s    <left>%(x)d</left><top>0</top>
%(p)s    <width>%(w)d</width><height>%(h)d</height>
%(p)s    <aspectratio>stretch</aspectratio>
%(p)s    <fadetime>240</fadetime>
%(p)s    <texture background="true"%(diffuse)s>$VAR[SiloHeroArt]</texture>
%(p)s    <!-- Held while the row scrolls. -->
%(held)s%(p)s</control>""" % {'p': ' ' * pad, 'x': 1920 - ART_W, 'w': ART_W, 'h': ART_H, 'held': held(pad + 4, shown),
                            'diffuse': ' diffuse="silo/%s"' % diffuse if diffuse else ''}
    return """
        <control type="group">
            <!-- The way to the whole screen. -->
            %(grows)s%(masked)s
            <control type="group">
                %(comes)s%(whole)s
            </control>
        </control>
        <control type="label" id="%(art)d">
            <width>1</width><height>1</height>
            <label>$VAR[SiloHeroArt]</label>
            <visible>false</visible>
        </control>
        <control type="group">
            <visible>%(full)s</visible>
            <animation effect="fade" start="0" end="100" delay="%(wait)d" time="%(time)d">Visible</animation>
            <animation effect="fade" start="100" end="0" time="%(time)d">Hidden</animation>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                <texture colordiffuse="%(background)s">silo/info_shade.png</texture>
            </control>
            <!-- In the title's colour, as on its own page. -->
            <control type="group">
                <visible>!String.IsEmpty(Window(Home).Property(%(tint)s))</visible>
                <animation effect="fade" start="%(strength)d" end="%(strength)d" time="0" condition="true">Conditional</animation>
                <control type="image">
                    <left>0</left><top>0</top><width>1920</width><height>1080</height>
                    <texture colordiffuse="$INFO[Window(Home).Property(%(tint)s)]">silo/info_shade.png</texture>
                </control>
            </control>
            <!-- More behind the bar's first names, over the picture now: at 60%%, the page's own reads at 3.8:1
                 or better over a white picture. -->
            <control type="group">
                <animation effect="fade" start="60" end="60" time="0" condition="true">Conditional</animation>%(bar)s
            </control>%(chevron)s
        </control>""" % {'bar': bar_shade(), 'tint': FULL_TINT, 'strength': FULL_TINT_STRENGTH,
            'grows': full_move('zoom', 100, '%.3f' % (100 * 1920.0 / ART_W)), 'comes': '<animation effect="fade" start="0" end="100" %s condition="%s">Conditional</animation>' % (FULL_LATE % (FULL_WAIT + FULL_LATE_WAIT), FULL),
            'masked': ''.join(art(mask, shown, 12) for mask, shown in (('home_open_mask.png', '$EXP[IsSiloArtPage]'),
                                                                       ('home_mask.png', '!$EXP[IsSiloArtPage]'))),
            'whole': art('', FULL, 16), 'art': FULL_ART, 'full': FULL, 'wait': FULL_WAIT, 'time': FULL_TIME, 'background': BACKGROUND,
            # The rows are below.
            'chevron': chevron(960 - CHEVRON_W // 2, 1080 - 18 - CHEVRON_H, 'true', up=False)}


def build():
    del DROPDOWNS[:]
    # Only the avatar has a card: the tabs' sections are sub menus in the bar's place.
    sections = avatar_menu()
    rows = ''.join(row(page, index, slot, landscape)
                   for index, page in enumerate(PAGES)
                   for slot in range(1, rows_of(page) + 1)
                   for landscape in styles(page)) + \
        ''.join(collection_row(page, index) for index, page in enumerate(PAGES) if page in COLLECTION_PAGES)
    search, settings, power = (icon_tab(*kept) for kept in BAR_KEPT)
    tabs = search + bar_places(BAR_ON_HOME) + settings + power
    # Silo's pages only: the TV page's and Recents' rows are the add-on's own, signed in or not.
    no_rows = no_silo_rows()
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_home.py: edit that, not this. -->
<window>
    <!-- Back from a trailer started from an info page (Kodi leaves it playing): stop it, which reopens the page. -->
    <!-- A video left playing behind the menus (Back from the player, a trailer's
         page, or Live TV left from the guide): stopped, as in Silo's apps, since
         these pages cover the screen and there's no way back to it. Kodi saves
         where it stopped; the TV guide keeps Live TV playing in its preview. -->
    <onload condition="Player.HasVideo + ![VideoPlayer.Content(LiveTV) + String.IsEqual(Window(Home).Property(silo.page),tv)]">PlayerControl(Stop)</onload>
    <defaultcontrol always="true">4000</defaultcontrol>
    <onload condition="String.IsEmpty(Window(Home).Property(silo.home.count))">SetFocus(9002)</onload>
    <!-- Kodi starting: the first-row timer may take focus from the bar for a while. -->
    <onload condition="String.IsEmpty(Window(Home).Property(silo.home.count))">SetProperty(silo.startup,1,home)</onload>
    <onload condition="String.IsEmpty(Window(Home).Property(silo.home.count))">AlarmClock(silostartup,ClearProperty(silo.startup,home),00:%(splash_max)d,silent)</onload>
%(bar_loaded)s%(youtube_return)s%(menu_return)s    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <!-- Silo's ambient wash: the focused title's colour, richest behind the art
             (top right) and carried dimmed to the bottom left. -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="$VAR[SiloHeroTint]">silo/tint_wash.png</texture>
            <!-- Hidden under a dialog: Kodi then reads the colour from the dialog's
                 window, finds no row and draws the wash white. -->
            <visible>$EXP[HasSiloTint] + !System.HasActiveModalDialog + !Window.IsVisible(shutdownmenu) + !Window.IsVisible(contextmenu) + !Window.IsVisible(1181)</visible>
            <!-- No fade out: as it fades, the dialog is up and the wash is white (a
                 flash). No fade back in after Silo's card menu: its own wash, the
                 same colour, hands straight back (silokodi.opt.tint set). -->
            <animation effect="fade" start="0" end="100" time="400" condition="String.IsEmpty(Window(Home).Property(silokodi.opt.tint))">Visible</animation>
        </control>
        <!-- Music's page takes the cover's colour all over, as an album's own does. -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="$VAR[SiloHeroTint]">colors/white.png</texture>
            <visible>%(music_page)s + $EXP[HasSiloTint] + !System.HasActiveModalDialog + !Window.IsVisible(shutdownmenu) + !Window.IsVisible(contextmenu) + !Window.IsVisible(1181)</visible>
            <animation effect="fade" start="40" end="40" time="0" condition="true">Conditional</animation>
        </control>
        <!-- The same wash under the side panel (1181: Silo's card menu, the TV page's), in the colour
             KodiConnectForSilo read from the card as it opened it: without it
             Home's left side went near black behind the panel. -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="$INFO[Window(Home).Property(silokodi.opt.tint)]">silo/tint_wash.png</texture>
            <!-- Window.IsVisible, not a modal dialog: while the menu slides out Kodi no
                 longer counts it as one, but still reads the row from it. -->
            <visible>Window.IsVisible(1181) + !String.IsEmpty(Window(Home).Property(silokodi.opt.tint))</visible>
        </control>
        <!-- The focused title's artwork (hero_art). -->%(hero_art)s%(shade)s

        <!-- Marquee: never focusable; follows whichever card has focus (on
             Home, its first card until a row has focus). -->
        <control type="group">
            <left>%(x)d</left>
            <visible>!String.IsEmpty(%(row_prop)s) | [[String.IsEqual(Window(Home).Property(silo.page),home) | String.IsEmpty(Window(Home).Property(silo.page))] + [Integer.IsGreater(Window(Home).Property(silo.home.1.cards),0) | Integer.IsGreater(Window(Home).Property(silo.home.2.cards),0)]] | %(waiting)s | [%(tv_playing)s]</visible>
            <animation effect="fade" start="0" end="100" time="240">Visible</animation>
            <!-- Down to where a title's own page has its text, over the full-screen artwork. -->
            %(text_drop)s%(logo)s
            <!-- Under the larger logo of the pages without a plot. -->
            <control type="group">
            <animation effect="slide" end="0,%(logo_more)d" time="0" condition="$EXP[IsSiloArtHero]">Conditional</animation>
            <!-- The name where there's no logo, ending where a logo does (y 360).
                 Kodi has no aligny bottom for a label (it draws from the top),
                 so the box is one line high, set just above the info line. -->
            <control type="label">
                <top>262</top>
                <width>1100</width><height>98</height>
                <aligny>center</aligny>
                <font>silo_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$VAR[SiloTitle]</label>
                <visible>!%(tv_page)s | $EXP[IsSiloRecentsTitle]</visible>
            </control>
            <!-- The TV page's channel logo, above its title (as a Sky Stream tile's). -->
            <control type="image">
                <top>150</top>
                <width>340</width><height>72</height>
                <aspectratio align="left" aligny="bottom">keep</aspectratio>
                <fadetime>200</fadetime>
                <texture background="true">$VAR[SiloTvLogo]</texture>
                <visible>%(tv_page)s</visible>
            </control>
            <!-- The TV page's: programmes' and matches' titles run long ("Saturday
                 Night Football : Nottingham Forest v Manchester City"), so smaller,
                 on up to two lines. Centred, just above the info line: Kodi tops a
                 wrapped label aligned to the bottom, leaving a one-line title a gap. -->
            <control type="label">
                <top>225</top>
                <width>1100</width><height>140</height>
                <aligny>center</aligny>
                <wrapmultiline>true</wrapmultiline>
                <font>silo_tv_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$VAR[SiloTitle]</label>
                <visible>%(tv_page)s + !$EXP[IsSiloRecentsTitle]</visible>
            </control>
            <!-- Age rating badge, then the info line. -->
            <control type="grouplist">
                <top>376</top>
                <width>1300</width><height>40</height>
                <orientation>horizontal</orientation>
                <itemgap>14</itemgap>
                <usecontrolcoords>true</usecontrolcoords>%(mpaa_badge)s
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label>$VAR[SiloHeroFacts]</label>
                </control>
                <!-- The ratings' marks, as the info page: images, so the line is in parts. -->
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label>[COLOR 80EDEDED]·[/COLOR]</label>
                    <visible>$EXP[HasSiloHeroImdb]</visible>
                </control>
                <control type="image">
                    <top>6</top><width>60</width><height>28</height>
                    <texture>silo/imdb.png</texture>
                    <visible>$EXP[HasSiloHeroImdb]</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label>  [B]$VAR[SiloHeroImdb][/B]</label>
                    <visible>$EXP[HasSiloHeroImdb]</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label>[COLOR 80EDEDED]·[/COLOR]</label>
                    <visible>$EXP[HasSiloHeroTmdb]</visible>
                </control>
                <control type="image">
                    <top>5</top><width>165</width><height>30</height>
                    <texture>silo/tmdb.png</texture>
                    <visible>$EXP[HasSiloHeroTmdb]</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label>  [B]$VAR[SiloHeroTmdb][/B]</label>
                    <visible>$EXP[HasSiloHeroTmdb]</visible>
                </control>
                <!-- Rotten Tomatoes': the critics' Fresh tomato or Rotten splat. -->
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label>[COLOR 80EDEDED]·[/COLOR]</label>
                    <visible>$EXP[HasSiloHeroRtCritic]</visible>
                </control>
                <control type="image">
                    <top>4</top><width>32</width><height>32</height>
                    <texture>$VAR[SiloHeroRtCriticMark]</texture>
                    <visible>$EXP[HasSiloHeroRtCritic]</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(meta)s</textcolor>
                    <label> [B]$VAR[SiloHeroRtCritic]%%[/B]</label>
                    <visible>$EXP[HasSiloHeroRtCritic]</visible>
                </control>
            </control>
            </control>
            <control type="textbox">
                <top>424</top>
                <width>860</width><height>76</height>
                <font>silo_plot</font>
                <textcolor>%(plot)s</textcolor>
                <label>$VAR[SiloPlot]</label>
                <autoscroll>false</autoscroll>
                <visible>!$EXP[IsSiloArtHero]</visible>
            </control>
            <!-- What follows the plot moves up where there is none. -->
            <control type="group">
            <animation effect="slide" end="0,-%(badges_up)d" time="0" condition="$EXP[IsSiloArtHero]">Conditional</animation>
            <!-- Cast, or a programme's channels: not on the TV page, whose Watch,
                 Guide and Sports buttons sit here (516); its info line names
                 the first channel. Recents' cards have it (its buttons come up
                 in the badges' place): when one was last watched. -->
            <!-- A film's or show's tagline, where its cast would be (most have one). -->
            <control type="label">
                <top>501</top>
                <width>1200</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_plot</font>
                <textcolor>%(text)s</textcolor>
                <label>$VAR[SiloHeroTagline]</label>
                <visible>!%(tv_only)s</visible>
            </control>
            <control type="grouplist">
                <top>504</top>
                <width>1000</width><height>34</height>
                <orientation>horizontal</orientation>
                <itemgap>8</itemgap>
                <visible>!%(tv_only)s</visible>
                <control type="label">
                    <width>auto</width><height>34</height>
                    <font>silo_detail</font>
                    <textcolor>%(cast)s</textcolor>
                    <label>$VAR[SiloStatusDot]$VAR[SiloDetail]</label>
                </control>
            </control>
            <!-- Quality badges, then why this title, as Netflix's: its place in a Top 10 row
                 (a TOP 10 badge), or a new episode (Home's alone: SiloHeroReason). -->
            <control type="grouplist">
                <top>%(badges_top)d</top>
                <width>1000</width><height>36</height>
                <orientation>horizontal</orientation>
                <itemgap>12</itemgap>%(quality_badges)s
                <control type="group">
                    <width>92</width><height>36</height>
                    <visible>$EXP[HasSiloHeroRank]</visible>
                    <control type="image">
                        <width>92</width><height>36</height>
                        <texture border="8" colordiffuse="%(outline)s">silo/badge_outline.png</texture>
                    </control>
                    <control type="label">
                        <width>92</width><height>36</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_badge</font>
                        <textcolor>%(text)s</textcolor>
                        <label>TOP 10</label>
                    </control>
                </control>
                <!-- When it would end: on Recents, where OK plays it (a title's own page says it elsewhere). -->
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>%(cast)s</textcolor>
                    <label>$VAR[SiloHeroEnds]</label>
                    <visible>%(recents_page)s</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloHeroReason]</label>
                </control>
                <visible>[!ControlGroup(%(hero_buttons)d).HasFocus() + !ControlGroup(%(recents_buttons)d).HasFocus()] | %(full)s</visible>
            </control>
            </control>%(hero_buttons_xml)s
        </control>%(tv_hero)s

        <!-- Rows: own all focus. -->
        <control type="grouplist" id="4000">
            <left>0</left><top>%(rows_top)d</top>
            <width>1920</width><height>%(rows_h)d</height>
            <orientation>vertical</orientation>
            <itemgap>%(row_overlap)d</itemgap>
            <scrolltime tween="cubic" easing="out">300</scrolltime>
            <!-- A page's rows move in as it is chosen. -->%(page_moves)s
            <!-- Out of the way of the full-screen artwork. -->
            %(rows_drop)s
            %(rows_go)s
            <!-- Room for Recents' buttons while they have focus, under a card's plot. -->
            <animation effect="slide" end="0,%(hero_room)d" time="300" tween="cubic" easing="out" condition="ControlGroup(%(recents_buttons)d).HasFocus() + !$EXP[IsSiloRecentsTitle]">Conditional</animation>
            <onup>9000</onup>%(rows)s
        </control>

        <!-- Before KodiConnectForSilo has published any rows: why, or a spinner while it loads. -->%(empty_home)s%(loading_home)s

        <!-- The page darkens behind an open dropdown; the bar stays lit. -->%(drop_dim)s

        <!-- Top menu bar. -->
%(wordmark)s
        <!-- Starts where the built-in tabs sit centred, so Movies and Series stay
             over their dropdowns; the user's own items extend it to the right. -->
        <control type="grouplist" id="9000">
            <left>%(bar_left)d</left><top>%(tabs_top)d</top>
            <width>%(bar_w)d</width><height>%(tabs_h)d</height>
            <orientation>horizontal</orientation>
            <!-- The buttons' own top: room above them for the chevron (a grouplist cuts off what is outside it). -->
            <usecontrolcoords>true</usecontrolcoords>
            <!-- Out of the way of an open sub menu. -->
            <animation effect="fade" start="100" end="0" time="160" condition="%(sub_open)s">Conditional</animation>
            <animation effect="slide" end="0,%(sub_slide)d" time="240" tween="cubic" easing="out" condition="%(sub_open)s">Conditional</animation>
            <!-- Centred however many custom items it holds. -->
            <align>center</align>
            <itemgap>8</itemgap>%(bar_down)s%(tabs)s
        </control>
%(custom_chevron)s
        <!-- The tabs' sub menus, in the bar's place. -->%(sub_menus)s
%(avatar)s
%(sections)s%(splash)s
        <!-- A trailer from an info page: its cover (Includes_SiloFrame.xml). -->
        <include>SiloTrailerCover</include>%(preload)s
    </controls>
</window>
''' % {'hero_art': hero_art(), 'shade': bar_shade(), 'logo_more': LOGO_MORE, 'badges_up': PLOT_ROOM - LOGO_MORE, 'badges_top': BADGES_TOP, 'logo': hero_logo(), 'outline': BADGE_OUTLINE, 'x': SAFE_X, 'text': TEXT, 'meta': HERO_META, 'plot': PLOT, 'cast': CAST, 'rows_top': ROWS_TOP, 'rows_h': BAND_H, 'hero_room': HERO_ROOM,
       'row_overlap': ROW_PITCH - BAND_H,
       'empty_home': empty_message(SAFE_X, ROWS_TOP, 1600, '$VAR[SiloEmptyHome]', '$VAR[SiloEmptyHomeHint]',
                                   '%s + [%s | %s | %s]' % (no_rows, NO_ADDON, SIGNED_OUT, HOME_PROBLEM)) + sign_in() + recents_empty() + music_empty(),
       'loading_home': spinner('%s + !%s + !%s + !%s' % (no_rows, NO_ADDON, SIGNED_OUT, HOME_PROBLEM), cy=ROWS_TOP + 160,
                               caption='Loading Silo…'),
       'page_moves': ''.join(arrives(page_visible(page)) for page in PAGES), 'rows': rows, 'tabs_top': BAR_TOP + 2 - CHEVRON_ROOM, 'tabs_h': 60 + CHEVRON_ROOM, 'tabs': tabs,
       'sub_open': SUB_OPEN, 'sub_slide': SUB_SLIDE, 'sub_menus': sub_menus(),
       'custom_chevron': custom_chevron(),
       'youtube_return': youtube_return(), 'menu_return': menu_onload(), 'bar_loaded': bar_loaded(),
       'bar_down': bar_down(), 'avatar': playing_pill() + avatar(), 'preload': preload(),
       'bar_left': BAR_LEFT, 'bar_w': BAR_RIGHT - BAR_LEFT, 'sections': sections, 'drop_dim': dropdown_dim(),
       'music_page': page_visible('music'), 'row_prop': prop('silo.row'), 'wordmark': wordmark(SAFE_X, BAR_TOP), 'waiting': ' | '.join('[%s]' % c for c, _ in waiting_rows()), 'background': BACKGROUND, 'splash_max': SPLASH_MAX,
       # The age rating as Silo draws it: the quality badges' size, centred on the info line.
       'splash': splash(), 'mpaa_badge': hero_badge('$VAR[SiloMpaa]', 34).replace(
           '<width>auto</width><height>34</height>', '<top>3</top><width>auto</width><height>34</height>', 1),
       'full': FULL, 'text_drop': full_move('slide', '0,0', '0,%d' % FULL_DROP),
       'rows_drop': full_move('slide', '0,0', '0,%d' % (1080 - ROWS_TOP)), 'rows_go': full_move('fade', 100, 0, 'out'),
       'hero_buttons': HERO_BUTTONS, 'hero_buttons_xml': hero_buttons(), 'tv_hero': tv_hero() + recents_hero(),
       'tv_playing': TV_PLAYING, 'tv_page': TV_LOOK, 'tv_only': TV_PAGE, 'recents_page': RECENTS_PAGE, 'recents_buttons': RECENTS_BUTTONS,
       'quality_badges': ''.join(hero_badge('$VAR[SiloBadge%d]' % n, 36) for n in (1, 2, 3))}


# The hero and marquee read from the row that last had focus (silo.row), so
# they stay put while the menu bar has focus, as in Silo. Each entry is a
# (condition, value) template; LI stands for that row's ListItem.
# A Home card: an item KodiConnectForSilo published as properties (rows.py).
HOME_CARD = '!String.IsEmpty(LI.Property(home.type))'
HERO_TITLE_TERM = '[!String.IsEmpty(Container(%(r)d).ListItem.Property(home.dbid)) + String.IsEmpty(Container(%(r)d).ListItem.Property(home.request.tmdb))] | [Integer.IsGreater(Container(%(r)d).ListItem.DBID,0) + [String.IsEqual(Container(%(r)d).ListItem.DBType,movie) | String.IsEqual(Container(%(r)d).ListItem.DBType,tvshow) | String.IsEqual(Container(%(r)d).ListItem.DBType,episode)]]'


# Home's hero badges: a card's own (home.badge<n>) joined with its home.dv.
HERO_DV = {'SiloBadge%d' % n: ('badge%d' % n, 'dv') for n in (1, 2, 3)}


HERO_STATIC = {'SiloHeroType': 'home.type', 'SiloHeroDbid': 'home.dbid', 'SiloHeroArt': 'home.art.fanart', 'SiloLogoArt': 'home.art.clearlogo', 'SiloTitle': 'home.hero.title', 'SiloHeroFacts': 'home.hero.facts', 'SiloHeroImdb': 'home.rating.imdb', 'SiloHeroTmdb': 'home.rating.tmdb', 'SiloHeroRtCritic': 'home.rating.rtcritic', 'SiloPlot': 'home.plot', 'SiloDetail': 'home.hero.detail', 'SiloHeroTagline': 'home.hero.tagline', 'SiloMpaa': 'home.mpaa', 'SiloHeroTint': 'home.tint', 'SiloBadge1': 'home.badge1', 'SiloBadge2': 'home.badge2', 'SiloBadge3': 'home.badge3'}

# Which rows each hero variable has entries for. The hero follows silo.row,
# which only a row's own focus sets and every page switch clears, so a row's
# entries only ever count on its own page. By default, every row's.
# - Play's and More info's (4801, 4802: a label and what they open): those
#   buttons get focus only by Up from a Home, Movies or Series row
#   (HasSiloHeroTitle), so only those rows' entries, and none for a page's
#   first card while no row has been chosen.
HERO_BUTTON_VARIABLES = ('SiloHeroType', 'SiloHeroDbid', 'SiloHeroPlayLabel')
# - The channel logo, shown only on the TV page and Recents: only their rows'.
TV_PAGE_VARIABLES = ('SiloTvLogo',)
# - The rest: all but the TV rows' when a TV card lacks the Home-card field
#   the variable shows (drop_tv). The fields by variable; the status dot
#   shows a request's status.
HERO_FIELDS = dict({name: field[len('home.'):] for name, field in HERO_STATIC.items()}, SiloStatusDot='status.tint')

HERO = [
    # The TV page's channel logo above its title: the focused card's channel
    # (KodiConnectForSilo's tv.logo), or the playing channel's (TV_HERO).
    # An iPlayer card (KodiConnectForSilo's iplayer.py, hero line "BBC iPlayer") has
    # no channel: the BBC iPlayer logo.
    ('SiloTvLogo', [('String.IsEmpty(LI.Property(home.tv.logo)) + String.IsEqual(LI.Property(home.hero.meta),BBC iPlayer)',
                     'silo/iplayer_logo.png'),
                    (None, '$INFO[LI.Property(home.tv.logo)]')]),
    # The hero's title for its Play and More info buttons (a library title's).
    ('SiloHeroType', [(None, '$INFO[LI.DBType]')]),
    # Its Play button's name: Resume when Play would resume (a Silo card's progress, or
    # Kodi's resume point), as the info page's button says. No $LOCALIZE: LI is replaced.
    ('SiloHeroPlayLabel', [('!String.IsEmpty(LI.Property(home.percent)) | LI.IsResumable', 'Resume'),
                           (None, 'Play')]),
    ('SiloHeroDbid', [(None, '$INFO[LI.DBID]')]),
    # A custom menu's widget items often have only a thumb, a poster (an add-on's lists) or an icon.
    # An add-on often gives every item its own fanart.jpg (the same picture for the whole
    # row, so the hero never changed): skipped for the item's own picture.
    ('SiloHeroArt', [('!String.IsEmpty(LI.Art(fanart)) + !String.Contains(LI.Art(fanart),addons/)', '$INFO[LI.Art(fanart)]'),
                     ('!String.IsEmpty(LI.Art(tvshow.fanart))', '$INFO[LI.Art(tvshow.fanart)]'),
                     ('!String.IsEmpty(LI.Art(landscape))', '$INFO[LI.Art(landscape)]'),
                     ('!String.IsEmpty(LI.Art(thumb))', '$INFO[LI.Art(thumb)]'),
                     ('!String.IsEmpty(LI.Art(poster))', '$INFO[LI.Art(poster)]'),
                     ('!String.StartsWith(LI.Art(icon),Default)', '$INFO[LI.Art(icon)]'),
                     (None, '$INFO[LI.Art(fanart)]')]),
    # A Silo title's from Kodi's library: without its empty margins, as KodiConnectForSilo's cards have it (its
    # address with -trimmed; only its addresses end in /clearlogo).
    ('SiloLogoArt', [('String.EndsWith(LI.Art(clearlogo),/clearlogo)', '$INFO[LI.Art(clearlogo),,-trimmed]'),
                     ('!String.IsEmpty(LI.Art(clearlogo))', '$INFO[LI.Art(clearlogo)]'),
                     ('String.EndsWith(LI.Art(tvshow.clearlogo),/clearlogo)', '$INFO[LI.Art(tvshow.clearlogo),,-trimmed]'),
                     (None, '$INFO[LI.Art(tvshow.clearlogo)]')]),
    # Empty when there is a logo: the logo stands in for the title.
    ('SiloTitle', [('!String.IsEmpty(LI.Art(clearlogo)) | !String.IsEmpty(LI.Art(tvshow.clearlogo))', ''),
                   ('String.IsEqual(LI.DBType,episode)', '$INFO[LI.TVShowTitle]'),
                   (None, '$INFO[LI.Label]')]),
    # The info line in parts, with the ratings' marks between them (IMDb's badge,
    # TMDB's wordmark, as the info page): an episode's has no ratings.
    ('SiloHeroFacts', [('String.IsEqual(LI.DBType,episode)', '$INFO[LI.Property(silo.code)]$INFO[LI.Title, · ,]'),
                       ('!String.IsEmpty(LI.Property(silo.genre))',
                        '$INFO[LI.Year]$INFO[LI.Property(silo.length), · ,]$INFO[LI.Property(silo.genre), · ,]')]
     + length_values('LI', '$INFO[LI.Year] · ', '$INFO[LI.Art(silogenre), · ,]')
     + [(None, '$INFO[LI.Year]$INFO[LI.Art(silogenre), · ,]')]),
    ('SiloHeroImdb', [('String.IsEqual(LI.DBType,episode)', ''),
                      ('!String.IsEmpty(LI.Property(silo.rating.imdb))', '$INFO[LI.Property(silo.rating.imdb)]'),
                      (None, '$INFO[LI.Rating(imdb)]')]),
    ('SiloHeroTmdb', [('String.IsEqual(LI.DBType,episode)', ''),
                      ('!String.IsEmpty(LI.Property(silo.rating.tmdb))', '$INFO[LI.Property(silo.rating.tmdb)]'),
                      # Kodi's own lists: KodiConnectForSilo's extra (they load only the default rating).
                      ('!String.IsEmpty(LI.Art(silotmdb))', '$INFO[LI.Art(silotmdb)]'),
                      (None, '$INFO[LI.Rating(themoviedb)]')]),
    ('SiloHeroRtCritic', [('String.IsEqual(LI.DBType,episode)', ''),
                          ('!String.IsEmpty(LI.Property(silo.rating.rtcritic))', '$INFO[LI.Property(silo.rating.rtcritic)]'),
                          (None, '$INFO[LI.Art(silortcritic)]')]),
    ('SiloPlot', [(None, '$INFO[LI.Plot]')]),
    # "Aired Sep 25, 2026 · Tom Hardy, Helen Mirren, Pierce Brosnan"
    # A Requests card: its state (Requested, Downloading, Available...).
    ('SiloDetail', [('!String.IsEmpty(LI.Property(silo.request.label))', '$INFO[LI.Property(silo.request.label)]'),
                    ('String.IsEqual(LI.DBType,episode)', '$INFO[LI.Property(silo.aired)]'
                     '$INFO[LI.Property(silo.cast), · ,]'),
                    ('!String.IsEmpty(LI.Property(silo.cast))', '$INFO[LI.Property(silo.cast)]'),
                    (None, '$INFO[LI.Art(silocast)]')]),
    # A film's or show's tagline (an episode's is its show's), in its cast's place.
    ('SiloHeroTagline', [('!String.IsEmpty(LI.Tagline)', '$INFO[LI.Tagline]'),
                         ('!String.IsEmpty(LI.Art(silotagline))', '$INFO[LI.Art(silotagline)]'),
                         (None, '$INFO[LI.Art(tvshow.silotagline)]')]),
    ('SiloMpaa', [('!String.IsEmpty(LI.Property(silo.mpaa))', '$INFO[LI.Property(silo.mpaa)]'),
                  (None, '$INFO[LI.Mpaa]')]),
    # A request's dot before its phrase.
    ('SiloStatusDot', [(HOME_CARD + ' + !String.IsEmpty(LI.Property(home.status.tint))',
                        '[COLOR $INFO[LI.Property(home.status.tint)]]•[/COLOR]  '),
                       ('!String.IsEmpty(LI.Property(silo.request.tint))',
                        '[COLOR $INFO[LI.Property(silo.request.tint)]]•[/COLOR]  ')]),
] + [
    # A title from one of Kodi's own lists (Movies' Recently Added...) has no
    # silo.* properties: KodiConnectForSilo keeps its genre, cast, badges and tint
    # in the library as text in art entries (silogenre...), read only as text.
    # Kodi gives a library item those entries in any list, so the property wins.
    (name, [('!String.IsEmpty(LI.Property(silo.%s))' % key, '$INFO[LI.Property(silo.%s)]' % key),
            (None, '$INFO[LI.Art(silo%s)]' % key)])
    for name, key in (('SiloHeroTint', 'tint'),)] + [
    # A stored badge names Dolby Vision's profile only when the skin's setting says (art_badge_values).
    ('SiloBadge%d' % n, dv_values('LI.Property(silo.badge%d)' % n, 'LI.Property(silo.dv)',
                                  '!String.IsEmpty(LI.Property(silo.badge%d))' % n)
     + art_badge_values('LI', n))
    for n in (1, 2, 3)]

CARDS = '''
    <variable name="SiloCardTitle">
        <value condition="!String.IsEmpty(ListItem.Property(home.type))">$INFO[ListItem.Property(home.card.title)]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.TVShowTitle]</value>
        <value>$INFO[ListItem.Label]</value>
    </variable>
    <variable name="SiloCardEpisode">
        <value condition="!String.IsEmpty(ListItem.Property(home.status.tint))">[COLOR $INFO[ListItem.Property(home.status.tint)]]•[/COLOR] $INFO[ListItem.Property(home.card.wide_sub)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(home.type))">$INFO[ListItem.Property(home.card.wide_sub)]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.Property(silo.code)]$INFO[ListItem.Title, · ,]</value>
        <value>$INFO[ListItem.Year]</value>
    </variable>
    <!-- A wide card's third line, as Silo's web app: time left, or Next Episode. -->
    <variable name="SiloCardStatus">
        <value condition="!String.IsEmpty(ListItem.Property(home.left))">$INFO[ListItem.Property(home.left)]</value>
        <value>$INFO[ListItem.Property(silo.left)]</value>
    </variable>
    <variable name="SiloCardYear">
        <value condition="String.IsEqual(ListItem.Property(home.type),request) | !String.IsEmpty(ListItem.Property(home.request.library))">$INFO[ListItem.Property(home.card.sub)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.request.caption))">$INFO[ListItem.Property(silo.request.caption)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(home.status.tint))">[COLOR $INFO[ListItem.Property(home.status.tint)]]•[/COLOR] $INFO[ListItem.Property(home.card.sub)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(home.left))">$INFO[ListItem.Property(home.card.sub),, · ]$INFO[ListItem.Property(home.left)]</value>
        <!-- A show you've started with an episode aired this week you haven't
             watched: said here instead of its year (both don't fit), so the
             poster's own art (its next-episode banner) stays clear. -->
        <value condition="!String.IsEmpty(ListItem.Property(home.type)) + [!String.IsEmpty(ListItem.Property(home.new)) | !String.IsEmpty(ListItem.Property(silo.new))]">[COLOR FFEDEDED]New episode[/COLOR]</value>
        <value condition="!String.IsEmpty(ListItem.Property(home.type))">$INFO[ListItem.Property(home.card.sub)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.left)) + String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.Property(silo.code),, · ]$INFO[ListItem.Property(silo.left)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.left))">$INFO[ListItem.Year,, · ]$INFO[ListItem.Property(silo.left)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.request.tint))">[COLOR $INFO[ListItem.Property(silo.request.tint)]]•[/COLOR] $INFO[ListItem.Property(silo.request.label)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.request.label))">$INFO[ListItem.Property(silo.request.label)]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.Property(silo.code)]</value>
        <value condition="[!String.IsEmpty(ListItem.Property(home.new)) | !String.IsEmpty(ListItem.Property(silo.new))]">[COLOR FFEDEDED]New episode[/COLOR]</value>
        <value>$INFO[ListItem.Year]</value>
    </variable>
    <!-- A title with no poster (often one Silo can request) shows its
         backdrop, cropped; with no art at all, its name (SiloNoPosterArt). -->
    <variable name="SiloPosterArt">
        <value condition="!String.IsEmpty(ListItem.Property(home.type)) + !String.IsEmpty(ListItem.Property(home.art.poster))">$INFO[ListItem.Property(home.art.poster)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(home.type))">$INFO[ListItem.Property(home.art.fanart)]</value>
        <value condition="!String.IsEmpty(ListItem.Art(poster))">$INFO[ListItem.Art(poster)]</value>
        <value condition="!String.IsEmpty(ListItem.Art(tvshow.poster))">$INFO[ListItem.Art(tvshow.poster)]</value>
        <value condition="!String.IsEmpty(ListItem.Art(thumb))">$INFO[ListItem.Art(thumb)]</value>
        <value>$INFO[ListItem.Art(fanart)]</value>
    </variable>
    <expression name="SiloNoPosterArt">[!String.IsEmpty(ListItem.Property(home.type)) + String.IsEmpty(ListItem.Property(home.art.poster)) + String.IsEmpty(ListItem.Property(home.art.fanart))] | [String.IsEmpty(ListItem.Property(home.type)) + String.IsEmpty(ListItem.Art(poster)) + String.IsEmpty(ListItem.Art(tvshow.poster)) + String.IsEmpty(ListItem.Art(thumb)) + String.IsEmpty(ListItem.Art(fanart))]</expression>
    <!-- An episode's own picture instead of its show's with Skin settings' Home >
         Episode pictures on Home (KodiConnectForSilo 0.22.0+ sends it as art.still). -->
    <variable name="SiloLandscapeArt">
        <value condition="!String.IsEmpty(ListItem.Property(home.type)) + Skin.HasSetting(SkylineEpisodeStills) + !String.IsEmpty(ListItem.Property(home.art.still))">$INFO[ListItem.Property(home.art.still)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(home.type))">$INFO[ListItem.Property(home.art.landscape)]</value>
        <!-- An episode Kodi lists itself on Home's pages (Series' Continue Watching): its show's
             artwork, as KodiConnectForSilo's own rows, unless Episode pictures on Home is on. Up Next's
             windows (not Home) keep the episode's picture. -->
        <value condition="Window.IsActive(home) + !Skin.HasSetting(SkylineEpisodeStills) + String.IsEqual(ListItem.DBType,episode) + !String.IsEmpty(ListItem.Art(tvshow.fanart))">$INFO[ListItem.Art(tvshow.fanart)]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode) + !String.IsEmpty(ListItem.Art(thumb))">$INFO[ListItem.Art(thumb)]</value>
        <value condition="!String.IsEmpty(ListItem.Art(landscape))">$INFO[ListItem.Art(landscape)]</value>
        <!-- Not an add-on's own fanart.jpg, which it gives every item: the item's own picture. -->
        <value condition="!String.IsEmpty(ListItem.Art(fanart)) + !String.Contains(ListItem.Art(fanart),addons/)">$INFO[ListItem.Art(fanart)]</value>
        <value condition="!String.IsEmpty(ListItem.Art(tvshow.fanart))">$INFO[ListItem.Art(tvshow.fanart)]</value>
        <!-- A custom menu's widgets (an add-on's lists, a folder of files) often have only a
             thumb, or an icon: as the poster cards, which fall back to the thumb. -->
        <value condition="!String.IsEmpty(ListItem.Art(thumb))">$INFO[ListItem.Art(thumb)]</value>
        <value condition="!String.StartsWith(ListItem.Art(icon),Default)">$INFO[ListItem.Art(icon)]</value>
        <value>$INFO[ListItem.Art(fanart)]</value>
    </variable>
'''


# Home's message before KodiConnectForSilo has published any rows: it publishes
# silokodi.signed_in as soon as its service starts.
NO_ADDON = '!System.AddonIsEnabled(plugin.video.kodiconnectforsilo)'
SIGNED_OUT = 'String.IsEqual(Window(Home).Property(silokodi.signed_in),false)'
# Silo hasn't answered since a start with no rows kept: why, asked again each minute.
HOME_PROBLEM = '!String.IsEmpty(Window(Home).Property(silokodi.home.problem))'
SIGN_IN = 9290  # the message's button


def no_silo_rows():
    """Nothing from Silo to show, on a page that shows nothing else (Live TV, Recents and the user's own items do)."""
    return 'String.IsEmpty(%s) + %s' % (prop('silo.home.count'),
                                        ' + '.join('!' + page_visible(page) for page in ('tv', 'recents', 'music', 'custom')))


def sign_in_shown():
    return '%s + !%s + %s' % (no_silo_rows(), NO_ADDON, SIGNED_OUT)


def sign_in():
    """Under Home's message while signed out: Sign in, by Down from the bar (bar_down)."""
    moves = '\n                        <onup>%d</onup><ondown>noop</ondown><onleft>noop</onleft><onright>noop</onright>' % 9002
    button = hero_pill(SIGN_IN, 'Sign in', 'silo/menu_profile.png',
                       [(None, 'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=signin)')], 200, moves)
    return '''
        <control type="group">
            <left>%d</left><top>%d</top><width>200</width><height>56</height>
            <visible>%s</visible>%s
        </control>''' % (SAFE_X, ROWS_TOP + 112, sign_in_shown(), button)


EMPTY_HOME = '''    <variable name="SiloEmptyHome">
        <value condition="%(no_addon)s">Nothing to show yet</value>
        <value condition="%(signed_out)s">Not signed in to Silo</value>
        <value>Nothing to show yet</value>
    </variable>
    <variable name="SiloEmptyHomeHint">
        <value condition="%(no_addon)s">Install KodiConnectForSilo and sign in to Silo to fill this screen.</value>
        <value condition="%(signed_out)s">Sign in to see your movies and shows here.</value>
        <value>$INFO[Window(Home).Property(silokodi.home.problem)] Trying again every minute.</value>
    </variable>
''' % {'no_addon': NO_ADDON, 'signed_out': SIGNED_OUT}


# A title's place in a chart row's first ten (KodiConnectForSilo's place: any
# ranking row, numbered on its posters or not).
RANK_OF = '[!String.IsEmpty(LI.Property(home.place)) | !String.IsEmpty(LI.Property(silo.place))]'
NEW_OF = '[!String.IsEmpty(LI.Property(home.new)) | !String.IsEmpty(LI.Property(silo.new))]'


def hero_reason():
    """Netflix's line on why this title, after its badges, for Home's rows (only they are
    charts): "#3 in IMDb Popular Shows" in a chart's top ten, else "New Episode".
    HasSiloHeroRank shows the TOP 10 badge before it."""
    home = PAGES.index('home')
    slots = [(list_id(home, slot, False), slot) for slot in range(1, rows_of('home') + 1)]
    mine = lambda row_id: 'String.IsEqual(%s,%d)' % (prop('silo.row'), row_id)
    item = lambda row_id: 'Container(%d).ListItem' % row_id
    out = '    <expression name="HasSiloHeroRank">%s</expression>\n' % ' | '.join(
        '[%s + %s]' % (mine(row_id), RANK_OF.replace('LI', item(row_id))) for row_id, _ in slots)
    out += '    <variable name="SiloHeroReason">\n'
    for row_id, slot in slots:
        out += '        <value condition="%s + %s">#$INFO[%s.Property(home.place)]$INFO[%s.Property(silo.place)] in $INFO[%s]</value>\n' % (
            mine(row_id), RANK_OF.replace('LI', item(row_id)), item(row_id), item(row_id), prop('silo.home.%d.title' % slot))
        out += '        <value condition="%s + %s">New Episode</value>\n' % (
            mine(row_id), NEW_OF.replace('LI', item(row_id)))
    return out + '    </variable>\n'


# A title's scores kept as text art by KodiConnectForSilo, for Kodi's own lists
# (they load only a title's default rating).
RATING_ART = {'themoviedb': 'silotmdb', 'rottentomatoes': 'silortcritic'}


def tv_rows():
    """The TV page's rows. Their cards are all published: a label and the
    home.* properties PAGE_FIELDS['tv'] names, nothing else."""
    assert all(published('tv', slot) for slot in range(1, rows_of('tv') + 1))
    return page_rows(PAGES.index('tv'), range(1, rows_of('tv') + 1))


def drop_tv(field, rows, waiting):
    """rows and waiting ([(condition, row id)], waiting_rows()) without the
    TV rows, Recents' and Music's, where that page's cards lack Home-card field
    `field` (None: keep them). Their cards have no silo.* properties, art,
    ratings or library fields either, so without the field all their
    entries come out empty."""
    dropped = set()
    for page in TV_LOOK_PAGES + ('music',):
        if field is not None and field not in PAGE_FIELDS[page]:
            dropped.update(page_rows(PAGES.index(page), range(1, rows_of(page) + 1)))
    return ([row_id for row_id in rows if row_id not in dropped],
            [(c, row_id) for c, row_id in waiting if row_id not in dropped])


def rt_marks(rows, waiting):
    """The hero's Rotten Tomatoes picture: the critics' Fresh tomato or Rotten
    splat, by whether the remembered row's title scores 60% or more."""
    out = ''
    for name, score, art, fresh, rotten in RT_MARKS:
        mark_rows, mark_waiting = drop_tv(score, rows, waiting)
        def values(condition, item):
            found = ''
            for source in ('Property(home.%s)' % score, 'Property(silo.%s)' % score, 'Art(%s)' % art):
                value = '%s.%s' % (item, source)
                found += '        <value condition="%s + Integer.IsGreaterOrEqual(%s,60)">%s</value>\n' % (condition, value, fresh)
                found += '        <value condition="%s + !String.IsEmpty(%s)">%s</value>\n' % (condition, value, rotten)
            return found
        out += '    <variable name="%s">\n' % name
        for row_id in mark_rows:
            out += values('String.IsEqual(%s,%d)' % (prop('silo.row'), row_id), 'Container(%d).ListItem' % row_id)
        for row in (1, 2):
            value = prop('silo.home.%d.1.%s' % (row, score))
            out += '        <value condition="%s + Integer.IsGreaterOrEqual(%s,60)">%s</value>\n' % (home_waiting(row), value, fresh)
            out += '        <value condition="%s + !String.IsEmpty(%s)">%s</value>\n' % (home_waiting(row), value, rotten)
        for condition, row_id in mark_waiting:
            out += values(condition, 'Container(%d).ListItem' % row_id)
        out += '    </variable>\n'
    return out


def page_of(row_id):
    return PAGES[row_id // 100 - 50]


def tagline_first(name, page):
    """The detail line's first value: nothing, where the title's tagline has its place."""
    if name != 'SiloDetail' or page in ('requests', 'tv'):
        return []
    return [('!String.IsEmpty(LI.Property(home.hero.tagline)) | ' + has_tagline('LI')[1:-1]
             + ' | !String.IsEmpty(LI.Art(tvshow.silotagline))', '')]


def variables():
    rows = [list_id(index, slot, landscape) for index, page in enumerate(PAGES)
            for slot in range(1, rows_of(page) + 1) for landscape in styles(page)]
    # The Collections rows: the hero shows the focused collection's name.
    hero_rows = rows + [collection_id(index) for index, page in enumerate(PAGES) if page in COLLECTION_PAGES]
    # The rows whose Up reaches the hero's Play and More info.
    button_rows = [row_id for page in HERO_PAGES for row_id in page_rows(PAGES.index(page), range(1, rows_of(page) + 1))]
    waiting = waiting_rows()
    out = ('\n    <!-- Silo Skyline (tools/build_home.py) -->' + CARDS + custom_tab_variables() + DROP_ICON
           + '    <expression name="IsSiloArtPage">[%s]</expression>\n' % ' | '.join(page_visible(page) for page in HERO_PAGES)
           + '    <expression name="IsSiloArtHero">$EXP[IsSiloArtPage] | $EXP[IsSiloRecentsTitle]</expression>\n'
           + '    <expression name="IsSiloHeroFull">[[ControlGroup(%d).HasFocus() + $EXP[IsSiloArtPage]] | '
             '[ControlGroup(%d).HasFocus() + $EXP[IsSiloRecentsTitle]]] + !String.IsEmpty(Control.GetLabel(%d))</expression>\n'
           % (HERO_BUTTONS, RECENTS_BUTTONS, FULL_ART))
    for index, page in enumerate(PAGES):
        for slot in range(1, rows_of(page) + 1):
            for landscape in styles(page):
                out += '    <expression name="SiloRow%d">%s</expression>\n' % (
                    list_id(index, slot, landscape), row_rules(page, index, slot, landscape))
        if page in COLLECTION_PAGES:
            out += '    <expression name="SiloRow%d">%s</expression>\n' % (collection_id(index), collection_rule(page, index))
    # Kodi's conditions can't test a $VAR, so each badge's "has text" is an
    # expression over the remembered row, like the hero variables.
    # Each also has Kodi's own field for an item Kodi lists itself (native).
    for name, item_property, native in (('SiloMpaa', 'silo.mpaa', 'Mpaa'), ('SiloTint', 'silo.tint', 'Art(silotint)'),
                                        ('SiloBadge1', 'silo.badge1', 'Art(silobadge1)'),
                                        ('SiloBadge2', 'silo.badge2', 'Art(silobadge2)'),
                                        ('SiloBadge3', 'silo.badge3', 'Art(silobadge3)')):
        home_property = 'home.' + item_property.split('.', 1)[1]
        def has(row_id):
            return ('[!String.IsEmpty(Container(%(r)d).ListItem.Property(%(p)s)) | '
                    '!String.IsEmpty(Container(%(r)d).ListItem.Property(%(h)s)) | '
                    '!String.IsEmpty(Container(%(r)d).ListItem.%(n)s)]'
                    % {'r': row_id, 'p': item_property, 'h': home_property, 'n': native})
        has_rows, has_waiting = drop_tv(home_property[5:], rows, waiting)
        terms = ['[String.IsEqual(%s,%d) + %s]' % (prop('silo.row'), row_id, has(row_id)) for row_id in has_rows]
        terms += ['[%s + %s]' % (condition, has(row_id)) for condition, row_id in has_waiting]
        terms += ['[%s + !String.IsEmpty(%s)]' % (home_waiting(row), prop('silo.home.%d.1.%s' % (row, home_property[5:])))
                  for row in (1, 2)]
        out += '    <expression name="Has%s">%s</expression>\n' % (name, ' | '.join(terms))
    # The hero shows a library title (its Play and More info apply), on Home, Movies or Series.
    hero_title = ' | '.join('[String.IsEqual(%s,%d) + [%s]]' % (prop('silo.row'), row_id, HERO_TITLE_TERM % {'r': row_id})
                            for row_id in button_rows)
    out += '    <expression name="HasSiloHeroTitle">%s</expression>\n' % (hero_title or 'false')
    # The ratings' marks: Silo's score (a library item, or a Home card's), else
    # Kodi's own rating for an item it lists itself; never an episode's.
    for name, item_property, home_property, kodi_rating in (
            ('SiloHeroImdb', 'silo.rating.imdb', 'home.rating.imdb', 'imdb'),
            ('SiloHeroTmdb', 'silo.rating.tmdb', 'home.rating.tmdb', 'themoviedb'),
            ('SiloHeroRtCritic', 'silo.rating.rtcritic', 'home.rating.rtcritic', 'rottentomatoes')):
        def has(item):
            art = RATING_ART.get(kodi_rating)
            return ('[!String.IsEqual(%(i)s.DBType,episode) + [!String.IsEmpty(%(i)s.Property(%(p)s)) | '
                    '!String.IsEmpty(%(i)s.Property(%(h)s)) | !String.IsEmpty(%(i)s.Rating(%(k)s))%(x)s]]'
                    % {'i': item, 'p': item_property, 'h': home_property, 'k': kodi_rating,
                       'x': ' | !String.IsEmpty(%s.Art(%s))' % (item, art) if art else ''})
        has_rows, has_waiting = drop_tv(home_property[5:], rows, waiting)
        terms = ['[String.IsEqual(%s,%d) + %s]' % (prop('silo.row'), row_id, has('Container(%d).ListItem' % row_id))
                 for row_id in has_rows]
        terms += ['[%s + %s]' % (condition, has('Container(%d).ListItem' % row_id)) for condition, row_id in has_waiting]
        terms += ['[%s + !String.IsEmpty(%s)]' % (home_waiting(row), prop('silo.home.%d.1.%s' % (row, home_property[5:])))
                  for row in (1, 2)]
        out += '    <expression name="Has%s">[%s] + %s</expression>\n' % (name, ' | '.join(terms), RATING_SHOWN[kodi_rating])
    out += rt_marks(rows, waiting)
    out += EMPTY_HOME + hero_reason()
    for name, entries in HERO:
        if name in HERO_BUTTON_VARIABLES:
            name_rows, name_waiting = button_rows, []
        elif name in TV_PAGE_VARIABLES:  # Recents' cards show their channel's logo there too
            tv = set(tv_rows() + recents_rows())
            name_rows = [row_id for row_id in hero_rows if row_id in tv]
            name_waiting = [(condition, row_id) for condition, row_id in waiting if row_id in tv]
        else:
            name_rows, name_waiting = drop_tv(HERO_FIELDS.get(name), hero_rows, waiting)
        # A Home card (KodiConnectForSilo's published rows) carries its text ready.
        if name in HERO_DV:
            badge, dv = HERO_DV[name]
            entries = [(HOME_CARD + (' + ' + condition if condition else ''), value) for condition, value in
                       dv_values('LI.Property(home.%s)' % badge, 'LI.Property(home.%s)' % dv)] + entries
        elif name in HERO_STATIC:
            entries = [(HOME_CARD, '$INFO[LI.Property(%s)]' % HERO_STATIC[name])] + entries
        elif name == 'SiloHeroTagline':  # a Requests card has none: its state has the line
            requests = page_rows(PAGES.index('requests'), range(1, rows_of('requests') + 1))
            name_rows = [row_id for row_id in name_rows if row_id not in requests]
            name_waiting = [(condition, row_id) for condition, row_id in name_waiting if row_id not in requests]
        out += '    <variable name="%s">\n' % name
        if name in TV_HERO:  # the TV page: what's playing, till a card has focus
            out += '        <value condition="%s">%s</value>\n' % (TV_HERO_PLAYING, TV_HERO[name])
        if name == 'SiloHeroArt':  # Recents' Home place: the Home page's sky
            out += '        <value condition="%s">%s</value>\n' % HOUSE_HERO
        for row_id in name_rows:
            item = 'Container(%d).ListItem' % row_id
            mine = 'String.IsEqual(%s,%d)' % (prop('silo.row'), row_id)
            for condition, value in tagline_first(name, page_of(row_id)) + entries:
                full = mine + (' + [%s]' % condition.replace('LI', item) if condition else '')
                out += '        <value condition="%s">%s</value>\n' % (full, value.replace('LI', item))
        # Switching to Home clears the remembered row until the first row takes
        # focus (a timer): show Home's first card meanwhile, not a black hero
        # (not for Play and More info, which can't have focus then).
        if name in HERO_DV:
            badge, dv = HERO_DV[name]
            for row in (1, 2):
                for condition, value in dv_values(prop('silo.home.%d.1.%s' % (row, badge)),
                                                  prop('silo.home.%d.1.%s' % (row, dv))):
                    out += '        <value condition="%s">%s</value>\n' % (
                        home_waiting(row) + (' + ' + condition if condition else ''), value)
        elif name in HERO_STATIC and name not in HERO_BUTTON_VARIABLES:
            field = HERO_STATIC[name][len('home.'):]
            for row in (1, 2):
                if name == 'SiloDetail':
                    out += '        <value condition="%s + !String.IsEmpty(%s)"></value>\n' % (
                        home_waiting(row), prop('silo.home.%d.1.hero.tagline' % row))
                out += '        <value condition="%s">$INFO[%s]</value>\n' % (
                    home_waiting(row), prop('silo.home.%d.1.%s' % (row, field)))
        # Another page before a row has focus: its first loaded row's item.
        for shown_first, row_id in name_waiting:
            item = 'Container(%d).ListItem' % row_id
            for condition, value in tagline_first(name, page_of(row_id)) + entries:
                full = shown_first + (' + [%s]' % condition.replace('LI', item) if condition else '')
                out += '        <value condition="%s">%s</value>\n' % (full, value.replace('LI', item))
        out += '    </variable>\n'
    return out + ahead_art() + recents_variables() + '    <!-- end Silo Skyline -->\n'


def add_fonts():
    start, end = '\t\t<!-- Silo Skyline: Inter, as the Silo TV apps use -->\n', '\t\t<!-- end Silo Skyline -->\n'
    block = start + ''.join('\t\t<font>\n\t\t\t<name>%s</name>\n\t\t\t<filename>%s</filename>\n'
                            '\t\t\t<size>%d</size>\n' % font[:3]
                            + ('\t\t\t<linespacing>%s</linespacing>\n' % font[3] if len(font) > 3 else '')
                            + '\t\t</font>\n' for font in FONTS) + end
    # One copy in each fontset.
    write_section(os.path.join(ROOT, 'xml', 'Font.xml'), start, end, block, '\t</fontset>', every=True)


SHORT_LIST = 24  # entries: a variable no longer than this stays whole
ROW_IS = re.compile(r'String\.IsEqual\(%s,((\d\d)\d\d)\)' % re.escape(prop('silo.row')))
# The colours by_page splits: a texture's colour, which Kodi asks for on behalf of the window on top.
COLOURS = ('SiloHeroTint',)


OWN_LIST = (re.compile(r'\bContainer\((?=[1-9])'), 'Container(0')


def own_answers(line, expressions, copies):
    """A value of a variable inside a variable, its conditions' list numbers written with a leading zero (the same
    list to Kodi). Kodi ties a variable's conditions to its window, but not those of a variable inside it: it keeps
    one answer a frame for each condition's text, whoever asks. With a menu over Home, the wash's colour and the
    first-row timer ask for the menu, which has no rows, and the hero took their answer: its artwork, logo and
    details went. Written its own way, the hero's is asked for Home alone (check_refs.py checks). An expression
    that names a list gets a copy written so (`copies`: its name and text)."""
    def expression(match):
        name = match.group(1)
        if not OWN_LIST[0].search(expressions.get(name, '')):
            return match.group(0)
        copies[name + 'Own'] = OWN_LIST[0].sub(OWN_LIST[1], expressions[name])
        return '$EXP[%sOwn]' % name

    def own(match):
        return OWN_LIST[0].sub(OWN_LIST[1], re.sub(r'\$EXP\[(\w+)\]', expression, match.group(0)))
    return re.sub(r'(?<=condition=")[^"]*', own, line)


def by_page(xml):
    """The hero's variables, each with its rows' values in a variable per page (SiloTitleHome, SiloTitleMovies...),
    a long one's in one per row (SiloTitleHome3), and one for before a row has had focus (SiloTitleFirst): the
    variable itself only picks which. Some builds of Kodi copy a variable's whole list each time they read it, on
    every frame, wherever in it the answer is: with all pages' rows in each (740 values for the artwork) that was a
    good part of what Home cost a TV box at rest. A value goes with its row's number (silo.row's first two digits
    are its page's), so none can stand in for another's."""
    expressions = dict(re.findall(r'<expression name="(\w+)">([^<]*)</expression>', xml))
    copies = {}

    def variable(name, lines):
        assert '"%s"' % name not in xml, name
        return '    <variable name="%s">\n%s    </variable>\n' % (name, ''.join(lines))

    def pick(condition, name):
        return '        <value condition="%s">$VAR[%s]</value>\n' % (condition, name)

    def split(match):
        name, body = match.groups()
        values = re.findall(r'        <value condition="([^"]*)">.*?</value>\n', body)
        lines = body.splitlines(True)
        if len(values) <= SHORT_LIST or not any(ROW_IS.match(c) for c in values):
            return match.group(0)
        assert len(lines) == len(values), name
        empty = 'String.IsEmpty(%s)' % prop('silo.row')
        first, groups = [], {}
        for condition, line in zip(values, lines):
            row = ROW_IS.match(condition)
            key = row.group(2) if row else '' if condition.startswith(empty) else None
            if key is None:  # what's playing on TV, say: before any row's
                assert not groups, (name, condition)
                first.append(line)
            else:
                groups.setdefault(key, []).append((row and row.group(1),
                                                   line if name in COLOURS
                                                   else own_answers(line, expressions, copies)))
        out = ''
        for key, own in groups.items():
            part = name + (PAGES[int(key) - 50].capitalize() if key else 'First')
            lines = [line for _, line in own]
            if key and len(lines) > SHORT_LIST:
                rows = {}
                for row, line in own:
                    rows.setdefault(row, []).append(line)
                names = {row: '%s%d' % (part, int(row[2:])) for row in rows}
                out += ''.join(variable(names[row], rows[row]) for row in rows)
                lines = [pick('String.IsEqual(%s,%s)' % (prop('silo.row'), row), names[row]) for row in rows]
            out += variable(part, lines)
            first.append(pick('String.StartsWith(%s,%s)' % (prop('silo.row'), key) if key else empty, part))
        return out + '    <variable name="%s">\n%s    </variable>\n' % (name, ''.join(first))
    out = re.sub(r'    <variable name="(\w+)">\n(.*?)    </variable>\n', split, xml, flags=re.S)
    # Inside the section: what's after its end marker, the next build doesn't replace.
    end = out.rindex('    <!-- end Silo Skyline -->')
    return out[:end] + ''.join('    <expression name="%s">%s</expression>\n' % copy
                               for copy in sorted(copies.items())) + out[end:]


def add_variables():
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), '<!-- Silo Skyline (tools/build_home.py) -->', '<!-- end Silo Skyline -->',
                  by_page(variables()), '</includes>')


def first_row_timer():
    """A skin timer (xml/Timers.xml) that puts focus on the first row once it
    has loaded, so the hero is filled at start-up: rows load after Home opens,
    and Kodi can't focus an empty list. It waits until no row has been chosen
    and focus is nowhere (Home's default row couldn't take it), never on the
    bar, a sub menu or the avatar, then focuses the first row showing a second later; it
    starts again if that row was still loading. Timers.xml gets its conditions in full: it has no $EXP."""
    ready, focus = [], []
    for index, page in enumerate(PAGES):
        rows = [(slot, landscape) for slot in range(1, lookahead(page) + 1) for landscape in styles(page)]
        loaded = ' | '.join('Integer.IsGreater(Container(%d).NumItems,0)' % list_id(index, slot, landscape)
                            for slot, landscape in rows)
        # Not from the bar, where someone chose to be (a tab's page fills its
        # hero from its first row without focus), except as Kodi starts.
        ready.append('[%s + [%s] + [[!ControlGroup(9000).HasFocus() + !%s + !Control.HasFocus(9011)] | '
                     '!String.IsEmpty(%s)]]' % (page_visible(page), loaded, SUB_OPEN, prop('silo.startup')))
        shown_rows = [('[%s]' % row_rules(page, index, slot, landscape), list_id(index, slot, landscape))
                      for slot, landscape in rows]
        for position, (rule, target) in enumerate(shown_rows):
            condition = ' + '.join([rule] + ['![%s]' % earlier[1:-1] for earlier, _ in shown_rows[:position]])
            focus.append('        <onstop condition="%s + String.IsEmpty(%s)">SetFocus(%d)</onstop>\n'
                         % (condition, prop('silo.row'), target))
    name = 'silo_first_row'
    return (TIMER_START + '    <timer>\n'
            '        <name>%s</name>\n'
            '        <description>Focus the first Silo row once it has loaded (tools/build_home.py)</description>\n'
            '        <start reset="true">Window.IsActive(home) + String.IsEmpty(%s) + [%s]</start>\n'
            '        <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(%s),1) | !Window.IsActive(home) | '
            '!String.IsEmpty(%s)</stop>\n%s'
            '    </timer>\n' % (name, prop('silo.row'), ' | '.join(ready), name, prop('silo.row'), ''.join(focus))
            + splash_timer() + youtube_return_timer() + youtube_leave_timers() + TIMER_END)


SPLASH_MAX = 20  # seconds: the splash never holds longer, whatever happens


def splash_timer():
    """Lifts the splash (silo.ready) once Home's first rows have items, or
    after SPLASH_MAX seconds (signed out, no rows, Silo unreachable)."""
    loaded = ' | '.join('Integer.IsGreater(Container(%d).NumItems,0)' % list_id(0, slot, landscape)
                        for slot in (1, 2) for landscape in styles('home'))
    return ('    <timer>\n'
            '        <name>silo_splash</name>\n'
            '        <description>Lift the start-up splash once Home has rows (tools/build_home.py)</description>\n'
            '        <start>Window.IsActive(home) + String.IsEmpty(%(ready)s)</start>\n'
            '        <stop>%(loaded)s | Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(silo_splash),%(max)d)</stop>\n'
            '        <onstop>SetProperty(silo.ready,1,home)</onstop>\n'
            '    </timer>\n' % {'ready': prop('silo.ready'), 'loaded': loaded, 'max': SPLASH_MAX})


def wordmark(x, top, extra=''):
    """Skyline's mark, top left on Home (its name made room the bar's custom items need)."""
    return '''        <!-- Skyline's mark (media/silo/skyline_mark.png). -->
        <control type="grouplist">
            <left>%(x)d</left><top>%(top)d</top>
            <width>440</width><height>64</height>
            <orientation>horizontal</orientation>
            <itemgap>12</itemgap>
            <usecontrolcoords>true</usecontrolcoords>%(extra)s
            <control type="image">
                <top>6</top><width>52</width><height>52</height>
                <texture>silo/skyline_mark.png</texture>
            </control>
        </control>''' % {'x': x, 'top': top, 'extra': extra}


def splash():
    """Skyline's start-up screen over Home until its first rows are in (a
    property, so it shows once per Kodi start, never on returning to Home)."""
    return '''
        <control type="group">
            <visible>String.IsEmpty(%(ready)s)</visible>
            <animation effect="fade" start="100" end="0" time="400">Hidden</animation>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture>silo/splash_bg.png</texture>
            </control>
            <control type="image">
                <left>840</left><top>270</top><width>240</width><height>240</height>
                <texture>silo/skyline_mark.png</texture>
            </control>
            <control type="grouplist">
                <left>0</left><top>540</top><width>1920</width><height>110</height>
                <orientation>horizontal</orientation>
                <align>center</align>
                <itemgap>22</itemgap>
                <control type="label">
                    <width>auto</width><height>110</height>
                    <aligny>center</aligny>
                    <font>silo_title</font>
                    <textcolor>%(text)s</textcolor>
                    <label>Skyline</label>
                </control>
            </control>
            <control type="image">
                <left>936</left><top>720</top><width>48</width><height>48</height>
                <animation effect="rotate" start="0" end="-360" center="auto" time="900" loop="true" reversible="false" condition="true">Conditional</animation>
                <texture colordiffuse="%(hint)s">silo/spinner_arc.png</texture>
            </control>
        </control>''' % {'hint': HINT_DIM, 'ready': prop('silo.ready'), 'text': TEXT}


TIMER_START, TIMER_END = '    <!-- Silo Skyline (tools/build_home.py) -->\n', '    <!-- end Silo Skyline -->\n'


def add_timer():
    write_section(os.path.join(ROOT, 'xml', 'Timers.xml'), TIMER_START, TIMER_END, first_row_timer(), '</timers>')


if __name__ == '__main__':
    write_card_includes()
    with open(os.path.join(ROOT, 'xml', 'Home.xml'), 'w', encoding='utf-8') as handle:
        handle.write(build())
    with open(os.path.join(ROOT, 'xml', 'Includes_SiloBar.xml'), 'w', encoding='utf-8') as handle:
        handle.write(bar_includes())
    add_variables()
    add_fonts()
    add_timer()
    print('Wrote xml/Home.xml, its bar in xml/Includes_SiloBar.xml, the Silo variables in xml/Variables.xml, its fonts in xml/Font.xml and its '
          'start-up focus timer in xml/Timers.xml')
