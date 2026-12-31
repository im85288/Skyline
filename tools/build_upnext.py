#!/usr/bin/env python3
"""Write Up Next's windows (service.upnext) in Silo's player style.

Up Next looks for its windows in the skin first, by file name:
script-upnext-upnext.xml (and -simple), script-upnext-stillwatching.xml
(and -simple) and script-upnext-skip.xml. It fills Window.Property(...)
with the next episode (tvshowtitle, title, season, episode, plot, thumb,
fanart, landscape, rating, endtime), counts down in remaining, and sets
credits_countdown/credits_remaining while the end credits roll. Its
buttons are 3012 (Watch now / Continue watching), 3013 (Close or Stop,
labelled by the add-on), 3014 the countdown bar and 3010 the Skip button.

Silo's Next Up takes over the screen and shrinks the video into a frame
beside the details. Kodi can't draw the playing video inside a dialog, so
the frame shows the next episode's still; the rest is laid out as Silo TV's
grid (the show's art behind, the panel and its buttons top right).

With the Showcase player style (the default) it takes the pause screen's look
instead (tools/build_showcase.py): the playing video dimmed behind, "UP NEXT",
the show's logo, the episode, its facts and plot, and its still on the right.
Up Next finds its controls by id, so the countdown, the buttons and the
eyebrow are shared and slide into the Showcase layout.

A film's popup (movieset, moviefacts) offers the next film in its set as the
credits start. Nothing plays by itself then, so it counts nothing down: the
set is named instead, and the film's facts take the episode's place.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_home import LANDSCAPE, card_body  # noqa: E402
from skyline_common import HERO_META, ROOT, TEXT, write_section  # noqa: E402

UPNEXT = 'service.upnext'
SILO = 'Skin.HasSetting(SkylineSiloOSD)'      # Silo's player style chosen
SHOWCASE = '!' + SILO
FILM = '!String.IsEmpty(Window.Property(movieset))'     # the next film in a set, not an episode
EPISODE = 'String.IsEmpty(Window.Property(movieset))'


def to_showcase(dx, dy, indent='                '):
    """A shared control's move into the Showcase layout."""
    return ('\n%s<animation effect="slide" end="%d,%d" time="0" condition="%s">Conditional</animation>'
            % (indent, dx, dy, SHOWCASE))


def button(control_id, label, width, onleft=None, onright=None):
    moves = ''
    if onleft:
        moves += '\n                    <onleft>%d</onleft>' % onleft
    if onright:
        moves += '\n                    <onright>%d</onright>' % onright
    # The row keeps focus only when asked (silo.deck): Kodi hands it focus as
    # the window opens, and OK would then play that title, not the next episode.
    # Only Silo's style has the row: Kodi would focus a list in a hidden group.
    moves += ('\n                    <ondown condition="%s">SetProperty(silo.deck,1)</ondown>'
              '\n                    <ondown condition="%s">SetFocus(%d)</ondown>' % (SILO, SILO, ON_DECK))
    # The border is half the height: Kodi cuts the bottom off when the two borders don't fit.
    return '''
                <control type="button" id="%(id)d">
                    <width>%(w)d</width><height>80</height>
                    <label>%(label)s</label>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <align>center</align><aligny>center</aligny>
                    <texturefocus border="40" colordiffuse="%(text)s">silo/dialog_button.png</texturefocus>
                    <texturenofocus border="40" colordiffuse="26FFFFFF">silo/dialog_button.png</texturenofocus>
                    <pulseonselect>false</pulseonselect>%(moves)s
                </control>''' % {'id': control_id, 'w': width, 'label': label, 'text': TEXT, 'moves': moves}


ON_DECK = 3100
# Silo's On Deck under the panel: KodiConnectForSilo's Continue Watching, five
# cards across, played from here (resuming where it was left).
ON_DECK_CARD = dict(LANDSCAPE, width=288, height=162)
ON_DECK_PATH = ('plugin://plugin.video.kodiconnectforsilo/?mode=widget&amp;section=continue_watching'
                '&amp;refresh=$INFO[Window(Home).Property(silokodi.library_updated)]'
                # Not the show Up Next is offering; last, as the title isn't URL-encoded.
                '&amp;exclude_show=$INFO[Window.Property(tvshowtitle)]')
# The row's path (SiloUpNextDeckPath) is empty unless it can show: Kodi loads a
# list as its window opens, even in a hidden group (Showcase's), and Up Next
# names the show only after that (onInit), so it would load twice in Silo's.
ON_DECK_SHOWN = '%s + !String.IsEmpty(Window.Property(tvshowtitle))' % SILO

# Silo TV's grid (1920 wide): 160 px margins, five cards of 288 with 40 px
# gaps. The video pane spans two cards; the panel takes the rest.
MARGIN, GAP = 160, 40
PANE_W = 2 * 288 + GAP
PANE_H = PANE_W * 9 // 16
PANE_TOP = 190
PANEL_X = MARGIN + PANE_W + GAP
PANEL_W = 1920 - MARGIN - PANEL_X


# The Showcase layout: the pause screen's (tools/build_showcase.py).
SHOWCASE_X, SHOWCASE_TOP = 120, 150
SHOWCASE_STILL_X, SHOWCASE_STILL_TOP = 1160, 160
SHOWCASE_BUTTONS_TOP = 730


def showcase():
    """The Showcase look's own parts: the dimmed video, the logo, the episode,
    its facts and plot, and its still."""
    return '''
        <control type="group">
            <visible>%(on)s</visible>
            <animation effect="fade" start="0" end="100" time="400">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="240">WindowClose</animation>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="B3000000">colors/white.png</texture>
            </control>
            <control type="image">
                <left>%(x)d</left><top>196</top><width>900</width><height>190</height>
                <aspectratio align="left" aligny="bottom">keep</aspectratio>
                <texture background="true">$INFO[Window.Property(clearlogo)]</texture>
            </control>
            <control type="label">
                <left>%(x)d</left><top>196</top><width>900</width><height>190</height>
                <aligny>bottom</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window.Property(tvshowtitle)]</label>
                <visible>%(episode)s + String.IsEmpty(Window.Property(clearlogo))</visible>
            </control>
            <!-- A film without a logo: its title, large, in place of its line. -->
            <control type="label">
                <left>%(x)d</left><top>374</top><width>900</width><height>80</height>
                <aligny>center</aligny>
                <font>silo_osd_title</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window.Property(title)]</label>
                <visible>%(film)s + String.IsEmpty(Window.Property(clearlogo))</visible>
            </control>
            <control type="label">
                <left>%(x)d</left><top>404</top><width>900</width><height>50</height>
                <font>silo_row</font>
                <textcolor>%(text)s</textcolor>
                <label>$VAR[SiloUpNextTitle]</label>
                <visible>%(episode)s | !String.IsEmpty(Window.Property(clearlogo))</visible>
            </control>
            <control type="label">
                <left>%(x)d</left><top>462</top><width>900</width><height>40</height>
                <font>silo_meta</font>
                <textcolor>%(dim)s</textcolor>
                <label>$VAR[SiloUpNextFacts]$INFO[Window.Property(endtime),  ·  Ends ,]</label>
            </control>
            <control type="textbox">
                <left>%(x)d</left><top>520</top><width>900</width><height>170</height>
                <font>silo_detail</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window.Property(plot)]</label>
                <autoscroll>false</autoscroll>
            </control>
            <control type="image">
                <left>%(sx)d</left><top>%(sy)d</top><width>640</width><height>360</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" diffuse="silo/card_landscape_mask.png">$VAR[SiloUpNextArt]</texture>
            </control>
            <!-- As Silo's Playing Next (2026-11): the episode finishing beside the
                 next one. Its picture, title, how far it is and the time left. -->
            <control type="group">
                <left>%(sx)d</left><top>%(fy)d</top>
                <!-- Or Up Next's developer preview, where nothing plays: it
                     passes the episode before as preview_finishing_*. -->
                <visible>VideoPlayer.Content(episodes) | %(film)s | !String.IsEmpty(Window.Property(preview_finishing_title))</visible>
                <control type="image">
                    <width>192</width><height>108</height>
                    <aspectratio>scale</aspectratio>
                    <texture background="true" diffuse="silo/card_landscape_mask.png">$VAR[SiloFinishingArt]</texture>
                </control>
                <control type="label">
                    <left>216</left><top>0</top><width>424</width><height>30</height>
                    <font>silo_detail</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>NOW FINISHING$VAR[SiloFinishingCode]</label>
                </control>
                <!-- The title alone on its line, scrolling when longer: with the
                     episode code before it, most titles were cut off at 424. -->
                <control type="label">
                    <left>216</left><top>32</top><width>424</width><height>36</height>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <scroll>true</scroll>
                    <scrollspeed>40</scrollspeed>
                    <label>$VAR[SiloFinishingTitle]</label>
                </control>
                <!-- Bar 240 wide, so the time left ("12:34  left", ~140 px) fits beside it. -->
                <control type="image">
                    <left>216</left><top>84</top><width>240</width><height>4</height>
                    <texture colordiffuse="33FFFFFF">colors/white.png</texture>
                </control>
                <!-- The preview's played part: Up Next's preview_finishing_progress
                     (96%%) of the bar, fixed, since Kodi sizes no control from a property. -->
                <control type="image">
                    <left>216</left><top>84</top><width>230</width><height>4</height>
                    <texture colordiffuse="%(text)s">colors/white.png</texture>
                    <visible>!String.IsEmpty(Window.Property(preview_finishing_title))</visible>
                </control>
                <control type="progress">
                    <left>216</left><top>84</top><width>240</width><height>4</height>
                    <info>Player.Progress</info>
                    <visible>String.IsEmpty(Window.Property(preview_finishing_title))</visible>
                    <texturebg colordiffuse="00FFFFFF">colors/white.png</texturebg>
                    <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                </control>
                <control type="label">
                    <left>466</left><top>68</top><width>174</width><height>36</height>
                    <align>right</align>
                    <font>silo_detail</font>
                    <textcolor>%(dim)s</textcolor>
                    <label>$VAR[SiloFinishingLeft]</label>
                </control>
            </control>
        </control>''' % {'on': SHOWCASE, 'x': SHOWCASE_X, 'text': TEXT, 'dim': HERO_META, 'sx': SHOWCASE_STILL_X,
                         'sy': SHOWCASE_STILL_TOP, 'fy': SHOWCASE_STILL_TOP + 360 + 72, 'film': FILM, 'episode': EPISODE}


def label(top, height, font, color, text, visible='', extra='', shared=False):
    return '''
            <control type="label">
                <left>%(x)d</left><top>%(top)d</top>
                <width>%(w)d</width><height>%(h)d</height>
                <aligny>center</aligny>
                <font>%(font)s</font>
                <textcolor>%(color)s</textcolor>
                <label>%(text)s</label>%(visible)s%(extra)s
            </control>''' % {'x': PANEL_X, 'top': top, 'w': PANEL_W, 'h': height, 'font': font,
                             'color': color, 'text': text, 'extra': extra,
                             'visible': ('\n                <visible>%s</visible>' % visible if visible else '')
                             + (to_showcase(SHOWCASE_X - PANEL_X, SHOWCASE_TOP - top) if shared else '')}


def popup(still_watching):
    top = PANE_TOP + 10
    if still_watching:
        eyebrows = label(top, 36, 'silo_meta', '85EDEDED', '$ADDON[%s 30024]' % UPNEXT, shared=True)
        main = '$ADDON[%s 30010]' % UPNEXT  # Continue watching
        what = 'Up Next asks before it plays another episode.'
    else:
        credits = 'String.IsEqual(Window.Property(credits_countdown),true)'
        # Up Next from 1.3.5 counts down in remaining_time (m:ss) too, so a popup
        # opened early shows its time; before that, only the last minute had one.
        timed = '!String.IsEmpty(Window.Property(remaining_time))'
        untimed = 'String.IsEmpty(Window.Property(remaining_time))'
        long_wait = '%s + Integer.IsGreater(Window.Property(remaining),59)' % timed
        seconds = '[[%s + !Integer.IsGreater(Window.Property(remaining),59)] | ' \
                  '[%s + !Integer.IsGreater(Player.TimeRemaining,59)]]' % (timed, untimed)
        eyebrows = (
            label(top, 36, 'silo_meta', '85EDEDED', '[UPPERCASE]NEXT IN $INFO[Window.Property(movieset)][/UPPERCASE]',
                  FILM, shared=True) +
            label(top, 36, 'silo_meta', '85EDEDED', 'UP NEXT IN $INFO[Window.Property(remaining_time)]',
                  '%s + !%s + %s' % (EPISODE, credits, long_wait), shared=True) +
            label(top, 36, 'silo_meta', '85EDEDED', 'UP NEXT',
                  '%s + !%s + %s + Integer.IsGreater(Player.TimeRemaining,59)' % (EPISODE, credits, untimed), shared=True) +
            label(top, 36, 'silo_meta', '85EDEDED', 'UP NEXT IN $INFO[Window.Property(remaining)] S',
                  '%s + !%s + %s' % (EPISODE, credits, seconds), shared=True) +
            # While the credits roll: the countdown and how to keep watching them.
            label(top, 36, 'silo_meta', '85EDEDED',
                  'Next episode in $INFO[Window.Property(remaining_time)]  ·  $ADDON[%s 30051]' % UPNEXT,
                  '%s + %s' % (credits, long_wait), shared=True) +
            label(top, 36, 'silo_meta', '85EDEDED',
                  '$ADDON[%s 30050]  ·  $ADDON[%s 30051]' % (UPNEXT, UPNEXT), '%s + ![%s]' % (credits, long_wait),
                  '\n                <description>credits countdown</description>', shared=True).replace(
                      '<control type="label">', '<control type="label" id="3015">', 1))
        main = 'Play Now'
        what = 'Up Next offers the next episode, or the next film in the set, as this one ends.'
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_upnext.py: %(what)s
     Silo TV's Next Up, full screen: the next episode's art behind, its still
     where Silo frames the playing video (Kodi can't frame it in a dialog),
     and the details and buttons beside it, top right. -->
<window>
    <defaultcontrol always="true">3012</defaultcontrol>
    <zorder>1</zorder>
    <controls>
        <control type="group">
            <visible>%(silo)s</visible>
            <animation effect="fade" start="0" end="100" time="300">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="240">WindowClose</animation>
            <control type="image">
                <width>1920</width><height>1080</height>
                <texture colordiffuse="FF0D0F12">colors/white.png</texture>
            </control>
            <control type="image">
                <width>1920</width><height>1080</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" colordiffuse="59FFFFFF">$VAR[SiloUpNextBackdrop]</texture>
            </control>
            <control type="image">
                <left>0</left><bottom>0</bottom>
                <width>1920</width><height>720</height>
                <texture>silo/scrim_bottom.png</texture>
            </control>
        </control>%(showcase)s
        <control type="group">
            <animation effect="fade" start="0" end="100" time="300">WindowOpen</animation>
            <animation effect="slide" start="0,40" end="0,0" time="300" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="240">WindowClose</animation>
            <!-- The pane: the next episode's still with a hairline edge, and the countdown. -->
            <control type="group">
            <visible>%(silo)s</visible>
            <control type="image">
                <left>%(x)d</left><top>%(pane_top)d</top>
                <width>%(pane_w)d</width><height>%(pane_h)d</height>
                <texture diffuse="silo/card_landscape_mask.png" colordiffuse="FF1A1D27">colors/white.png</texture>
            </control>
            <control type="image">
                <left>%(x)d</left><top>%(pane_top)d</top>
                <width>%(pane_w)d</width><height>%(pane_h)d</height>
                <aspectratio>scale</aspectratio>
                <texture background="true" diffuse="silo/card_landscape_mask.png">$VAR[SiloUpNextArt]</texture>
            </control>
            <control type="image">
                <left>%(x)d</left><top>%(pane_top)d</top>
                <width>%(pane_w)d</width><height>%(pane_h)d</height>
                <texture diffuse="silo/card_landscape_mask.png">silo/card_scrim.png</texture>
            </control>
            <control type="image">
                <left>%(x)d</left><top>%(pane_top)d</top>
                <width>%(pane_w)d</width><height>%(pane_h)d</height>
                <texture border="24" colordiffuse="29FFFFFF">silo/card_landscape_focus.png</texture>
            </control>
            </control>
            <control type="progress" id="3014">%(bar_move)s
                <visible>%(episode_shown)s</visible>
                <left>%(bar_x)d</left><top>%(bar_top)d</top>
                <width>%(bar_w)d</width><height>6</height>
                <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                <lefttexture /><righttexture /><overlaytexture />
                <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
            </control>
            <!-- The panel. -->%(eyebrows)s
            <control type="group">
            <visible>%(silo)s</visible>%(show)s%(episode)s%(plot)s
            </control>
            <control type="grouplist" id="3000">%(buttons_move)s
                <left>%(panel_x)d</left><top>%(buttons_top)d</top>
                <width>%(panel_w)d</width><height>80</height>
                <orientation>horizontal</orientation>
                <itemgap>20</itemgap>%(main)s%(close)s
            </control>
            <!-- On Deck: the rest of Continue Watching (Silo's style). -->
            <control type="group">
            <visible>%(silo)s</visible>
            <control type="label">
                <left>%(x)d</left><top>%(deck_top)d</top>
                <width>1200</width><height>46</height>
                <font>silo_row</font>
                <textcolor>%(text)s</textcolor>
                <label>Continue Watching</label>
                <visible>Integer.IsGreater(Container(%(deck)d).NumItems,0) | Container(%(deck)d).IsUpdating</visible>
            </control>
            <control type="list" id="%(deck)d">
                <left>%(deck_x)d</left><top>%(deck_list_top)d</top>
                <width>%(deck_w)d</width><height>%(deck_h)d</height>
                <orientation>horizontal</orientation>
                <scrolltime tween="cubic" easing="out">280</scrolltime>
                <onup>ClearProperty(silo.deck)</onup>
                <onup>SetFocus(3012)</onup>
                <!-- allowhiddenfocus: hidden while its path is empty, it still sees the
                     path come (Kodi never loads a hidden list whose path changed). -->
                <visible allowhiddenfocus="true">Integer.IsGreater(Container(%(deck)d).NumItems,0) | Container(%(deck)d).IsUpdating</visible>
                <onfocus condition="!String.IsEqual(Window.Property(silo.deck),1)">SetFocus(3012)</onfocus>
                <!-- Not PlayMedia here: started under Up Next's open dialog, Kodi's two busy
                     spinners met and Kodi quit ("two concurrent busydialogs"). Note the title,
                     close the dialog as Back does (Up Next keeps the video playing), and a
                     timer plays it once Up Next has let go (Timers.xml). -->
                <onclick>SetProperty(silo.deck_play,$ESCINFO[ListItem.FileNameAndPath],home)</onclick>
                <onclick condition="Integer.IsGreater(ListItem.PercentPlayed,0)">SetProperty(silo.deck_resume,resume,home)</onclick>
                <onclick condition="!Integer.IsGreater(ListItem.PercentPlayed,0)">SetProperty(silo.deck_resume,noresume,home)</onclick>
                <onclick>Action(Back)</onclick>
                <content target="videos">%(deck_path)s</content>
                <itemlayout width="%(deck_item_w)d" height="%(deck_h)d">%(deck_card)s
                </itemlayout>
                <focusedlayout width="%(deck_item_w)d" height="%(deck_h)d">%(deck_card_focused)s
                </focusedlayout>
            </control>
            </control>
        </control>
    </controls>
</window>
''' % {'what': what, 'x': MARGIN, 'silo': SILO, 'showcase': showcase(),
       'bar_move': to_showcase(SHOWCASE_STILL_X + 30 - (MARGIN + 18), SHOWCASE_STILL_TOP + 376 - (PANE_TOP + PANE_H - 6)),
       'buttons_move': to_showcase(SHOWCASE_X - PANEL_X, SHOWCASE_BUTTONS_TOP - (PANE_TOP + PANE_H - 80)), 'pane_top': PANE_TOP, 'pane_w': PANE_W, 'pane_h': PANE_H,
       'bar_x': MARGIN + 18, 'bar_top': PANE_TOP + PANE_H - 6, 'bar_w': PANE_W - 36, 'text': TEXT,
       'panel_x': PANEL_X, 'panel_w': PANEL_W, 'buttons_top': PANE_TOP + PANE_H - 80, 'eyebrows': eyebrows,
       'deck': ON_DECK, 'deck_top': PANE_TOP + PANE_H + 56, 'deck_list_top': PANE_TOP + PANE_H + 112,
       # Cards start at the margin (their focus ring sits 6 px outside).
       'deck_x': MARGIN - 6, 'deck_w': 1920 - MARGIN + 6, 'deck_h': ON_DECK_CARD['height'] + 12 + 76,
       'deck_item_w': ON_DECK_CARD['width'] + GAP, 'deck_path': '$VAR[SiloUpNextDeckPath]',
       'deck_card': card_body(ON_DECK_CARD, False), 'deck_card_focused': card_body(ON_DECK_CARD, True, ON_DECK),
       'show': label(top + 44, 60, 'silo_wordmark', TEXT, '$VAR[SiloUpNextName]'),
       'episode': label(top + 110, 40, 'silo_meta', '9EEDEDED',
                        '$INFO[Window.Property(season),S,]$INFO[Window.Property(episode), E,  ]'
                        '[COLOR %s]$INFO[Window.Property(title)][/COLOR]'
                        '$INFO[Window.Property(endtime),  ·  Ends ,]' % TEXT, EPISODE)
       + label(top + 110, 40, 'silo_meta', '9EEDEDED',
               '$INFO[Window.Property(moviefacts)]$INFO[Window.Property(endtime),  ·  Ends ,]', FILM),
       'plot': '''
            <control type="textbox">
                <left>%d</left><top>%d</top>
                <width>%d</width><height>62</height>
                <font>silo_detail</font>
                <textcolor>94EDEDED</textcolor>
                <label>$INFO[Window.Property(plot)]</label>
                <autoscroll>false</autoscroll>
            </control>''' % (PANEL_X, top + 162, PANEL_W),
       'episode_shown': EPISODE, 'main': button(3012, main, 340, onright=3013),
       'close': button(3013, '$ADDON[%s 30034]' % UPNEXT, 220, onleft=3012)}

SKIP_W, SKIP_H, SKIP_ROUND, SLICES = 380, 96, 48, 4  # the Skip button, its round ends and their strips (pill_slices)
SKIP_NOTES = ((3021, 30062), (3022, 30063))  # hidden labels with Up Next's "Skipping intro" and "Skipping recap"
FILL_TIME = 2900  # its NOTE_TIME is 3 s


def skip_fill():
    """Before a skip that comes by itself the button fills from left to right, and is full as it comes. Up Next's other
    two, Skip intro and Always play this intro, wait for a press and stay plain: they're told apart by their words,
    as a condition can't hold $ADDON[] itself."""
    noted = ' | '.join('String.IsEqual(Window.Property(label),Control.GetLabel(%d))' % n for n, _ in SKIP_NOTES)
    when = '!String.IsEmpty(Window.Property(label)) + [%s]' % noted
    strip = SKIP_ROUND // SLICES
    pieces = [(n * strip, strip, 'silo/pill_slice_%d.png' % (n + 1), '') for n in range(SLICES)]
    pieces += [(SKIP_ROUND, SKIP_W - 2 * SKIP_ROUND, 'colors/white.png', '')]
    pieces += [(SKIP_W - (n + 1) * strip, strip, 'silo/pill_slice_%d.png' % (n + 1), ' flipx="true"') for n in reversed(range(SLICES))]
    out = ''.join('''
            <control type="label" id="%d"><width>1</width><height>1</height><visible>false</visible><label>$ADDON[%s %d]</label></control>''' % (n, UPNEXT, text)
                  for n, text in SKIP_NOTES)
    for x, width, texture, turned in pieces:
        start, end = (FILL_TIME * edge // SKIP_W for edge in (x, x + width))
        out += '''
            <control type="image">
                <left>%d</left><width>%d</width><height>%d</height>
                <texture%s colordiffuse="47FFFFFF">%s</texture>
                <visible>%s</visible>
                <animation effect="zoom" start="0,100" end="100,100" center="%d,0" time="%d" delay="%d">Visible</animation>
            </control>''' % (x, width, SKIP_H, turned, texture, when, x, end - start, start)
    return out


SKIP = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_upnext.py: Up Next's Skip intro / Skip recap
     button as Silo's skip pill, bottom right above where the player's
     controls sit: dark glass with a faint outline, white outline and text
     with focus. The glass is pill_48.png, the outline's own shape: it reaches
     the outline all round. Before a skip that comes by itself it fills from left
     to right (skip_fill). Control 3010 is the button. -->
<window>
    <defaultcontrol always="true">3010</defaultcontrol>
    <zorder>1</zorder>
    <controls>
        <control type="group">
            <right>64</right><bottom>112</bottom>
            <width>380</width><height>96</height>
            <animation effect="fade" start="0" end="100" time="240">WindowOpen</animation>
            <animation effect="slide" start="40,0" end="0,0" time="240" tween="cubic" easing="out">WindowOpen</animation>
            <animation effect="fade" start="100" end="0" time="200">WindowClose</animation>
            <!-- Up above the player's controls while they show, as Silo's does. -->
            <animation effect="slide" end="0,-240" time="220" tween="cubic" easing="out" condition="Window.IsVisible(videoosd) | Window.IsVisible(seekbar)">Conditional</animation>
            <control type="button" id="3010">
                <width>380</width><height>96</height>
                <label>$INFO[Window.Property(label)]</label>
                <font>silo_meta</font>
                <textcolor>8CFFFFFF</textcolor>
                <focusedcolor>FFFFFFFF</focusedcolor>
                <align>center</align><aligny>center</aligny>
                <texturefocus border="48" colordiffuse="A6000000">silo/pill_48.png</texturefocus>
                <texturenofocus border="48" colordiffuse="A6000000">silo/pill_48.png</texturenofocus>
                <pulseonselect>false</pulseonselect>
            </control>''' + skip_fill() + '''
            <control type="image">
                <width>380</width><height>96</height>
                <texture border="48" colordiffuse="FFFFFFFF">silo/pill_ring.png</texture>
                <visible>Control.HasFocus(3010)</visible>
            </control>
            <control type="image">
                <width>380</width><height>96</height>
                <texture border="48" colordiffuse="40FFFFFF">silo/pill_ring.png</texture>
                <visible>!Control.HasFocus(3010)</visible>
            </control>
        </control>
    </controls>
</window>
'''

VARIABLES = '''    <!-- The show, or the film itself: its set is named above (movieset). -->
    <variable name="SiloUpNextName">
        <value condition="!String.IsEmpty(Window.Property(movieset))">$INFO[Window.Property(title)]</value>
        <value>$INFO[Window.Property(tvshowtitle)]</value>
    </variable>
    <variable name="SiloUpNextTitle">
        <value condition="!String.IsEmpty(Window.Property(movieset))">$INFO[Window.Property(title)]</value>
        <value>$INFO[Window.Property(season),S,]$INFO[Window.Property(episode), E,]$INFO[Window.Property(title), · ,]</value>
    </variable>
    <variable name="SiloUpNextFacts">
        <value condition="!String.IsEmpty(Window.Property(moviefacts))">$INFO[Window.Property(moviefacts)]</value>
        <value>$INFO[Window.Property(year)]</value>
    </variable>
    <variable name="SiloUpNextBackdrop">
        <value condition="!String.IsEmpty(Window.Property(fanart))">$INFO[Window.Property(fanart)]</value>
        <value condition="!String.IsEmpty(Window.Property(landscape))">$INFO[Window.Property(landscape)]</value>
        <value>$INFO[Window.Property(thumb)]</value>
    </variable>
    <variable name="SiloUpNextArt">
        <value condition="!String.IsEmpty(Window.Property(thumb))">$INFO[Window.Property(thumb)]</value>
        <value condition="!String.IsEmpty(Window.Property(landscape))">$INFO[Window.Property(landscape)]</value>
        <value>$INFO[Window.Property(fanart)]</value>
    </variable>
    <variable name="SiloFinishingArt">
        <value condition="!String.IsEmpty(Window.Property(preview_finishing_art))">$INFO[Window.Property(preview_finishing_art)]</value>
        <!-- A film's thumb is its poster. -->
        <value condition="!String.IsEmpty(Window.Property(movieset)) + !String.IsEmpty(Player.Art(landscape))">$INFO[Player.Art(landscape)]</value>
        <value condition="!String.IsEmpty(Window.Property(movieset))">$INFO[Player.Art(fanart)]</value>
        <value condition="!String.IsEmpty(Player.Art(thumb))">$INFO[Player.Art(thumb)]</value>
        <value condition="!String.IsEmpty(Player.Art(tvshow.landscape))">$INFO[Player.Art(tvshow.landscape)]</value>
        <value>$INFO[Player.Art(fanart)]</value>
    </variable>
    <variable name="SiloFinishingCode">
        <value condition="!String.IsEmpty(Window.Property(preview_finishing_title))">$INFO[Window.Property(preview_finishing_season),  ·  S,]$INFO[Window.Property(preview_finishing_episode), E,]</value>
        <value>$INFO[VideoPlayer.Season,  ·  S,]$INFO[VideoPlayer.Episode, E,]</value>
    </variable>
    <variable name="SiloFinishingTitle">
        <value condition="!String.IsEmpty(Window.Property(preview_finishing_title))">$INFO[Window.Property(preview_finishing_title)]</value>
        <value>$INFO[VideoPlayer.Title]</value>
    </variable>
    <variable name="SiloFinishingLeft">
        <value condition="!String.IsEmpty(Window.Property(preview_finishing_title))">$INFO[Window.Property(preview_finishing_remaining),,  left]</value>
        <value>$INFO[Player.TimeRemaining(mm:ss),,  left]</value>
    </variable>
    <variable name="SiloUpNextDeckPath">
        <value condition="%s">%s</value>
    </variable>
''' % (ON_DECK_SHOWN, ON_DECK_PATH)
START, END = '    <!-- Silo Up Next variables (tools/build_upnext.py) -->\n', '    <!-- end Silo Up Next variables -->\n'


TIMER_START, TIMER_END = '    <!-- Silo Up Next (tools/build_upnext.py) -->\n', '    <!-- end Silo Up Next -->\n'
# A Continue Watching title chosen in an Up Next dialog: played once the
# dialog has closed (Up Next clears service.upnext.dialog then).
TIMERS = '''    <timer>
        <name>silo_deck_play</name>
        <start reset="true">!String.IsEmpty(Window(Home).Property(silo.deck_play)) + String.IsEmpty(Window(Home).Property(service.upnext.dialog))</start>
        <stop>true</stop>
        <onstop>PlayMedia($ESCINFO[Window(Home).Property(silo.deck_play)],$INFO[Window(Home).Property(silo.deck_resume)])</onstop>
        <onstop>ClearProperty(silo.deck_play,home)</onstop>
    </timer>
'''


def add_timers():
    write_section(os.path.join(ROOT, 'xml', 'Timers.xml'), TIMER_START, TIMER_END, TIMER_START + TIMERS + TIMER_END, '</timers>')


def add_variables():
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), START, END, START + VARIABLES + END, '</includes>')


if __name__ == '__main__':
    for name, still in (('upnext', False), ('stillwatching', True)):
        page = popup(still)
        for suffix in ('', '-simple'):
            with open(os.path.join(ROOT, 'xml', 'script-upnext-%s%s.xml' % (name, suffix)), 'w',
                      encoding='utf-8') as handle:
                handle.write(page)
    with open(os.path.join(ROOT, 'xml', 'script-upnext-skip.xml'), 'w', encoding='utf-8') as handle:
        handle.write(SKIP)
    add_variables()
    add_timers()
    print('Wrote xml/script-upnext-*.xml, their variables in xml/Variables.xml and timer in xml/Timers.xml')
