#!/usr/bin/env python3
"""Generate Skyline's TV guide (xml/MyPVRGuide.xml) and programme information
(xml/DialogPVRInfo.xml), the guide as Sky Stream lays one out
in Silo's look:

    python3 tools/build_tv.py

The focused programme at the top (channel, title, Sky's line, plot) over its
picture, which fills the top right; the channel groups as Silo's pills; then
the timeline on the skin's glass: channel names down the left,
programme titles across (finished ones dimmed), the focused one a lighter
band, a white line at the current time. Kodi fills the
groups (control 11) and the grid; the bar's TV tab opens it (Live TV only).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import HINT_DIM, BACKGROUND, ROOT, SAFE_X, TEXT, focus_zoom, remove_section, write_section  # noqa: E402

GROUPS_ID, GRID_ID = 11, 51
RAIL_ID = 52                # the guide's "Restart what's on now" row (KodiConnectForSilo's restart_now)
RAIL_HEAD_Y, RAIL_Y = 400, 446
RAIL_CARD_W, RAIL_CARD_H, RAIL_GAP = 384, 216, 24
RAIL_SHIFT = 222            # how far the grid sits lower while the row has focus (Sky's)
ON_RAIL = 'Control.HasFocus(%d)' % RAIL_ID
# The row's layout (the grid lower) unless the grid has focus: so while the row
# loads as the guide opens, nothing jumps to full screen and back.
# Sky OS 2.0's Day Picker: a row of days above the timeline (buttons, not a
# list, so ListItem stays the grid's programme for the details above).
GUIDE_DAYS_ID = 60           # the grouplist; its buttons 61 to 64
DAY_TODAY = 63
DAYS_W, DAYS_GAP = 190, 14
# Days back only while catch-up works (the restart row has cards): past
# programmes can't be watched without it. Ahead only tomorrow: the playlist
# server takes Sky's schedule for today and tomorrow (dmb iptv-playlist).
CATCHUP_UP = 'Integer.IsGreater(Container(%d).NumItems,0)' % RAIL_ID
WEEKDAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')
DAYS = ((61, -2, None, CATCHUP_UP), (62, -1, 'Yesterday', CATCHUP_UP), (DAY_TODAY, 0, 'Today', ''),
        (64, 1, 'Tomorrow', ''))
ON_DAYS = 'ControlGroup(%d).HasFocus()' % GUIDE_DAYS_ID
OFF_GRID = '![Control.HasFocus(%d) | %s]' % (GRID_ID, ON_DAYS)
PILLS_Y = 408               # under the programme's details (Sky Stream's top half)
GRID_Y = PILLS_Y + 74      # 482: the ruler and 8 rows of 69 end at the screen's foot
CHANNEL_W = 400             # Sky OS 2.0's: the channel's logo (its name without one); no number (no number keys)
GUIDE_LOGO_W, GUIDE_LOGO_H = 160, 44
# What's playing, bottom right (Sky OS 2.0's). A 4K channel shows stretched here on
# the Ugoos: its scaler can only shrink 4K to a quarter of its height (960x540 is right).
GUIDE_VIDEO_W, GUIDE_VIDEO_H = 352, 198
ROW_H = 69                  # 8 channels on screen
GRID_ROWS = 8
BAND = '1A485A78'           # the glass: Live TV's frost, as the mini guide's panel (70 per cent), on the page's own
                            # dark (GUIDE_BASE), so the rows keep one colour (was the theme's veil over the picture until 2026-11-27)
CHANNEL_BAND = BAND         # the channels' glass: the programmes' own
TILE = '1AFFFFFF'           # Sky's: each channel and programme a faint tile of its own, apart from the next
GUIDE_PAGE = 'FF2A3445'     # the guide's one colour (deep navy: Live TV's frost over the dark), the picture fading into it
DIVIDER = '26FFFFFF'        # Sky Stream's guide (2026-11-27): no tiles, a faint line between programmes and rows
PANEL_X = SAFE_X - 16       # the glass starts just left of the channel names (the focus outline's edge)
RULER_H = 46
PREVIEW_W, PREVIEW_H = 496, 279
BLOCK_W = 60                # a 5-minute block
# Sky's blue (its highlight, brightened to read on the dark glass): the
# playing channel, the programme on now, today (TiviMate's places, in its
# yellow before).
ACCENT = 'FF3A9DFF'
# Progress bars white, as the player's (DialogSeekBar's SkylineFocus).
PROGRESS = 'FFEDEDED'
PLAYING = 'ListItem.IsPlaying'
# Kodi's Live TV banner hidden: Back hid it (silo.live.hidden, the channel it
# hid), or it's the one Kodi shows as a channel starts (KodiConnectForSilo's
# live.switched; Skyline's timers end it as the viewer browses, or once Kodi's
# own has gone). Kodi's banner can't be closed early, only timed.
LIVE_HIDDEN = '[String.IsEqual(Window(Home).Property(silo.live.hidden),VideoPlayer.ChannelName) | !String.IsEmpty(Window(Home).Property(silokodi.live.switched))]'

PILL_BG = 'E6262A33'          # the group pills' dark fill
ENDED = 'Integer.IsEqual(ListItem.Progress,100)'  # a programme that has finished
# A BBC channel's programme can be played from BBC iPlayer instead (KodiConnectForSilo's iplayer.py,
# played by iPlayer WWW): finished, no catch-up, on one of the BBC's channels.
IPLAYER_CHANNELS = ('BBC One', 'BBC Two', 'BBC News', 'BBC Three', 'BBC Four')
ON_IPLAYER = ('[System.AddonIsEnabled(plugin.video.iplayerwww) + [%s]]'
              % ' | '.join('String.IsEqual(ListItem.ChannelName,%s)' % c for c in IPLAYER_CHANNELS))
NO_CATCHUP = ENDED + ' + !ListItem.IsPlayable + !' + ON_IPLAYER  # finished, and nothing to watch it back from
IPLAYER_ONLY = ENDED + ' + !ListItem.IsPlayable + ' + ON_IPLAYER  # finished, no catch-up, but on iPlayer
# More than a minute behind live: catch-up, or live TV paused or rewound (PVR.TimeShiftOffset is m:ss under an hour).
BEHIND_LIVE = '[!String.IsEmpty(PVR.TimeShiftOffset) + !String.StartsWith(PVR.TimeShiftOffset,00:)]'


def playing_mark(left, top, size=24, colour=ACCENT, also='true'):
    """TiviMate's ▶ by the playing channel (also: when else it shows)."""
    return '''
                        <control type="label">
                            <left>%(x)d</left><top>%(y)d</top><width>%(s)d</width><height>%(s)d</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_detail</font>
                            <textcolor>%(colour)s</textcolor>
                            <!-- Kodi marks the playing channel selected: the same colour then. -->
                            <selectedcolor>%(colour)s</selectedcolor>
                            <label>▶</label>
                            <visible>%(playing)s + %(also)s</visible>
                        </control>''' % {'x': left, 'y': top, 's': size, 'colour': colour, 'playing': PLAYING, 'also': also}


def channel(focused):
    """A channel down the left, as Sky OS 2.0's: its logo (its name without
    one) on a tile of its own, no number (the remote has no number keys);
    the playing channel's
    tile tinted blue, its name and TiviMate's ▶ white; the focused row's
    tile lighter, as its programme's,
    while the timeline has focus."""
    colour = TEXT if focused else 'C7EDEDED'
    # Sky Stream's guide (2026-11-27): no tile, a faint line along the row's foot.
    tile = '''
                    <control type="image">
                        <left>%d</left><top>%d</top><width>%d</width><height>1</height>
                        <texture colordiffuse="%s">colors/white.png</texture>
                    </control>''' % (SAFE_X - 16, ROW_H - 1, CHANNEL_W - SAFE_X + 16, DIVIDER)
    # The channel's logo (Kodi's channel icon), as Sky OS 2.0's guide; a channel
    # without one (Kodi's default icon) shows its name instead.
    no_logo = '[String.IsEmpty(ListItem.Icon) | String.Contains(ListItem.Icon,DefaultTV)]'
    mark_x = CHANNEL_W - 12 - 44
    return tile + '''
                    <control type="image">
                        <left>%(x)d</left><top>%(ly)d</top><width>%(lw)d</width><height>%(lh)d</height>
                        <aspectratio align="left">keep</aspectratio>
                        <texture background="true">$INFO[ListItem.Icon]</texture>
                        <visible>!%(no_logo)s</visible>
                    </control>''' % {'x': SAFE_X, 'ly': (ROW_H - GUIDE_LOGO_H) // 2, 'lw': GUIDE_LOGO_W, 'lh': GUIDE_LOGO_H,
                        'no_logo': no_logo} + ''.join('''
                    <control type="label">
                        <left>%(x)d</left><top>0</top><width>%(w)d</width><height>%(h)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(c)s</textcolor>
                        <selectedcolor>%(c)s</selectedcolor>
                        <label>$INFO[ListItem.Label]</label>
                        <visible>%(no_logo)s + %(when)s</visible>
                    </control>''' % {'x': SAFE_X, 'w': mark_x - 8 - SAFE_X, 'h': ROW_H, 'c': c, 'no_logo': no_logo, 'when': when}
                    for c, when in (('FFFFFFFF', PLAYING), (colour, '!' + PLAYING))) + \
        playing_mark(mark_x, (ROW_H - 28) // 2, 28, 'FFFFFFFF')


def programme(focused):
    """A programme, as Sky Stream's: its title on a faint tile of its own,
    a gap from the next (Kodi widens the image with id 2 and the label with
    id 1 by the programme's length less the layout's, so its 3 px either
    side stay); focused (the timeline having focus), a lighter tile. The
    colours come from variables."""
    return '''
                    <control type="image" id="2">
                        <left>0</left><top>0</top><width>%(cw)d</width><height>%(ch)d</height>
                        <texture border="17" colordiffuse="%(fill)s">%(texture)s</texture>
                    </control>
                    <control type="label" id="1">
                        <left>18</left><top>6</top><width>%(lw)d</width><height>%(h)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <label>%(label)s</label>
                    </control>''' % {'lw': BLOCK_W - 30, 'h': ROW_H - 12,
                                      'cw': BLOCK_W, 'ch': ROW_H,
                                      # Sky's: no tile, a thin line at its left and foot; the selected
                                      # one the banner's raised glass (Kodi widens only this image).
                                      'texture': '$VAR[SiloGuideCellTexture]' if focused else 'silo/guide_divider.png',
                                      'fill': '$VAR[SiloGuideCell]' if focused else DIVIDER,
                                      'label': '$VAR[SiloGuideTitle]' if focused else '$VAR[SiloGuideTitleRest]'}


def variables():
    """The focused programme's block and title: white with dark text while
    the grid has focus, as the others otherwise."""
    lit = 'Control.HasFocus(%d)' % GRID_ID
    return ('    <!-- Silo Skyline TV guide (tools/build_tv.py) -->\n'
            '    <variable name="SiloGuideCell">\n'
            '        <value condition="%(lit)s">FFFFFFFF</value>\n'
            '        <value>%(divider)s</value>\n'
            '    </variable>\n'
            '    <variable name="SiloGuideCellTexture">\n'
            '        <value condition="%(lit)s">silo/guide_glass_selected.png</value>\n'
            '        <value>silo/guide_divider.png</value>\n'
            '    </variable>\n'
            # A channel with no guide data: "No information", as TiviMate. What has
            # finished is dimmed, as Sky's.
            '    <variable name="SiloGuideTitle">\n'
            '        <value condition="%(lit)s + String.IsEmpty(ListItem.Label)">[COLOR B3FFFFFF]No information[/COLOR]</value>\n'
            '        <value condition="%(lit)s">[COLOR FFFFFFFF]$INFO[ListItem.Label][/COLOR]</value>\n'
            '        <value condition="String.IsEmpty(ListItem.Label)">[COLOR 80EDEDED]No information[/COLOR]</value>\n'
            # Finished with no catch-up to watch it back (Kodi: not playable): greyed out.
            '        <value condition="%(no_catchup)s">[COLOR 59EDEDED]$INFO[ListItem.Label][/COLOR]</value>\n'
            '        <value>[COLOR E6EDEDED]$INFO[ListItem.Label][/COLOR]</value>\n'
            '    </variable>\n'
            '    <variable name="SiloGuideTitleRest">\n'
            '        <value condition="String.IsEmpty(ListItem.Label)">[COLOR 80EDEDED]No information[/COLOR]</value>\n'
            # Finished with no catch-up to watch it back (Kodi: not playable): greyed out.
            '        <value condition="%(no_catchup)s">[COLOR 59EDEDED]$INFO[ListItem.Label][/COLOR]</value>\n'
            '        <value>[COLOR E6EDEDED]$INFO[ListItem.Label][/COLOR]</value>\n'
            '    </variable>\n'
            # The picture and plot of what has focus: a restart card's, else the programme's.
            '    <variable name="SiloGuidePicture">\n'
            '        <value condition="%(on_rail)s">$INFO[Container(%(rail)d).ListItem.Art(thumb)]</value>\n'
            '        <value>$INFO[ListItem.EpgEventIcon]</value>\n'
            '    </variable>\n'
            '    <variable name="SiloGuidePlot">\n'
            '        <value condition="%(on_rail)s">$INFO[Container(%(rail)d).ListItem.Property(silo.plot)]</value>\n'
            '        <value>$INFO[ListItem.Plot]</value>\n'
            '    </variable>\n'
            # Sky's length: "30m", "2h", "1h 30m".
            '    <variable name="SiloGuideLength">\n'
            '        <value condition="String.IsEmpty(ListItem.Duration)"></value>\n'
            '        <value condition="Integer.IsGreater(ListItem.Duration(h),0) + Integer.IsGreater(ListItem.Duration(m),0)">$INFO[ListItem.Duration(h)]h $INFO[ListItem.Duration(m)]m</value>\n'
            '        <value condition="Integer.IsGreater(ListItem.Duration(h),0)">$INFO[ListItem.Duration(h)]h</value>\n'
            '        <value>$INFO[ListItem.Duration(m)]m</value>\n'
            '    </variable>\n'
            # Sky's "Started at 1.00pm": when the focused programme starts or started.
            '    <variable name="SiloGuideWhen">\n'
            '        <value condition="%(ended)s">Was on at $INFO[ListItem.StartTime]</value>\n'
            '        <value condition="Integer.IsGreater(ListItem.Progress,0)">Started at $INFO[ListItem.StartTime]</value>\n'
            '        <value condition="!String.IsEmpty(ListItem.StartTime)">Starts at $INFO[ListItem.StartTime]</value>\n'
            '    </variable>\n'
            ) % {'lit': lit, 'divider': DIVIDER, 'no_catchup': NO_CATCHUP, 'ended': ENDED, 'on_rail': ON_RAIL, 'rail': RAIL_ID} + day_variables() + stream_variables() + banner_variables() + '    <!-- end Silo Skyline TV guide -->\n'


def day_variables():
    """The Day Picker's day before yesterday: its weekday, from today's."""
    out = ''
    for name, shift in (('SiloGuideDayBack2', -2),):
        out += '    <variable name="%s">\n' % name
        for n, today in enumerate(WEEKDAYS):
            out += '        <value condition="String.IsEqual(System.Date(dddd),%s)">%s</value>\n' % (
                today, WEEKDAYS[(n + shift) % 7][:3])
        out += '    </variable>\n'
    return out


def day_buttons():
    """The Day Picker's buttons: OK goes to now, then that many days on (Kodi's
    EpgGridControl moves the grid from its selected time), and back to the grid."""
    out = ''
    for control_id, days, label, visible in DAYS:
        label = label or '$VAR[SiloGuideDayBack2]'
        move = ('\n                <onclick>PVR.EpgGridControl(%+d)</onclick>' % (24 * days)) if days else ''
        out += """
            <control type="button" id="%(id)d">
                <width>%(w)d</width><height>52</height>
                <label>%(label)s</label>
                <font>silo_detail</font>
                <align>center</align><aligny>center</aligny>
                <textcolor>%(text)s</textcolor>
                <focusedcolor>FF000000</focusedcolor>
                <texturefocus border="26" colordiffuse="%(text)s">silo/pill_26.png</texturefocus>
                <texturenofocus border="26" colordiffuse="%(pill_bg)s">silo/pill_26.png</texturenofocus>
                <onup>noop</onup>
                <ondown>SetFocus(%(grid)d)</ondown>
                <onclick>PVR.EpgGridControl(currentprogramme)</onclick>%(move)s
                <onclick>SetFocus(%(grid)d)</onclick>%(visible)s
            </control>""" % {'id': control_id, 'w': DAYS_W, 'label': label, 'text': TEXT, 'pill_bg': PILL_BG,
                             'grid': GRID_ID, 'move': move,
                             'visible': ('\n                <visible>%s</visible>' % visible) if visible else ''}
    return out


def add_variables():
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), '<!-- Silo Skyline TV guide (tools/build_tv.py) -->',
                  '<!-- end Silo Skyline TV guide -->', variables(), '</includes>')


def group_pill(focused, width=290):
    """A channel group: Silo's pill, the chosen group outlined, the focused
    one white. Dark, not see-through: they sit on the programme's picture.
    The pills share the full width between them (pill_layouts): width is a
    pill's slot, 12 px of it the gap."""
    chosen = 'ListItem.IsSelected'
    if focused:
        return '''
                    <control type="image">
                        <width>%(pw)d</width><height>52</height>
                        <texture border="26" colordiffuse="%(text)s">silo/pill_26.png</texture>
                        <visible>Control.HasFocus(%(id)d)</visible>
                    </control>
                    <control type="label">
                        <left>16</left><width>%(lw)d</width><height>52</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>FF000000</textcolor>
                        <selectedcolor>FF000000</selectedcolor>
                        <label>$INFO[ListItem.Label]</label>
                        <visible>Control.HasFocus(%(id)d)</visible>
                    </control>
                    <control type="image">
                        <width>%(pw)d</width><height>52</height>
                        <texture border="26" colordiffuse="%(pill_bg)s">silo/pill_26.png</texture>
                        <visible>!Control.HasFocus(%(id)d)</visible>
                    </control>                    <control type="image">
                        <width>%(pw)d</width><height>52</height>
                        <texture border="28" colordiffuse="D9FFFFFF">silo/season_ring.png</texture>
                        <visible>!Control.HasFocus(%(id)d)</visible>
                    </control>
                    <control type="label">
                        <left>16</left><width>%(lw)d</width><height>52</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>%(text)s</textcolor>
                        <selectedcolor>%(text)s</selectedcolor>
                        <label>$INFO[ListItem.Label]</label>
                        <visible>!Control.HasFocus(%(id)d)</visible>
                    </control>''' % {'text': TEXT, 'id': GROUPS_ID, 'pill_bg': PILL_BG, 'pw': width - 12, 'lw': width - 44}
    return '''
                    <control type="image">
                        <width>%(pw)d</width><height>52</height>
                        <texture border="26" colordiffuse="%(pill_bg)s">silo/pill_26.png</texture>
                    </control>
                    <control type="image">
                        <width>%(pw)d</width><height>52</height>
                        <texture border="28" colordiffuse="D9FFFFFF">silo/season_ring.png</texture>
                        <visible>%(chosen)s</visible>
                    </control>
                    <control type="label">
                        <left>16</left><width>%(lw)d</width><height>52</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>%(dim)s</textcolor>
                        <selectedcolor>%(dim)s</selectedcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>''' % {'chosen': chosen, 'dim': HINT_DIM, 'pill_bg': PILL_BG, 'pw': width - 12, 'lw': width - 44}


def pill_layouts():
    """The groups' layouts: as many pills as there are groups share the
    guide's width (Kodi picks a list's layout by its condition), up to
    eight; more scroll at 290 px."""
    full = 1920 - 2 * SAFE_X + 12  # the last pill's gap runs past the edge
    out = ''
    for count in range(2, 9):
        condition = 'Integer.IsEqual(Container(%d).NumItems,%d)' % (GROUPS_ID, count)
        width = full // count
        out += ('''
            <itemlayout width="%(w)d" height="52" condition="%(c)s">%(pill)s
            </itemlayout>
            <focusedlayout width="%(w)d" height="52" condition="%(c)s">%(focused)s
            </focusedlayout>''' % {'w': width, 'c': condition, 'pill': group_pill(False, width),
                                     'focused': group_pill(True, width)})
    return out + '''
            <itemlayout width="290" height="52">%s
            </itemlayout>
            <focusedlayout width="290" height="52">%s
            </focusedlayout>''' % (group_pill(False), group_pill(True))


RAIL_CARDS = 24  # KodiConnectForSilo's plugin.RESTART_CARDS


def rail_items():
    """The restart row's cards: one static item each, from silokodi.restart.N.*,
    shown while it has a title; OK plays it from its start."""
    out = ''
    for n in range(1, RAIL_CARDS + 1):
        p = 'Window(Home).Property(silokodi.restart.%d.%%s)' % n
        out += '''
                <item>
                    <label>$INFO[%(title)s]</label>
                    <thumb>$INFO[%(thumb)s]</thumb>
                    <property name="silo.logo">$INFO[%(logo)s]</property>
                    <property name="silo.started">$INFO[%(started)s]</property>
                    <property name="silo.plot">$INFO[%(plot)s]</property>
                    <property name="silo.minutes">$INFO[%(minutes)s]</property>
                    <property name="silo.length">$INFO[%(length)s]</property>
                    <property name="silo.quality">$INFO[%(quality)s]</property>
                    <property name="silo.live">$INFO[%(live)s]</property>
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=play_catchup&amp;channel=$INFO[%(channelid)s]&amp;start=$INFO[%(start)s])</onclick>
                    <visible>!String.IsEmpty(%(title)s)</visible>
                </item>''' % {k: p % k for k in ('title', 'thumb', 'logo', 'started', 'plot', 'minutes', 'length',
                                                  'quality', 'live', 'channelid', 'start')}
    return out


def rail_card(focused):
    """A restart card, as Sky Stream's: the programme's picture, the channel's
    logo on a dark tag at its top left, its title and "Started at 19:00" over
    a shade along its foot; focused, larger, as the skin's other cards."""
    zoom = focus_zoom('Control.HasFocus(%d)' % RAIL_ID, indent=20) if focused else ''
    return '''
                <control type="group">
                    <left>12</left><top>12</top>%(zoom)s
                    <!-- The backing and the shades are the picture's own size and mask,
                         so their corners are its corners (no dark corner past it). -->
                    <control type="image">
                        <width>%(w)d</width><height>%(h)d</height>
                        <texture diffuse="silo/card_landscape_mask.png" colordiffuse="FF1A1D24">colors/white.png</texture>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(h)d</height>
                        <aspectratio>scale</aspectratio>
                        <texture background="true" diffuse="silo/card_landscape_mask.png">$INFO[ListItem.Art(thumb)]</texture>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(h)d</height>
                        <texture diffuse="silo/card_landscape_mask.png">silo/card_scrim.png</texture>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(h)d</height>
                        <texture diffuse="silo/card_landscape_mask.png">silo/card_scrim.png</texture>
                    </control>
                    <control type="image">
                        <left>18</left><top>16</top><width>112</width><height>36</height>
                        <aspectratio>keep</aspectratio>
                        <texture background="true">$INFO[ListItem.Property(silo.logo)]</texture>
                    </control>
                    <control type="label">
                        <left>16</left><top>%(title_y)d</top><width>%(tw)d</width><height>40</height>
                        <aligny>center</aligny>
                        <font>silo_card_title</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                    <control type="label">
                        <left>16</left><top>%(sub_y)d</top><width>%(tw)d</width><height>32</height>
                        <aligny>center</aligny>
                        <font>silo_card_sub</font>
                        <textcolor>D9EDEDED</textcolor>
                        <label>$INFO[ListItem.Property(silo.started)]</label>
                    </control>
                </control>''' % {'zoom': zoom, 'w': RAIL_CARD_W, 'h': RAIL_CARD_H,                                          'title_y': RAIL_CARD_H - 82, 'sub_y': RAIL_CARD_H - 44, 'tw': RAIL_CARD_W - 32,
                                         'text': TEXT}


def build():
    # Whole rows: Kodi's page is the rows that fit in full, and it loads the
    # logo of a row past the page only once scrolled to. 1080 - GRID_Y held
    # 7 rows and most of an 8th, which showed its programmes but no logo.
    grid_h = RULER_H + GRID_ROWS * ROW_H
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. -->
<window>
    <!-- Opens on the restart row, as Sky's (timer silo_guide_rail: the grid if it has no cards). -->
    <defaultcontrol always="true">%(rail)d</defaultcontrol>
    <views>%(grid)d</views>
    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
        </control>

        <!-- Sky Stream's guide: the focused programme's picture across the top
             right, faded into the page as the Home hero's art (Sky's, from the
             playlist's guide: ListItem.EpgEventIcon). No live video: the channel
             plays on in sound only while the guide is open, as Sky's. -->
        <!-- Full screen (guide_mask): faded to the left in the top half for the
             details, edge to edge behind the rows, so it shows through both
             sides of the glass. -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <aspectratio>scale</aspectratio>
            <fadetime>200</fadetime>
            <texture background="true" diffuse="silo/guide_mask.png">$VAR[SiloGuidePicture]</texture>
        </control>
        <!-- The day and times sit on the page itself: the picture fades out
             (guide_mask) from under the details to the rows' top, so no band
             of their own (a flat one read as a grey bar, 2026-11-27). -->

        <!-- Sky's glass under the rows (the day and times above stay on the
             picture): the programmes on see-through navy, the channels on the
             same a little less see-through, from just left of their names (a
             rounded corner there); a sheen and a fine light edge along the top.
             Kodi can't blur what's behind, so the glass is this. -->
        <!-- The page's own dark under the glass: the picture stops at the rows. -->
        <control type="image">
            <left>%(panel_x)d</left><top>%(band_y)d</top><width>%(panel_w)d</width><height>%(band_h)d</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
        </control>
        <control type="image">
            <left>%(panel_x)d</left><top>%(band_y)d</top><width>%(cw_panel)d</width><height>%(band_h)d</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <!-- Square: a rounded corner let the picture show through as coloured triangles. -->
            <texture colordiffuse="%(channel_band)s">colors/white.png</texture>
        </control>
        <control type="image">
            <left>%(cw)d</left><top>%(band_y)d</top><width>%(pw_band)d</width><height>%(band_h)d</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <texture colordiffuse="%(band)s">colors/white.png</texture>
        </control>
        <!-- The banner's raised edge along the top: a soft glow down from it, a
             dark hairline above a bright rim. -->
        <control type="image">
            <left>%(panel_x)d</left><top>%(band_y)d</top><width>%(panel_w)d</width><height>40</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <texture flipy="true" colordiffuse="1AFFFFFF">silo/scrim_bottom_white.png</texture>
        </control>
        <control type="image">
            <left>%(edge_x)d</left><top>%(hair_band_y)d</top><width>%(edge_w)d</width><height>2</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <texture colordiffuse="8C000000">colors/white.png</texture>
        </control>
        <control type="image">
            <left>%(edge_x)d</left><top>%(band_y)d</top><width>%(edge_w)d</width><height>2</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <texture colordiffuse="B3E6EEFF">colors/white.png</texture>
        </control>
        <!-- A dark fade along the top, so the clock reads over a bright picture. -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>200</height>
            <texture flipy="true" colordiffuse="%(top_fade)s">silo/scrim_bottom_white.png</texture>
        </control>
        <control type="label">
            <right>%(x)d</right><top>40</top><width>400</width><height>48</height>
            <align>right</align><aligny>center</aligny>
            <font>silo_meta</font>
            <textcolor>%(text)s</textcolor>
            <label>$INFO[System.Time]</label>
        </control>

        <!-- At the left, over the picture's fade: the channel, the title, Sky's
             line (LIVE, length, when it started) and the plot. -->
        <control type="group">
            <left>%(x)d</left><top>36</top>
            <!-- The channel's logo, as Sky's (KodiConnectForSilo publishes it:
                 Kodi 21 has no logo label for guide programmes), else its name. -->
            <control type="image">
                <width>320</width><height>72</height>
                <aspectratio align="left">keep</aspectratio>
                <texture background="true">$INFO[Window(Home).Property(silokodi.guide.logo)]</texture>
                <visible>%(logo_shown)s + !%(on_rail)s</visible>
            </control>
            <control type="image">
                <width>320</width><height>72</height>
                <aspectratio align="left">keep</aspectratio>
                <texture background="true">$INFO[Container(%(rail)d).ListItem.Property(silo.logo)]</texture>
                <visible>%(on_rail)s</visible>
            </control>
            <control type="label">
                <width>%(dw)d</width><height>72</height>
                <aligny>center</aligny>
                <font>silo_meta</font>
                <textcolor>%(dim)s</textcolor>
                <label>$INFO[ListItem.ChannelName]</label>
                <visible>%(name_shown)s + !%(on_rail)s</visible>
            </control>
            <control type="label">
                <top>80</top><width>%(dw)d</width><height>72</height>
                <aligny>center</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[ListItem.Label]</label>
                <visible>!String.IsEmpty(ListItem.Label) + !%(on_rail)s</visible>
            </control>
            <!-- In the guide window ListItem is the grid's, whatever has focus: the row's
                 card is Container(%(rail)d)'s. -->
            <control type="label">
                <top>80</top><width>%(dw)d</width><height>72</height>
                <aligny>center</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Container(%(rail)d).ListItem.Label]</label>
                <visible>%(on_rail)s</visible>
            </control>
            <!-- No programme (the guide has none): the channel's name, which on an
                 event channel says what's on. -->
            <control type="label">
                <top>80</top><width>%(dw)d</width><height>72</height>
                <aligny>center</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[ListItem.ChannelName]</label>
                <visible>String.IsEmpty(ListItem.Label) + !%(on_rail)s</visible>
            </control>
            <control type="grouplist">
                <top>164</top><width>%(dw)d</width><height>36</height>
                <orientation>horizontal</orientation>
                <itemgap>20</itemgap>
                <visible>%(on_rail)s</visible>%(rail_live)s
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[Container(%(rail)d).ListItem.Property(silo.length)]</label>
                </control>%(rail_quality)s
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[Container(%(rail)d).ListItem.Property(silo.started)]</label>
                </control>
            </control>
            <control type="grouplist">
                <top>164</top><width>%(dw)d</width><height>36</height>
                <orientation>horizontal</orientation>
                <itemgap>20</itemgap>
                <usecontrolcoords>true</usecontrolcoords>
                <visible>!%(on_rail)s</visible>%(guide_live)s
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloGuideLength]</label>
                </control>%(guide_quality)s
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloGuideWhen]</label>
                </control>%(guide_catchup)s
            </control>
            <control type="textbox">
                <top>214</top><width>%(dw)d</width><height>%(plot_h)d</height>
                <font>silo_plot</font>
                <textcolor>%(soft)s</textcolor>
                <label>$VAR[SiloGuidePlot]</label>
                <autoscroll>false</autoscroll>
            </control>
        </control>

        <!-- Sky Stream's "Restart what's on now": programmes on now on catch-up
             channels (KodiConnectForSilo's restart_now), OK from the start. The
             guide opens on it (timer silo_guide_rail); Down to the grid, which
             then takes the screen, Up from its first channel back here. -->
        <control type="label">
            <left>%(x)d</left><top>%(rail_head_y)d</top><width>800</width><height>40</height>
            <aligny>center</aligny>
            <font>silo_meta</font>
            <textcolor>%(text)s</textcolor>
            <label>Restart what's on now</label>
            <visible>%(off_grid)s</visible>
            <animation effect="fade" start="0" end="100" time="200">Visible</animation>
            <animation effect="fade" start="100" end="0" time="160">Hidden</animation>
        </control>
        <control type="list" id="%(rail)d">
            <left>%(rail_x)d</left><top>%(rail_y)d</top><width>%(rail_w)d</width><height>%(rail_h)d</height>
            <orientation>horizontal</orientation>
            <visible allowhiddenfocus="true">%(off_grid)s</visible>
            <animation effect="fade" start="0" end="100" time="200">Visible</animation>
            <animation effect="fade" start="100" end="0" time="160">Hidden</animation>
            <ondown>SetFocus(%(grid)d)</ondown>
            <onup>SetFocus(%(today)d)</onup>
            <scrolltime tween="cubic" easing="out">200</scrolltime>
            <!-- The service keeps the cards ready (silokodi.restart.N.*): a plugin
                 listing took about 5 s to arrive as the guide opened. -->
            <content>%(rail_items)s
            </content>
            <itemlayout width="%(slot)d" height="%(rail_h)d">%(rail_card)s
            </itemlayout>
            <focusedlayout width="%(slot)d" height="%(rail_h)d">%(rail_card_focused)s
            </focusedlayout>
        </control>

        <!-- Channel groups (Kodi fills list 11): Silo's pills. Down to the
             timeline goes to now (Kodi's 0 on the grid): a new group keeps the
             time of the programme selected before, which can be hours ago.
             Back: window 1189 (GUIDE_BACK). -->
        <control type="list" id="%(groups)d">
            <!-- Hidden, as Sky Stream's guide has none (Kodi still fills it). -->
            <visible>false</visible>
            <left>%(x)d</left><top>%(pills_y)d</top><width>%(gw)d</width><height>52</height>
            <orientation>horizontal</orientation>
            <ondown>SetFocus(%(grid)d)</ondown>
            <ondown>Action(Number0)</ondown>
            <scrolltime tween="cubic" easing="out">200</scrolltime>
%(pill_layouts)s
        </control>

        <!-- Sky OS 2.0's Day Picker, above the timeline while it (or the row) has
             focus: Up from the first channel (or the restart row), OK to that day
             at the same time. Days back only while catch-up works. -->
        <control type="grouplist" id="%(guide_days)d">
            <left>%(x)d</left><top>%(pills_y)d</top><width>%(days_w)d</width><height>52</height>
            <orientation>horizontal</orientation>
            <itemgap>%(days_gap)d</itemgap>
            <defaultcontrol>%(today)d</defaultcontrol>
            <visible allowhiddenfocus="true">!%(off_grid)s</visible>
            <animation effect="fade" start="0" end="100" time="200">Visible</animation>
            <animation effect="fade" start="100" end="0" time="160">Hidden</animation>%(day_buttons)s
        </control>

        <!-- The timeline: channels down the left, programmes across. -->
        <control type="epggrid" id="%(grid)d">
            <left>0</left><top>%(grid_y)d</top><width>1920</width><height>%(grid_h)d</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <!-- Kodi's "vertical": channels down, time across (TiviMate's timeline). -->
            <orientation>vertical</orientation>
            <viewtype label="19298">list</viewtype>
            <timeblocks>%(blocks)d</timeblocks>
            <rulerunit>6</rulerunit>
            <!-- Up from the first channel to the restart row, only when it has cards:
                 empty (catch-up offline), it can't take focus, and SetFocus left
                 nothing focused, so the guide stopped answering the arrows. -->
            <onup condition="Integer.IsGreater(Container(%(rail)d).NumItems,0)">SetFocus(%(rail)d)</onup>
            <onup condition="Integer.IsEqual(Container(%(rail)d).NumItems,0)">SetFocus(%(today)d)</onup>
            <scrolltime tween="cubic" easing="out">240</scrolltime>
            <!-- Now: a white line at the current time from the rows down (clear over
                 the time row), its dot at the rows' top; what has aired isn't shaded
                 (Sky's dims its titles instead). -->
            <progresstexture border="0,58,18,0" colordiffuse="F2FFFFFF">silo/epg_now_line.png</progresstexture>
            <!-- The ruler's first cell is the day, above the channels; the others
                 are the times (the only cells with a colon). -->
            <rulerlayout height="%(ruler_h)d" width="1400">
                <control type="label">
                    <left>18</left><width>%(half_hour)d</width><height>%(ruler_h)d</height>
                    <aligny>center</aligny>
                    <!-- 56-58 px wide, under a 60.8 px step (5 minutes): see the edge mask below. -->
                    <font>silo_badge</font>
                    <textcolor>%(dim)s</textcolor>
                    <selectedcolor>%(dim)s</selectedcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>String.Contains(ListItem.Label,:)</visible>
                </control>
                <!-- The ruler's first cell is the day shown (Kodi's long date, as
                     System.Date's): "Today" for today, as Sky's, in white. -->
                <control type="label">
                    <left>%(date_x)d</left><width>%(date_w)d</width><height>%(ruler_h)d</height>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>%(text)s</textcolor>
                    <selectedcolor>%(text)s</selectedcolor>
                    <label>$LOCALIZE[33006]</label>
                    <visible>!String.Contains(ListItem.Label,:) + String.IsEqual(ListItem.Label,System.Date)</visible>
                </control>
                <control type="label">
                    <left>%(date_x)d</left><width>%(date_w)d</width><height>%(ruler_h)d</height>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>%(text)s</textcolor>
                    <selectedcolor>%(text)s</selectedcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>!String.Contains(ListItem.Label,:) + !String.IsEqual(ListItem.Label,System.Date)</visible>
                </control>
            </rulerlayout>
            <channellayout height="%(row_h)d" width="%(cw)d">%(channel)s
            </channellayout>
            <focusedchannellayout height="%(row_h)d" width="%(cw)d">%(channel_focused)s
            </focusedchannellayout>
            <itemlayout height="%(row_h)d" width="%(block)d">%(item)s
            </itemlayout>
            <focusedlayout height="%(row_h)d" width="%(block)d">%(item_focused)s
            </focusedlayout>
        </control>

        <!-- The time row's first, cut-off time (")0" of 22:00) faded into the
             row's backing: Kodi clips a half-hour that began before the grid's
             left edge. The grid scrolls by 5 minutes (60 px), so a time sits at
             the edge or a step (60.8 px: 1520 px over 25 blocks) before it.
             The times (silo_badge, 56-58 px) start 18 px in, so a cut-off one
             ends by 15 px: a solid 16 px hides it, and a time at the edge
             starts clear of it. -->
        <control type="image">
            <left>%(cw)d</left><top>%(grid_y)d</top><width>16</width><height>%(ruler_h)d</height>
            <animation effect="slide" end="0,%(shift)d" time="240" tween="cubic" easing="out" condition="%(off_grid)s">Conditional</animation>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
        </control>

        <!-- What's playing, in a box at the bottom right over the grid, as Sky
             OS 2.0's guide: a dark tile behind it (a channel still starting, or
             letterboxed), the video, then the faint rim the guide's tiles have. -->
        <control type="group">
            <left>%(vx)d</left><top>%(vy)d</top>
            <visible>Player.HasVideo</visible>
            <control type="image">
                <left>-4</left><top>-4</top><width>%(vbw)d</width><height>%(vbh)d</height>
                <texture border="8" colordiffuse="FF0D0F12">silo/guide_cell.png</texture>
            </control>
            <control type="videowindow">
                <width>%(vw)d</width><height>%(vh)d</height>
            </control>
            <control type="image">
                <left>-4</left><top>-4</top><width>%(vbw)d</width><height>%(vbh)d</height>
                <texture border="8" colordiffuse="66FFFFFF">silo/guide_rim.png</texture>
            </control>
        </control>

        <!-- Kodi's labels for the window's own use. -->
        <control type="label" id="29"><visible>false</visible></control>
        <control type="label" id="30"><visible>false</visible></control>
    </controls>
</window>
''' % {'grid': GRID_ID, 'groups': GROUPS_ID, 'background': GUIDE_PAGE, 'x': SAFE_X, 'text': TEXT, 'dim': HINT_DIM,
       'logo_shown': '[!String.IsEmpty(Window(Home).Property(silokodi.guide.logo)) + '
                     'String.IsEqual(Window(Home).Property(silokodi.guide.logo_for),ListItem.ChannelName)]',
       # Only a channel with no logo shows its name: until the logo is known, neither.
       'name_shown': '[String.IsEmpty(Window(Home).Property(silokodi.guide.logo)) + '
                     'String.IsEqual(Window(Home).Property(silokodi.guide.logo_for),ListItem.ChannelName)]',
       'pills_y': PILLS_Y, 'dw': 1000, 'plot_h': 112,
       'vx': 1920 - SAFE_X - GUIDE_VIDEO_W, 'vy': 1080 - 40 - GUIDE_VIDEO_H, 'vw': GUIDE_VIDEO_W, 'vh': GUIDE_VIDEO_H,
       'vbw': GUIDE_VIDEO_W + 8, 'vbh': GUIDE_VIDEO_H + 8,
       'rail': RAIL_ID, 'on_rail': ON_RAIL, 'off_grid': OFF_GRID, 'guide_days': GUIDE_DAYS_ID, 'today': DAY_TODAY,
       'days_w': 1920 - 2 * SAFE_X, 'days_gap': DAYS_GAP, 'day_buttons': day_buttons(), 'shift': RAIL_SHIFT, 'rail_head_y': RAIL_HEAD_Y, 'rail_y': RAIL_Y,
       # The row's cards from the glass's left edge: no gap there for the picture to show through.
       'rail_x': PANEL_X - 12, 'rail_w': 1920 - PANEL_X + 12, 'rail_h': RAIL_CARD_H + 24, 'slot': RAIL_CARD_W + RAIL_GAP,
       'rail_card': rail_card(False), 'rail_card_focused': rail_card(True), 'rail_items': rail_items(),
       'rail_live': live_tag('!String.IsEmpty(Container(%d).ListItem.Property(silo.live))' % RAIL_ID, top=2,
                             indent='                '),
       'band': BAND, 'band_y': GRID_Y + RULER_H, 'hair_band_y': GRID_Y + RULER_H - 2,
       'top_fade': '80' + GUIDE_PAGE[2:],
       'band_h': 1080 - GRID_Y - RULER_H + 40, 'pw_band': 1920 - CHANNEL_W, 'channel_band': CHANNEL_BAND,
       'panel_x': PANEL_X, 'cw_panel': CHANNEL_W - PANEL_X, 'panel_w': 1920 - PANEL_X,
       'edge_x': PANEL_X, 'edge_w': 1920 - PANEL_X,

       'guide_live': live_tag(genre_live('ListItem'), top=2, indent='                '),
       # A finished programme: watch it back (as the banner's OK key), or "Not on catch-up".
       'guide_catchup': outline_badge('OK', '[%s + ListItem.IsPlayable] | [%s]' % (ENDED, IPLAYER_ONLY), top=3) + '''
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%s</textcolor>
                    <label>Watch from the start</label>
                    <visible>%s + ListItem.IsPlayable</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%s</textcolor>
                    <label>Watch on iPlayer</label>
                    <visible>%s</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>B3EDEDED</textcolor>
                    <label>Not on catch-up</label>
                    <visible>%s</visible>
                </control>''' % (TEXT, ENDED, TEXT, IPLAYER_ONLY, NO_CATCHUP),
       'guide_quality': quality_badge('String.Contains(Window(Home).Property(silokodi.tv.uhd),ListItem.ChannelName)',
                                      '!String.IsEmpty(ListItem.ChannelName)'),
       'rail_quality': quality_badge('String.IsEqual(Container(%d).ListItem.Property(silo.quality),UHD)' % RAIL_ID,
                                     '!String.IsEmpty(Container(%d).ListItem.Property(silo.quality))' % RAIL_ID),
       'soft': 'D9EDEDED',
       'gw': 1920 - 2 * SAFE_X, 'pill_layouts': pill_layouts(),
       'grid_y': GRID_Y, 'grid_h': grid_h, 'ruler_h': RULER_H, 'row_h': ROW_H, 'cw': CHANNEL_W,
       'date_x': SAFE_X + 4, 'date_w': CHANNEL_W - SAFE_X - 4,
       'channel': channel(False), 'channel_focused': channel(True),
       'item': programme(False), 'item_focused': programme(True),
       # 5 minutes a block, half an hour 360 px (TiviMate's scale); as many as fit.
       'block': BLOCK_W, 'half_hour': 6 * BLOCK_W, 'blocks': (1920 - CHANNEL_W) // BLOCK_W}


# Kodi's programme information buttons (DialogPVRInfo): id, label (None: Kodi
# sets it, as Record's), and when it shows.
GUIDE_INFO = 'Window.IsActive(PVRGuideInfo)'
INFO_BUTTONS = ((5, '$LOCALIZE[19165]', GUIDE_INFO),                                       # Switch
                (10, '$LOCALIZE[19190]', GUIDE_INFO),                                      # Play programme
                (8, '$LOCALIZE[19687]', GUIDE_INFO + ' | Window.IsActive(PVRRecordingInfo)'),  # Play recording
                (6, None, GUIDE_INFO),                                                     # Record
                (9, '$LOCALIZE[19061]', GUIDE_INFO),                                       # Add timer
                (11, '$LOCALIZE[826]', GUIDE_INFO),                                        # Reminder
                (4, '$LOCALIZE[19003]', GUIDE_INFO + ' | Window.IsActive(PVRRecordingInfo)'))  # Find similar


def info_button(control_id, label, visible):
    """A programme action as Silo's pill: white with dark text on focus."""
    return '''
                <control type="button" id="%(id)d">
                    <width>auto</width><height>64</height>%(label)s
                    <font>silo_tab</font>
                    <textoffsetx>36</textoffsetx>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(text)s</textcolor>
                    <selectedcolor>%(text)s</selectedcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus border="30" colordiffuse="2EFFFFFF">silo/pill.png</texturenofocus>
                    <visible>%(visible)s</visible>
                </control>''' % {'id': control_id, 'text': TEXT, 'visible': visible,
                                  'label': '\n                    <label>%s</label>' % label if label else ''}


def build_info():
    """Kodi's programme information (from the guide, or a recording's), as
    Silo's details page: the channel, title, time and plot at the left, the
    programme's picture at the right, its actions as Silo's pills."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. -->
<window>
    <defaultcontrol always="true">9000</defaultcontrol>
    <controls>
        <control type="group">
            <animation effect="fade" start="0" end="100" time="160">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="120">WindowClose</animation>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                <texture colordiffuse="%(background)s">colors/white.png</texture>
            </control>
            <control type="group">
                <left>%(x)d</left><top>120</top>
                <control type="grouplist">
                    <width>1000</width><height>64</height>
                    <orientation>horizontal</orientation>
                    <itemgap>18</itemgap>
                    <control type="image">
                        <width>112</width><height>64</height>
                        <aspectratio align="left">keep</aspectratio>
                        <texture>$INFO[ListItem.ChannelLogo]</texture>
                        <visible>!String.IsEmpty(ListItem.ChannelLogo)</visible>
                    </control>
                    <control type="label">
                        <width>auto</width><height>64</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(dim)s</textcolor>
                        <selectedcolor>%(dim)s</selectedcolor>
                        <label>$INFO[ListItem.ChannelNumberLabel,,  ·  ]$INFO[ListItem.ChannelName]</label>
                    </control>
                </control>
                <control type="textbox">
                    <top>90</top><width>1000</width><height>132</height>
                    <font>silo_osd_title</font>
                    <textcolor>%(text)s</textcolor>
                    <selectedcolor>%(text)s</selectedcolor>
                    <label>$INFO[ListItem.Title]$INFO[ListItem.EpisodeName,[CR][COLOR B3EDEDED],[/COLOR]]</label>
                </control>
                <control type="grouplist">
                    <top>236</top><width>1000</width><height>36</height>
                    <orientation>horizontal</orientation>
                    <itemgap>18</itemgap>
                    <control type="label">
                        <width>auto</width><height>36</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(text)s</textcolor>
                        <selectedcolor>%(text)s</selectedcolor>
                        <label>$INFO[ListItem.Date]$INFO[ListItem.EndTime, – ,]$INFO[ListItem.Genre,  ·  ,]</label>
                    </control>
                    <control type="progress">
                        <top>15</top><width>180</width><height>6</height>
                        <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                        <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                        <info>ListItem.Progress</info>
                        <visible>Integer.IsGreater(ListItem.Progress,0) + Integer.IsLess(ListItem.Progress,100)</visible>
                    </control>
                </control>
                <control type="textbox">
                    <top>296</top><width>1000</width><height>290</height>
                    <font>silo_plot</font>
                    <textcolor>B3EDEDED</textcolor>
                    <selectedcolor>B3EDEDED</selectedcolor>
                    <label>$INFO[ListItem.Plot]</label>
                </control>
            </control>
            <control type="group">
                <left>%(px)d</left><top>120</top>
                <control type="image">
                    <width>%(pw)d</width><height>%(ph)d</height>
                    <texture diffuse="silo/card_landscape_mask.png" colordiffuse="FF000000">colors/white.png</texture>
                </control>
                <control type="image">
                    <width>%(pw)d</width><height>%(ph)d</height>
                    <aspectratio>keep</aspectratio>
                    <texture background="true" diffuse="silo/card_landscape_mask.png" fallback="DefaultTVShows.png">$INFO[ListItem.Icon]</texture>
                </control>
            </control>
            <!-- The programme's actions (Kodi's ids: it acts on them and sets Record's label). -->
            <control type="grouplist" id="9000">
                <left>%(x)d</left><top>760</top><width>%(bw)d</width><height>64</height>
                <orientation>horizontal</orientation>
                <itemgap>16</itemgap>%(buttons)s
            </control>
        </control>
    </controls>
</window>
''' % {'x': SAFE_X, 'background': BACKGROUND, 'text': TEXT, 'dim': HINT_DIM, 'px': 1920 - SAFE_X - PREVIEW_W,
       'pw': PREVIEW_W, 'ph': PREVIEW_H, 'bw': 1920 - 2 * SAFE_X,
       'buttons': ''.join(info_button(*button) for button in INFO_BUTTONS)}


# KodiConnectForSilo's picture and live flag for the channel the banner shows,
# browsed (Up/Down) or playing: Kodi gives only the playing programme's.
BANNER_PICTURE = '!String.IsEmpty(Window(Home).Property(silokodi.tv.banner_picture))'
BANNER_LIVE = 'String.IsEqual(Window(Home).Property(silokodi.tv.banner_live),1)'
# Left/Right while browsing channels, as Sky's: the shown channel's earlier or
# later programme (KodiConnectForSilo's banner.py, silokodi.banner.*).
BANNER_STEPPED = '!String.IsEmpty(Window(Home).Property(silokodi.banner.title))'
STEPPED = 'Window(Home).Property(silokodi.banner.%s)'
BANNER_HAS_PICTURE = '[[%s + !String.IsEmpty(%s)] | [!%s + %s]]' % (
    BANNER_STEPPED, STEPPED % 'picture', BANNER_STEPPED, BANNER_PICTURE)
BANNER_SHOWS_LIVE = '[[%s + String.IsEqual(%s,1)] | [!%s + %s]]' % (
    BANNER_STEPPED, STEPPED % 'live', BANNER_STEPPED, BANNER_LIVE)


# Live TV's banner: one glass card across the screen (Sky Stream's had a
# channel column at the left and its next programmes off the screen's edge):
# the channel's logo, name, day and time along its top; the programme's
# picture, title and plot; the next two programmes inside its right end.
# As Sky Stream's banner (2026-11-27): the channel in a column at the left
# (up / down arrows, its name, the day and time), the card in the middle (the
# picture with the logo on it, its times and quality under it; the title and
# plot beside it), and the next programmes as a strip past the card's right
# end, the second cut by the screen's edge.
SKY_H = 270
SKY_Y = 1080 - 36 - SKY_H                     # the card
SKY_COL_X, SKY_COL_W = SAFE_X, 380            # the channel's column
SKY_NEXT_W, SKY_NEXT_GAP = 240, 16
SKY_NEXT_H = SKY_NEXT_W * 9 // 16
SKY_NEXT_X = 1920 - SAFE_X - SKY_NEXT_W + 2   # the strip's first; the second peeks past the screen's edge
SKY_CARD_X = SKY_COL_X + SKY_COL_W + 24
SKY_CARD_W = SKY_NEXT_X - SKY_NEXT_GAP - SKY_CARD_X
SKY_HEAD_H = 0                                # (no channel row in the card now)
SKY_PIC_W, SKY_PIC_H = 380, 214


def outline_badge(label, condition, top=4):
    """Sky's badge (HD, UHD, 5.1): white text in a thin white outline, as wide as its text."""
    return """
                    <control type="button">
                        <top>%(top)d</top><width>auto</width><height>30</height>
                        <label>%(label)s</label>
                        <font>silo_badge</font>
                        <textoffsetx>8</textoffsetx>
                        <aligny>center</aligny>
                        <enable>false</enable>
                        <disabledcolor>%(text)s</disabledcolor>
                        <texturenofocus border="8" colordiffuse="%(text)s">silo/badge_outline.png</texturenofocus>
                        <texturefocus border="8" colordiffuse="%(text)s">silo/badge_outline.png</texturefocus>
                        <visible>%(condition)s</visible>
                    </control>""" % {'top': top, 'label': label, 'condition': condition, 'text': TEXT}


def sky_next(n, y):
    """A next programme in the strip past the card's right end, as Sky's: title above, picture, time below."""
    x = SKY_NEXT_X + (n - 1) * (SKY_NEXT_W + SKY_NEXT_GAP)
    shown = ('[[%(s)s + !String.IsEmpty(Window(Home).Property(silokodi.banner.next%(n)d.title))] | '
             '[!%(s)s + !String.IsEmpty(Window(Home).Property(silokodi.tv.next%(n)d.title))]]'
             % {'s': BANNER_STEPPED, 'n': n})
    return """
            <control type="group">
                <left>%(x)d</left><top>%(y)d</top>
                <visible>%(shown)s</visible>
                <control type="label">
                    <top>4</top><width>%(w)d</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                    <label>$VAR[SiloBannerNext%(n)dTitle]</label>
                </control>
                <control type="image">
                    <top>52</top><width>%(w)d</width><height>%(h)d</height>
                    <texture diffuse="silo/card_landscape_mask.png" colordiffuse="CC1A1D24">colors/white.png</texture>
                </control>
                <control type="image">
                    <top>52</top><width>%(w)d</width><height>%(h)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="silo/card_landscape_mask.png">$VAR[SiloBannerNext%(n)dPicture]</texture>
                </control>
                <control type="image">
                    <left>40</left><top>82</top><width>%(lw)d</width><height>%(lh)d</height>
                    <aspectratio>keep</aspectratio>
                    <texture>$VAR[SiloBannerLogo]</texture>
                    <visible>%(no_picture)s</visible>
                </control>
                <control type="label">
                    <top>%(time_y)d</top><width>%(w)d</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                    <label>$VAR[SiloBannerNext%(n)dTime]</label>
                </control>
            </control>""" % {'x': x, 'y': y - 10, 'shown': shown, 'n': n, 'w': SKY_NEXT_W, 'h': SKY_NEXT_H,
                             'lw': SKY_NEXT_W - 80, 'lh': SKY_NEXT_H - 60,
                             'no_picture': ('[[%(s)s + String.IsEmpty(Window(Home).Property(silokodi.banner.next%(n)d.picture))] | '
                                            '[!%(s)s + String.IsEmpty(Window(Home).Property(silokodi.tv.next%(n)d.picture))]]'
                                            % {'s': BANNER_STEPPED, 'n': n}),
                             'time_y': 52 + SKY_NEXT_H + 10, 'text': TEXT, 'shadow': 'CC000000'}


HINT = 'Window(Home).Property(silokodi.banner.hint)'
# KodiConnectForSilo's hints (banner.py hint()) as Sky shows a key: the key
# in an outline, then what it does, in white.
HINT_ACTIONS = (('OK  Watch from the start', 'Watch from the start'), ('OK  Remind me', 'Remind me'),
                ('OK  Watch', 'Watch'), ('Reminder set  ·  OK to remove', 'Remove reminder'),
                ('OK  Watch on iPlayer', 'Watch on iPlayer'))


def sky_key(key, text, condition):
    """A key and what it does, as Sky's: the key outlined, the words in white."""
    return outline_badge(key, condition) + """
                <control type="label">
                    <width>auto</width><height>38</height>
                    <aligny>center</aligny>
                    <font>silo_card_sub</font>
                    <textcolor>%s</textcolor><shadowcolor>CC000000</shadowcolor>
                    <label>%s</label>
                    <visible>%s</visible>
                </control>""" % (TEXT, text, condition)


def sky_keys():
    """The row's keys: OK (watch, remind, watch from the start) and Left/Right
    while stepping; OK to watch while browsing channels."""
    ok = '%s + [%s]' % (BANNER_STEPPED, ' | '.join('String.IsEqual(%s,%s)' % (HINT, h) for h, _ in HINT_ACTIONS))
    return (sky_key('OK', '$VAR[SiloBannerAction]', ok) +
            sky_key('OK', 'Watch', 'Player.ChannelPreviewActive + !%s' % BANNER_STEPPED) + """
                <control type="label">
                    <width>auto</width><height>38</height>
                    <aligny>center</aligny>
                    <font>silo_card_sub</font>
                    <textcolor>D9EDEDED</textcolor><shadowcolor>CC000000</shadowcolor>
                    <label>Not on catch-up</label>
                    <visible>%s + String.IsEqual(%s,Not on catch-up)</visible>
                </control>""" % (BANNER_STEPPED, HINT) +
            sky_key('◀ ▶', 'Earlier, later', BANNER_STEPPED) +
            # Menu: from the beginning (KodiConnectForSilo's from_start): the stepped
            # programme's (banner.fromstart), else the channel shown's (tv.fromstart).
            sky_key('Menu', 'Options', '%s | !String.IsEmpty(VideoPlayer.ChannelName)' % BANNER_STEPPED))


def sky_banner():
    """Live TV's banner, as Sky Stream's: the channel's column at the left (an
    up arrow, its name, a down arrow: Up / Down browse; the day and time under
    them), a navy glass card in the middle (the programme's picture with the
    channel's logo on it and the progress line along its foot, its times and
    HD / UHD under it; the title, two lines at most, the plot and a row of
    LIVE, the time left and the sound and HDR badges beside it), and the next
    two programmes as a strip past the card's right end. Left/Right's stepped
    programme (silokodi.banner.*) shows in the card, with its hint on the row."""
    y = SKY_Y
    px, pic_y = SKY_CARD_X + 14, y + 14
    tx = px + SKY_PIC_W + 24
    tw = SKY_CARD_X + SKY_CARD_W - 24 - tx
    times_y = pic_y + SKY_PIC_H + 6
    playing = '!String.IsEmpty(VideoPlayer.EndTime) + !%s' % BANNER_STEPPED
    return """
            <!-- The channel's column: up, the channel, down; the day and time. -->
            <control type="label">
                <left>%(col_x)d</left><top>%(up_y)d</top><width>%(col_w)d</width><height>40</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                <label>↑</label>
            </control>
            <control type="label">
                <left>%(col_x)d</left><top>%(name_y)d</top><width>%(col_w)d</width><height>60</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                <label>$VAR[SiloBannerChannelName]</label>
            </control>
            <control type="label">
                <left>%(col_x)d</left><top>%(down_y)d</top><width>%(col_w)d</width><height>40</height>
                <align>center</align><aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                <label>↓</label>
            </control>
            <control type="label">
                <left>%(col_x)d</left><top>%(clock_y)d</top><width>%(col_w)d</width><height>36</height>
                <aligny>center</aligny>
                <font>silo_card_sub</font>
                <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                <label>$INFO[System.Date(dddd)]$INFO[System.Time,  ·  ,]</label>
            </control>
            <!-- The card, as Sky Stream's (measured from its banner): frosted glass
                 that lightens the picture a little (BANNER_GLASS), a dark hairline
                 just outside it, a bright rim, and a soft glow down from its top
                 edge, which together read as raised glass. -->
            <control type="image">
                <left>%(shadow_x)d</left><top>%(shadow_y)d</top><width>%(shadow_w)d</width><height>%(shadow_h)d</height>
                <texture border="8" colordiffuse="8C000000">silo/guide_rim.png</texture>
            </control>
            <control type="image">
                <left>%(card_x)d</left><top>%(y)d</top><width>%(card_w)d</width><height>%(card_h)d</height>
                <texture border="8" colordiffuse="%(glass)s">silo/guide_cell.png</texture>
            </control>
            <control type="image">
                <left>%(glow_x)d</left><top>%(glow_y)d</top><width>%(glow_w)d</width><height>40</height>
                <texture flipy="true" colordiffuse="1AFFFFFF">silo/scrim_bottom_white.png</texture>
            </control>
            <control type="image">
                <left>%(card_x)d</left><top>%(y)d</top><width>%(card_w)d</width><height>%(card_h)d</height>
                <texture border="8" colordiffuse="B3E6EEFF">silo/guide_rim.png</texture>
            </control>
            <!-- The picture, the channel's logo on its corner and the progress
                 line along its foot; no picture, the logo alone. -->
            <control type="image">
                <left>%(px)d</left><top>%(pic_y)d</top><width>%(pw)d</width><height>%(ph)d</height>
                <texture diffuse="silo/card_landscape_mask.png" colordiffuse="CC1A1D24">colors/white.png</texture>
            </control>
            <control type="image">
                <left>%(px)d</left><top>%(pic_y)d</top><width>%(pw)d</width><height>%(ph)d</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" diffuse="silo/card_landscape_mask.png">$VAR[SiloBannerPicture]</texture>
                <visible>%(picture)s</visible>
            </control>
            <control type="image">
                <left>%(px)d</left><top>%(pic_y)d</top><width>%(pw)d</width><height>%(ph)d</height>
                <texture diffuse="silo/card_landscape_mask.png">silo/card_scrim.png</texture>
                <visible>%(picture)s</visible>
            </control>
            <control type="image">
                <left>%(logo_x)d</left><top>%(logo_y)d</top><width>130</width><height>40</height>
                <aspectratio align="left" aligny="bottom">keep</aspectratio>
                <texture>$VAR[SiloBannerLogo]</texture>
                <visible>%(picture)s</visible>
            </control>
            <control type="image">
                <left>%(logo_alone_x)d</left><top>%(logo_alone_y)d</top><width>%(logo_alone_w)d</width><height>%(logo_alone_h)d</height>
                <aspectratio>keep</aspectratio>
                <texture>$VAR[SiloBannerLogo]</texture>
                <visible>!%(picture_or)s</visible>
            </control>
            <control type="progress">
                <left>%(bar_x)d</left><top>%(bar_y)d</top><width>%(bar_w)d</width><height>4</height>
                <texturebg colordiffuse="40FFFFFF">colors/white.png</texturebg>
                <midtexture colordiffuse="%(progress)s">colors/white.png</midtexture>
                <info>PVR.EpgEventProgress</info>
                <visible>%(playing)s</visible>
            </control>
            <control type="label">
                <left>%(px)d</left><top>%(times_y)d</top><width>%(pw)d</width><height>36</height>
                <aligny>center</aligny>
                <font>silo_card_sub</font>
                <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                <label>$VAR[SiloBannerTimes]</label>
            </control>
            <control type="grouplist">
                <left>%(px)d</left><top>%(times_y)d</top><width>%(pw)d</width><height>36</height>
                <orientation>horizontal</orientation><align>right</align>
                <usecontrolcoords>true</usecontrolcoords>  <!-- the badge's top (3) centres it on the 36-high times -->
                <itemgap>8</itemgap>%(quality)s
            </control>
            <!-- The title (a long one on two lines, as no scrolling) and the plot
                 under it, as much as fits; then the row. -->
            <control type="grouplist">
                <left>%(tx)d</left><top>%(pic_y)d</top><width>%(tw)d</width><height>%(text_h)d</height>
                <orientation>vertical</orientation>
                <itemgap>8</itemgap>
                <usecontrolcoords>false</usecontrolcoords>
                <control type="textbox">
                    <width>%(tw)d</width><height max="88">auto</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                    <label>$VAR[SiloBannerTitle]</label>
                    <autoscroll>false</autoscroll>
                </control>
                <control type="textbox">
                    <width>%(tw)d</width><height max="110">auto</height>
                    <font>silo_plot</font>
                    <textcolor>E6EDEDED</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                    <label>$VAR[SiloBannerPlot]</label>
                    <autoscroll>false</autoscroll>
                </control>
            </control>
            <control type="grouplist">
                <left>%(tx)d</left><top>%(times_y)d</top><width>%(tw)d</width><height>38</height>
                <orientation>horizontal</orientation>
                <!-- Each tag's own top (4) applies, so it sits level with the 38-high text. -->
                <usecontrolcoords>true</usecontrolcoords>
                <itemgap>16</itemgap>%(live)s
                <control type="label">
                    <width>auto</width><height>38</height>
                    <aligny>center</aligny>
                    <font>silo_card_sub</font>
                    <textcolor>%(text)s</textcolor><shadowcolor>%(shadow)s</shadowcolor>
                    <label>$VAR[SiloBannerLeft]</label>
                    <visible>%(playing)s</visible>
                </control>%(badges)s
%(keys)s
            </control>%(nexts)s""" % {
        'y': y, 'card_x': SKY_CARD_X, 'card_w': SKY_CARD_W, 'card_h': SKY_H,
        'shadow_x': SKY_CARD_X - 2, 'shadow_y': y - 2, 'shadow_w': SKY_CARD_W + 4, 'shadow_h': SKY_H + 4,
        'glow_x': SKY_CARD_X + 3, 'glow_y': y + 3, 'glow_w': SKY_CARD_W - 6,
        'col_x': SKY_COL_X, 'col_w': SKY_COL_W, 'up_y': y + 10, 'name_y': y + 62, 'down_y': y + 134,
        'clock_y': y + SKY_H - 44,
        'px': px, 'pic_y': pic_y, 'pw': SKY_PIC_W, 'ph': SKY_PIC_H,
        'logo_x': px + 12, 'logo_y': pic_y + SKY_PIC_H - 12 - 40 - 8,
        'logo_alone_x': px + 40, 'logo_alone_y': pic_y + 30, 'logo_alone_w': SKY_PIC_W - 80,
        'logo_alone_h': SKY_PIC_H - 60,
        'bar_x': px + 12, 'bar_y': pic_y + SKY_PIC_H - 12, 'bar_w': SKY_PIC_W - 24, 'times_y': times_y,
        'tx': tx, 'tw': tw, 'text_h': times_y - pic_y - 8,
        'text': TEXT, 'shadow': 'CC000000', 'progress': PROGRESS, 'playing': playing, 'glass': BANNER_GLASS,
        'picture': BANNER_HAS_PICTURE, 'picture_or': '[%s]' % BANNER_HAS_PICTURE,
        'live': live_tag(BANNER_SHOWS_LIVE, top=4, indent='                ', height=30),  # as the badges beside it
        'quality': outline_badge('$VAR[SiloBannerQuality]',
                                 '[Player.ChannelPreviewActive | !String.IsEmpty(VideoPlayer.VideoResolution)] + !%s'
                                 % BANNER_STEPPED, top=3),
        'badges': ''.join(outline_badge(label, '%s + !%s + !Player.ChannelPreviewActive' % (cond, BANNER_STEPPED))
                          for label, cond in (('$VAR[SiloLiveHdr]', '!String.IsEmpty(VideoPlayer.HdrType)'),
                                              ('$VAR[SiloLiveAudio]', '!String.IsEmpty(VideoPlayer.AudioChannels)'))),
        'keys': sky_keys(),
        'nexts': sky_next(1, y) + sky_next(2, y)}

FPS = (('59.9', '60'), ('60', '60'), ('50', '50'), ('48', '48'), ('29.9', '30'), ('30', '30'), ('25', '25'),
       ('23.9', '24'), ('24', '24'))


def quality_badge(uhd, shown):
    """Sky's HD / UHD badge beside a programme's length: outlined, in a
    grouplist (UHD for the channels the playlist plays in UHD: uhd)."""
    return ''.join('''
                <control type="group">
                    <width>%(w)d</width><height>36</height>
                    <visible>%(when)s</visible>
                    <control type="image">
                        <top>4</top><width>%(w)d</width><height>28</height>
                        <texture border="8" colordiffuse="%(text)s">silo/badge_outline.png</texture>
                    </control>
                    <control type="label">
                        <top>4</top><width>%(w)d</width><height>28</height>
                        <align>center</align><aligny>center</aligny>
                        <font>silo_badge</font>
                        <textcolor>%(text)s</textcolor>
                        <label>%(label)s</label>
                    </control>
                </control>''' % {'w': w, 'label': label, 'text': TEXT, 'when': '%s + %s' % (shown, when)}
                   for label, w, when in (('UHD', 62, uhd), ('HD', 46, '!' + uhd)))


LIVE_RED = 'FFE0262F'  # Sky's red for a live event


def live_tag(condition, top=4, indent='                    ', height=32):
    """Sky's LIVE tag: white on red, a rounded tag for a programme shown as it
    happens (the guide's Live category: Kodi's genre, with IPTV Simple's
    useEpgGenreText), a disabled button so it fits any row of facts."""
    return '''
%(p)s<control type="button">
%(p)s    <top>%(top)d</top><width>auto</width><height>%(h)d</height>
%(p)s    <label>LIVE</label>
%(p)s    <font>silo_badge</font>
%(p)s    <textoffsetx>10</textoffsetx>
%(p)s    <aligny>center</aligny>
%(p)s    <enable>false</enable>
%(p)s    <disabledcolor>FFFFFFFF</disabledcolor>
%(p)s    <texturenofocus border="8" colordiffuse="%(red)s">silo/badge_solid.png</texturenofocus>
%(p)s    <texturefocus border="8" colordiffuse="%(red)s">silo/badge_solid.png</texturefocus>
%(p)s    <visible>%(condition)s</visible>
%(p)s</control>''' % {'p': indent, 'top': top, 'h': height, 'red': LIVE_RED, 'condition': condition}


def live_badge(condition, indent='                        '):
    """The LIVE tag inside a list's item layout, where Kodi draws no buttons:
    an image and a label."""
    return '''
%(p)s<control type="image">
%(p)s    <width>60</width><height>28</height>
%(p)s    <texture border="8" colordiffuse="%(red)s">silo/badge_solid.png</texture>
%(p)s    <visible>%(c)s</visible>
%(p)s</control>
%(p)s<control type="label">
%(p)s    <width>60</width><height>28</height>
%(p)s    <align>center</align><aligny>center</aligny>
%(p)s    <font>silo_badge</font>
%(p)s    <textcolor>FFFFFFFF</textcolor>
%(p)s    <label>LIVE</label>
%(p)s    <visible>%(c)s</visible>
%(p)s</control>''' % {'p': indent, 'red': LIVE_RED, 'c': condition}


def genre_live(item):
    """An item shown live: the guide's Live category in its genre."""
    return 'String.Contains(%s.Genre,Live)' % item


def banner_variables():
    """The banner's text and picture: the programme Left/Right stepped to, else Kodi's."""
    def var(name, stepped, kodi):
        return ('    <variable name="%s">\n        <value condition="%s">$INFO[%s]</value>\n'
                '        <value>%s</value>\n    </variable>\n' % (name, BANNER_STEPPED, STEPPED % stepped, kodi))
    # Live TV's backgrounds, the overlay's shade and the notes' panel: one navy
    # glass (LIVE_GLASS), the mini TV guide's, everywhere while watching (the
    # programme's tint until 2026-11-27); the notes' label white on it.
    tint = ('    <variable name="SiloLiveTint">\n        <value>%s</value>\n    </variable>\n' % LIVE_GLASS +
            '    <variable name="SiloNoteTint">\n        <value>%s</value>\n    </variable>\n' % LIVE_GLASS +
            '    <variable name="SiloNoteLabel">\n        <value>FFEDEDED</value>\n    </variable>\n')
    return (tint + var('SiloBannerTitle', 'title', '$INFO[VideoPlayer.Title]') +
            var('SiloBannerTimes', 'times', '$INFO[VideoPlayer.StartTime]$INFO[VideoPlayer.EndTime, — ,]') +
            var('SiloBannerPlot', 'plot', '$INFO[VideoPlayer.Plot]') +
            var('SiloBannerPicture', 'picture', '$INFO[Window(Home).Property(silokodi.tv.banner_picture)]') +
            var('SiloBannerLogo', 'logo', '$INFO[Player.Icon]') +
            ''.join(var('SiloBannerNext%d%s' % (n, key.title()), 'next%d.%s' % (n, key),
                        '$INFO[Window(Home).Property(silokodi.tv.next%d.%s)]' % (n, key))
                    for n in (1, 2) for key in ('title', 'time', 'picture')) +
            '    <variable name="SiloBannerAction">\n' + ''.join(
                '        <value condition="String.IsEqual(%s,%s)">%s</value>\n' % (HINT, h, a) for h, a in HINT_ACTIONS) +
            '    </variable>\n' +
            '    <variable name="SiloBannerChannelName">\n        <value condition="%s">$INFO[%s]</value>\n'
            '        <value>$INFO[VideoPlayer.ChannelName]</value>\n    </variable>\n' % (BANNER_STEPPED, STEPPED % 'channel') +
            # Sky's time left: "55m left", "1h 20m left".
            '    <variable name="SiloBannerLeft">\n'
            '        <value condition="Integer.IsGreater(PVR.EpgEventRemainingTime(h),0) + Integer.IsGreater(PVR.EpgEventRemainingTime(m),0)">$INFO[PVR.EpgEventRemainingTime(h)]h $INFO[PVR.EpgEventRemainingTime(m)]m left</value>\n'
            '        <value condition="Integer.IsGreater(PVR.EpgEventRemainingTime(h),0)">$INFO[PVR.EpgEventRemainingTime(h)]h left</value>\n'
            '        <value condition="!String.IsEmpty(PVR.EpgEventRemainingTime(m))">$INFO[PVR.EpgEventRemainingTime(m)]m left</value>\n'
            '    </variable>\n')


def stream_variables():
    fps = ''.join('        <value condition="String.StartsWith(Player.Process(videofps),%s)">%s</value>\n' % pair for pair in FPS)
    # TiviMate's names: 4K, FHD (1080), HD (720), SD; STEREO for 2.0.
    return ('    <variable name="SiloBannerQuality">\n'  # a browsed channel's: the playlist's UHD ones (KodiConnectForSilo's tv.uhd)
            '        <value condition="Player.ChannelPreviewActive + String.Contains(Window(Home).Property(silokodi.tv.uhd),VideoPlayer.ChannelName)">UHD</value>\n'
            '        <value condition="Player.ChannelPreviewActive">HD</value>\n'
            '        <value>$VAR[SiloLiveQuality]</value>\n'
            '    </variable>\n'
            '    <variable name="SiloLiveQuality">\n'  # Sky's badge: UHD, HD or SD
            '        <value condition="String.IsEqual(VideoPlayer.VideoResolution,4K)">UHD</value>\n'
            '        <value condition="String.IsEqual(VideoPlayer.VideoResolution,1080) | String.IsEqual(VideoPlayer.VideoResolution,720)">HD</value>\n'
            '        <value>SD</value>\n'
            '    </variable>\n'
            '    <variable name="SiloLiveFps">\n' + fps + '    </variable>\n'
            '    <variable name="SiloLiveHdr">\n'
            '        <value condition="String.IsEqual(VideoPlayer.HdrType,dolbyvision)">DOLBY VISION</value>\n'
            '        <value condition="String.IsEqual(VideoPlayer.HdrType,hdr10plus)">HDR10+</value>\n'
            '        <value condition="String.IsEqual(VideoPlayer.HdrType,hdr10)">HDR10</value>\n'
            '        <value condition="String.IsEqual(VideoPlayer.HdrType,hlg)">HLG</value>\n'
            '        <value>[UPPERCASE]$INFO[VideoPlayer.HdrType][/UPPERCASE]</value>\n'
            '    </variable>\n'
            '    <variable name="SiloLiveAudio">\n'
            '        <value condition="Integer.IsEqual(VideoPlayer.AudioChannels,1)">MONO</value>\n'
            '        <value condition="Integer.IsEqual(VideoPlayer.AudioChannels,2)">STEREO</value>\n'
            '        <value condition="Integer.IsEqual(VideoPlayer.AudioChannels,6)">5.1</value>\n'
            '        <value condition="Integer.IsEqual(VideoPlayer.AudioChannels,8)">7.1</value>\n'
            '        <value>$INFO[VideoPlayer.AudioChannels,, CH]</value>\n'
            '    </variable>\n')


def corners():
    """The playing channel's group at the top left and the time at the right, as TiviMate's."""
    return '''
            <control type="label">
                <left>88</left><top>40</top><width>900</width><height>56</height>
                <font>silo_meta</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[VideoPlayer.ChannelGroup]</label>
            </control>
            <control type="label">
                <right>88</right><top>40</top><width>600</width><height>56</height>
                <align>right</align>
                <font>silo_meta</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[System.Date(ddd d mmm)]$INFO[System.Time,  ·  ,]</label>
            </control>''' % {'text': TEXT}


def banner():
    """Live TV's banner (a channel change, Info) in Kodi's seek bar window,
    as TiviMate's in Silo's look; Estuary's stays for its own OSD."""
    return '''		<!-- Silo Skyline Live TV banner (tools/build_tv.py) -->
		<control type="group">
			<!-- Not under the banner window (1183, Left/Right), which draws its own. -->
			<visible>VideoPlayer.Content(LiveTV) + [Player.ShowInfo | Window.IsActive(fullscreeninfo) | Player.ChannelPreviewActive] + !%(hidden)s + !Window.IsActive(videoosd) + !Window.IsActive(pvrosdchannels) + !Window.IsActive(%(ok)d) + !Window.IsActive(%(mini)d) + !Window.IsActive(%(banner_window)d)</visible>
			<animation effect="slide" start="0,120" end="0,0" time="220" tween="cubic" easing="out">Visible</animation>
			<animation effect="fade" start="100" end="0" time="160">Hidden</animation>
			<!-- As Sky's: a light fade under the banner, no black band, nothing at the top. -->
			<control type="image">
				<left>0</left><top>560</top><width>1920</width><height>520</height>
				<texture colordiffuse="B3FFFFFF">silo/scrim_bottom.png</texture>
			</control>%(info)s
		</control>
		<!-- end Silo Skyline Live TV banner -->
''' % {'ok': OK_ID, 'mini': MINI_ID, 'banner_window': BANNER_WINDOW, 'info': sky_banner(), 'hidden': LIVE_HIDDEN}


TIMER_START, TIMER_END = '    <!-- Silo Skyline TV (tools/build_tv.py) -->\n', '    <!-- end Silo Skyline TV -->\n'
# The OK screen closes after 5 s without a key (TiviMate: 3 s, too quick from the sofa).
TIMERS = '''    <!-- Left and Right in Live TV (KodiConnectForSilo's keymap sets silo.live.step),
         while watching, the Live TV overlay (window 1198) on its recent channels, the channel
         watched before selected: OK switches to it (a new silokodi.recent_changed reloads the row,
         so it starts on the first tile in the current order, whatever switched
         the channel); with the banner up (Info or browsing), the banner's
         programmes, as Sky Stream's: note the
         channel it shows, open Skyline's banner window (it holds the keys after)
         and step. -->
    <!-- More than a minute behind live (catch-up, or live TV paused or rewound;
         PVR.TimeShiftOffset is m:ss under an hour, so "00:" is under a minute):
         Left / Right go 10 seconds back or 30 on, as Sky's, rather than the
         overlay and the mini guide. -->
    <!-- OK in the TV guide (KodiConnectForSilo's keymap sets silo.guide.ok): a finished
         BBC programme with no catch-up plays from BBC iPlayer (iplayer.py, by channel and
         start; iPlayer WWW plays it), anything else Kodi's own OK. -->
    <timer>
        <name>silo_guide_ok</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.guide.ok),1)</start>
        <onstart>ClearProperty(silo.guide.ok,home)</onstart>
        <onstart condition="%(grid_iplayer)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=iplayer_epg&amp;channel=$INFO[ListItem.ChannelName]&amp;date=$INFO[ListItem.Date])</onstart>
        <onstart condition="!%(grid_iplayer)s">Action(Select)</onstart>
        <stop>true</stop>
    </timer>
    <!-- Menu (KodiConnectForSilo's keymaps set silo.live.menu and silo.guide.menu): the
         options panel (window 1182, KodiConnectForSilo's options) for the banner's
         stepped programme, else the one on now on the channel shown (browsing) or
         playing; in the guide the programme focused. -->
    <timer>
        <name>silo_live_menu</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.live.menu),1)</start>
        <onstart>ClearProperty(silo.live.menu,home)</onstart>
        <onstart condition="%(stepped)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=options&amp;stepped=1)</onstart>
        <onstart condition="!%(stepped)s + !Window.IsActive(%(window)d) + !Window.IsActive(%(mini)d)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=options)</onstart>
        <stop>true</stop>
    </timer>
    <timer>
        <name>silo_guide_menu</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.guide.menu),1)</start>
        <onstart>ClearProperty(silo.guide.menu,home)</onstart>
        <onstart condition="Control.HasFocus(%(grid)d)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=options&amp;channel=$INFO[ListItem.ChannelName]&amp;date=$INFO[ListItem.Date])</onstart>
        <onstart condition="!Control.HasFocus(%(grid)d)">Action(ContextMenu)</onstart>
        <stop>true</stop>
    </timer>
    <!-- Held Left / Right (silo.live.step -2 / 2): skip 5 minutes back or on, as Sky's.
         Every Live TV seek goes through KodiConnectForSilo's tv_seek, which lands on
         a whole minute: the provider's catch-up starts only on whole minutes, and a
         seek between them reopened the stream two or three times, black meanwhile. -->
    <timer>
        <name>silo_live_skip_back</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.live.step),-2)</start>
        <onstart>ClearProperty(silo.live.step,home)</onstart>
        <onstart>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_seek&amp;by=-300)</onstart>
        <stop>true</stop>
    </timer>
    <!-- The overlay bar's scrub target (KodiConnectForSilo's tv_scrub): jump there
         once keys stop for 2 s (OK jumps at once). -->
    <timer>
        <name>silo_scrub_go</name>
        <start reset="true">!String.IsEmpty(Window(Home).Property(silo.scrub)) + System.IdleTime(2)</start>
        <onstart>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_scrub&amp;go=1)</onstart>
        <stop>true</stop>
    </timer>
    <timer>
        <name>silo_live_skip_on</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.live.step),2)</start>
        <onstart>ClearProperty(silo.live.step,home)</onstart>
        <onstart>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_seek&amp;by=300)</onstart>
        <stop>true</stop>
    </timer>
    <!-- Back hid Kodi's banner (window 1188 or 1183 noted the channel in
         silo.live.hidden; Kodi's banner can't be closed early, only timed, by
         Display channel info): once Kodi's own has gone, forget it. Browsing
         to another channel shows the banner again (the names differ). -->
    <timer>
        <name>silo_live_switch_seen</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silokodi.live.switched),1) + Player.ShowInfo</start>
        <onstart>SetProperty(silokodi.live.switched,2,home)</onstart>
        <stop>true</stop>
    </timer>
    <timer>
        <name>silo_live_switch_end</name>
        <start reset="true">!String.IsEmpty(Window(Home).Property(silokodi.live.switched)) + [Player.ChannelPreviewActive | [String.IsEqual(Window(Home).Property(silokodi.live.switched),2) + !Player.ShowInfo]]</start>
        <onstart>ClearProperty(silokodi.live.switched,home)</onstart>
        <stop>true</stop>
    </timer>
    <!-- The Live TV overlay (OK, Left/Right) closes after %(idle)d s without a key, unless paused. -->
    <timer>
        <name>silo_recent_idle</name>
        <start reset="true">Window.IsActive(%(window)d) + System.IdleTime(%(idle)d) + !Player.Paused</start>
        <onstart>Dialog.Close(%(window)d)</onstart>
        <stop>true</stop>
    </timer>
    <!-- Kodi keeps a reloaded list on the item it had, so the row would open on
         the tile chosen last time: once loaded, the first tile (the channel
         watched before), then play/pause unless Left/Right opened it. The row stays
         unseen until then (card_row). -->
    <timer>
        <name>silo_recent_first</name>
        <start reset="true">Window.IsActive(%(window)d) + Integer.IsGreater(Container(%(list)d).NumItems,0) + String.IsEmpty(Window(Home).Property(silo.recent.placed))</start>
        <onstart>SetFocus(%(list)d,0,absolute)</onstart>
        <onstart condition="!String.IsEqual(Window(Home).Property(silo.ok.from),row)">SetFocus(%(play)d)</onstart>
        <onstart>SetProperty(silo.recent.placed,1,home)</onstart>
        <stop>true</stop>
    </timer>
    <!-- The mini TV guide (Right) closes after %(mini_idle)d s without a key. -->
    <timer>
        <name>silo_mini_idle</name>
        <start reset="true">Window.IsActive(%(mini)d) + System.IdleTime(%(mini_idle)d)</start>
        <onstart>Dialog.Close(%(mini)d)</onstart>
        <stop>true</stop>
    </timer>
    <timer>
        <name>silo_live_unhide</name>
        <start reset="true">!String.IsEmpty(Window(Home).Property(silo.live.hidden)) + !Player.ShowInfo + !Player.ChannelPreviewActive</start>
        <onstart>ClearProperty(silo.live.hidden,home)</onstart>
        <stop>true</stop>
    </timer>
    <timer>
        <name>silo_live_left</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.live.step),-1)</start>
        <onstart>ClearProperty(silo.live.step,home)</onstart>
        <onstart condition="!%(banner_up)s + !%(behind)s">SetProperty(silo.ok.from,row,home)</onstart>
        <onstart condition="!%(banner_up)s + !%(behind)s">ActivateWindow(%(window)d)</onstart>
        <onstart condition="!%(banner_up)s + %(behind)s + !Window.IsActive(%(window)d)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_seek&amp;by=-10)</onstart>
        <onstart condition="%(banner_up)s + !Window.IsActive(%(banner_window)d)">SetProperty(silo.live.for,$INFO[VideoPlayer.ChannelName],home)</onstart>
        <onstart condition="%(banner_up)s + !Window.IsActive(%(banner_window)d)">ActivateWindow(%(banner_window)d)</onstart>
        <onstart condition="%(banner_up)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=banner_step&amp;dir=-1)</onstart>
        <stop>true</stop>
    </timer>
    <timer>
        <name>silo_live_right</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.live.step),1)</start>
        <onstart>ClearProperty(silo.live.step,home)</onstart>
        <onstart condition="!%(banner_up)s + !%(behind)s">ActivateWindow(%(mini)d)</onstart>
        <onstart condition="!%(banner_up)s + %(behind)s + !Window.IsActive(%(mini)d)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_seek&amp;by=30)</onstart>
        <onstart condition="%(banner_up)s + !Window.IsActive(%(banner_window)d)">SetProperty(silo.live.for,$INFO[VideoPlayer.ChannelName],home)</onstart>
        <onstart condition="%(banner_up)s + !Window.IsActive(%(banner_window)d)">ActivateWindow(%(banner_window)d)</onstart>
        <onstart condition="%(banner_up)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=banner_step&amp;dir=1)</onstart>
        <stop>true</stop>
    </timer>
    <!-- Long OK in Live TV (KodiConnectForSilo's keymap sets silo.live.longok):
         the OK screen's channel menu (Remove from recent channels) while it's
         open, else the TV guide. The keymap's Live TV section catches long OK
         in the OK screen too, so it can't tell them apart itself. -->
    <timer>
        <name>silo_live_longok</name>
        <start reset="true">String.IsEqual(Window(Home).Property(silo.live.longok),1)</start>
        <onstart>ClearProperty(silo.live.longok,home)</onstart>
        <onstart condition="Window.IsActive(%(window)d)">Action(ContextMenu)</onstart>
        <onstart condition="!Window.IsActive(%(window)d)">ActivateWindow(TVGuide)</onstart>
        <stop>true</stop>
    </timer>
    <!-- The guide opens on its restart row (the window's default); with no cards
         once it has loaded, nothing can have focus there: the grid. -->
    <timer>
        <name>silo_guide_rail</name>
        <start reset="true">Window.IsActive(tvguide) + !Control.HasFocus(%(rail)d) + !Control.HasFocus(%(grid)d) + !ControlGroup(%(guide_days)d).HasFocus() + Integer.IsEqual(Container(%(rail)d).NumItems,0)</start>
        <onstart>SetFocus(%(grid)d)</onstart>
        <stop>true</stop>
    </timer>
'''


def add_timers():
    write_section(os.path.join(ROOT, 'xml', 'Timers.xml'), TIMER_START, TIMER_END,
                  TIMER_START + TIMERS % {'grid': GRID_ID, 'banner_up': BANNER_UP, 'stepped': BANNER_STEPPED, 'rail': RAIL_ID, 'banner_window': BANNER_WINDOW, 'window': OK_ID, 'list': RECENT_LIST, 'idle': OVERLAY_IDLE, 'play': PLAY_PAUSE, 'mini': MINI_ID, 'mini_list': MINI_LIST, 'mini_idle': MINI_IDLE, 'sched': SCHEDULE_ID, 'days': DAYS_ID, 'guide_days': GUIDE_DAYS_ID, 'controls': CONTROLS, 'behind': BEHIND_LIVE,
                  # The selected programme is ListItem: in the guide's grid Container(51).ListItem is the
                  # channel's programme on now, not the one selected.
                  'grid_iplayer': '[Control.HasFocus(%d) + %s]' % (GRID_ID, IPLAYER_ONLY)}
                  + TIMER_END, '</timers>')


def add_banner():
    write_section(os.path.join(ROOT, 'xml', 'DialogSeekBar.xml'), '<!-- Silo Skyline Live TV banner (tools/build_tv.py) -->',
                  '<!-- end Silo Skyline Live TV banner -->', banner(), '\t<controls>', before=False)


PANEL = '272A30'             # the panels' grey: the programme card's (silo/menu_panel.png), as TiviMate's match
OK_ID = 1198                 # OK in Live TV: what's on and the playback buttons
RECENT_LIST = 5600
CONTROLS = 5610               # the OK screen's playback bar (Up from the tiles)
# The OK screen's row of channels, as TiviMate's: compact tiles at the bottom.
TILE_W, TILE_GAP = 290, 20
TILE_PIC_H = TILE_W * 9 // 16  # the tile's picture, 16:9, with what's on under it
TILE_H = TILE_PIC_H + 49
# The row's top: what's on under the pictures ends where the banner's and the
# OK screen's card does (SKY_Y + SKY_H, 36 from the bottom).
ROW_Y = SKY_Y + SKY_H - (TILE_PIC_H + 40)


SCHEDULE_ID, DAYS_ID = 14, 13


def build_quick_guide():
    """Kodi's channel list while Live TV plays (DialogPVRChannelsOSD: the C
    key, a Playlist button, Estuary's OSD Channels button) opens the TV guide
    instead. It was TiviMate's quick guide (channels, their schedule and
    days); retired 2026-11-25 for the TV guide, which marks the playing
    channel and restarts what's on."""
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. -->
<window>
    <onload>Dialog.Close(pvrosdchannels,true)</onload>
    <onload>ActivateWindow(TVGuide)</onload>
    <controls />
</window>
'''


# TiviMate's playback bar (Up from the OK screen's tiles), over the shade:
# the time at the left, the transport buttons in the middle, restart and
# LIVE at the right; the information block moves down to it and the tiles
# peek out below. Positions from TiviMate's screen at 1080p.
BAND_Y, BAND_H = 885, 108
BUTTON = 84
RESTART, LIVE_BUTTON = 5617, 5618
# Back to live also plays again if paused (TiviMate's).
UNPAUSE = '<onclick condition="Player.Paused">PlayerControl(Play)</onclick>'


def round_button(control_id, icons, action, left, right, caption='', x=None, live=False, down=None):
    """A round button: a white disc with a dark icon when focused, else the
    icon in white, and its caption, if any, under it while focused (TiviMate's). Its
    neighbours are named (Kodi doesn't step between buttons nested in a
    grouplist's groups). live: TiviMate's outlined LIVE tag for its icon."""
    lit = 'Control.HasFocus(%d)' % control_id
    if live:
        icons = ()
    images = ''.join('''
                        <control type="image">
                            <left>22</left><top>22</top><width>40</width><height>40</height>
                            <texture colordiffuse="%(colour)s">%(icon)s</texture>
                            <visible>%(visible)s</visible>
                        </control>''' % {'icon': icon, 'colour': colour,
                                        'visible': ' + '.join(part for part in (when, shown) if part)}
                     for icon, shown in icons for colour, when in (('FF000000', lit), (TEXT, '!' + lit)))
    if live:
        images = ''.join('''
                        <control type="image">
                            <left>13</left><top>27</top><width>58</width><height>30</height>
                            <texture border="8" colordiffuse="%(colour)s">silo/badge_outline.png</texture>
                            <visible>%(when)s</visible>
                        </control>
                        <control type="label">
                            <left>13</left><top>27</top><width>58</width><height>30</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_badge</font>
                            <textcolor>%(colour)s</textcolor>
                            <label>LIVE</label>
                            <visible>%(when)s</visible>
                        </control>''' % {'colour': colour, 'when': when}
                         for colour, when in (('FF000000', lit), (TEXT, '!' + lit)))
    if caption:
        images += '''
                        <control type="label">
                            <left>-60</left><top>%(y)d</top><width>%(w)d</width><height>34</height>
                            <align>center</align>
                            <font>silo_detail</font>
                            <textcolor>%(text)s</textcolor>
                            <label>%(caption)s</label>
                            <visible>%(lit)s</visible>
                        </control>''' % {'y': BUTTON + 6, 'w': BUTTON + 120, 'text': TEXT, 'caption': caption, 'lit': lit}
    extra = UNPAUSE if action == 'PVR.SeekPercentage(100)' else ''
    return '''
                    <control type="group">%(pos)s
                        <width>%(b)d</width><height>%(b)d</height>
                        <control type="button" id="%(id)d">
                            <width>%(b)d</width><height>%(b)d</height>
                            <texturefocus colordiffuse="%(text)s">silo/round_button.png</texturefocus>
                            <texturenofocus />
                            <onleft>%(left)s</onleft>
                            <onright>%(right)s</onright>
                            <onup>noop</onup>
                            <ondown>%(list)s</ondown>
                            <onclick>%(action)s</onclick>%(extra)s
                        </control>%(images)s
                    </control>''' % {'id': control_id, 'action': action, 'text': TEXT, 'images': images, 'b': BUTTON,
                                     'left': left, 'right': right, 'list': RECENT_LIST if down is None else down, 'extra': extra,
                                     'pos': '\n                        <left>%d</left>' % x if x is not None else ''}


def recent_card(focused, list_id=None, w=None):
    """A recently watched channel: the programme's picture (Sky's) with the
    channel's logo at the top left, LIVE at the top right, and what's on over
    a dark foot shade above how far through; with no picture, the logo on
    the panel."""
    from skyline_common import focus_sheen, focus_zoom
    w = w or TILE_W  # the card's width; its picture is 16:9
    LOGO_H = 52 if w >= 500 else 40  # the channel's logo, larger on the overlay's big cards
    ph = w * 9 // 16
    lit = 'Control.HasFocus(%d)' % (list_id or RECENT_LIST)
    has = '!String.IsEmpty(ListItem.Property(silo.picture))'
    return '''
                <control type="group">%(zoom)s
                    <control type="image">
                        <width>%(w)d</width><height>%(ph)d</height>
                        <texture diffuse="silo/card_landscape_mask.png" colordiffuse="E6%(panel)s">colors/white.png</texture>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(ph)d</height>
                        <aspectratio>scale</aspectratio>
                        <texture background="true" diffuse="silo/card_landscape_mask.png">$INFO[ListItem.Property(silo.picture)]</texture>
                        <visible>%(has)s</visible>
                    </control>
                    <!-- Shades for what's on the picture: the logo at the top, the title at the foot. -->
                    <!-- Each the picture's own size and mask, so their corners are its corners. -->
                    <control type="image">
                        <width>%(w)d</width><height>%(ph)d</height>
                        <texture flipy="true" diffuse="silo/card_landscape_mask.png" colordiffuse="99FFFFFF">silo/card_scrim.png</texture>
                        <visible>%(has)s</visible>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(ph)d</height>
                        <texture diffuse="silo/card_landscape_mask.png">silo/card_scrim.png</texture>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(ph)d</height>
                        <texture diffuse="silo/card_landscape_mask.png">silo/card_scrim.png</texture>
                    </control>
                    <control type="image">
                        <left>16</left><top>14</top><width>%(logo_w)d</width><height>%(logo_h)d</height>
                        <aspectratio align="left" aligny="top">keep</aspectratio>
                        <texture>$INFO[ListItem.Icon]</texture>
                        <visible>%(has)s</visible>
                    </control>
                    <control type="image">
                        <left>22</left><top>16</top><width>%(lw)d</width><height>%(lh)d</height>
                        <aspectratio>keep</aspectratio>
                        <texture fallback="DefaultTVShows.png">$INFO[ListItem.Icon]</texture>
                        <visible>!%(has)s</visible>
                    </control>
                    <control type="group">
                        <left>%(live_x)d</left><top>14</top>%(live)s
                    </control>
                    <control type="progress">
                        <left>16</left><top>%(bar)d</top><width>%(bw)d</width><height>5</height>
                        <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                        <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                        <info>ListItem.Property(silo.progress)</info>
                        <visible>Integer.IsGreater(ListItem.Property(silo.progress),0)</visible>
                    </control>%(sheen)s
                    <control type="label">
                        <left>16</left><top>%(ty)d</top><width>%(tw)d</width><height>34</height>
                        <aligny>center</aligny>
                        <font>silo_card_title</font>
                        <textcolor>%(colour)s</textcolor>
                        <selectedcolor>%(colour)s</selectedcolor>
                        <shadowcolor>CC000000</shadowcolor>
                        <label>$INFO[ListItem.Property(silo.now)]</label>
                    </control>
                </control>''' % {'zoom': focus_zoom(lit, 16) if focused else '', 'w': w, 'ph': ph,
                                  'panel': PANEL, 'lw': w - 44, 'lh': ph - 90, 'has': has,
                                  'logo_w': LOGO_H * 29 // 10, 'logo_h': LOGO_H, 'bar': ph - 16, 'bw': w - 32,
                                  'tw': w - 32, 'ty': ph - 16 - 10 - 34, 'text': TEXT,
                                  'live_x': w - 14 - 60,
                                  'live': live_badge('String.IsEqual(ListItem.Property(silo.live),1)'),
                                  # Over the picture itself: focus_sheen sits 6 px in, as the
                                  # home cards' art does, which left its rim hanging below these.
                                  'sheen': focus_sheen(w, ph, 'silo/card_landscape_mask.png',
                                                       'silo/card_landscape_rim.png', lit, 16).replace(
                                      '<left>6</left><top>6</top>', '<left>0</left><top>0</top>', 1)
                                  if focused else '',
                                  'colour': 'FFFFFFFF' if focused else 'E6FFFFFF'}


# Live TV's one background while watching: the mini TV guide's panel, the
# banner's card, the overlay's shade and the notes' panel (the banner's
# frosted blue-grey glass).
# The banner's card, as Sky Stream's: a frosted blue-grey glass (Sky's lifts
# a calm picture at about a quarter; at that, a busy one showed through the
# text, so a darker blue-grey at half), over the window's dark fade.
from glass import GLASS as BANNER_GLASS  # noqa: E402 (tools/glass.py: the one recipe)
LIVE_GLASS = BANNER_GLASS  # the banner's frosted blue-grey everywhere (80 per cent navy until 2026-11-27)

NEXT_UP = '!String.IsEmpty(Window(Home).Property(silokodi.next.title))'
NOTES_ID = 1182  # the notes' dialog
NOTE_W, NOTE_X, NOTE_Y = 640, 88, 120  # under the banner's clock, top right
NOTES_START, NOTES_END = '\t\t<!-- Silo Skyline Live TV notes (tools/build_tv.py) -->\n', '\t\t<!-- end Silo Skyline Live TV notes -->\n'


def live_notes():
    """Sky's Coming up next over full-screen Live TV, top right (KodiConnectForSilo's
    liveprompts.py says when), in a programme's last two minutes (window %d:
    the Live TV overlay, which hides it). Not over the menus
    Live TV opens, nor while browsing channels. A dialog of their own: drawn
    in Kodi's player window (VideoFullScreen.xml), they never showed. On the
    skin's glass (menu_panel.png, themed), as the player's other panels.""" % OK_ID
    hidden = ('VideoPlayer.Content(LiveTV) + !Player.ChannelPreviewActive + !Window.IsActive(videoosd) + '
              '!Window.IsActive(pvrosdchannels) + !Window.IsActive(%d) + !Window.IsActive(%d) + !Window.IsActive(%d) + '
              '!Window.IsActive(tvguide)' % (OK_ID, MINI_ID, BANNER_WINDOW))
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. -->
<!-- Kodi opens and closes this dialog by its visible condition; with nothing
     to focus, the keys go on to the player. -->
<window type="dialog" id="%(id)d">
	<visible>Window.IsActive(fullscreenvideo) + VideoPlayer.Content(LiveTV) + %(next)s</visible>
	<zorder>1</zorder>
	<controls>
		<control type="group">
			<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>150</height>
			<visible>%(hidden)s + %(next)s</visible>
			<animation effect="slide" start="0,-40" end="0,0" time="220" tween="cubic" easing="out">Visible</animation>
			<animation effect="fade" start="0" end="100" time="220">Visible</animation>
			<animation effect="fade" start="100" end="0" time="160">Hidden</animation>
			<!-- Live TV's navy glass (LIVE_GLASS), as the banner's and the overlay's. -->
			<control type="image">
				<width>%(w)d</width><height>150</height>
				<texture border="28" colordiffuse="$VAR[SiloNoteTint]">silo/menu_panel.png</texture>
			</control>
			<!-- The next programme's picture, else the channel's logo. -->
			<control type="image">
				<left>20</left><top>20</top><width>196</width><height>110</height>
				<aspectratio>keep</aspectratio>
				<texture>$INFO[Player.Icon]</texture>
				<visible>String.IsEmpty(Window(Home).Property(silokodi.next.picture))</visible>
			</control>
			<control type="image">
				<left>20</left><top>20</top><width>196</width><height>110</height>
				<aspectratio>scale</aspectratio>
				<texture background="true">$INFO[Window(Home).Property(silokodi.next.picture)]</texture>
			</control>
			<control type="label">
				<left>240</left><top>18</top><width>%(nw)d</width><height>34</height>
				<font>silo_card_sub</font>
				<textcolor>$VAR[SiloNoteLabel]</textcolor>
				<label>COMING UP NEXT</label>
			</control>
			<control type="label">
				<left>240</left><top>52</top><width>%(nw)d</width><height>44</height>
				<font>silo_card_title</font>
				<textcolor>%(text)s</textcolor>
				<label>$INFO[Window(Home).Property(silokodi.next.title)]</label>
			</control>
			<control type="label">
				<left>240</left><top>96</top><width>%(nw)d</width><height>36</height>
				<font>silo_card_sub</font>
				<textcolor>%(dim)s</textcolor>
				<label>$INFO[Window(Home).Property(silokodi.next.time),at ,]</label>
			</control>
		</control>
	</controls>
</window>
''' % {'id': NOTES_ID, 'x': 1920 - NOTE_X - NOTE_W, 'y': NOTE_Y, 'w': NOTE_W, 'nw': NOTE_W - 264, 'hidden': hidden,
       'next': NEXT_UP, 'text': TEXT, 'dim': HINT_DIM}


def add_live_notes():
    # Once drawn in VideoFullScreen.xml: Kodi's player window drew none of it.
    remove_section(os.path.join(ROOT, 'xml', 'VideoFullScreen.xml'), NOTES_START, NOTES_END)
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloLiveNotes.xml' % NOTES_ID), 'w', encoding='utf-8') as handle:
        handle.write(live_notes())


# OK, Left or Right in Live TV, as YouTube's player (option C, 2026-11-26): what's
# on at the top, the progress bar, the buttons (Restart and Live, previous /
# play-pause / next channel, Guide and Options), then chips that switch the
# row of cards below between Recent, On now and Coming up on this channel.
# OK opens it on play/pause, Left/Right on the recent channels (the one
# watched before first). It closes after OVERLAY_IDLE s without a key unless
# paused. Browsing channels (Up/Down) OK watches the one shown; on a programme
# Left/Right stepped to, OK plays it from catch-up or sets its reminder: not this.
OVERLAY_IDLE = 6
PLAY_PAUSE, PREV_CHANNEL, NEXT_CHANNEL = 5613, 5611, 5614
RESTART_PILL, LIVE_PILL, GUIDE_PILL, OPTIONS_PILL = 5615, 5616, 5617, 5619
SEEK_BAR = 5630
CHIPS = ((5620, 'Recent', 'recent', 5600, 'recent_channels'),
         (5621, 'On now', 'now', 5601, 'on_now_channels'),
         (5622, 'Coming up', 'next', 5602, 'next_on'))
OK_FIRST = PLAY_PAUSE
ROW_PROP = 'Window(Home).Property(silo.ok.row)'
# chips: the row below switched by chips (Recent / On now / Coming up);
# peek (YouTube's): Recent only, its cards' tops peeking at the foot under
# controls that sit low; Down into them slides the controls off the top and
# the cards up into view, larger (about three and a half across).
OVERLAY_STYLE = os.environ.get('SILO_OVERLAY', 'peek')  # peek since 2026-11-26 (0.30.0)
PEEK = OVERLAY_STYLE == 'peek'
if PEEK:
    # As YouTube's player at 1080p: the bar at 713, the buttons round 790,
    # three cards across the margins (552 wide, 36 apart) peeking from 897.
    TITLE_Y, BAR_Y, BUTTONS_Y, CHIPS_Y = 100, 713, 748, 0
    PEEK_W, PEEK_GAP = 552, 36
    CARDS_Y = 897
    # The rows stack below (Recent, On now, Coming up), PEEK_STEP apart; Down
    # moves the stack up so the row with focus has its cards' top at PEEK_TOP,
    # the next row's name peeking at the foot.
    PEEK_CARD_H = PEEK_W * 9 // 16 + 49
    # The row's pictures end where the banner's card does (36 from the bottom).
    PEEK_STEP, PEEK_TOP = PEEK_CARD_H + 90, SKY_Y + SKY_H - PEEK_W * 9 // 16
else:
    TITLE_Y, BAR_Y, BUTTONS_Y, CHIPS_Y = 70, 580, 620, 764
    CARDS_Y = CHIPS_Y + 64
PILL = 64


def row_shown(key):
    """The chips' row: Recent unless another chip chose it."""
    if key == 'recent':
        return '[String.IsEmpty(%s) | String.IsEqual(%s,recent)]' % (ROW_PROP, ROW_PROP)
    return 'String.IsEqual(%s,%s)' % (ROW_PROP, key)


def opened_by(label):
    """How much wider a pill opens for its name (as the info page's: silo_tab, ~16 px a character)."""
    return 16 * len(label) + 30


PILL_XML = """
            <control type="group">
                <left>%(x)d</left><top>%(y)d</top><width>%(p)d</width><height>%(p)d</height>%(slides)s
                <control type="button" id="%(id)d">
                    <width>%(p)d</width><height>%(p)d</height>
                    <label />
                    <texturefocus />
                    <texturenofocus border="32" colordiffuse="33FFFFFF">silo/pill_32.png</texturenofocus>
                    <onleft>%(left)s</onleft><onright>%(right)s</onright>
                    <onup>%(up)s</onup>%(down)s%(clicks)s
                </control>
                <control type="group">
                    <visible>%(lit)s</visible>
                    <animation effect="zoom" start="40,100" end="100,100" center="0,32" time="180" tween="sine" easing="out">Visible</animation>
                    <control type="image">
                        <width>%(open_w)d</width><height>%(p)d</height>
                        <texture border="32" colordiffuse="%(text)s">silo/pill_32.png</texture>
                    </control>
                    <control type="label">
                        <left>62</left><width>%(label_w)d</width><height>%(p)d</height>
                        <aligny>center</aligny>
                        <font>silo_tab</font>
                        <textcolor>FF000000</textcolor>
                        <label>%(name)s</label>
                    </control>
                </control>
                <control type="image">
                    <left>16</left><top>16</top><width>32</width><height>32</height>
                    <texture colordiffuse="FF000000">%(icon)s</texture>
                    <visible>%(lit)s</visible>
                </control>
                <control type="image">
                    <left>16</left><top>16</top><width>32</width><height>32</height>
                    <texture colordiffuse="%(text)s">%(icon)s</texture>
                    <visible>!%(lit)s</visible>
                </control>
            </control>"""


def pill_button(control_id, icon, label, onclick, x, left, right, up, down, after=()):
    """The info page's round icon: with focus, a white pill with its name.
    onclick: [(action, condition or '')]. after: the buttons before it in
    its group, whose pills push it along."""
    lit = 'Control.HasFocus(%d)' % control_id
    slides = ''.join('\n                <animation effect="slide" end="%d,0" time="180" tween="sine" easing="out" '
                     'condition="Control.HasFocus(%d)">Conditional</animation>' % (opened_by(name), other)
                     for other, name in after)
    clicks = ''.join('\n                    <onclick%s>%s</onclick>' % (' condition="%s"' % when if when else '', action)
                     for action, when in onclick)
    return PILL_XML % {'id': control_id, 'x': x, 'y': BUTTONS_Y + (BUTTON - PILL) // 2, 'p': PILL, 'slides': slides,
                       'left': left, 'right': right, 'up': up, 'down': down, 'clicks': clicks, 'lit': lit,
                       'icon': icon, 'text': TEXT, 'name': label,
                       'open_w': PILL + opened_by(label), 'label_w': opened_by(label) - 4}


def down_to_row():
    """Down from the buttons: the chip of the row shown (peek: the recent row)."""
    if PEEK:  # always the first card: the row reloads as the overlay opens, and Kodi
        # keeps the card it had selected, wherever the new order put it
        return '\n                    <ondown>SetFocus(%d,0,absolute)</ondown>' % CHIPS[0][3]
    return ''.join('\n                    <ondown condition="%s">%d</ondown>' % (row_shown(key), chip_id)
                   for chip_id, _, key, _, _ in CHIPS)


CHIP_XML = """
            <control type="group">
                <width>%(w)d</width><height>48</height>
                <control type="image">
                    <width>%(w)d</width><height>48</height>
                    <texture border="24" colordiffuse="%(text)s">silo/pill_24.png</texture>
                    <visible>Control.HasFocus(%(id)d)</visible>
                </control>
                <control type="image">
                    <width>%(w)d</width><height>48</height>
                    <texture border="24" colordiffuse="66FFFFFF">silo/pill_24.png</texture>
                    <visible>!Control.HasFocus(%(id)d) + %(shown)s</visible>
                </control>
                <control type="button" id="%(id)d">
                    <width>%(w)d</width><height>48</height>
                    <label>%(label)s</label>
                    <font>silo_detail</font>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(text)s</textcolor><focusedcolor>FF000000</focusedcolor>
                    <texturefocus /><texturenofocus border="24" colordiffuse="26FFFFFF">silo/pill_24.png</texturenofocus>
                    <onfocus>SetProperty(silo.ok.row,%(key)s,home)</onfocus>
                    <onleft>%(left)s</onleft><onright>%(right)s</onright>
                    <onup>%(play)d</onup><ondown>%(list)d</ondown>
                </control>
            </control>"""


def chip(control_id, label, key, list_id, left, right):
    """A chip, as YouTube's: white when focused, a lighter wash when its row
    is shown, else glass; focusing it shows its row. 48 high on pill_24.png:
    pill.png's 30 px ends, cut to a 22 px border, came out pointed."""
    return CHIP_XML % {'id': control_id, 'label': label, 'key': key, 'list': list_id, 'w': 180, 'text': TEXT,
                       'shown': row_shown(key), 'left': left, 'right': right, 'play': PLAY_PAUSE}


ROW_XML = """
            <control type="list" id="%(list)d">%(placed)s
                <left>%(lx)d</left><top>%(y)d</top><width>%(lw)d</width><height>%(ih)d</height>
                <visible>%(shown)s</visible>
                <orientation>horizontal</orientation>
                <onup>%(chip)s</onup><ondown>noop</ondown>
                <scrolltime tween="cubic" easing="out">200</scrolltime>
                <content target="videos">plugin://plugin.video.kodiconnectforsilo/?mode=%(mode)s&amp;v=$INFO[Window(Home).Property(silokodi.recent_changed)]</content>%(closes)s
                <onclick>%(click)s</onclick>
                <itemlayout width="%(iw)d" height="%(ih)d">%(card)s
                </itemlayout>
                <focusedlayout width="%(iw)d" height="%(ih)d">%(card_focused)s
                </focusedlayout>
            </control>"""


def card_row(chip_id, key, list_id, mode, y=None, up=None, down='noop'):
    """A chip's row of cards (the recent row's), from KodiConnectForSilo; a
    new silokodi.recent_changed reloads it as the overlay opens. OK on a
    channel watches it; on a later programme (Coming up), sets its reminder."""
    if mode == 'next_on':
        click, closes = 'RunPlugin($INFO[ListItem.FileNameAndPath])', ''
    else:
        click = ('RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=play_channel&amp;'
                 'id=$INFO[ListItem.Property(silo.channelid)])')
        closes = ('\n                <onclick>Dialog.Close(%d)</onclick>'
                  '\n                <onclick>SetProperty(silo.live.hide,1,home)</onclick>' % OK_ID)
    # The recent row stays unseen until its first card is selected (timer silo_recent_first).
    placed = ('\n                <animation effect="fade" start="100" end="0" time="0" condition="String.IsEmpty('
              'Window(Home).Property(silo.recent.placed))">Conditional</animation>') if key == 'recent' else ''
    w = PEEK_W if PEEK else TILE_W
    xml = ROW_XML.replace('<ondown>noop</ondown>', '<ondown>%s</ondown>' % down) if down else \
        ROW_XML.replace('<ondown>noop</ondown>', '').replace('<onup>%(chip)d</onup>', '')
    return xml % {'list': list_id, 'placed': placed, 'lx': SAFE_X - 8, 'y': CARDS_Y if y is None else y,
                      'lw': 1920 - SAFE_X + 8,
                      'ih': w * 9 // 16 + 49, 'iw': w + (PEEK_GAP if PEEK else TILE_GAP),
                      'shown': 'true' if PEEK else row_shown(key),
                      'chip': up if up is not None else chip_id,
                      'mode': mode, 'closes': closes, 'click': click,
                      'card': recent_card(False, list_id, w), 'card_focused': recent_card(True, list_id, w)}


OK_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. OK, Left or Right in Live TV. -->
<window id="%(window)d" type="dialog">
    <defaultcontrol always="true">%(first)d</defaultcontrol>
    <!-- Browsing channels in the banner (Up/Down, Kodi's Confirm channel switch):
         OK watches the one shown, as Sky's mini guide, not this screen. -->
    <onload condition="Player.ChannelPreviewActive + !%(hidden)s">Dialog.Close(%(window)d,true)</onload>
    <onload condition="Player.ChannelPreviewActive + !%(hidden)s + String.IsEmpty(Window(Home).Property(silokodi.banner.title))">SetProperty(silo.live.hide,1,home)</onload>
    <onload condition="Player.ChannelPreviewActive + !%(hidden)s + String.IsEmpty(Window(Home).Property(silokodi.banner.title))">Action(Select)</onload>
    <!-- On an earlier or later programme the banner stepped to (Left/Right):
         catch-up or a reminder, not this screen. -->
    <onload condition="!Player.ChannelPreviewActive + !String.IsEmpty(Window(Home).Property(silokodi.banner.title))">Dialog.Close(%(window)d,true)</onload>
    <onload condition="!String.IsEmpty(Window(Home).Property(silokodi.banner.title))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=banner_play)</onload>
    <!-- The rows reload as it opens (timer silo_recent_first selects the first card). -->
    <onload>ClearProperty(silo.recent.placed,home)</onload>
    <onload>SetProperty(silo.ok.row,recent,home)</onload>
    <onload>SetProperty(silokodi.recent_changed,$INFO[System.Time(hh:mm:ss)],home)</onload>
    <onunload>ClearProperty(silo.ok.from,home)</onunload>
    <controls>
        <!-- A shade behind the title at the top only, as YouTube's (a 55 per cent black
             over the whole screen dimmed the picture everywhere); the navy covers the foot. -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>%(top_h)d</height>
            <texture flipy="true" colordiffuse="B3000000">silo/scrim_bottom.png</texture>
            <animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="140">WindowClose</animation>
        </control>
        <!-- Live TV's glass (LIVE_GLASS), solid from just above the bar down, as the
             banner's and the mini TV guide's panels, with a short fade ending where
             the solid starts (overlapping it, the doubled frost showed as a pale
             bar across the screen). -->
        <control type="group">
            <animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="140">WindowClose</animation>
            <!-- A sheet of the banner's raised glass rising from the foot (2026-11-27):
                 its top edge as the banner card's, a dark hairline above a bright
                 rim with a soft glow down from it; no fade above. -->
            <control type="image">
                <left>0</left><top>%(solid_y)d</top><width>1920</width><height>%(solid_h)d</height>
                <texture colordiffuse="$VAR[SiloLiveTint]">colors/white.png</texture>
            </control>
            <control type="image">
                <left>0</left><top>%(solid_y)d</top><width>1920</width><height>40</height>
                <texture flipy="true" colordiffuse="1AFFFFFF">silo/scrim_bottom_white.png</texture>
            </control>
            <control type="image">
                <left>0</left><top>%(hair_y)d</top><width>1920</width><height>2</height>
                <texture colordiffuse="8C000000">colors/white.png</texture>
            </control>
            <control type="image">
                <left>0</left><top>%(solid_y)d</top><width>1920</width><height>2</height>
                <texture colordiffuse="B3E6EEFF">colors/white.png</texture>
            </control>
        </control>
        <control type="group">
            <animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="140">WindowClose</animation>%(osd_anim)s
            <!-- What's on, as YouTube's title and channel line. -->
            <control type="label">
                <left>%(x)d</left><top>%(ty)d</top><width>1400</width><height>70</height>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor><shadowcolor>CC000000</shadowcolor>
                <label>$INFO[VideoPlayer.Title]</label>
            </control>
            <!-- The channel and times, then the stream's badges (option A,
                 2026-11-26), as the banner's: quality, HDR, sound, frame rate. -->
            <control type="grouplist">
                <left>%(x)d</left><top>%(my)d</top><width>1700</width><height>40</height>
                <orientation>horizontal</orientation>
                <itemgap>10</itemgap>
                <usecontrolcoords>true</usecontrolcoords>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <font>silo_meta</font>
                    <textcolor>CCEDEDED</textcolor><shadowcolor>CC000000</shadowcolor>
                    <label>$INFO[VideoPlayer.ChannelName]$INFO[VideoPlayer.StartTime,  ·  ]$INFO[VideoPlayer.EndTime, – ,  ]</label>
                </control>%(badges)s
            </control>
            <!-- The bar, as YouTube's: Up from the buttons; Left / Right seek. -->
            <control type="label">
                <left>%(x)d</left><top>%(tly)d</top><width>600</width><height>34</height>
                <font>silo_detail</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[PVR.EpgEventElapsedTime]$INFO[PVR.EpgEventDuration,[COLOR %(dim)s] / ,[/COLOR]]</label>
                <visible>String.IsEmpty(Window(Home).Property(silo.scrub))</visible>
            </control>
            <!-- Scrubbing (the bar's Left / Right, KodiConnectForSilo's tv_scrub): where OK,
                 or a pause, will jump to; the marker on the bar shows it. -->
            <control type="label">
                <left>%(x)d</left><top>%(tly)d</top><width>600</width><height>34</height>
                <font>silo_detail</font>
                <textcolor>%(text)s</textcolor>
                <label>[COLOR %(accent)s]Go to $INFO[Window(Home).Property(silo.scrub.label)][/COLOR]$INFO[PVR.EpgEventDuration,[COLOR %(dim)s] / ,[/COLOR]]</label>
                <visible>!String.IsEmpty(Window(Home).Property(silo.scrub))</visible>
            </control>
            <!-- LIVE ends where the bar does (the tag is 60 wide), level with the time. -->
            <control type="group">
                <left>%(lx)d</left><top>%(livey)d</top><visible>!PVR.IsTimeShift</visible>%(live)s
            </control>
            <control type="label">
                <left>%(rx)d</left><top>%(tly)d</top><width>600</width><height>34</height>
                <align>right</align>
                <font>silo_detail</font>
                <textcolor>CCEDEDED</textcolor>
                <label>$INFO[PVR.TimeShiftOffset,,  behind live]</label>
                <visible>PVR.IsTimeShift</visible>
            </control>
            <control type="progress">
                <left>%(x)d</left><top>%(by)d</top><width>%(bw)d</width><height>6</height>
                <texturebg colordiffuse="40FFFFFF">colors/white.png</texturebg>
                <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                <info>PVR.EpgEventProgress</info>
                <visible>!Control.HasFocus(%(bar)d)</visible>
            </control>
            <control type="progress">
                <left>%(x)d</left><top>%(by2)d</top><width>%(bw)d</width><height>12</height>
                <texturebg colordiffuse="40FFFFFF">colors/white.png</texturebg>
                <midtexture colordiffuse="FFFFFFFF">colors/white.png</midtexture>
                <info>PVR.EpgEventProgress</info>
                <visible>Control.HasFocus(%(bar)d)</visible>
            </control>
            <control type="button" id="%(bar)d">
                <left>%(x)d</left><top>%(bfy)d</top><width>%(bw)d</width><height>30</height>
                <texturefocus /><texturenofocus /><label />
                <onleft>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_scrub&amp;dir=-1)</onleft><onright>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_scrub&amp;dir=1)</onright>
                <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=tv_scrub&amp;go=1)</onclick>
                <onup>noop</onup><ondown>%(play)d</ondown>
            </control>%(scrub_marks)s%(pills)s%(transport)s
%(chips)s
        </control>
        <control type="group">
            <animation effect="fade" start="0" end="100" time="200">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="140">WindowClose</animation>%(rows)s
        </control>
    </controls>
</window>
"""


# The previous / next channel buttons' card (option B, 2026-11-26): selecting
# one pops up the channel it plays above it, as YouTube's "up next": its
# programme's picture (else its logo), LIVE, its name, and what's on with the
# time left. KodiConnectForSilo publishes them (tv.chprev.*, tv.chnext.*).
CARD_W = 400
CARD_PIC_H = CARD_W * 9 // 16
NEIGHBOUR_XML = """
            <control type="group">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
                <visible>Control.HasFocus(%(button)d) + !String.IsEmpty(%(p)s(name))</visible>
                <animation effect="slide" start="0,24" end="0,0" time="180" tween="cubic" easing="out">Visible</animation>
                <animation effect="fade" start="0" end="100" time="180">Visible</animation>
                <animation effect="fade" start="100" end="0" time="120">Hidden</animation>
                <control type="image">
                    <width>%(w)d</width><height>%(h)d</height>
                    <texture diffuse="silo/card_landscape_mask.png" colordiffuse="F2%(panel)s">colors/white.png</texture>
                </control>
                <control type="image">
                    <width>%(w)d</width><height>%(ph)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="silo/card_landscape_mask.png">$INFO[%(p)s(picture)]</texture>
                    <visible>!String.IsEmpty(%(p)s(picture))</visible>
                </control>
                <control type="image">
                    <left>24</left><top>20</top><width>%(lw)d</width><height>%(lh)d</height>
                    <aspectratio>keep</aspectratio>
                    <texture>$INFO[%(p)s(logo)]</texture>
                    <visible>String.IsEmpty(%(p)s(picture))</visible>
                </control>
                <control type="image">
                    <left>12</left><top>%(logo_y)d</top><width>116</width><height>40</height>
                    <aspectratio align="left" aligny="bottom">keep</aspectratio>
                    <texture>$INFO[%(p)s(logo)]</texture>
                    <visible>!String.IsEmpty(%(p)s(picture))</visible>
                </control>
                <control type="group">
                    <left>10</left><top>10</top>%(live)s
                </control>
                <control type="label">
                    <left>14</left><top>%(ny)d</top><width>%(tw)d</width><height>34</height>
                    <font>silo_card_title</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(p)s(name)]</label>
                </control>
                <control type="label">
                    <left>14</left><top>%(sy)d</top><width>%(tw)d</width><height>30</height>
                    <font>silo_card_sub</font>
                    <textcolor>B3EDEDED</textcolor>
                    <label>$INFO[%(p)s(title)]$INFO[%(p)s(left),  ·  ]</label>
                </control>
            </control>"""


def neighbour_card(button, prefix, centre_x):
    """The card above a previous / next channel button (centre_x: the button's middle)."""
    p = 'Window(Home).Property(silokodi.tv.%s.' % prefix
    h = CARD_PIC_H + 84
    return NEIGHBOUR_XML.replace('%(p)s(', p) % {
        'x': centre_x - CARD_W // 2, 'y': BAR_Y - 24 - h, 'w': CARD_W, 'h': h, 'ph': CARD_PIC_H,
        'button': button, 'panel': PANEL, 'lw': CARD_W - 48, 'lh': CARD_PIC_H - 40,
        'logo_y': CARD_PIC_H - 12 - 40, 'ny': CARD_PIC_H + 8, 'sy': CARD_PIC_H + 42, 'tw': CARD_W - 28,
        'text': TEXT, 'live': live_badge('String.IsEqual(%slive),1)' % p, indent='                    ')}




PEEK_ROWS = 5640


def in_rows():
    return 'ControlGroup(%d).HasFocus()' % PEEK_ROWS


def peek_osd_anim():
    """Down into the rows: the controls are hidden (a quick fade, no movement)."""
    return ('\n            <animation effect="fade" start="100" end="0" time="150" '
            'condition="%s">Conditional</animation>' % in_rows())


def peek_rows():
    """The row under the controls (YouTube's shelf): Recent channels only, its
    title shown once risen. At rest its cards peek at the foot; Down brings it up to PEEK_TOP
    (the controls fade); Up goes back to them."""
    rows = CHIPS[:1]  # Recent only (2026-11-27): On now and Coming up live in the mini guide and TV page
    lists = [list_id for _, _, _, list_id, _ in rows]
    out = ''
    for n, (chip_id, _, key, list_id, mode) in enumerate(rows):
        lit = 'Control.HasFocus(%d)' % list_id
        if n == 0:
            # At rest it peeks at the foot; selected, it rises; another selected, it fades.
            y = CARDS_Y
            anims = ('\n                    <animation effect="slide" end="0,-%d" time="300" tween="cubic" easing="out" '
                     'condition="%s">Conditional</animation>'
                     '\n                    <animation effect="fade" start="100" end="0" time="150" '
                     'condition="%s + !%s">Conditional</animation>' % (CARDS_Y - PEEK_TOP, in_rows(), in_rows(), lit))
        else:
            y = PEEK_TOP
            anims = ('\n                    <animation effect="fade" start="100" end="0" time="150" '
                     'condition="!%s">Conditional</animation>'
                     '\n                    <animation effect="slide" start="0,40" end="0,0" time="250" tween="cubic" easing="out" '
                     'condition="%s">Conditional</animation>' % (lit, lit))
        # The row's title, halfway between the glass's edge (BAR_Y - 60) and the
        # selected card's top once risen; it rises with the cards, shown only then.
        title = """
                    <control type="label">
                        <left>%d</left><top>%d</top><width>1000</width><height>46</height>
                        <aligny>center</aligny>
                        <font>silo_row</font>
                        <textcolor>%s</textcolor><shadowcolor>CC000000</shadowcolor>
                        <label>Recent channels</label>
                        <animation effect="fade" time="150">VisibleChange</animation>
                        <visible>%s</visible>
                    </control>""" % (SAFE_X, y - (PEEK_TOP - (BAR_Y - 60 + 9)), TEXT, in_rows()) if n == 0 else ''
        out += """
                <control type="group">%(anims)s%(title)s%(row)s
                </control>""" % {'anims': anims, 'title': title,
                                 # Into the next row on its first card, as from the buttons.
                                 'row': card_row(chip_id, key, list_id, mode, y=y,
                                                 up='SetFocus(%d,0,absolute)' % lists[n - 1] if n else PLAY_PAUSE,
                                                 down='SetFocus(%d,0,absolute)' % lists[n + 1]
                                                 if n + 1 < len(lists) else 'noop')}
    return """
            <control type="group" id="%d">%s
            </control>""" % (PEEK_ROWS, out)


def overlay_badges():
    """The overlay's stream badges after the channel line: the banner's
    outlined ones (quality, HDR, sound) and the frame rate, each only when
    Kodi reports it (a rate it doesn't name, as 0, shows none)."""
    rate = '[%s]' % ' | '.join('String.StartsWith(Player.Process(videofps),%s)' % value for value, _ in FPS)
    return ''.join(outline_badge(label, condition, top=5) for label, condition in (
        ('$VAR[SiloLiveQuality]', '!String.IsEmpty(VideoPlayer.VideoResolution)'),
        ('$VAR[SiloLiveHdr]', '!String.IsEmpty(VideoPlayer.HdrType)'),
        ('$VAR[SiloLiveAudio]', '!String.IsEmpty(VideoPlayer.AudioChannels)'),
        ('$VAR[SiloLiveFps] FPS', rate)))


def build_ok():
    centre = (1920 - 3 * BUTTON - 2 * 24) // 2
    left_x, right_x = SAFE_X, 1920 - SAFE_X - 2 * PILL - 16 - opened_by('Options')
    down = down_to_row()
    pills = (pill_button(RESTART_PILL, 'silo/skip_back.png', 'Restart',
                         [('PVR.SeekPercentage(0)', '')], left_x, 'noop', LIVE_PILL, SEEK_BAR, down)
             + pill_button(LIVE_PILL, 'silo/go_live.png', 'Live',  # skip to the live edge (was Kodi's record dot)
                          
                           [('PVR.SeekPercentage(100)', ''), ('PlayerControl(Play)', 'Player.Paused')],
                           left_x + PILL + 16, RESTART_PILL, PREV_CHANNEL, SEEK_BAR, down,
                           after=((RESTART_PILL, 'Restart'),))
             + pill_button(GUIDE_PILL, 'osd/fullscreen/buttons/guide.png', 'Guide',
                           [('Dialog.Close(%d,true)' % OK_ID, ''), ('ActivateWindow(TVGuide)', '')],
                           right_x, NEXT_CHANNEL, OPTIONS_PILL, SEEK_BAR, down)
             + pill_button(OPTIONS_PILL, 'osd/fullscreen/buttons/settings.png', 'Options',
                           [('ActivateWindow(1180)', '')], right_x + PILL + 16, GUIDE_PILL, 'noop', SEEK_BAR, down,
                           after=((GUIDE_PILL, 'Guide'),)))
    transport = ''
    steps = (
        (PREV_CHANNEL, (('osd/fullscreen/buttons/previous.png', ''),),
         'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=channel_step&amp;dir=-1)', 'Previous channel'),
        (PLAY_PAUSE, (('osd/fullscreen/buttons/pause.png', '!Player.Paused'),
                      ('osd/fullscreen/buttons/play.png', 'Player.Paused')), 'PlayerControl(Play)', ''),  # no caption: the icon says it
        (NEXT_CHANNEL, (('osd/fullscreen/buttons/next.png', ''),),
         'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=channel_step&amp;dir=1)', 'Next channel'))
    neighbours = ((LIVE_PILL, PLAY_PAUSE), (PREV_CHANNEL, NEXT_CHANNEL), (PLAY_PAUSE, GUIDE_PILL))
    for n, (cid, icons, action, caption) in enumerate(steps):
        button = round_button(cid, icons, action, neighbours[n][0], neighbours[n][1], caption=caption,
                              x=centre + n * (BUTTON + 24), down='noop')
        # round_button names no Up or Down: the bar above, the row's chip below.
        button = button.replace('<onup>noop</onup>', '<onup>%d</onup>' % SEEK_BAR, 1)
        button = button.replace('<ondown>noop</ondown>', down.strip(), 1)
        transport += button.replace('<control type="group">', '<control type="group">\n                        <top>%d</top>' % BUTTONS_Y, 1)
    # The channel each step button plays, above it while it's selected.
    transport += (neighbour_card(PREV_CHANNEL, 'chprev', centre + BUTTON // 2)
                  + neighbour_card(NEXT_CHANNEL, 'chnext', centre + 2 * (BUTTON + 24) + BUTTON // 2))
    chips = '''
            <!-- The chips and their rows of cards. -->
            <control type="grouplist">
                <left>%d</left><top>%d</top><width>800</width><height>48</height>
                <orientation>horizontal</orientation>
                <itemgap>16</itemgap>%s
            </control>''' % (SAFE_X, CHIPS_Y, ''.join(chip(cid, label, key, list_id, CHIPS[n - 1][0] if n else 'noop',
                                                         CHIPS[n + 1][0] if n + 1 < len(CHIPS) else 'noop')
                                                    for n, (cid, label, key, list_id, _) in enumerate(CHIPS)))
    rows = ''.join(card_row(cid, key, list_id, mode) for cid, _, key, list_id, mode in CHIPS)
    osd_anim = ''
    if PEEK:
        chips, rows, osd_anim = '', peek_rows(), peek_osd_anim()
    return OK_XML % {'dim': HINT_DIM, 'window': OK_ID, 'first': OK_FIRST, 'hidden': LIVE_HIDDEN, 'text': TEXT, 'x': SAFE_X,
                     'ty': TITLE_Y, 'my': TITLE_Y + 76, 'tly': BAR_Y - 42, 'livey': BAR_Y - 42 + 3, 'lx': 1920 - SAFE_X - 60,
                     'rx': 1920 - SAFE_X - 600, 'live': live_badge('true', indent='                '),
                     'by': BAR_Y, 'by2': BAR_Y - 3, 'bfy': BAR_Y - 12, 'bw': 1920 - 2 * SAFE_X, 'bar': SEEK_BAR,
                     'play': PLAY_PAUSE, 'pills': pills, 'transport': transport, 'osd_anim': osd_anim, 'chips': chips,
                     'rows': rows, 'badges': overlay_badges(), 'top_h': TITLE_Y + 76 + 40 + 140, 'hair_y': BAR_Y - 62, 'solid_y': BAR_Y - 60,
                     'solid_h': 1080 - (BAR_Y - 60), 'accent': ACCENT, 'scrub_marks': scrub_marks()}


def scrub_marks():
    """The scrub target's marker on the overlay's bar: one per percent (Kodi
    can't place a control from a property), shown for silo.scrub.pct."""
    width = 1920 - 2 * SAFE_X
    return ''.join('''
            <control type="image">
                <left>%d</left><top>%d</top><width>6</width><height>28</height>
                <texture colordiffuse="%s">colors/white.png</texture>
                <visible>String.IsEqual(Window(Home).Property(silo.scrub.pct),%d)</visible>
            </control>''' % (SAFE_X + width * n // 100 - 3, BAR_Y - 11, ACCENT, n) for n in range(101))


# Right in Live TV (2026-11-27), as Sky OS 2's Mini TV Guide: a panel on the right
# of every channel by number, opening on the playing one (its row raised into a
# card: what's on, LIVE, the channel, when it started with the stream's badges,
# how far in, and what's next); Up / Down move through the channels (wrapping),
# OK watches, Left closes, as does MINI_IDLE s without a key.
MINI_ID, MINI_LIST = 1199, 5650
MINI_IDLE = 10
MINI_X = 1000                          # the panel's left edge: a straight line, as Sky's
MINI_ROW, MINI_CARD, MINI_GAP = 92, 262, 14
MINI_FOCUS = 4                         # rows above the card
MINI_TOP = 540 - (MINI_CARD + 2 * MINI_GAP) // 2 - MINI_FOCUS * MINI_ROW
MINI_PANEL = 'B3' + LIVE_GLASS[2:]      # Live TV's glass, less see-through (70 per cent): a panel of text
MINI_TX = 230                          # the text's left, after the logo
MINI_MARGIN = 24                       # the selected card's space from the panel's sides
MINI_INSET = 26                        # its logo's and text's space from its sides


def mini_row():
    """A channel's row: its logo and what's on, the logo where the selected
    card's starts (MINI_MARGIN + MINI_INSET), so it doesn't step in and out."""
    return """
                <control type="image">
                    <left>%(lx)d</left><top>%(ly)d</top><width>150</width><height>44</height>
                    <aspectratio align="left">keep</aspectratio>
                    <texture>$INFO[ListItem.Icon]</texture>
                </control>
                <control type="label">
                    <left>%(tx)d</left><top>0</top><width>%(tw)d</width><height>%(h)d</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>C8EDEDED</textcolor>
                    <label>$INFO[ListItem.Property(silo.now)]</label>
                </control>""" % {'ly': (MINI_ROW - 44) // 2, 'lx': MINI_MARGIN + MINI_INSET, 'tx': MINI_TX, 'tw': 1920 - MINI_X - MINI_TX - 90,
                                 'h': MINI_ROW}


def mini_card():
    """The selected channel's card."""
    # The card MINI_MARGIN in from both sides of the panel; its text ends as far
    # inside its right edge as the logo starts inside its left.
    g, w = MINI_GAP, 1920 - MINI_X - 2 * MINI_MARGIN
    live = 'String.IsEqual(ListItem.Property(silo.live),1)'
    playing = 'String.IsEqual(ListItem.Property(silo.playing),1)'
    tw = MINI_MARGIN + w - MINI_INSET - MINI_TX
    title = """
                <control type="label">
                    <left>%%d</left><top>%(ty)d</top><width>%%d</width><height>50</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[ListItem.Property(silo.now)]</label>
                    <visible>%%s</visible>
                </control>""" % {'ty': g + 22, 'text': TEXT}
    badge = """
                <control type="image">
                    <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>30</height>
                    <texture border="8" colordiffuse="%(text)s">silo/badge_outline.png</texture>
                    <visible>%(when)s</visible>
                </control>
                <control type="label">
                    <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>30</height>
                    <align>center</align><aligny>center</aligny>
                    <font>silo_badge</font>
                    <textcolor>%(text)s</textcolor>
                    <label>%(label)s</label>
                    <visible>%(when)s</visible>
                </control>"""
    # Quality on every card (the playlist's UHD channels; the playing one's own
    # stream), and the sound on the playing one's (Kodi knows only its stream).
    # The sound badge is wider: STEREO didn't fit a 66 px one.
    badges = ''.join(badge % {'x': MINI_TX + 210 + n * 76, 'y': g + 116, 'w': 66 if n == 0 else 104, 'text': TEXT,
                              'label': label, 'when': cond}
                     for n, label, cond in (
                         (0, '$VAR[SiloLiveQuality]', '%s + !String.IsEmpty(VideoPlayer.VideoResolution)' % playing),
                         (0, '$INFO[ListItem.Property(silo.quality)]', '!%s + !String.IsEmpty(ListItem.Property(silo.quality))' % playing),
                         (1, '$VAR[SiloLiveAudio]', '%s + !String.IsEmpty(VideoPlayer.AudioChannels)' % playing)))
    return """
                <!-- The banner's raised glass (sky_banner): a dark hairline outside, a
                     frosted fill, a soft glow down from the top edge, a bright rim. -->
                <control type="image">
                    <left>%(hair_x)d</left><top>%(hair_y)d</top><width>%(hair_w)d</width><height>%(hair_h)d</height>
                    <texture border="8" colordiffuse="8C000000">silo/guide_rim.png</texture>
                </control>
                <control type="image">
                    <left>%(m)d</left><top>%(g)d</top><width>%(w)d</width><height>%(ch)d</height>
                    <texture border="8" colordiffuse="%(glass)s">silo/guide_cell.png</texture>
                </control>
                <control type="image">
                    <left>%(gx)d</left><top>%(gy)d</top><width>%(gw)d</width><height>40</height>
                    <texture flipy="true" colordiffuse="1AFFFFFF">silo/scrim_bottom_white.png</texture>
                </control>
                <control type="image">
                    <left>%(m)d</left><top>%(g)d</top><width>%(w)d</width><height>%(ch)d</height>
                    <texture border="8" colordiffuse="B3E6EEFF">silo/guide_rim.png</texture>
                </control>
                <control type="image">
                    <left>%(lx)d</left><top>%(ly)d</top><width>160</width><height>56</height>
                    <aspectratio align="left">keep</aspectratio>
                    <texture>$INFO[ListItem.Icon]</texture>
                </control>%(title_plain)s%(title_live)s
                <control type="group">
                    <left>%(tx)d</left><top>%(lvy)d</top>%(live_tag)s
                </control>
                <control type="label">
                    <left>%(tx)d</left><top>%(cy)d</top><width>%(tw)d</width><height>34</height>
                    <font>silo_detail</font>
                    <textcolor>CCEDEDED</textcolor>
                    <label>$INFO[ListItem.Property(silo.channel)]</label>
                </control>
                <control type="label">
                    <left>%(tx)d</left><top>%(sy)d</top><width>%(tw)d</width><height>34</height>
                    <font>silo_detail</font>
                    <textcolor>CCEDEDED</textcolor>
                    <label>$INFO[ListItem.Property(silo.started),Started at ]</label>
                </control>%(badges)s
                <control type="progress">
                    <left>%(tx)d</left><top>%(py)d</top><width>%(tw)d</width><height>6</height>
                    <texturebg colordiffuse="40FFFFFF">colors/white.png</texturebg>
                    <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                    <info>ListItem.Property(silo.progress)</info>
                </control>
                <control type="label">
                    <left>%(tx)d</left><top>%(ny)d</top><width>%(tw)d</width><height>34</height>
                    <font>silo_detail</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[ListItem.Property(silo.next),[COLOR BEEDEDED]Next:[/COLOR]  ]</label>
                </control>
                <control type="label">
                    <left>%(tx)d</left><top>%(ny)d</top><width>%(tw)d</width><height>34</height>
                    <align>right</align>
                    <font>silo_detail</font>
                    <textcolor>BEEDEDED</textcolor>
                    <label>$INFO[ListItem.Property(silo.next_time)]</label>
                </control>""" % {
        'g': g, 'w': w, 'm': MINI_MARGIN, 'lx': MINI_MARGIN + MINI_INSET, 'ch': MINI_CARD,
        'hair_x': MINI_MARGIN - 2, 'hair_y': g - 2, 'hair_w': w + 4, 'hair_h': MINI_CARD + 4,
        'gx': MINI_MARGIN + 3, 'gy': g + 3, 'gw': w - 6, 'glass': BANNER_GLASS, 'ly': g + 34, 'tx': MINI_TX, 'tw': tw, 'text': TEXT,
        'title_plain': title % (MINI_TX, tw, '!' + live), 'title_live': title % (MINI_TX + 76, tw - 76, live),
        'lvy': g + 34, 'live_tag': live_badge(live, indent='                    '),
        'cy': g + 78, 'sy': g + 114, 'badges': badges, 'py': g + 166, 'ny': g + 190}


MINI_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. Right in Live TV: the mini TV guide. -->
<window id="%(id)d" type="dialog">
    <defaultcontrol always="true">%(list)d</defaultcontrol>
    <!-- On the playing channel, the cards' first (KodiConnectForSilo publishes them from it). -->
    <onload>SetFocus(%(list)d,0,absolute)</onload>
    <controls>
        <control type="group">
            <animation effect="slide" start="%(slide)d,0" end="0,0" time="260" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="slide" start="0,0" end="%(slide)d,0" time="200" tween="cubic" easing="in">WindowClose</animation>
            <control type="image">
                <left>%(x)d</left><top>0</top><width>%(w)d</width><height>1080</height>
                <texture colordiffuse="%(panel)s">colors/white.png</texture>
            </control>
            <control type="wraplist" id="%(list)d">
                <left>%(x)d</left><top>%(top)d</top><width>%(w)d</width><height>%(lh)d</height>
                <orientation>vertical</orientation>
                <focusposition>%(focus)d</focusposition>
                <scrolltime tween="cubic" easing="out">220</scrolltime>
                <onleft>Dialog.Close(%(id)d)</onleft><onright>noop</onright>
                <content>%(items)s
                </content>
                <itemlayout height="%(row)d" width="%(w)d">%(row_xml)s
                </itemlayout>
                <focusedlayout height="%(card_h)d" width="%(w)d">%(card_xml)s
                </focusedlayout>
            </control>
        </control>
    </controls>
</window>
"""


MINI_CARDS = 40  # KodiConnectForSilo's plugin.MINI_CARDS


def mini_items():
    """The channels as static items from KodiConnectForSilo's published cards
    (silokodi.mini.N.*), shown while one has a name: there as the panel
    opens (a plugin listing arrived after it)."""
    out = ''
    for n in range(1, MINI_CARDS + 1):
        p = 'Window(Home).Property(silokodi.mini.%d.%%s)' % n
        props = ''.join('\n                    <property name="silo.%s">$INFO[%s]</property>' % (field, p % field)
                        for field in ('now', 'started', 'progress', 'live', 'next', 'next_time', 'channelid',
                                      'playing', 'quality'))
        out += """
                <item>
                    <label>$INFO[%(name)s]</label>
                    <icon>$INFO[%(logo)s]</icon>
                    <property name="silo.channel">$INFO[%(name)s]</property>%(props)s
                    <onclick>Dialog.Close(%(id)d)</onclick>
                    <onclick>SetProperty(silo.live.hide,1,home)</onclick>
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=play_channel&amp;id=$INFO[%(cid)s])</onclick>
                    <visible>!String.IsEmpty(%(name)s)</visible>
                </item>""" % {'name': p % 'name', 'logo': p % 'logo', 'props': props, 'id': MINI_ID, 'cid': p % 'channelid'}
    return out


def build_mini():
    return MINI_XML % {'id': MINI_ID, 'list': MINI_LIST, 'slide': 1920 - MINI_X, 'x': MINI_X, 'w': 1920 - MINI_X,
                       'panel': MINI_PANEL, 'top': MINI_TOP, 'lh': 1080 - MINI_TOP, 'focus': MINI_FOCUS,
                       'row': MINI_ROW, 'card_h': MINI_CARD + 2 * MINI_GAP, 'row_xml': mini_row(),
                       'card_xml': mini_card(), 'items': mini_items()}


# Live TV's options panel (2026-11-29, as Sky's sidebar): Menu on a programme
# (the banner's, the guide's, a TV page card's, or the one on now) opens it
# from the right in the mini guide's glass (MINI_PANEL), with only the actions
# that apply, the likeliest first (KodiConnectForSilo's options.py publishes
# silokodi.opt.*); OK runs one (its option), Back or Left closes.
OPTIONS_ID, OPTIONS_LIST = 1181, 5690
OPTIONS_X = 1280                       # the panel's left edge, straight
OPTIONS_SLOTS = 6                      # options.SLOTS
OPTIONS_ROW = 80
OPTIONS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. Live TV's options panel. -->
<window id="%(id)d" type="dialog">
    <defaultcontrol always="true">%(list)d</defaultcontrol>
    <onload>SetFocus(%(list)d,0,absolute)</onload>
    <controls>
        <control type="group">
            <animation effect="slide" start="%(slide)d,0" end="0,0" time="260" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="slide" start="0,0" end="%(slide)d,0" time="200" tween="cubic" easing="in">WindowClose</animation>
            <!-- Over video the mini guide's glass; over Home's pages or the guide, busy behind,
                 the same colour nearly solid, so the text stays readable. -->
            <control type="image">
                <left>%(x)d</left><top>0</top><width>%(w)d</width><height>1080</height>
                <texture colordiffuse="%(panel)s">colors/white.png</texture>
                <visible>Window.IsActive(fullscreenvideo) + !%(home)s</visible>
            </control>
            <control type="image">
                <left>%(x)d</left><top>0</top><width>%(w)d</width><height>1080</height>
                <texture colordiffuse="%(solid)s">colors/white.png</texture>
                <visible>!Window.IsActive(fullscreenvideo) + !%(home)s</visible>
            </control>
            <!-- Silo's cards (KodiConnectForSilo's style home): Home's pop-up menu's colour, the
                 theme's: its menu_panel.png's grey (flat here) tinted SkylineGlass, as that menu. -->
            <control type="image">
                <left>%(x)d</left><top>0</top><width>%(w)d</width><height>1080</height>
                <texture colordiffuse="SkylineGlass">silo/menu_panel_flat.png</texture>
                <visible>%(home)s</visible>
            </control>
            <!-- The programme's picture, rounded as the cards, the channel's logo on it as theirs. -->
            <control type="group">
                <left>%(tx)d</left><top>56</top>
                <control type="image">
                    <width>%(tw)d</width><height>%(ph_pic)d</height>
                    <texture diffuse="silo/card_landscape_mask.png" colordiffuse="FF1C2433">colors/white.png</texture>
                </control>
                <control type="image">
                    <width>%(tw)d</width><height>%(ph_pic)d</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="silo/card_landscape_mask.png">$INFO[%(p)spicture)]</texture>
                </control>
                <control type="image">
                    <left>22</left><top>18</top><width>170</width><height>56</height>
                    <aspectratio align="left" aligny="top">keep</aspectratio>
                    <texture background="true">$INFO[%(p)slogo)]</texture>
                    <visible>!String.IsEmpty(%(p)spicture))</visible>
                </control>
                <control type="image">
                    <left>%(lgx)d</left><top>%(lgy)d</top><width>%(lgw)d</width><height>%(lgh)d</height>
                    <aspectratio>keep</aspectratio>
                    <texture background="true">$INFO[%(p)slogo)]</texture>
                    <visible>String.IsEmpty(%(p)spicture))</visible>
                </control>
            </control>
            <!-- No channel name: the logo on the picture says it. -->
            <control type="textbox">
                <left>%(tx)d</left><top>376</top><width>%(tw)d</width><height>92</height>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[%(p)stitle)]</label>
                <autoscroll>false</autoscroll>
            </control>
            <control type="grouplist">
                <left>%(tx)d</left><top>470</top><width>%(tw)d</width><height>40</height>
                <orientation>horizontal</orientation>
                <itemgap>14</itemgap>
                <usecontrolcoords>true</usecontrolcoords>%(live)s
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>BEEDEDED</textcolor>
                    <label>$INFO[%(p)stimes)]</label>
                </control>
            </control>
            <control type="textbox">
                <left>%(tx)d</left><top>518</top><width>%(tw)d</width><height>88</height>
                <font>silo_detail</font>
                <textcolor>CCEDEDED</textcolor>
                <label>$INFO[%(p)splot)]</label>
                <autoscroll>false</autoscroll>
            </control>
            <control type="list" id="%(list)d">
                <left>%(lx)d</left><top>640</top><width>%(lw)d</width><height>%(lh)d</height>
                <orientation>vertical</orientation>
                <scrolltime tween="cubic" easing="out">160</scrolltime>
                <onleft>Dialog.Close(%(id)d)</onleft><onright>noop</onright>
                <content>%(items)s
                </content>
                <itemlayout height="%(row)d" width="%(lw)d">
                    <control type="image">
                        <left>28</left><top>%(iy)d</top><width>32</width><height>32</height>
                        <texture colordiffuse="%(text)s">$INFO[ListItem.Icon]</texture>
                    </control>
                    <control type="label">
                        <left>80</left><top>0</top><width>%(lbw)d</width><height>%(ph)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                </itemlayout>
                <focusedlayout height="%(row)d" width="%(lw)d">
                    <control type="image">
                        <width>%(lw)d</width><height>%(ph)d</height>
                        <texture border="32" colordiffuse="%(text)s">silo/pill_32.png</texture>
                    </control>
                    <control type="image">
                        <left>28</left><top>%(iy)d</top><width>32</width><height>32</height>
                        <texture colordiffuse="FF000000">$INFO[ListItem.Icon]</texture>
                    </control>
                    <control type="label">
                        <left>80</left><top>0</top><width>%(lbw)d</width><height>%(ph)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>FF000000</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                </focusedlayout>
            </control>
            <control type="label">
                <left>%(tx)d</left><top>1020</top><width>%(tw)d</width><height>36</height>
                <font>silo_detail</font>
                <textcolor>BEEDEDED</textcolor>
                <label>$INFO[%(p)snote)]</label>
            </control>
        </control>
    </controls>
</window>
"""


def options_items():
    """The actions as static items from KodiConnectForSilo's published ones
    (silokodi.opt.N.*), shown while one has a label."""
    out = ''
    for n in range(1, OPTIONS_SLOTS + 1):
        p = 'Window(Home).Property(silokodi.opt.%d.%%s)' % n
        out += """
                <item>
                    <label>$INFO[%(label)s]</label>
                    <icon>$INFO[%(icon)s]</icon>
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=option&amp;n=%(n)d)</onclick>
                    <visible>!String.IsEmpty(%(label)s)</visible>
                </item>""" % {'label': p % 'label', 'icon': p % 'icon', 'n': n}
    return out


def build_options():
    w = 1920 - OPTIONS_X
    return OPTIONS_XML % {'id': OPTIONS_ID, 'list': OPTIONS_LIST, 'slide': w, 'x': OPTIONS_X, 'w': w,
                          'panel': MINI_PANEL, 'tx': OPTIONS_X + 56, 'tw': w - 112, 'text': TEXT,
                          'p': 'Window(Home).Property(silokodi.opt.',
                          'solid': 'F2' + LIVE_GLASS[2:],
                          'home': 'String.IsEqual(Window(Home).Property(silokodi.opt.style),home)',
                          # live_badge's image and label in one place: a grouplist lays them side by side.
                          'live': '''
                <control type="group">
                    <width>60</width><height>40</height>
                    <visible>!String.IsEmpty(Window(Home).Property(silokodi.opt.live))</visible>
                    <control type="group">
                        <top>6</top>%s
                    </control>
                </control>''' % live_badge('true', indent='                        '),
                          # 16:9 across the text's width; with no picture, the logo centred on its tile.
                          'ph_pic': (w - 112) * 9 // 16, 'lgx': (w - 112) // 4, 'lgy': (w - 112) * 9 // 16 // 4,
                          'lgw': (w - 112) // 2, 'lgh': (w - 112) * 9 // 32,
                          'lx': OPTIONS_X + 40, 'lw': w - 80, 'lh': OPTIONS_ROW * 5, 'row': OPTIONS_ROW,
                          'ph': 64, 'iy': 16, 'lbw': w - 80 - 100, 'items': options_items()}


# Back in the guide (KodiConnectForSilo's player keymap opens this dialog,
# as Back in the video window opens 1188): to what's playing, else Kodi's own
# Back (leave the guide). Kodi's guide window takes Back before any control's
# onback sees it, so the guide's controls can't do this themselves.
GUIDE_BACK = 1189
GUIDE_BACK_WINDOW = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. Back in the TV guide. -->
<!-- focus lands in MyPVRGuide.xml -->
<window type="dialog" id="%(id)d">
    <onload>Dialog.Close(%(id)d,true)</onload>
    <onload condition="Player.HasVideo + PVR.IsPlayingTV + !PVR.IsPlayingEpgTag">Action(FullScreen)</onload>
    <!-- A catch-up programme, or one from BBC iPlayer (not TV), playing behind: stop it
         (back to it was a loop: its Back comes here, and here sent it back). -->
    <onload condition="Player.HasVideo + [PVR.IsPlayingEpgTag | !PVR.IsPlayingTV]">PlayerControl(Stop)</onload>
    <!-- Nothing playing: Kodi's own Back (leave the guide); its groups no longer show. -->
    <onload condition="!Player.HasVideo">Action(Back)</onload>
    <controls />
</window>
'''


# Left and Right in Live TV, as Sky's banner: skin timers (TIMERS,
# silo_live_left/right) note the channel shown, open this window and step;
# the window draws the banner and holds the keys (Left/Right step, OK plays
# or reminds, Back/Up/Down close; Back hides Kodi's banner beneath too).
# It has no timer: it stays until a key closes it. Kodi's own
# banner (DialogSeekBar) timed out mid-step, and holding it open gave the
# keys to its seek bar.
BANNER_WINDOW = 1183
# The banner is up: Kodi's (Info, a channel change, browsing) or Skyline's window.
BANNER_UP = ('[Window.IsActive(%d) | [[Player.ShowInfo | Player.ChannelPreviewActive | Window.IsActive(fullscreeninfo)] + !%s]]'
             % (BANNER_WINDOW, LIVE_HIDDEN))
LIVE_BANNER_WINDOW = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_tv.py: edit that, not this. Live TV's banner for Left/Right. -->
<window type="dialog" id="%(id)d">
    <defaultcontrol always="true">100</defaultcontrol>
    <onunload condition="String.IsEmpty(Window(Home).Property(silo.live.keep))">SetProperty(silo.live.hidden,$INFO[VideoPlayer.ChannelName],home)</onunload>
    <onunload>ClearProperty(silo.live.keep,home)</onunload>
    <controls>
        <control type="image">
            <left>0</left><top>560</top><width>1920</width><height>520</height>
            <texture colordiffuse="B3FFFFFF">silo/scrim_bottom.png</texture>
        </control>%(info)s
        <!-- The keys: an unseen button with focus. -->
        <control type="button" id="100">
            <left>-20</left><top>-20</top><width>1</width><height>1</height>
            <texturefocus /><texturenofocus />
            <onleft>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=banner_step&amp;dir=-1)</onleft>
            <onright>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=banner_step&amp;dir=1)</onright>
            <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=banner_play)</onclick>
            <onup>SetProperty(silo.live.keep,1,home)</onup>
            <onup>Dialog.Close(%(id)d)</onup>
            <ondown>SetProperty(silo.live.keep,1,home)</ondown>
            <ondown>Dialog.Close(%(id)d)</ondown>
        </control>
    </controls>
</window>
'''


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'MyPVRGuide.xml'), 'w', encoding='utf-8') as handle:
        handle.write(build())
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloGuideBack.xml' % GUIDE_BACK), 'w', encoding='utf-8') as handle:
        handle.write(GUIDE_BACK_WINDOW % {'id': GUIDE_BACK, 'groups': GROUPS_ID})
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloLiveBanner.xml' % BANNER_WINDOW), 'w', encoding='utf-8') as handle:
        handle.write(LIVE_BANNER_WINDOW % {'id': BANNER_WINDOW, 'info': sky_banner()})
    with open(os.path.join(ROOT, 'xml', 'DialogPVRInfo.xml'), 'w', encoding='utf-8') as handle:
        handle.write(build_info())
    with open(os.path.join(ROOT, 'xml', 'DialogPVRChannelsOSD.xml'), 'w', encoding='utf-8') as handle:
        handle.write(build_quick_guide())
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloLiveOK.xml' % OK_ID), 'w', encoding='utf-8') as handle:
        handle.write(build_ok())
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloMiniGuide.xml' % MINI_ID), 'w', encoding='utf-8') as handle:
        handle.write(build_mini())
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloLiveOptions.xml' % OPTIONS_ID), 'w', encoding='utf-8') as handle:
        handle.write(build_options())
    add_banner()
    add_live_notes()
    add_timers()
    add_variables()
    print('Wrote xml/MyPVRGuide.xml, DialogPVRInfo.xml and their variables in xml/Variables.xml')
