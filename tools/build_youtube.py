#!/usr/bin/env python3
"""Skyline's own layouts for the YouTube add-on's two windows (plugin.video.youtube 8):

    python3 tools/build_youtube.py

Writes xml/youtube-tv.xml (the add-on's TV interface, opened by the bar's
YouTube button) and xml/youtube-overlay.xml (its player overlay: the video in
a box beside its comments, related videos or live chat). Kodi opens a script's
window from the skin when the skin has a file of that name, so these replace
the add-on's own layouts while Skyline is the skin, and the add-on's code goes
on filling them.

These are Skyline's own layouts (GPL-2.0-only, as the skin), written against
the controls and properties the add-on's code fills (ADDON_CONTRACT); they
copy nothing from the add-on's templates (GPL-3.0-only). If an add-on update
changes those ids or properties, the window misbehaves until this builder
follows it: check the contract against the add-on's own templates
(resources/tv/youtube-tv.xml and youtube-overlay.xml) at each update.
"""
import os

from build_home import YOUTUBE_LEAVE, YOUTUBE_LEAVING, YOUTUBE_TAB, YOUTUBE_TO_BAR, bar_shade, youtube_bar
from build_showcase import BAR_W, BAR_X, BUBBLE_TOP
from skyline_common import ROOT, SAFE_X, TEXT, TEXT_DIM, TITLE_DIM, SUB_DIM, HERO_META, HINT_DIM, PLOT, write_section

# The add-on version these layouts were written against (checked by hand at each update).
ADDON_CONTRACT = '8.0.0~beta18'
# The menu's test for a bar button having chosen something (YOUTUBE_LEAVE holds the button's id): its own
# condition, read nowhere else. Kodi keeps a condition's answer until the frame has been drawn, and shares it
# between every condition that reads it. The fallback timer (build_home.py youtube_leave_timers) reads
# String.IsEmpty(...) of the same property, and now and then it did so in the frame of the click, before the
# click set the property: the menu's <onfocus> then had the stale "empty", sent no Back, and the timer closed
# the window a second later (1 trip in 7-10, measured on a TV box).
LEAVING_NOW = 'Integer.IsGreater(Window(Home).Property(%s),0)' % YOUTUBE_LEAVE

# The add-on's own pictures (its rail icons come with the items; these are its masks and app icon).
ADDON_MEDIA = 'special://home/addons/plugin.video.youtube/resources/tv/media'

# --- The TV interface -------------------------------------------------------------------------------
# Controls the add-on's code drives (resources/lib/youtube/tv/window.py):
RAIL = 100       # the menu list (Search, Home, Shorts, ..., Now playing)
ROW = 200        # the focused row: the add-on moves rows through it as Up and Down are pressed
NEXT_ROW = 201   # a look at the row below

RAIL_W = 120             # the menu's icons, at rest
RAIL_OPEN_W = 440        # with labels, while it has focus
LEFT = 200               # where the hero's text and the rows' titles start
CARD_W, CARD_H = 384, 216
GAP = 32
GROW = 108               # focus: the card grows (Silo's Apple TV focus, a little less in a dense row)
ROOM = 12                # around a card's picture, for it to grow into
SLOT_W, SLOT_H = CARD_W + GAP, ROOM + CARD_H + ROOM + 92
ROW0_TITLE, ROW0_LIST = 468, 516
ROW1_TITLE = ROW0_LIST + SLOT_H + 8
ROW1_LIST = ROW1_TITLE + 48

MASK = 'silo/card_landscape_mask.png'
RIM = 'silo/card_landscape_rim.png'


def card(focused):
    """A row's card: its picture (or a channel's round one, an icon, a text or a comment), with its
    progress, badge, title and second line under it. The add-on sets the item properties named."""
    lit = 'Control.HasFocus(%d)' % ROW if focused else 'false'
    pic = '''
                <control type="group">
                    <left>%(room)d</left><top>%(room)d</top>%(grow)s
                    <control type="image">
                        <width>%(w)d</width><height>%(h)d</height>
                        <visible>!String.IsEqual(ListItem.Property(round),1)</visible>
                        <texture diffuse="%(mask)s" colordiffuse="SkylineCard">colors/white.png</texture>
                    </control>
                    <control type="image">
                        <width>%(w)d</width><height>%(h)d</height>
                        <aspectratio>scale</aspectratio>
                        <visible>!String.IsEqual(ListItem.Property(round),1)</visible>
                        <texture background="true" diffuse="%(mask)s">$INFO[ListItem.Art(thumb)]</texture>
                    </control>
                    <!-- A channel: its picture in a circle. -->
                    <control type="image">
                        <left>%(round_x)d</left>
                        <width>%(h)d</width><height>%(h)d</height>
                        <aspectratio>scale</aspectratio>
                        <visible>String.IsEqual(ListItem.Property(round),1)</visible>
                        <texture background="true" diffuse="silo/avatar_mask.png">$INFO[ListItem.Art(thumb)]</texture>
                    </control>%(ring)s
                    <!-- A menu tile (an icon) or a text tile (a topic, Show more). -->
                    <control type="image">
                        <left>%(icon_x)d</left><top>%(icon_y)d</top>
                        <width>%(icon)d</width><height>%(icon)d</height>
                        <visible>String.IsEqual(ListItem.Property(icon_tile),1)</visible>
                        <texture colordiffuse="%(text)s">$INFO[ListItem.Art(icon)]</texture>
                    </control>
                    <control type="label">
                        <left>24</left><width>%(text_w)d</width><height>%(h)d</height>
                        <font>silo_row</font>
                        <align>center</align><aligny>center</aligny>
                        <wrapmultiline>true</wrapmultiline>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                        <visible>String.IsEqual(ListItem.Property(text_tile),1)</visible>
                    </control>
                    <!-- A comment: its author's picture and the start of its text. -->
                    <control type="group">
                        <visible>String.IsEqual(ListItem.Property(comment_tile),1)</visible>
                        <control type="image">
                            <left>20</left><top>20</top><width>52</width><height>52</height>
                            <aspectratio>scale</aspectratio>
                            <texture background="true" diffuse="silo/avatar_mask.png">$INFO[ListItem.Art(icon)]</texture>
                        </control>
                        <control type="textbox">
                            <left>88</left><top>16</top><width>%(ctext_w)d</width><height>%(ctext_h)d</height>
                            <font>silo_card_sub</font>
                            <textcolor>%(text)s</textcolor>
                            <label>$INFO[ListItem.Property(text)]</label>
                        </control>
                    </control>
                    <!-- How far it's been watched, as Skyline's cards show it. -->
                    <control type="progress">
                        <left>16</left><top>%(prog_y)d</top>
                        <width>%(prog_w)d</width><height>6</height>
                        <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
                        <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                        <info>ListItem.Property(progress)</info>
                        <visible>!String.IsEmpty(ListItem.Property(progress))</visible>
                    </control>
                    <!-- Its length, or LIVE (the add-on's colour, red for live): in the corner, raised
                         over a progress bar. -->
                    <control type="group">
                        <left>%(badge_x)d</left><top>%(badge_y)d</top>
                        <visible>!String.IsEmpty(ListItem.Property(badge))</visible>
                        <animation effect="slide" end="0,-%(badge_lift)d" time="0" condition="!String.IsEmpty(ListItem.Property(progress))">Conditional</animation>
                        <control type="image">
                            <width>112</width><height>36</height>
                            <texture border="18" colordiffuse="$INFO[ListItem.Property(badge_color)]">silo/pill_18.png</texture>
                        </control>
                        <control type="label">
                            <width>112</width><height>36</height>
                            <font>silo_badge</font>
                            <align>center</align><aligny>center</aligny>
                            <textcolor>%(text)s</textcolor>
                            <label>$INFO[ListItem.Property(badge)]</label>
                        </control>
                    </control>%(sheen)s
                </control>''' % {
        'room': ROOM, 'w': CARD_W, 'h': CARD_H, 'mask': MASK, 'text': TEXT,
        'round_x': (CARD_W - CARD_H) // 2, 'icon': CARD_H * 2 // 5,
        'icon_x': (CARD_W - CARD_H * 2 // 5) // 2, 'icon_y': (CARD_H - CARD_H * 2 // 5) // 2,
        'text_w': CARD_W - 48, 'ctext_w': CARD_W - 104, 'ctext_h': CARD_H - 32,
        'prog_y': CARD_H - 16, 'prog_w': CARD_W - 32, 'badge_x': CARD_W - 124, 'badge_y': CARD_H - 48, 'badge_lift': 14,
        'grow': ('\n                    <animation effect="zoom" start="100" end="%d" time="180" tween="sine" '
                 'easing="out" center="auto" condition="%s">Conditional</animation>' % (GROW, lit)) if focused else '',
        'ring': ('''
                    <!-- Focused, a ring 6 px outside it, as cast photos have (cards get a sheen and rim). -->
                    <control type="image">
                        <left>%d</left><top>-6</top><width>228</width><height>228</height>
                        <visible>%s + String.IsEqual(ListItem.Property(round),1)</visible>
                        <texture colordiffuse="%s">silo/channel_ring.png</texture>
                    </control>''' % ((CARD_W - CARD_H) // 2 - 6, lit, TEXT)) if focused else '',
        'sheen': ('''
                    <control type="group">
                        <visible>%s + !String.IsEqual(ListItem.Property(round),1)</visible>
                        <control type="image">
                            <width>%d</width><height>%d</height>
                            <texture diffuse="%s" colordiffuse="0FFFFFFF">colors/white.png</texture>
                        </control>
                        <control type="image">
                            <width>%d</width><height>%d</height>
                            <texture colordiffuse="33FFFFFF">%s</texture>
                        </control>
                    </control>''' % (lit, CARD_W, CARD_H, MASK, CARD_W, CARD_H, RIM)) if focused else ''}
    words = '''
                <control type="label">
                    <left>%(x)d</left><top>%(y1)d</top><width>%(w)d</width><height>36</height>
                    <font>silo_card_title</font>
                    <textcolor>%(title)s</textcolor>
                    <scroll>%(scroll)s</scroll>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>!String.IsEqual(ListItem.Property(text_tile),1)</visible>
                </control>
                <control type="label">
                    <left>%(x)d</left><top>%(y2)d</top><width>%(w)d</width><height>32</height>
                    <font>silo_card_sub</font>
                    <textcolor>%(sub)s</textcolor>
                    <scroll>%(scroll)s</scroll>
                    <label>$INFO[ListItem.Label2]</label>
                </control>''' % {'x': ROOM + 2, 'w': CARD_W - 4, 'y1': ROOM + CARD_H + 22, 'y2': ROOM + CARD_H + 58,
                                 'title': TEXT if focused else TITLE_DIM, 'sub': TEXT_DIM if focused else SUB_DIM,
                                 'scroll': 'true' if focused else 'false'}
    if focused:
        # Titles scroll only while the row has focus: still while the menu is open over it.
        words = words.replace('<scroll>true</scroll>', '<scroll>true</scroll>\n                    '
                              '<visible>Control.HasFocus(%d)</visible>' % ROW, 1)
        words += '''
                <control type="label">
                    <left>%(x)d</left><top>%(y1)d</top><width>%(w)d</width><height>36</height>
                    <font>silo_card_title</font>
                    <textcolor>%(title)s</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>!Control.HasFocus(%(row)d) + !String.IsEqual(ListItem.Property(text_tile),1)</visible>
                </control>''' % {'x': ROOM + 2, 'w': CARD_W - 4, 'y1': ROOM + CARD_H + 22, 'title': TEXT, 'row': ROW}
        # (the scrolling title above carries both visible conditions: Kodi ANDs a control's <visible>s)
    return pic + words


def rail_item(focused):
    """A menu entry: its icon (a channel's in a circle), its label while the menu is open, and a mark on
    the page showing. Now playing shows four rising bars in place of an icon."""
    on_pill = 'Control.HasFocus(%d)' % RAIL if focused else 'false'
    bar = 'SkylineFocusText' if focused else TEXT
    bars = ''.join('''
                    <control type="image">
                        <left>%d</left><top>24</top><width>6</width><height>36</height>
                        <animation effect="zoom" start="100,25" end="100,100" center="auto" time="%d" tween="sine"
                                   easing="inout" pulse="true" condition="true">Conditional</animation>
                        <texture colordiffuse="%s">colors/white.png</texture>
                    </control>''' % (x, t, bar) for x, t in ((2, 520), (14, 700), (26, 580), (38, 640)))
    return '''%(pill)s
                <!-- The page showing: Skyline's faint pill, as the bar's selected tab. -->
                <control type="image">
                    <left>30</left><top>12</top><width>60</width><height>60</height>
                    <texture colordiffuse="26FFFFFF">silo/avatar_mask.png</texture>
                    <visible>String.IsEqual(ListItem.Property(current),1) + !%(on_pill)s</visible>
                </control>
                <control type="group">
                    <left>38</left>
                    <visible>String.IsEqual(ListItem.Property(wave),1)</visible>%(bars)s
                </control>
                <control type="image">
                    <left>40</left><top>22</top><width>40</width><height>40</height>
                    <visible>!String.IsEqual(ListItem.Property(round),1) + !String.IsEqual(ListItem.Property(wave),1) + !%(on_pill)s</visible>
                    <texture colordiffuse="B3EDEDED">$INFO[ListItem.Art(icon)]</texture>
                </control>
                <control type="image">
                    <left>40</left><top>22</top><width>40</width><height>40</height>
                    <visible>!String.IsEqual(ListItem.Property(round),1) + !String.IsEqual(ListItem.Property(wave),1) + %(on_pill)s</visible>
                    <texture colordiffuse="SkylineFocusText">$INFO[ListItem.Art(icon)]</texture>
                </control>
                <control type="image">
                    <left>40</left><top>22</top><width>40</width><height>40</height>
                    <aspectratio>scale</aspectratio>
                    <visible>String.IsEqual(ListItem.Property(round),1)</visible>
                    <texture background="true" diffuse="silo/avatar_mask.png">$INFO[ListItem.Art(icon)]</texture>
                </control>
                <control type="label">
                    <left>112</left><width>300</width><height>84</height>
                    <font>silo_tab</font>
                    <aligny>center</aligny>
                    <textcolor>%(label)s</textcolor>
                    <scroll>%(scroll)s</scroll>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>Control.HasFocus(%(rail)d)</visible>
                </control>''' % {
        'pill': ('''
                <control type="image">
                    <left>20</left><top>8</top><width>400</width><height>68</height>
                    <texture border="34" colordiffuse="SkylineFocus">silo/pill_34.png</texture>
                    <visible>Control.HasFocus(%d)</visible>
                </control>''' % RAIL) if focused else '',
        'on_pill': on_pill, 'bars': bars, 'rail': RAIL,
        'label': 'SkylineFocusText' if focused else TAB_DIM_TEXT,
        'scroll': 'true' if focused else 'false'}


TAB_DIM_TEXT = 'B3EDEDED'


def tv_window():
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_youtube.py: edit that, not this. -->
<!-- The YouTube add-on's TV interface, as a Skyline page: the focused video as the hero (its
     picture faded in from the right, its title, details and description), the focused row of
     cards and a look at the next, and the add-on's menu at the left edge. Written for
     plugin.video.youtube %(contract)s: the add-on fills the menu (%(rail)d), the focused row
     (%(row)d) and the next (%(next)d), and Window.Property(screen.title | row0.title |
     row1.title | plot.scroll | busy | message). -->
<window>
    <defaultcontrol always="true">%(row)d</defaultcontrol>
    <controls>
        <!-- A video playing behind the window: drawn here, under the page, or it stalls. -->
        <control type="videowindow">
            <width>1920</width><height>1080</height>
            <visible>Player.HasVideo</visible>
        </control>
        <control type="image">
            <width>1920</width><height>1080</height>
            <texture colordiffuse="SkylineBackground">colors/white.png</texture>
        </control>

        <!-- The hero: the focused card's video or channel. -->
        <control type="group">
            <visible>!String.IsEmpty(Container(%(row)d).ListItem.Label)</visible>
            <control type="image">
                <left>576</left><top>0</top><width>1344</width><height>756</height>
                <aspectratio>scale</aspectratio>
                <fadetime>240</fadetime>
                <!-- dimmed: YouTube's pictures carry big words of their own, which fight the title -->
                <texture background="true" diffuse="silo/hero_mask.png" colordiffuse="99FFFFFF">$INFO[Container(%(row)d).ListItem.Art(fanart)]</texture>
                <visible>!Container(%(row)d).Scrolling</visible>
                <animation effect="fade" start="100" end="0" time="160">Hidden</animation>
                <animation effect="fade" start="0" end="100" time="320">Visible</animation>
            </control>%(shade)s
            <!-- Two lines at most: a textbox shows only the lines its box holds (with aligny it showed a third).
                 It draws whole lines at the font's line height, so the spaced font: at Kodi's own the
                 second line's descenders were cut ("Biggest"). -->
            <control type="textbox">
                <left>%(left)d</left><top>172</top><width>1060</width><height>164</height>
                <font>silo_tv_title_spaced</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Container(%(row)d).ListItem.Label]</label>
            </control>
            <!-- The add-on's description starts with the channel, views and age. One too long for the box
                 scrolls up while the row has focus, after a pause to start reading: a line every 3 seconds,
                 back to the top 10 seconds after the end. The add-on clears plot.scroll for a moment after
                 each move, so every description starts at the top with the full pause. -->
            <control type="textbox">
                <left>%(left)d</left><top>340</top><width>860</width><height>104</height>
                <font>silo_plot</font>
                <textcolor>%(plot)s</textcolor>
                <autoscroll delay="5000" time="3000" repeat="10000">Control.HasFocus(%(row)d) + !String.IsEmpty(Window.Property(plot.scroll))</autoscroll>
                <label>$INFO[Container(%(row)d).ListItem.Property(plot)]</label>
            </control>
        </control>
        <!-- Which page: Home, Subscriptions, a channel... (under Skyline's bar) -->
        <control type="label">
            <left>%(left)d</left><top>132</top><width>1200</width><height>40</height>
            <font>silo_meta</font>
            <textcolor>%(hint)s</textcolor>
            <label>[UPPERCASE]$INFO[Window.Property(screen.title)][/UPPERCASE]</label>
        </control>

        <!-- The focused row: the add-on moves the page's rows through it. -->
        <control type="label">
            <left>%(left)d</left><top>%(row0_title)d</top><width>1500</width><height>48</height>
            <font>silo_row</font>
            <textcolor>%(text)s</textcolor>
            <label>$INFO[Window.Property(row0.title)]</label>
        </control>
        <control type="fixedlist" id="%(row)d">
            <left>%(list_x)d</left><top>%(row0_list)d</top><width>%(list_w)d</width><height>%(slot_h)d</height>
            <orientation>horizontal</orientation>
            <focusposition>0</focusposition>
            <scrolltime tween="cubic" easing="out">220</scrolltime>
            <onleft>%(rail)d</onleft>
            <onright>noop</onright>
            <onup>%(row)d</onup>
            <ondown>%(row)d</ondown>
            <itemlayout width="%(slot_w)d" height="%(slot_h)d">%(card)s
            </itemlayout>
            <focusedlayout width="%(slot_w)d" height="%(slot_h)d">%(card_focused)s
            </focusedlayout>
        </control>
        <!-- The next row: its title and a look at its cards. -->
        <control type="group">
            <animation effect="fade" end="45" time="0" condition="true">Conditional</animation>
            <control type="label">
                <left>%(left)d</left><top>%(row1_title)d</top><width>1500</width><height>48</height>
                <font>silo_row</font>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window.Property(row1.title)]</label>
            </control>
            <control type="fixedlist" id="%(next)d">
                <left>%(list_x)d</left><top>%(row1_list)d</top><width>%(list_w)d</width><height>%(slot_h)d</height>
                <orientation>horizontal</orientation>
                <focusposition>0</focusposition>
                <onup>%(row)d</onup><ondown>%(row)d</ondown><onleft>%(row)d</onleft><onright>%(row)d</onright>
                <itemlayout width="%(slot_w)d" height="%(slot_h)d">%(card)s
                </itemlayout>
                <focusedlayout width="%(slot_w)d" height="%(slot_h)d">%(card)s
                </focusedlayout>
            </control>
        </control>

        <!-- The menu: icons at the left edge; Left opens it as a Skyline panel, dimming the page. -->
        <control type="image">
            <width>1920</width><height>1080</height>
            <visible>Control.HasFocus(%(rail)d)</visible>
            <animation effect="fade" time="160">VisibleChange</animation>
            <texture colordiffuse="B3000000">colors/white.png</texture>
        </control>
        <control type="label">
            <left>%(left)d</left><top>520</top><width>1400</width><height>200</height>
            <font>silo_plot</font>
            <textcolor>%(plot)s</textcolor>
            <wrapmultiline>true</wrapmultiline>
            <animation effect="slide" end="320,0" time="160" tween="cubic" easing="out"
                       condition="Control.HasFocus(%(rail)d)">Conditional</animation>
            <label>$INFO[Window.Property(message)]</label>
        </control>
        <control type="image">
            <width>%(rail_open_w)d</width><height>1080</height>
            <visible>Control.HasFocus(%(rail)d)</visible>
            <animation effect="slide" start="-%(rail_slide)d,0" end="0,0" time="160" tween="cubic" easing="out">Visible</animation>
            <texture colordiffuse="SkylinePanel">colors/white.png</texture>
        </control>
        <control type="image">
            <left>36</left><top>40</top><width>48</width><height>48</height>
            <texture diffuse="silo/avatar_mask.png">%(media)s/icon.png</texture>
        </control>
        <control type="list" id="%(rail)d">
            <left>0</left><top>140</top><width>%(rail_open_w)d</width><height>900</height>
            <orientation>vertical</orientation>
            <onright>%(row)d</onright>
            <onleft>%(rail)d</onleft>
            <!-- Up from the first entry: Skyline's bar, on YouTube's tab. -->
            <onup>SetFocus(%(youtube_tab)d)</onup>
            <!-- Back: up to the bar, as on Skyline's pages; the add-on, seeing Back away from its menu, focuses
                 the menu again, which goes on to the bar (see build_home.py, YOUTUBE_TO_BAR). -->
            <onback condition="!%(leaving_now)s">SetProperty(%(to_bar)s,1,home)</onback>
            <onback condition="!%(leaving_now)s">SetFocus(%(youtube_tab)d)</onback>
            <onfocus condition="!String.IsEmpty(Window(Home).Property(%(to_bar)s))">SetFocus(%(youtube_tab)d)</onfocus>
            <onfocus condition="!String.IsEmpty(Window(Home).Property(%(to_bar)s))">ClearProperty(%(to_bar)s,home)</onfocus>
            <!-- A button on the bar chose a page: Back here closes the window, marked as sent so the
                 fallback timer doesn't send another (build_home.py, youtube_leave_timers). <onfocus> actions
                 run a moment later, after the click's own Select has reached the add-on: Back sent with the
                 click came first, and the add-on, closed by it, opened again on the Select. -->
            <onfocus condition="%(leaving_now)s">SetProperty(%(leaving)s,1,home)</onfocus>
            <onfocus condition="%(leaving_now)s">Action(Back)</onfocus>
            <scrolltime>160</scrolltime>
            <itemlayout width="%(rail_open_w)d" height="84">%(rail_item)s
            </itemlayout>
            <focusedlayout width="%(rail_open_w)d" height="84">%(rail_item_focused)s
            </focusedlayout>
        </control>

%(bar)s

        <!-- Loading: a pill at the top right, under the bar. -->
        <control type="group">
            <left>1592</left><top>132</top>
            <visible>!String.IsEmpty(Window.Property(busy))</visible>
            <animation effect="fade" start="0" end="100" time="200" delay="250">Visible</animation>
            <control type="image">
                <width>240</width><height>52</height>
                <texture border="26" colordiffuse="SkylinePanel">silo/pill_26.png</texture>
            </control>
            <control type="label">
                <width>240</width><height>52</height>
                <font>silo_detail</font>
                <align>center</align><aligny>center</aligny>
                <textcolor>%(text)s</textcolor>
                <label>$INFO[Window.Property(busy)]</label>
            </control>
        </control>
    </controls>
</window>
''' % {'contract': ADDON_CONTRACT, 'rail': RAIL, 'row': ROW, 'next': NEXT_ROW, 'left': LEFT, 'text': TEXT,
       'plot': PLOT, 'hint': HINT_DIM, 'media': ADDON_MEDIA,
       'row0_title': ROW0_TITLE, 'row0_list': ROW0_LIST, 'row1_title': ROW1_TITLE, 'row1_list': ROW1_LIST,
       'list_x': LEFT - ROOM - 2, 'list_w': 1920 - (LEFT - ROOM - 2), 'slot_w': SLOT_W, 'slot_h': SLOT_H,
       'card': card(False), 'card_focused': card(True), 'rail_open_w': RAIL_OPEN_W,
       'rail_slide': RAIL_OPEN_W - RAIL_W, 'rail_item': rail_item(False), 'rail_item_focused': rail_item(True),
       'bar': youtube_bar(), 'shade': bar_shade(), 'youtube_tab': YOUTUBE_TAB, 'leaving_now': LEAVING_NOW, 'leaving': YOUTUBE_LEAVING,
       'to_bar': YOUTUBE_TO_BAR}


# --- The player overlay -----------------------------------------------------------------------------
# Controls the add-on's code drives (resources/lib/youtube/overlay.py): list 50 (comments, related
# videos, Show more), list 51 (live chat), tabs 101 Comments, 102 Related videos, 104 Live chat
# (Window.Property(has_chat)), 103 the comments' order (Window.Property(order), can_order), and
# Window.Property(tab | heading | busy | empty).
LIST, CHAT = 50, 51
TABS = ((101, 'Comments', '$ADDON[plugin.video.youtube 30311]', 'comments', 186),
        (102, 'Related videos', '$ADDON[plugin.video.youtube 30104]', 'related', 250),
        (104, 'Live chat', '$ADDON[plugin.video.youtube 30375]', 'chat', 180))
ORDER = 103
PANEL_X = 1200
PANEL_IN = PANEL_X + 32
PANEL_W = 1920 - PANEL_IN - 48   # the three tabs and their gaps fit: 186 + 250 + 180 + 2 x 12
ITEM_H = 200
COMMENT_LINES_H = 96             # three lines of silo_bio: a textbox draws a part line that falls in its box
# The comment you're on grows to show all its lines, up to FOCUS_LINES (a longer one scrolls through the rest);
# one of three lines or fewer stays the others' size. Kodi can't size a list's items one by one: it picks the
# list's focused layout by condition, for the whole list. So a textbox the list can't see (MEASURE: a line high,
# the comment text's width and font, transparent) holds the focused comment's text, its page count is the
# text's number of lines, and each count has its own layout (focused_layouts). On the Comments tab and a
# comment's replies only: related videos keep ITEM_H.
FOCUS_LINES = 8
LINE_H = COMMENT_LINES_H // 3
MEASURE = 5050
FOCUS_ROW = 'silo/card_landscape_mask.png'


def overlay_item(focused, item_h=ITEM_H, text_h=COMMENT_LINES_H, scroll=False):
    lit = 'Control.HasFocus(%d)' % LIST
    out = ''
    if focused:
        out += '''
                <control type="image">
                    <width>%d</width><height>%d</height>
                    <texture border="24" colordiffuse="1FFFFFFF">%s</texture>
                    <visible>%s</visible>
                </control>''' % (PANEL_W, item_h - 10, FOCUS_ROW, lit)
    out += '''
                <!-- A comment: its author, likes, age and replies, and as much of its text as fits
                     (OK shows all of it, or its replies). -->
                <control type="group">
                    <visible>String.IsEqual(ListItem.Property(kind),comment)</visible>
                    <!-- The author's picture beside the name and details; the text below keeps the full
                         width, which the hidden measuring textbox (MEASURE) counts its lines at. -->
                    <control type="image">
                        <left>24</left><top>16</top><width>66</width><height>66</height>
                        <texture background="true" diffuse="silo/avatar_mask.png" fallback="silo/person_placeholder.png">$INFO[ListItem.Art(thumb)]</texture>
                    </control>
                    <control type="label">
                        <left>106</left><top>16</top><width>%(nw)d</width><height>34</height>
                        <font>silo_card_title</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                    <control type="label">
                        <left>106</left><top>52</top><width>%(nw)d</width><height>30</height>
                        <font>silo_detail</font>
                        <textcolor>%(hint)s</textcolor>
                        <label>$INFO[ListItem.Label2]</label>
                    </control>
                    <control type="textbox">
                        <left>24</left><top>90</top><width>%(w)d</width><height>%(text_h)d</height>
                        <font>silo_bio</font>
                        <textcolor>%(body)s</textcolor>
                        <label>$INFO[ListItem.Property(text)]</label>%(scroll)s
                    </control>
                </control>
                <!-- A related video: its picture, title and channel. -->
                <control type="group">
                    <visible>String.IsEqual(ListItem.Property(kind),video)</visible>
                    <control type="image">
                        <left>16</left><top>16</top><width>264</width><height>148</height>
                        <aspectratio>scale</aspectratio>
                        <texture background="true" diffuse="%(mask)s">$INFO[ListItem.Art(thumb)]</texture>
                    </control>
                    <!-- Two lines and their descenders, in silo_card_title_spaced: with Kodi's spacing no height showed
                         a g on the second line without the top of a third. -->
                    <control type="textbox">
                        <left>300</left><top>18</top><width>%(vw)d</width><height>74</height>
                        <font>silo_card_title_spaced</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                    <control type="label">
                        <left>300</left><top>120</top><width>%(vw)d</width><height>32</height>
                        <font>silo_card_sub</font>
                        <textcolor>%(hint)s</textcolor>
                        <label>$INFO[ListItem.Label2]</label>
                    </control>
                </control>
                <!-- Show more: the next page. -->
                <control type="label">
                    <left>24</left><width>%(w)d</width><height>%(item_h)d</height>
                    <font>silo_card_title</font>
                    <aligny>center</aligny>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                    <visible>String.IsEqual(ListItem.Property(kind),more)</visible>
                </control>''' % {'w': PANEL_W - 48, 'nw': PANEL_W - 130, 'vw': PANEL_W - 320, 'text_h': text_h, 'item_h': item_h - 10,
                                 'scroll': ('\n                        <autoscroll delay="5000" time="3000" repeat="8000">true'
                                            '</autoscroll>' if scroll else ''),
                                 'text': TEXT, 'hint': HINT_DIM, 'body': TEXT if focused else TEXT_DIM, 'mask': MASK}
    return out


def measure_box():
    """The textbox whose page count is the focused comment's number of lines
    (one line a page): processed before the list, so the list's layout
    conditions see the comment it has just moved to."""
    return '''
        <!-- The focused comment's number of lines, as this textbox's pages (tools/build_youtube.py, MEASURE). -->
        <control type="textbox" id="%(id)d">
            <left>%(x)d</left><top>190</top><width>%(w)d</width><height>%(h)d</height>
            <font>silo_bio</font>
            <textcolor>00FFFFFF</textcolor>
            <label>$INFO[Container(%(list)d).ListItem.Property(text)]</label>
        </control>''' % {'id': MEASURE, 'x': PANEL_IN + 24, 'w': PANEL_W - 48, 'h': LINE_H, 'list': LIST}


def focused_layouts():
    """The list's focused layouts: a comment of 4 to FOCUS_LINES - 1 lines
    shows them all, a longer one FOCUS_LINES and scrolls; one of three lines
    or fewer, and a related video, take the others' size. Every layout has a
    condition and one holds at a time, so the one in use stops holding when
    the count changes and Kodi picks again; the last is a fallback."""
    lines = 'Container(%d).NumPages' % MEASURE
    related = 'String.IsEqual(Window.Property(tab),related)'
    comments = '!' + related
    out = ''
    for count in range(4, FOCUS_LINES + 1):
        test = ('Integer.IsGreaterOrEqual(%s,%d)' if count == FOCUS_LINES else 'Integer.IsEqual(%s,%d)') % (lines, count)
        text_h = LINE_H * count
        item_h = ITEM_H + text_h - COMMENT_LINES_H
        out += '''
            <focusedlayout height="%d" condition="%s + %s">%s
            </focusedlayout>''' % (item_h, comments, test, overlay_item(True, item_h, text_h, count == FOCUS_LINES))
    for condition in (' condition="%s | Integer.IsLessOrEqual(%s,3)"' % (related, lines), ''):
        out += '''
            <focusedlayout height="%d"%s>%s
            </focusedlayout>''' % (ITEM_H, condition, overlay_item(True))
    return out


def tab(control_id, label, text, tab_name, x, width):
    moves = ''
    ids = [t[0] for t in TABS]
    index = ids.index(control_id)
    left = ids[index - 1] if index else control_id
    right = ids[index + 1] if index + 1 < len(ids) else control_id
    moves += '\n                <onleft>%d</onleft>' % left
    if right == 104:
        moves += ('\n                <onright condition="Control.IsVisible(104)">104</onright>'
                  '\n                <onright>noop</onright>')
    else:
        moves += '\n                <onright>%d</onright>' % right
    moves += ('\n                <ondown condition="Control.IsVisible(%d)">%d</ondown>'
              '\n                <ondown condition="String.IsEqual(Window.Property(tab),chat)">%d</ondown>'
              '\n                <ondown>%d</ondown>' % (ORDER, ORDER, CHAT, LIST))
    return '''
            <!-- %(label)s: Skyline's faint pill while it shows, white while focused. -->
            <control type="image">
                <left>%(x)d</left><width>%(w)d</width><height>60</height>
                <texture border="30" colordiffuse="26FFFFFF">silo/pill.png</texture>
                <visible>String.IsEqual(Window.Property(tab),%(tab)s) + !Control.HasFocus(%(id)d)%(shown)s</visible>
            </control>
            <control type="button" id="%(id)d">
                <left>%(x)d</left><width>%(w)d</width><height>60</height>
                <font>silo_tab</font>
                <align>center</align><aligny>center</aligny>
                <label>%(text)s</label>
                <textcolor>%(dim)s</textcolor>
                <focusedcolor>SkylineFocusText</focusedcolor>
                <texturefocus border="30" colordiffuse="SkylineFocus">silo/pill.png</texturefocus>
                <texturenofocus />%(moves)s%(visible)s
            </control>''' % {'label': label, 'x': x, 'w': width, 'tab': tab_name, 'id': control_id, 'text': text,
                             'dim': TAB_DIM_TEXT, 'moves': moves,
                             'shown': ' + !String.IsEmpty(Window.Property(has_chat))' if control_id == 104 else '',
                             'visible': '\n                <visible>!String.IsEmpty(Window.Property(has_chat))</visible>'
                             if control_id == 104 else ''}


def overlay_window():
    tabs, x = '', 0
    for control_id, label, text, tab_name, width in TABS:
        tabs += tab(control_id, label, text, tab_name, x, width)
        x += width + 12
    chat_row = '''
                <!-- The author's picture beside their name; the message keeps the full width. -->
                <control type="image">
                    <left>24</left><top>8</top><width>34</width><height>34</height>
                    <texture background="true" diffuse="silo/avatar_mask.png" fallback="silo/person_placeholder.png">$INFO[ListItem.Art(thumb)]</texture>
                </control>
                <control type="label">
                    <left>68</left><top>10</top><width>%(nw)d</width><height>30</height>
                    <font>silo_detail</font>
                    <textcolor>%(hint)s</textcolor>
                    <label>$INFO[ListItem.Label]</label>
                </control>
                <control type="textbox">
                    <left>24</left><top>42</top><width>%(w)d</width><height>70</height>
                    <font>silo_bio</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[ListItem.Property(text)]</label>
                </control>''' % {'w': PANEL_W - 48, 'nw': PANEL_W - 92, 'hint': HINT_DIM, 'text': TEXT}
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_youtube.py: edit that, not this. -->
<!-- The YouTube add-on's player overlay, as a Skyline page: the playing video in a box with its
     title, channel and progress, and beside it a panel of its comments, related videos or live
     chat. Written for plugin.video.youtube %(contract)s (see tools/build_youtube.py). -->
<window>
    <defaultcontrol always="true">%(list)d</defaultcontrol>
    <controls>
        <control type="image">
            <width>1920</width><height>1080</height>
            <texture colordiffuse="SkylineBackground">colors/white.png</texture>
        </control>
        <!-- The playing video. -->
        <control type="videowindow">
            <left>%(safe)d</left><top>150</top><width>1072</width><height>603</height>
        </control>
        <control type="label">
            <left>%(safe)d</left><top>782</top><width>1072</width><height>56</height>
            <font>silo_row</font>
            <textcolor>%(text)s</textcolor>
            <scroll>true</scroll>
            <label>$INFO[VideoPlayer.Title]</label>
        </control>
        <control type="label">
            <left>%(safe)d</left><top>840</top><width>1072</width><height>40</height>
            <font>silo_meta</font>
            <textcolor>%(meta)s</textcolor>
            <label>$INFO[VideoPlayer.Studio]</label>
        </control>
        <control type="progress">
            <left>%(safe)d</left><top>904</top><width>1072</width><height>6</height>
            <info>Player.Progress</info>
            <texturebg colordiffuse="33FFFFFF">colors/white.png</texturebg>
            <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
        </control>
        <control type="label">
            <left>%(safe)d</left><top>926</top><width>1072</width><height>36</height>
            <font>silo_detail</font>
            <textcolor>%(dim)s</textcolor>
            <label>$INFO[Player.Time]$INFO[Player.Duration,  /  ]</label>
        </control>
        <control type="label">
            <left>%(safe)d</left><top>926</top><width>1072</width><height>36</height>
            <font>silo_detail</font>
            <align>right</align>
            <textcolor>%(dim)s</textcolor>
            <label>$LOCALIZE[112]</label>
            <visible>Player.Paused</visible>
        </control>

        <!-- The panel. -->
        <control type="image">
            <left>%(panel_x)d</left><width>%(panel_full)d</width><height>1080</height>
            <texture colordiffuse="SkylineDialog">colors/white.png</texture>
        </control>
        <control type="group">
            <left>%(panel_in)d</left><top>56</top>%(tabs)s
        </control>
        <control type="label">
            <left>%(panel_in)d</left><top>136</top><width>%(panel_w)d</width><height>36</height>
            <font>silo_detail</font>
            <textcolor>%(hint)s</textcolor>
            <label>$INFO[Window.Property(heading)]</label>
        </control>
        <!-- The comments' order: Window.Property(order) names the one it switches to. -->
        <control type="button" id="%(order)d">
            <left>%(order_x)d</left><top>132</top><width>240</width><height>40</height>
            <font>silo_detail</font>
            <align>center</align><aligny>center</aligny>
            <label>$INFO[Window.Property(order)]</label>
            <textcolor>%(dim)s</textcolor>
            <focusedcolor>SkylineFocusText</focusedcolor>
            <texturefocus border="20" colordiffuse="SkylineFocus">silo/pill_20.png</texturefocus>
            <texturenofocus border="20" colordiffuse="1AFFFFFF">silo/pill_20.png</texturenofocus>
            <onup>101</onup>
            <onleft>noop</onleft>
            <onright>noop</onright>
            <ondown>%(list)d</ondown>
            <visible>String.IsEqual(Window.Property(tab),comments) + String.IsEmpty(Window.Property(heading)) + !String.IsEmpty(Window.Property(can_order))</visible>
        </control>
        <control type="label">
            <left>%(panel_in)d</left><top>200</top><width>%(panel_w)d</width><height>60</height>
            <font>silo_meta</font>
            <textcolor>%(hint)s</textcolor>
            <label>$ADDON[plugin.video.youtube 30373]</label>
            <visible>!String.IsEmpty(Window.Property(busy)) + [[String.IsEqual(Window.Property(tab),chat) + Integer.IsEqual(Container(%(chat)d).NumItems,0)] | [!String.IsEqual(Window.Property(tab),chat) + Integer.IsEqual(Container(%(list)d).NumItems,0)]]</visible>
        </control>
        <control type="label">
            <left>%(panel_in)d</left><top>200</top><width>%(panel_w)d</width><height>60</height>
            <font>silo_meta</font>
            <textcolor>%(hint)s</textcolor>
            <label>$ADDON[plugin.video.youtube 30346]</label>
            <visible>!String.IsEmpty(Window.Property(empty)) + String.IsEmpty(Window.Property(busy))</visible>
        </control>
%(measure)s
        <control type="list" id="%(list)d">
            <left>%(panel_in)d</left><top>190</top><width>%(panel_w)d</width><height>890</height>
            <onup condition="Control.IsVisible(%(order)d)">%(order)d</onup>
            <onup>101</onup>
            <onleft>noop</onleft>
            <onright>noop</onright>
            <scrolltime tween="cubic" easing="out">200</scrolltime>
            <visible>!String.IsEqual(Window.Property(tab),chat)</visible>
            <itemlayout height="%(item_h)d">%(item)s
            </itemlayout>%(focused_layouts)s
        </control>
        <!-- A live stream's chat, newest at the bottom. -->
        <control type="list" id="%(chat)d">
            <left>%(panel_in)d</left><top>150</top><width>%(panel_w)d</width><height>930</height>
            <onup>104</onup>
            <onleft>noop</onleft>
            <onright>noop</onright>
            <scrolltime>150</scrolltime>
            <visible>String.IsEqual(Window.Property(tab),chat)</visible>
            <itemlayout height="120">%(chat_row)s
            </itemlayout>
            <focusedlayout height="120">
                <control type="image">
                    <width>%(panel_w)d</width><height>112</height>
                    <texture border="24" colordiffuse="1FFFFFFF">%(focus_row)s</texture>
                    <visible>Control.HasFocus(%(chat)d)</visible>
                </control>%(chat_row)s
            </focusedlayout>
        </control>
    </controls>
</window>
''' % {'contract': ADDON_CONTRACT, 'list': LIST, 'chat': CHAT, 'order': ORDER, 'safe': SAFE_X, 'text': TEXT,
       'meta': HERO_META, 'dim': TEXT_DIM, 'hint': HINT_DIM, 'panel_x': PANEL_X, 'panel_full': 1920 - PANEL_X,
       'panel_in': PANEL_IN, 'panel_w': PANEL_W, 'order_x': PANEL_IN + PANEL_W - 240, 'tabs': tabs,
       'item_h': ITEM_H, 'item': overlay_item(False), 'measure': measure_box(), 'focused_layouts': focused_layouts(),
       'chat_row': chat_row, 'focus_row': FOCUS_ROW}


# Seek previews (the add-on's seekpreview.py): while seeking in a YouTube video, its storyboard's frame at the time
# sought, over the seek bar where the seek lands. The add-on names the frame's sheet (a grid of 3 x 3 or 5 x 5
# frames), column and row, and where the time is along the video (0 to PREVIEW_STEPS). Kodi can't cut a frame out of
# a picture, so the sheet is drawn at the preview's scale in a grouplist the preview's size, which clips it, placed
# so the frame shows.
PREVIEW = 'Window(Home).Property(plugin.video.youtube.seek_preview%s)'
# The same for a title from the library (KodiConnectForSilo's seekpreviews.py), while it has pictures of it: each is
# a file of its own, so there's no sheet to cut, and one place property as the add-on's. (build_showcase.py's bubble
# leaves out the skip's amount while either shows.)
TITLE_PREVIEW = 'Window(Home).Property(silokodi.seek.%s)'
# It fades out with the picture still there (the add-on keeps it a moment); gone without one, it just goes.
TITLE_FADES = '''
				<animation effect="fade" start="0" end="100" time="120">Visible</animation>
				<animation effect="fade" start="100" end="0" time="200" condition="!String.IsEmpty(%s)">Hidden</animation>''' % (
    TITLE_PREVIEW % 'picture')
PREVIEW_W, PREVIEW_H = 384, 216
PREVIEW_STEPS = 40
PREVIEW_RIM = 3
# Each player style's bar: its left and width, where the preview's foot goes (over the Silo style's bar, over
# Showcase's bubble with the time) and the condition it shows by (DialogSeekBar.xml).
PREVIEW_BARS = (('Skin.HasSetting(SkylineSiloOSD)', 96, 862 - 24, 1728),
                ('!Skin.HasSetting(SkylineSiloOSD)', BAR_X, BUBBLE_TOP - 14, BAR_W))
PREVIEW_START = '<!-- Silo Skyline seek previews (tools/build_youtube.py) -->'
PREVIEW_END = '<!-- end Silo Skyline seek previews -->'


def sheet_pictures():
    """The frame of the storyboard's sheet: one picture per place in the grid, at fixed coordinates. Kodi clips a
    grouplist's controls where they are placed, but moves the clip with an animated control, so sliding one picture
    can't pick the frame."""
    sheets = ''
    for grid in (3, 5):
        for row in range(grid):
            for column in range(grid):
                sheets += """
						<control type="image">
							<left>%(left)d</left><top>%(top)d</top><width>%(w)d</width><height>%(h)d</height>
							<texture background="true">$INFO[%(sheet)s]</texture>
							<aspectratio>stretch</aspectratio>
							<visible>String.IsEqual(%(grid_property)s,%(grid)d) + String.IsEqual(%(col_property)s,%(column)d) + String.IsEqual(%(row_property)s,%(row)d)</visible>
						</control>""" % {'left': -column * PREVIEW_W, 'top': -row * PREVIEW_H, 'w': grid * PREVIEW_W,
                                         'h': grid * PREVIEW_H, 'sheet': PREVIEW % '', 'grid_property': PREVIEW % '.grid',
                                         'grid': grid, 'col_property': PREVIEW % '.col', 'column': column,
                                         'row_property': PREVIEW % '.row', 'row': row}
    return """
					<control type="grouplist">
						<left>0</left><top>0</top><width>%d</width><height>%d</height>
						<orientation>vertical</orientation>
						<usecontrolcoords>true</usecontrolcoords>%s
					</control>""" % (PREVIEW_W, PREVIEW_H, sheets)


def title_picture():
    """The title's own picture. Not a background texture: Kodi would keep each in its picture cache for good."""
    return """
					<control type="image">
						<left>0</left><top>0</top><width>%d</width><height>%d</height>
						<texture>$INFO[%s]</texture>
						<aspectratio>stretch</aspectratio>
					</control>""" % (PREVIEW_W, PREVIEW_H, TITLE_PREVIEW % 'picture')


def seek_preview():
    """The previews over both player styles' bars, as a DialogSeekBar.xml section."""
    parts = ['\t\t\t' + PREVIEW_START]
    for style, bar_left, foot, bar_width in PREVIEW_BARS:
        lowest, highest = SAFE_X, 1920 - SAFE_X - PREVIEW_W
        lefts = [min(highest, max(lowest, int(bar_left + bar_width * step / float(PREVIEW_STEPS) - PREVIEW_W / 2)))
                 for step in range(PREVIEW_STEPS + 1)]
        for name, shown, at, picture, fades in (
                ('YouTube video', PREVIEW % '', PREVIEW % '.at', sheet_pictures(), ''),
                ('title', TITLE_PREVIEW % 'picture', TITLE_PREVIEW % 'at', title_picture(), TITLE_FADES)):
            places = ''.join(
                '\n\t\t\t\t\t<animation effect="slide" end="%d,0" time="0" condition="String.IsEqual(%s,%d)">Conditional</animation>'
                % (left - lowest, at, step) for step, left in enumerate(lefts) if left != lowest)
            # The places go on a group inside: Kodi checks a control's animation conditions every
            # frame, shown or not, so on the outer group they ran while any video's seek bar showed.
            parts.append("""			<!-- A %(name)s's, over the %(style_name)s style's bar. -->
			<control type="group">
				<left>%(left)d</left><top>%(top)d</top><width>%(w)d</width><height>%(h)d</height>
				<visible>%(style)s + Player.Seeking + !String.IsEmpty(%(shown)s)</visible>%(fades)s
				<control type="group">%(places)s
					<control type="image">
						<left>-%(rim)d</left><top>-%(rim)d</top><width>%(rim_w)d</width><height>%(rim_h)d</height>
						<texture colordiffuse="E6FFFFFF">colors/white.png</texture>
					</control>%(picture)s
				</control>
			</control>""" % {'name': name, 'style_name': 'Silo' if style.startswith('Skin') else 'Showcase', 'left': lowest,
                             'top': foot - PREVIEW_H, 'w': PREVIEW_W, 'h': PREVIEW_H, 'style': style,
                             'shown': shown, 'fades': fades, 'places': places, 'rim': PREVIEW_RIM, 'rim_w': PREVIEW_W + 2 * PREVIEW_RIM,
                             'rim_h': PREVIEW_H + 2 * PREVIEW_RIM, 'picture': picture})
    parts.append('\t\t\t' + PREVIEW_END)
    return '\n'.join(parts)


def main():
    for name, text in (('youtube-tv.xml', tv_window()), ('youtube-overlay.xml', overlay_window())):
        with open(os.path.join(ROOT, 'xml', name), 'w', encoding='utf-8') as handle:
            handle.write(text)
    # Over the bars: after Showcase's, the last of the player chrome (both styles' bars come before it).
    write_section(os.path.join(ROOT, 'xml', 'DialogSeekBar.xml'), PREVIEW_START, PREVIEW_END, seek_preview(),
                  '\t\t\t<!-- end Silo Skyline Showcase bar -->', before=False)
    print('Wrote xml/youtube-tv.xml, xml/youtube-overlay.xml and the seek previews in DialogSeekBar.xml '
          '(for plugin.video.youtube %s)' % ADDON_CONTRACT)


if __name__ == '__main__':
    main()
