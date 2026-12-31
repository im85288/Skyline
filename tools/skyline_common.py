"""What every builder shares: the skin's folder, Silo's palette, the card
widgets and badge variables more than one window draws, and the one way a
builder writes its section of a shared skin file.

A section is a run of whole lines from a start marker comment to its end
marker comment (Variables.xml, Timers.xml, Font.xml and the hand-written
windows a builder adds to). put_section replaces a section where it already
is, so each builder only ever touches its own lines and the sections keep
their places whatever order the builders run in; a section not there yet
goes next to its anchor. drop_section takes one out.
"""
import os


# The skin's folder (the builders write into its xml/).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Silo's palette and margins, as its TV apps draw them.
SAFE_X = 88
TEXT = 'FFEDEDED'
TEXT_DIM = 'BFEDEDED'      # Silo's secondary text: 75%
TAB_DIM = 'B3EDEDED'       # Silo's dimmed bar items: 70%
# Measured on Silo's Apple TV app (October 2026) against Kodi on the SHIELD.
TITLE_DIM = '99EDEDED'     # a card's title until it has focus: 60% (40% until 2026-12-29, hard to read)
SUB_DIM = '80EDEDED'       # its second line until it has focus: 50% (29% until then)
HERO_META = 'BFEDEDED'     # the hero's info line: 75%, as the info page's plot (53% until 2026-12-16, dim over a picture)
HINT_DIM = '99EDEDED'      # headings, counts, hints and spinners: 60%
BADGE_OUTLINE = 'B3FFFFFF'  # an outlined badge's rim: 70%
GRID_BACKDROP = '40FFFFFF'  # the focused title's backdrop behind a grid or list page: 25%
PLOT = 'BFEDEDED'          # its plot: 75%, as the info page's (was 54%)
CAST = 'B3EDEDED'          # its cast line: 70%, as the info page's credits (was 45%)
BACKGROUND = 'FF0D0F12'     # Silo's near-black page

# The YouTube add-on's TV interface (the bar's YouTube button opens it) came with its version 8: the button and
# its setting are hidden with version 7, Kodi's repository's when the button came back, where the path fails.
YOUTUBE_TV = ('System.AddonIsEnabled(plugin.video.youtube) + '
              '!String.StartsWith(System.AddonVersion(plugin.video.youtube),7.)')

# The clock (Includes_SiloFrame.xml's SiloTime): the one size, no date, its right edge on the margin. PAGE_CLOCK_Y is
# level with Home's bar, CLOCK_Y nearer the top, over a picture and on the sports pages. 48 high, centred.
CLOCK_W = 160
CLOCK_X = 1920 - SAFE_X - CLOCK_W
PAGE_CLOCK_Y, CLOCK_Y = 64, 40


def clock(left=CLOCK_X, top=CLOCK_Y, over_picture=True, indent=12, align='right'):
    """The clock: white with a shadow over a picture, else in the page's secondary text."""
    pad = ' ' * indent
    return ('\n%(p)s<include content="SiloTime"><param name="left">%(x)d</param><param name="top">%(y)d</param>'
            '<param name="colour">%(colour)s</param><param name="shadow">%(shadow)s</param>%(align)s</include>'
            % {'p': pad, 'x': left, 'y': top, 'colour': TEXT if over_picture else TEXT_DIM,
               'shadow': '99000000' if over_picture else '00000000',
               'align': '' if align == 'right' else '<param name="align">%s</param>' % align})


def length_values(item, before='', after=''):
    """[(condition, text)] for a variable: how long item runs, worded as KodiConnectForSilo words a length and the time
    left (2 h 9 min, 45 min, 2 h), between before and after. item: ListItem, Container(5301).ListItem, VideoPlayer."""
    hours, minutes = '%s.Duration(h)' % item, '%s.Duration(m)' % item
    has_hours, has_minutes = ('Integer.IsGreater(%s,0)' % part for part in (hours, minutes))
    return [('%s + %s' % (has_hours, has_minutes), '%s$INFO[%s] h $INFO[%s] min%s' % (before, hours, minutes, after)),
            (has_hours, '%s$INFO[%s] h%s' % (before, hours, after)),
            (has_minutes, '%s$INFO[%s] min%s' % (before, minutes, after))]


def length_variable(name, item):
    """How long item runs as a variable, empty for none: $VAR[name, · ,]."""
    return '    <variable name="%s">\n%s    </variable>\n' % (name, ''.join(
        '        <value condition="%s">%s</value>\n' % value for value in length_values(item)))


def has_tagline(item):
    """Whether a film or show has a tagline: Kodi's own (a film's), or KodiConnectForSilo's (Kodi keeps none for a show)."""
    return '[!String.IsEmpty(%(i)s.Tagline) | !String.IsEmpty(%(i)s.Art(silotagline))]' % {'i': item}


# Short moves, none longer than half a second, so nothing keeps the screen drawing at rest.
# Off with Skyline's Use slide animations.
MOVES = '!Skin.HasSetting(no_slide_animations)'


def arrives(when=None, start='0,40', indent=12):
    """A page's content fades in as it moves the last few pixels to its place: as its window opens, or each time
    the condition when starts to hold (a list's titles are there, another page was chosen). Kodi leaves a
    condition that already holds as the window opens at the end of its move, so coming back plays nothing."""
    kind = 'Conditional' if when else 'WindowOpen'
    return '''
%(p)s<animation type="%(kind)s" reversible="false" condition="%(when)s">
%(p)s    <effect type="fade" start="0" end="100" time="200" />
%(p)s    <effect type="slide" start="%(start)s" end="0,0" time="300" tween="cubic" easing="out" />
%(p)s</animation>''' % {'p': ' ' * indent, 'kind': kind, 'start': start,
                        'when': ' + '.join('[%s]' % c if '|' in c else c for c in (when, MOVES) if c)}


def list_arrives(list_id, indent=12):
    """arrives() for a list: as its window opens, and when its titles come in after that."""
    return arrives(indent=indent) + arrives('Integer.IsGreater(Container(%d).NumItems,0)' % list_id, indent=indent)


# A title's artwork over the whole screen: its page's first view (build_info.py), and Home's with Up from its top row
# (build_home.py). Both take the same time, with the text the same way down, so that one follows on from the other.
FULL_TIME, FULL_DROP = 360, 376
# The picture grows with a fade mask on it, and comes in without one when it's nearly there: its edges never show.
FULL_LATE = 'delay="%d" time="240" tween="quadratic" easing="in"'
FULL_LATE_WAIT = 200


# Focus as Silo's Apple TV app shows it: the card grows, with no ring. It goes a hair past its size and settles.
FOCUS_ZOOM = 110


def focus_zoom(condition, indent=24):
    return ('\n%s<animation effect="zoom" start="100" end="%d" time="240" tween="back" easing="out" '
            'center="auto" condition="%s">Conditional</animation>' % (' ' * indent, FOCUS_ZOOM, condition))


def focus_sheen(width, height, mask, rim, condition, indent=24):
    """Silo's Apple TV focus over the art, as measured there: a 6% white veil
    and a hairline rim at 20%."""
    pad = ' ' * indent
    return '''
%(p)s<control type="group">
%(p)s    <left>6</left><top>6</top>
%(p)s    <visible>%(condition)s</visible>
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <texture diffuse="%(mask)s" colordiffuse="0FFFFFFF">colors/white.png</texture>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <texture colordiffuse="33FFFFFF">%(rim)s</texture>
%(p)s    </control>
%(p)s</control>''' % {'p': pad, 'w': width, 'h': height, 'mask': mask, 'rim': rim, 'condition': condition}


def watched_disc(x, y, visible, indent=24):
    """Silo's watched mark: a black tick on an off-white disc, inside the poster's corner."""
    pad = ' ' * indent
    return '''
%(p)s<control type="group">
%(p)s    <left>%(x)d</left><top>%(y)d</top>
%(p)s    <visible>%(visible)s</visible>
%(p)s    <control type="image">
%(p)s        <width>40</width><height>40</height>
%(p)s        <texture colordiffuse="F2EDEDED">silo/avatar_mask.png</texture>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <left>9</left><top>9</top><width>22</width><height>22</height>
%(p)s        <texture colordiffuse="FF000000">OverlayWatched.png</texture>
%(p)s    </control>
%(p)s</control>''' % {'p': pad, 'x': x, 'y': y, 'visible': visible}


# A show you've started and not finished: its episodes left, from Home's
# cards (KodiConnectForSilo's home.episodes_left) or Kodi's own counts (the
# library's lists and the add-on's, which carry them). A show not started
# has none, as Silo's apps: the count would be on every new show.
EPISODES_LEFT = (
    ('ListItem.Property(home.episodes_left)', '!String.IsEmpty(ListItem.Property(home.episodes_left))'),
    ('ListItem.Property(UnWatchedEpisodes)',
     'String.IsEmpty(ListItem.Property(home.episodes_left)) + Integer.IsGreater(ListItem.Property(WatchedEpisodes),0)'
     ' + Integer.IsGreater(ListItem.Property(UnWatchedEpisodes),0)'))


def episodes_left(right, y, indent=24):
    """Silo's watch-status corner on a started show: the episodes left in a
    dark disc where a watched title has its tick, a pill when the number is
    wider. right: the disc's right edge. One group per source, holding a
    group per width: Kodi checks a hidden group's controls not at all, so a
    card with no count costs two checks a frame, not eight."""
    pad = ' ' * indent
    groups = ''
    for count, shown in EPISODES_LEFT:
        groups += '\n%(p)s<control type="group">\n%(p)s    <visible>%(shown)s</visible>' % {'p': pad, 'shown': shown}
        for width, digits in ((40, 'Integer.IsLess(%s,10)'),
                              (50, 'Integer.IsGreater(%s,9) + Integer.IsLess(%s,100)'),
                              (62, 'Integer.IsGreater(%s,99) + Integer.IsLess(%s,1000)'),
                              (74, 'Integer.IsGreater(%s,999)')):
            groups += '''
%(p)s<control type="group">
%(p)s    <left>%(x)d</left><top>%(y)d</top>
%(p)s    <visible>%(visible)s</visible>
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>40</height>
%(p)s        <texture border="20,0,20,0">silo/count_disc.png</texture>
%(p)s    </control>
%(p)s    <control type="label">
%(p)s        <width>%(w)d</width><height>40</height>
%(p)s        <align>center</align><aligny>center</aligny>
%(p)s        <font>silo_badge</font>
%(p)s        <textcolor>%(text)s</textcolor>
%(p)s        <label>$INFO[%(count)s]</label>
%(p)s    </control>
%(p)s</control>''' % {'p': pad + '    ', 'x': right - width, 'y': y, 'w': width, 'text': TEXT, 'count': count,
                       'visible': digits.replace('%s', count)}
        groups += '\n%s</control>' % pad
    return groups


def watched_veil(width, height, mask, visible, focus='', indent=24):
    """A watched title's card, dimmed so what's left to watch stands out; it
    lifts while the card has focus (focus: that condition)."""
    pad = ' ' * indent
    return '''
%(p)s<control type="image">
%(p)s    <left>6</left><top>6</top>
%(p)s    <width>%(w)d</width><height>%(h)d</height>
%(p)s    <texture diffuse="%(mask)s" colordiffuse="99000000">colors/white.png</texture>
%(p)s    <visible>%(v)s</visible>
%(p)s    <animation effect="fade" time="160">VisibleChange</animation>
%(p)s</control>''' % {'p': pad, 'w': width, 'h': height, 'mask': mask,
                       'v': '[%s]' % visible + (' + !%s' % focus if focus else '')}


def watched_mark(width, height, mask, visible, focus='', indent=24, left=False):
    """Every card's watched look, as Home's: the card dimmed (watched_veil)
    under Silo's tick disc in its top right corner. left: a show card, which
    has its episodes left there while started."""
    return (watched_veil(width, height, mask, visible, focus, indent) + watched_disc(width - 44, 16, visible, indent)
            + (episodes_left(width - 4, 16, indent) if left else ''))


def empty_message(x, y, width, heading, hint, visible, indent=8, align='left'):
    """What a list with nothing in it says: what's empty (silo_meta, white),
    then what to do about it or why (silo_detail, HINT_DIM), as Favourites'.
    One look on every page. hint may be '' (the heading alone)."""
    pad = ' ' * indent
    out = ('\n%(p)s<control type="group">\n'
           '%(p)s    <left>%(x)d</left><top>%(y)d</top>\n'
           '%(p)s    <visible>%(visible)s</visible>\n'
           # A list that has only just been asked for says nothing yet: without the wait it flashed as a page opened.
           '%(p)s    <animation effect="fade" start="0" end="100" delay="400" time="200">WindowOpen</animation>\n'
           '%(p)s    <animation effect="fade" start="0" end="100" delay="400" time="200">Visible</animation>\n'
           '%(p)s    <control type="label">\n'
           '%(p)s        <width>%(w)d</width><height>44</height>\n'
           '%(p)s        <align>%(align)s</align>\n'
           '%(p)s        <font>silo_meta</font>\n'
           '%(p)s        <textcolor>%(text)s</textcolor>\n'
           '%(p)s        <label>%(heading)s</label>\n'
           '%(p)s    </control>\n') % {'p': pad, 'x': x, 'y': y, 'visible': visible, 'w': width, 'align': align,
                                        'text': TEXT, 'heading': heading}
    if hint:
        out += ('%(p)s    <control type="label">\n'
                '%(p)s        <top>50</top><width>%(w)d</width><height>40</height>\n'
                '%(p)s        <align>%(align)s</align>\n'
                '%(p)s        <font>silo_detail</font>\n'
                '%(p)s        <textcolor>%(hint_dim)s</textcolor>\n'
                '%(p)s        <label>%(hint)s</label>\n'
                '%(p)s    </control>\n') % {'p': pad, 'w': width, 'align': align, 'hint_dim': HINT_DIM, 'hint': hint}
    return out + '%s</control>' % pad


# Why the list last asked of KodiConnectForSilo came back empty (Silo didn't answer, say); empty when it answered.
LIST_PROBLEM = 'Window(Home).Property(silokodi.list.problem)'


def empty_or_problem(x, y, width, heading, hint, visible, indent=8):
    """empty_message for a list from KodiConnectForSilo: with no answer, what's wrong instead."""
    return (empty_message(x, y, width, heading, hint, '[%s] + String.IsEmpty(%s)' % (visible, LIST_PROBLEM), indent)
            + empty_message(x, y, width, "This list couldn't be loaded", '$INFO[%s]' % LIST_PROBLEM,
                            '[%s] + !String.IsEmpty(%s)' % (visible, LIST_PROBLEM), indent))


def count_values(number, thing, condition='', things=None):
    """A variable's values for a count (an info label): '1 title', '12 titles'."""
    one = ' + '.join(c for c in (condition, 'Integer.IsEqual(%s,1)' % number) if c)
    return ('        <value condition="%s">1 %s</value>\n        <value%s>$INFO[%s,, %s]</value>\n'
            % (one, thing, ' condition="%s"' % condition if condition else '', number, things or thing + 's'))


def count_variable(name, number, thing):
    return '    <variable name="%s">\n%s    </variable>\n' % (name, count_values(number, thing))


def held(indent=12, also=''):
    """For a big picture of the focused title: Netflix and Apple TV hold it
    while you fly along a row. Hidden while the list in focus scrolls (a held
    key, or presses one after another), so Kodi loads none of the backdrops
    passed; it fades back in on the title stopped at. A single press changes
    it straight away. also: its other condition, first."""
    pad = ' ' * indent
    return ('%(p)s<visible>%(also)s!Container.Scrolling</visible>\n'
            '%(p)s<animation effect="fade" start="100" end="0" time="160">Hidden</animation>\n'
            '%(p)s<animation effect="fade" start="0" end="100" time="320">Visible</animation>\n') % {
                'p': pad, 'also': also + ' + ' if also else ''}


def drift(indent, place, row=''):
    """Apple TV's slow drift on a big picture: a gentle zoom from the top right,
    in on one title and out on the next, then still (off with Look > Background
    drift). It used to go back and forth for good, and Kodi drew the whole
    screen again for every frame of it: two thirds of what Home asked of a TV
    box's processor. place: an info with the title's number in its list (one
    without a number reads as even); row: one with its row's, where there are
    several. In while both are even or both odd: a step along the row turns it,
    one to another row does when that row's place is of the same kind."""
    even, odd = 'Integer.IsEven(%s)', 'Integer.IsOdd(%s)'
    way = '[[%s + %s] | [%s + %s]]' % (even % place, even % row, odd % place, odd % row) if row else even % place
    return ('%(p)s<animation effect="zoom" start="100" end="106" time="18000" center="1920,0" tween="sine" easing="inout"\n'
            '%(p)s           condition="!Skin.HasSetting(SkylineNoDrift) + %(way)s">Conditional</animation>\n') % {
                'p': ' ' * indent, 'way': way}


def spinner(visible, cx=960, cy=540, caption='', indent=8, size=64):
    """A list still loading: Skyline's arc turning, centred on (cx, cy), with
    an optional line under it (silo_detail, HINT_DIM). One look on every page."""
    pad = ' ' * indent
    out = ('\n%(p)s<control type="group">\n'
           '%(p)s    <visible>%(visible)s</visible>\n'
           '%(p)s    <control type="image">\n'
           '%(p)s        <left>%(x)d</left><top>%(y)d</top><width>%(s)d</width><height>%(s)d</height>\n'
           '%(p)s        <texture colordiffuse="%(hint)s">silo/spinner_arc.png</texture>\n'
           '%(p)s        <animation effect="rotate" start="0" end="-360" center="auto" time="900" loop="true" '
           'condition="true">Conditional</animation>\n'
           '%(p)s    </control>\n') % {'p': pad, 'visible': visible, 'x': cx - size // 2, 'y': cy - size // 2,
                                        's': size, 'hint': HINT_DIM}
    if caption:
        out += ('%(p)s    <control type="label">\n'
                '%(p)s        <left>%(x)d</left><top>%(y)d</top><width>1200</width><height>40</height>\n'
                '%(p)s        <align>center</align>\n'
                '%(p)s        <font>silo_detail</font>\n'
                '%(p)s        <textcolor>%(hint)s</textcolor>\n'
                '%(p)s        <label>%(caption)s</label>\n'
                '%(p)s    </control>\n') % {'p': pad, 'x': cx - 600, 'y': cy + size // 2 + 20, 'hint': HINT_DIM,
                                             'caption': caption}
    return out + '%s</control>' % pad


def outlined_badge(label, visible, height=36, font='silo_badge', indent=' ' * 16, step='    ', note=None):
    """Silo's Apple TV badge (4K, DOLBY VISION, an age rating): white text in a
    thin outline, as wide as its text. indent: the control's; step: one level
    more (tabs in the hand-written windows); note: a comment above its textures."""
    return """
%(p)s<control type="button">
%(p)s%(s)s<width>auto</width><height>%(h)d</height>
%(p)s%(s)s<label>%(label)s</label>
%(p)s%(s)s<font>%(font)s</font>
%(p)s%(s)s<textoffsetx>12</textoffsetx>
%(p)s%(s)s<aligny>center</aligny>
%(p)s%(s)s<enable>false</enable>
%(p)s%(s)s<disabledcolor>%(text)s</disabledcolor>%(note)s
%(p)s%(s)s<texturenofocus border="8" colordiffuse="%(outline)s">silo/badge_outline.png</texturenofocus>
%(p)s%(s)s<texturefocus border="8" colordiffuse="%(outline)s">silo/badge_outline.png</texturefocus>
%(p)s%(s)s<visible>%(visible)s</visible>
%(p)s</control>""" % {'p': indent, 's': step, 'h': height, 'label': label, 'font': font, 'text': TEXT,
                       'outline': BADGE_OUTLINE, 'visible': visible,
                       'note': '\n%s%s<!-- %s -->' % (indent, step, note) if note else ''}

# The skin setting (off unless chosen) for Dolby Vision's profile beside its
# name: DOLBY VISION 7.6. KodiConnectForSilo (0.22.0+) sends badges without it
# and the profile apart (silo.dv, home.dv, the silodv extra), so the skin
# joins them here, and the setting changes every screen at once.
DV_PROFILE = '!Skin.HasSetting(SkylineHideDVProfile)'  # on unless turned off


def dv_values(badge, dv, plain=None):
    """[(condition, value)] for a badge (an info label): with the profile dv
    after it when the setting is on and the badge is Dolby Vision's; else
    the badge alone, under the condition plain (None: none)."""
    return [('%s + String.IsEqual(%s,DOLBY VISION) + !String.IsEmpty(%s)' % (DV_PROFILE, badge, dv),
             '$INFO[%s] $INFO[%s]' % (badge, dv)),
            (plain, '$INFO[%s]' % badge)]


def dv_variable(name, values):
    out = '    <variable name="%s">\n' % name
    for condition, value in values:
        out += ('        <value condition="%s">%s</value>\n' % (condition, value) if condition
                else '        <value>%s</value>\n' % value)
    return out + '    </variable>\n'


def art_badge_values(item, n):
    """A title's stored badge n (silobadge<n>), with its profile (silodv) when the setting is on."""
    return dv_values('%s.Art(silobadge%d)' % (item, n), '%s.Art(silodv)' % item)


def art_badge_variables(prefix, item):
    """Variables <prefix>1..3: the stored badges of item (art_badge_values)."""
    return ''.join(dv_variable('%s%d' % (prefix, n), art_badge_values(item, n)) for n in (1, 2, 3))


def property_badge_variables(prefix, badge, dv):
    """Variables <prefix>1..3: badges sent as properties, badge % n, with the profile dv."""
    return ''.join(dv_variable('%s%d' % (prefix, n), dv_values(badge % n, dv)) for n in (1, 2, 3))


# Each rating source shown unless turned off (Skin settings > General): by Kodi's rating name.
RATING_SHOWN = {'imdb': '!Skin.HasSetting(SkylineHideImdb)', 'themoviedb': '!Skin.HasSetting(SkylineHideTmdb)',
                'rottentomatoes': '!Skin.HasSetting(SkylineHideRt)'}
# Rotten Tomatoes' critics' mark: (variable, score, art extra, 60% and up, under).
RT_MARKS = (('SiloHeroRtCriticMark', 'rating.rtcritic', 'silortcritic', 'silo/rt_fresh.png', 'silo/rt_rotten.png'),)


def rt_list_marks(item, indent, colour):
    """Rotten Tomatoes' critics' mark with its score for a title in a list (Browse,
    Kodi's own lists), from KodiConnectForSilo's art extras: Kodi's lists load
    only a title's default rating."""
    out = ''
    for _, score, art, fresh, rotten in RT_MARKS:
        value = '%s.Art(%s)' % (item, art)
        for mark, condition in ((fresh, 'Integer.IsGreaterOrEqual(%s,60)' % value),
                                (rotten, '!Integer.IsGreaterOrEqual(%s,60)' % value)):
            out += """
%(i)s<control type="image">
%(i)s    <top>4</top><width>32</width><height>32</height>
%(i)s    <texture>%(mark)s</texture>
%(i)s    <visible>!String.IsEmpty(%(v)s) + %(c)s + %(on)s</visible>
%(i)s</control>""" % {'i': indent, 'mark': mark, 'v': value, 'c': condition, 'on': RATING_SHOWN['rottentomatoes']}
        out += """
%(i)s<control type="label">
%(i)s    <width>auto</width><height>40</height>
%(i)s    <aligny>center</aligny>
%(i)s    <font>silo_meta</font>
%(i)s    <textcolor>%(colour)s</textcolor>
%(i)s    <label> [B]$INFO[%(v)s]%%[/B]   </label>
%(i)s    <visible>!String.IsEmpty(%(v)s) + %(on)s</visible>
%(i)s</control>""" % {'i': indent, 'v': value, 'colour': colour, 'on': RATING_SHOWN['rottentomatoes']}
    return out


def _comment(marker):
    """The marker's comment alone: no indent, no newline."""
    return marker.strip()


def _span(text, start, end, at=0):
    """(from, to, inline) of the first section at or after at, or None.
    from/to take in the whole lines the markers are on when nothing else is on
    them; inline is True when other text shares the start marker's line."""
    start, end = _comment(start), _comment(end)
    s = text.find(start, at)
    if s < 0:
        return None
    e = text.index(end, s + len(start)) + len(end)
    line = text.rfind('\n', 0, s) + 1
    inline = bool(text[line:s].strip())
    a = s if inline else line
    stop = text.find('\n', e)
    stop = len(text) if stop < 0 else stop
    b = stop + 1 if not text[e:stop].strip() and stop < len(text) else e
    return a, b, inline


def _block(block):
    """block as whole lines: no blank lines before it, a newline after it."""
    return block.lstrip('\n').rstrip(' \t\n') + '\n'


def put_section(text, start, end, block, anchor, before=True, last=False, every=False):
    """text with the section between start and end set to block (which holds
    both markers). Where the section is already, it is replaced in place;
    else it goes on its own lines before the line anchor starts (or after the
    line anchor ends, before=False); last uses anchor's last occurrence. every
    does the same for each copy (Font.xml has one per fontset)."""
    block = _block(block)
    out, at, done = '', 0, False
    while True:
        span = _span(text, start, end, at)
        if span is None:
            break
        a, b, inline = span
        out += text[at:a] + ('\n' if inline else '') + block
        at, done = b, True
        if not every:
            break
    if done:
        return out + text[at:]
    positions = []
    index = text.rfind(anchor) if last else text.find(anchor)
    if index < 0:
        raise ValueError('no %r to put %s next to' % (anchor, _comment(start)))
    while index >= 0:
        positions.append(index)
        index = text.find(anchor, index + len(anchor)) if every and not last else -1
    for index in reversed(positions):
        if before:
            line = text.rfind('\n', 0, index) + 1
            if text[line:index].strip():
                text = text[:index] + '\n' + block + text[index:]
            else:
                text = text[:line] + block + text[line:]
        else:
            stop = text.find('\n', index + len(anchor))
            stop = len(text) if stop < 0 else stop + 1
            text = text[:stop] + block + text[stop:]
    return text


def drop_section(text, start, end, every=True):
    """text without the section between start and end (every copy)."""
    while True:
        span = _span(text, start, end)
        if span is None:
            return text
        a, b, inline = span
        text = text[:a] + ('\n' if inline and text[b - 1] == '\n' else '') + text[b:]
        if not every:
            return text


def edit_file(path, change):
    """Rewrites path with change(text), only when that changes it."""
    with open(path, encoding='utf-8') as handle:
        text = handle.read()
    new = change(text)
    if new != text:
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(new)


def write_section(path, start, end, block, anchor, **options):
    """put_section on a file."""
    edit_file(path, lambda text: put_section(text, start, end, block, anchor, **options))


def remove_section(path, start, end):
    """drop_section on a file."""
    if os.path.exists(path):
        edit_file(path, lambda text: drop_section(text, start, end))


# ----- A title's rating marks and title art: Browse (build_library.py) and Kodi's
# library lists (build_browse.py) draw them alike -----

def rating_marks(item, indent):
    """IMDb's and TMDB's marks with their scores, then Rotten Tomatoes', for item
    (ListItem or a container's), as the hero's: each while it has a score and
    isn't turned off. TMDB's comes from KodiConnectForSilo's extras (silotmdb):
    Kodi's lists load only a title's default rating."""
    out = ''
    for rating, mark, width, height, top in (('imdb', 'silo/imdb.png', 60, 28, 6),
                                             ('themoviedb', 'silo/tmdb.png', 165, 30, 5)):
        score = ('%s.Art(silotmdb)' % item) if rating == 'themoviedb' else '%s.Rating(%s)' % (item, rating)
        out += """
%(i)s<control type="image">
%(i)s    <top>%(top)d</top><width>%(w)d</width><height>%(h)d</height>
%(i)s    <texture>%(mark)s</texture>
%(i)s    <visible>!String.IsEmpty(%(score)s) + %(on)s</visible>
%(i)s</control>
%(i)s<control type="label">
%(i)s    <width>auto</width><height>40</height>
%(i)s    <aligny>center</aligny>
%(i)s    <font>silo_meta</font>
%(i)s    <textcolor>%(dim)s</textcolor>
%(i)s    <label> [B]$INFO[%(score)s][/B]   </label>
%(i)s    <visible>!String.IsEmpty(%(score)s) + %(on)s</visible>
%(i)s</control>""" % {'i': indent, 'top': top, 'w': width, 'h': height, 'mark': mark, 'score': score,
                       'on': RATING_SHOWN[rating], 'dim': TEXT_DIM}
    return out + rt_list_marks(item, indent, TEXT_DIM)


def title_name(label, left, foot, width, shown, line=62, font='silo_osd_title', indent=' ' * 12):
    """A title's name where its logo would be, ending at foot. One line high: Kodi has no aligny bottom for a
    label (it draws from the top)."""
    return """
%(i)s<control type="label">
%(i)s    <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
%(i)s    <aligny>center</aligny>
%(i)s    <font>%(font)s</font>
%(i)s    <textcolor>%(text)s</textcolor>
%(i)s    <label>%(label)s</label>
%(i)s    <visible>%(shown)s</visible>
%(i)s</control>""" % {'i': indent, 'x': left, 'y': foot - line, 'w': width, 'h': line, 'font': font, 'text': TEXT,
                       'label': label, 'shown': shown}


def title_art(item, left, top, width, height, hidden=None, indent=' ' * 12, name=None):
    """item's clearlogo (ListItem or a container's), or its name in Silo's title
    font without one; neither while hidden (a box set has its own name). name:
    title_name's width, line and font for it, if not the logo's width."""
    shown = '!%s' % hidden if hidden else ''
    return """
%(i)s<control type="image">
%(i)s    <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
%(i)s    <aspectratio align="left" aligny="bottom">keep</aspectratio>
%(i)s    <texture background="true">$INFO[%(item)s.Art(clearlogo)]</texture>%(image_shown)s
%(i)s</control>""" % {'i': indent, 'x': left, 'y': top, 'w': width, 'h': height, 'item': item,
                       'image_shown': '\n%s    <visible>%s</visible>' % (indent, shown) if shown else ''} \
        + title_name('$INFO[%s.Label]' % item, left, top + height, indent=indent, shown=' + '.join(
            c for c in ('String.IsEmpty(%s.Art(clearlogo))' % item, shown) if c), **(name or {'width': width}))


def opened_by(label):
    """How much wider a pill or round button opens for its name: the name in
    silo_tab (about 16 px a character) and the pill's end. The info page's
    buttons (build_info.py) and the Live TV overlay's pills (build_tv.py)."""
    return 16 * len(label) + 30
