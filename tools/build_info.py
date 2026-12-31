"""Write xml/DialogVideoInfo.xml: the Silo TV apps' detail page for Kodi.

    python3 tools/build_info.py

Silo's detail page (Skyline): the clear logo, a facts line, the tagline, a
three-line synopsis, a credit line, quality badges and an action row (a
Play/Resume pill, then round buttons). The page opens with these at the foot
of the title's artwork, which fills the screen (REST). Down from the actions
brings the rest: the artwork goes to the top right, fading into the page, the
text to the top left, and a show's episodes, the cast and the other rows come
in below. Up to the actions goes back.

Kodi drives this window through fixed control ids, kept here: 8 Play (Browse
for a show), 11 Trailer, 14 Versions, 50 the cast list Kodi fills. Text comes
from Kodi's own info labels, which the info window always has.
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ElementTree
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_home import ART_W, CHEVRON_H, CHEVRON_W, FROM_FULL, FROM_FULL_NAME, POSTER, card_layout, chevron  # noqa: E402
from skyline_common import FULL_DROP, FULL_LATE, FULL_LATE_WAIT, FULL_TIME, MOVES, arrives, has_tagline, length_variable, outlined_badge, HINT_DIM, dv_variable, property_badge_variables, DV_PROFILE, RATING_SHOWN, focus_sheen, focus_zoom, watched_mark, BACKGROUND, ROOT, SAFE_X, TEXT, TEXT_DIM, opened_by, write_section  # noqa: E402

# Silo's detail hero: 100 px down (tvOS 100pt on a 1080pt canvas).
TOP = 100

# The page's first view: its actions have the focus (7001 is the lower column's empty top), and it has artwork to
# fill the screen with. The text is REST_DROP lower then, its actions ending 70 px off the foot of the screen.
REST = ('![ControlGroup(7000).HasFocus + !Control.HasFocus(7001)] + '
        'String.IsEmpty(Window(movieinformation).Property(silo.page_plain))')
REST_DROP = FULL_DROP
HOME_ART = '%.3f' % (100.0 * ART_W / 1920)  # Home's artwork, of the whole screen (the same corner, the same shape)
ART = ('fanart', 'tvshow.fanart', 'landscape')  # what SiloDetailArt has to show, first to last


def rest_move(effect, start, end, easing='inout', away=False):
    """An animation on the way to the first view, played backwards as it's left (away: the other way round). All
    take the same time. With easing out, one that fades something out does it at once, and brings it back late."""
    return ('<animation effect="%s" start="%s" end="%s"%s time="%d" tween="cubic" easing="%s" condition="%s">Conditional</animation>'
            % (effect, start, end, ' center="1920,0"' if effect == 'zoom' else '', FULL_TIME, easing, '![%s]' % REST if away else REST))


# As the page opens, its artwork grows from the size it had on Home (HOME_ART). Not from More info on Home's
# full-screen artwork (FROM_FULL): it fills the screen already.
# One animation each: Kodi runs only a control's first WindowOpen, and holds one inside a group that's still invisible.
GROWS = '<effect type="zoom" start="%s" end="100" center="1920,0" time="%d" tween="cubic" easing="inout" />' % (HOME_ART, FULL_TIME)
COMES = '<effect type="fade" start="0" end="100" %s />' % (FULL_LATE % FULL_LATE_WAIT)
REST_GROWS, REST_COMES, REST_BOTH = ('<animation type="WindowOpen" condition="%s + String.IsEmpty(%s)">%s</animation>'
                                     % (MOVES, FROM_FULL, effects) for effects in (GROWS, COMES, GROWS + COMES))
# What's behind the page goes a moment after the artwork has started to come in, so a title's picture there carries
# on into the page's. The page's pictures have no fadetime for the same reason: Kodi would fade each new title's
# in from nothing over what's behind the page, a dark flash the first time a title is opened.
PAGE_COMES = '<animation effect="fade" start="0" end="100" delay="30" time="150" condition="%s">WindowOpen</animation>' % MOVES


def rest_view():
    """The first view's artwork: the whole screen, under the page's own colours where the text is (info_shade). As
    the view is left for the rows, it shrinks into its place at the top right (70% of the screen) and goes: the
    page's own artwork, under it, moves in step, so its soft edges take over."""
    def shade(colour, visible=''):
        return """
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                <texture colordiffuse="%s">silo/info_shade.png</texture>%s
            </control>""" % (colour, visible)
    tint = 'Window(movieinformation).Property(silo.tint.base)'
    return """
        <!-- The first view (REST): the artwork over the whole screen. -->
        <control type="group">
            %(fade)s
            <visible>String.IsEmpty(Window(movieinformation).Property(silo.page_plain))</visible>
            <control type="image">
                <left>0</left><top>0</top><width>1920</width><height>1080</height>
                %(shrinks)s
                %(opens)s
                <aspectratio>scale</aspectratio>
                <texture background="true">$VAR[SiloDetailArt]</texture>
            </control>
            <control type="group">
                %(comes)s%(shades)s%(chevron)s
            </control>
        </control>""" % {
            'fade': rest_move('fade', 100, 0, 'out', away=True), 'shrinks': rest_move('zoom', 100, 70, away=True),
            'comes': REST_COMES, 'opens': REST_BOTH,
            'shades': shade(BACKGROUND) + shade('$INFO[%s]' % tint, '\n                <visible>!String.IsEmpty(%s)</visible>' % tint),
            # Only with something below: the rows load while they're faded out.
            'chevron': chevron(960 - CHEVRON_W // 2, 1080 - 18 - CHEVRON_H, ' | '.join((SHOW, BOX_ROW, HAS_SEASON, HAS_CAST, HAS_VIDEOS, HAS_SIMILAR, HAS_ALSO, HAS_FACTS)), up=False)}


def badge(label, condition, font='silo_badge', height=36):
    return outlined_badge(label, condition, height, font, note="Outlined, as on Silo's Apple TV app.")


# The round buttons in the row's order, with their names: the focused one
# opens into a white pill with its name, as in Silo's Apple TV app.
ROUND_BUTTONS = [(304, 'Start over'), (302, 'Previous'), (305, 'Shuffle'), (11, 'Trailer'), (351, 'Trailer'), (352, 'Watchlist'),
                 (353, 'Rate'), (354, 'Audio'), (355, 'Subtitles'),
                 (14, 'Versions'), (303, 'Mark unwatched')]


# A title watched (a show: every episode), or as its Watched button just set it.
WATCHED = ('[String.IsEqual(Window(movieinformation).Property(silo.marked),watched) | '
           '[String.IsEmpty(Window(movieinformation).Property(silo.marked)) + [Integer.IsGreater(ListItem.PlayCount,0) | '
           '[String.IsEqual(ListItem.DBType,tvshow) + Integer.IsGreater(ListItem.Property(TotalEpisodes),0) + '
           'Integer.IsEqual(ListItem.Property(UnWatchedEpisodes),0)]]]]')


def play_face(button, label):
    """A Play button's face, as the film's: Silo's play icon, then the label
    (black on the white pill when the button has focus)."""
    lit = 'Control.HasFocus(%d)' % button
    out = ''
    for colour, visible in (('FF000000', lit), ('%(text)s', '!' + lit)):
        out += '''
                    <control type="label">
                        <left>78</left><width>%(w)d</width><height>64</height>
                        <aligny>center</aligny>
                        <font>silo_tab</font>
                        <textcolor>%(c)s</textcolor>
                        <label>%(label)s</label>
                        <visible>%(v)s</visible>
                    </control>''' % {'w': 250, 'c': colour, 'label': label, 'v': visible}
    for colour, visible in (('FF000000', lit), ('%(text)s', '!' + lit)):
        out += '''
                    <control type="image">
                        <left>36</left><top>18</top><width>28</width><height>28</height>
                        <texture colordiffuse="%s">silo/icon_play.png</texture>
                        <visible>%s</visible>
                    </control>''' % (colour, visible)
    return out


# Buttons whose name follows the title's state, as the side panel words them
# (KodiConnectForSilo 30202/30203, 30205/30206): (condition, name when it
# holds, name otherwise). Each name gets a pill of its own width.
ROUND_STATES = {303: (WATCHED, 'Mark unwatched', 'Mark watched'),
                352: ('$EXP[SiloOnWatchlist]', 'Remove from Watchlist', 'Add to Watchlist')}


def round_names(control_id):
    """A round button's names, each with the condition it shows under (None: always)."""
    if control_id in ROUND_STATES:
        condition, when, otherwise = ROUND_STATES[control_id]
        return [(condition, when), ('![%s]' % condition, otherwise)]
    return [(None, dict(ROUND_BUTTONS)[control_id])]


def round_button(control_id, icon, visible, onclick=''):
    """A round icon at rest; with focus, a white pill with its name. The
    button stays round and in place (Kodi's grouplist can't resize it): the
    pill reaches past it, and the buttons after it slide over to make room."""
    action = '\n                    <onclick>%s</onclick>' % onclick if onclick else ''
    lit = 'Control.HasFocus(%d)' % control_id
    earlier = [other for other, _ in ROUND_BUTTONS[:[i for i, _ in ROUND_BUTTONS].index(control_id)]]
    slides = ''.join('\n                    <animation effect="slide" end="%d,0" time="240" tween="back" easing="out" '
                     'condition="Control.HasFocus(%d)%s">Conditional</animation>'
                     % (opened_by(name), other, ' + [%s]' % condition if condition else '')
                     for other in earlier for condition, name in round_names(other))
    pills = ''.join('''
                    <control type="group">
                        <visible>%(lit)s%(when)s</visible>
                        <animation effect="zoom" start="40,100" end="100,100" center="0,32" time="240" tween="back" easing="out">Visible</animation>
                        <control type="image">
                            <width>%(open_w)d</width><height>64</height>
                            <texture border="30" colordiffuse="%(text)s">silo/pill.png</texture>
                        </control>
                        <control type="label">
                            <left>62</left><width>%(label_w)d</width><height>64</height>
                            <aligny>center</aligny>
                            <font>silo_tab</font>
                            <textcolor>FF000000</textcolor>
                            <label>%(name)s</label>
                        </control>
                    </control>''' % {'lit': lit, 'when': ' + [%s]' % condition if condition else '', 'text': TEXT, 'name': name,
                                    'open_w': 64 + opened_by(name), 'label_w': opened_by(name) - 4}
                    for condition, name in round_names(control_id))
    return '''
                <control type="group" id="%(group)d">
                    <width>64</width><height>64</height>
                    <visible>%(visible)s</visible>%(slides)s
                    <control type="button" id="%(id)d">
                        <width>64</width><height>64</height>
                        <label />
                        <texturefocus />
                        <texturenofocus border="30" colordiffuse="33FFFFFF">silo/pill.png</texturenofocus>%(action)s
                    </control>%(pills)s
                    <control type="image">
                        <left>16</left><top>16</top>
                        <width>32</width><height>32</height>
                        <texture colordiffuse="FF000000">%(icon)s</texture>
                        <visible>%(lit)s</visible>
                    </control>
                    <control type="image">
                        <left>16</left><top>16</top>
                        <width>32</width><height>32</height>
                        <texture colordiffuse="%(text)s">%(icon)s</texture>
                        <visible>!%(lit)s</visible>
                    </control>
                </control>''' % {'id': control_id, 'icon': icon, 'visible': visible, 'text': TEXT, 'action': action,
                                  'group': control_id + 1000, 'lit': lit, 'pills': pills,
                                  'slides': slides}


def build():
    episode = 'String.IsEqual(ListItem.DBType,episode)'
    has_logo = '[!String.IsEmpty(ListItem.Art(clearlogo)) | !String.IsEmpty(ListItem.Art(tvshow.clearlogo))]'
    # Silo's own badges from the widget item, else Kodi's stream details.
    silo_badges = '!String.IsEmpty(ListItem.Property(silo.badge1))'
    badges = ''.join([badge('$VAR[SiloInfoBadge%d]' % n,
                            '!String.IsEmpty(ListItem.Property(silo.badge%d))' % n) for n in (1, 2, 3)] + [
        badge('$INFO[ListItem.VideoResolution]$VAR[SiloDetailResolutionSuffix]',
              '!%s + !String.IsEmpty(ListItem.VideoResolution)' % silo_badges),
        badge('$VAR[SiloDetailHdr]', '!%s + !String.IsEmpty(ListItem.HdrType)' % silo_badges),
        badge('$VAR[SiloDetailAudio]', '!%s + !String.IsEmpty(ListItem.AudioCodec)' % silo_badges),
    ])
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_info.py: edit that, not this. -->
<window>
    <defaultcontrol always="true">308</defaultcontrol>
    <!-- Kodi keeps this window's controls between pages, the lower column's scroll
         too: left from More Like This, the next page opened scrolled down, a show's
         seasons out of sight. Focusing the column's top (7001, an empty button)
         scrolls it back up; the button then gives the page its first focus. -->
    <onload>SetFocus(7001)</onload>
    <!-- What Silo told of the last page after it opened (LATE). -->
    <onload>ClearProperty(silo.late.trailer,movieinformation)</onload>
    <onload>ClearProperty(silo.late.watchlist,movieinformation)</onload>
    <onload>ClearProperty(silo.late.myrating,movieinformation)</onload>
    <onload>SetProperty(silo.tint,$INFO[ListItem.Property(silo.tint)],movieinformation)</onload>
%(page_copies)s    <onload>SetProperty(silo.content_id,$INFO[ListItem.Property(silo.content_id)],movieinformation)</onload>
    <!-- For Trailers & More, where ListItem is the video: the page's own title and art. -->
    <!-- KodiConnectForSilo's token for this page: Back (window 1194) goes back along
         its trail of pages only from the page that token names (infotrail.py). -->
    <onload>SetProperty(silo.page_token,$INFO[ListItem.Property(silo.page_token)],movieinformation)</onload>
    <!-- No artwork: the page opens as it is with its rows (REST). -->
    <onload>ClearProperty(silo.page_plain,movieinformation)</onload>
    <onload condition="%(plain)s">SetProperty(silo.page_plain,1,movieinformation)</onload>
    <!-- As it's left too: the next page would open as this one and move to its first view. -->
    <onunload>ClearProperty(silo.page_plain,movieinformation)</onunload>
    <onload>SetProperty(silo.page_type,$INFO[ListItem.DBType],movieinformation)</onload>
    <onload>SetProperty(silo.page_dbid,$INFO[ListItem.DBID],movieinformation)</onload>
    <onload>SetProperty(silo.page_fanart,$INFO[ListItem.Art(fanart)],movieinformation)</onload>
    <onload>SetProperty(silo.episode_id,$INFO[ListItem.DBID],movieinformation)</onload>
    <onload>SetProperty(silo.episode_number,$INFO[ListItem.Episode],movieinformation)</onload>
    <onload>SetProperty(silo.episode_season,$INFO[ListItem.Season],movieinformation)</onload>
    <!-- The page's show, by which its lists are told from the last page's (they stay
         until this page's are in), and the season it opens on, which its row lists
         from the start (folder_variables): an episode's own, a show's next episode's. -->
    <onload condition="String.IsEqual(ListItem.DBType,episode)">SetProperty(silo.page_show,$ESCINFO[ListItem.TVShowTitle],movieinformation)</onload>
    <onload condition="String.IsEqual(ListItem.DBType,tvshow)">SetProperty(silo.page_show,$ESCINFO[ListItem.Title],movieinformation)</onload>
    <onload>SetProperty(silo.season_folder,$INFO[ListItem.Property(silo.season_path)],movieinformation)</onload>
    <!-- Another show's page last: its row is listed as Kodi has it first (SiloShowRow). -->
    <onload condition="!String.IsEqual(Container(64).ListItem.TVShowTitle,ListItem.TVShowTitle) + String.IsEqual(ListItem.DBType,episode)">ClearProperty(silokodi.gaps_in,home)</onload>
    <onload condition="!String.IsEqual(Container(61).ListItem.TVShowTitle,ListItem.Title) + String.IsEqual(ListItem.DBType,tvshow)">ClearProperty(silokodi.gaps_in,home)</onload>
    <!-- The rows start where the last page left them (row_places); jump_timers does the
         rest. Cleared here, not as the page closes: its rows would change then. -->
%(row_places)s
    <onunload>ClearProperty(%(from_full)s,home)</onunload>
    <onunload condition="String.IsEqual(Window(movieinformation).Property(silo.page_type),tvshow)">SetProperty(silo.row.tvshow,$INFO[Control.GetLabel(%(show_row)d)],movieinformation)</onunload>
    <onunload condition="String.IsEqual(Window(movieinformation).Property(silo.page_type),episode)">SetProperty(silo.row.episode,$INFO[Control.GetLabel(%(episode_row)d)],movieinformation)</onunload>
    <onload>ClearProperty(silo.jump,movieinformation)</onload>
    <onload>ClearProperty(silo.jump_row,movieinformation)</onload>
    <!-- Back from its trailer: the cover under the page can go. -->
    <onload>ClearProperty(silokodi.trailer_playing,home)</onload>
    <onload>ClearProperty(silokodi.trailer_return,home)</onload>
    <backgroundcolor>%(background)s</backgroundcolor>
    <controls>
        <control type="group">
        %(page_comes)s
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="%(background)s">colors/white.png</texture>
        </control>
        <!-- Silo's ambient wash in the title's colour, for a page without the
             backdrop's colours below (a widget item carries only silo.tint). -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <!-- The page's own copy: with another dialog over it (More's menu), ListItem
                 is that dialog's, and an empty colour would draw the wash white. -->
            <texture colordiffuse="$INFO[Window(movieinformation).Property(silo.tint)]">silo/tint_wash.png</texture>
            <visible>!String.IsEmpty(Window(movieinformation).Property(silo.tint)) + String.IsEmpty(Window(movieinformation).Property(silo.tint.base))</visible>
        </control>
        <!-- The page as Silo's Apple TV app colours it (TVDetailPageSurface), from the
             backdrop (KodiConnectForSilo's pagefacts): its average colour over the dark
             page, a glow of its most vivid hue under the artwork, and one of its shadows
             at the bottom left. Each colour carries its strength (42%%, 30%%, 55%%). -->
        <control type="image">
            <left>0</left><top>0</top><width>1920</width><height>1080</height>
            <texture colordiffuse="$INFO[Window(movieinformation).Property(silo.tint.base)]">colors/white.png</texture>
            <visible>!String.IsEmpty(Window(movieinformation).Property(silo.tint.base))</visible>
        </control>
        <control type="image">
            <!-- Centred 70%% across the foot of the screen, reaching 30%% of it. -->
            <left>768</left><top>756</top><width>1152</width><height>648</height>
            <texture colordiffuse="$INFO[Window(movieinformation).Property(silo.tint.accent)]">silo/glow_radial.png</texture>
            <visible>!String.IsEmpty(Window(movieinformation).Property(silo.tint.accent))</visible>
        </control>
        <control type="image">
            <!-- Centred on the bottom-left corner, reaching 42%% of the screen. -->
            <left>-806</left><top>626</top><width>1612</width><height>908</height>
            <texture colordiffuse="$INFO[Window(movieinformation).Property(silo.tint.shadow)]">silo/glow_radial.png</texture>
            <visible>!String.IsEmpty(Window(movieinformation).Property(silo.tint.shadow))</visible>
        </control>
        </control>
        <control type="image">
            <!-- 16:9 like the artwork, so Kodi draws it whole: cropped to fit,
                 the fade mask no longer lines up and the left edge shows. -->
            <left>576</left><top>0</top>
            <width>1344</width><height>756</height>
            <aspectratio>stretch</aspectratio>
            <!-- As big as the first view's while that is shown over it. -->
            %(rest_art)s
            %(rest_grows)s
            <texture background="true" diffuse="silo/hero_mask.png">$VAR[SiloDetailArt]</texture>
        </control>%(rest_view)s

        <control type="group">
            <left>%(x)d</left><top>%(top)d</top>
            %(rest_text)s
            <!-- A show's seasons and episodes, the box set, Trailers &amp; More, More Like This
                 and Also In fill the screen to its edge: the page slides up so a focused
                 card's title and year stay on screen. -->
%(opens)s
            <animation effect="slide" end="0,-%(lift)d" time="300" tween="cubic" easing="out" condition="Control.HasFocus(60) | Control.HasFocus(61) | Control.HasFocus(64) | Control.HasFocus(65) | Control.HasFocus(63) | Control.HasFocus(66) | Control.HasFocus(71) | Control.HasFocus(72) | Control.HasFocus(73)">Conditional</animation>
            <!-- Logo, or the title in text. -->
            <control type="image">
                <width>820</width><height>160</height>
                <aspectratio align="left" aligny="bottom">keep</aspectratio>
                <texture background="true">$VAR[SiloDetailLogo]</texture>
                <visible>%(has_logo)s</visible>
            </control>
            <control type="grouplist">
                <width>1200</width><height>172</height>
                <orientation>vertical</orientation>
                <align>bottom</align>
                <visible>!%(has_logo)s</visible>
                <control type="textbox">
                    <width>1200</width><height max="172">auto</height>
                    <font>silo_tv_title</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloDetailTitle]</label>
                </control>
            </control>
            <!-- Age rating, then the facts. -->
            <control type="grouplist">
                <top>180</top>
                <width>1500</width><height>40</height>
                <orientation>horizontal</orientation>
                <itemgap>0</itemgap>
                <usecontrolcoords>true</usecontrolcoords>%(mpaa)s
                <control type="image">
                    <width>14</width><height>40</height>
                    <texture />
                    <visible>[!String.IsEmpty(ListItem.Mpaa) | !String.IsEmpty(ListItem.Property(silo.mpaa))]</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloDetailFacts]</label>
                </control>
                <!-- The rating sources' marks are images (IMDb in its colours, TMDB as
                     Silo's Apple TV app shows it), so the line is in parts around them. -->
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>%(facts_dot)s</label>
                    <visible>%(imdb_shown)s</visible>
                </control>
                <control type="image">
                    <top>6</top><width>60</width><height>28</height>
                    <texture>silo/imdb.png</texture>
                    <visible>%(imdb_shown)s</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloDetailFactsImdb]</label>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>%(facts_dot)s</label>
                    <visible>%(tmdb_shown)s</visible>
                </control>
                <control type="image">
                    <top>5</top><width>165</width><height>30</height>
                    <texture>silo/tmdb.png</texture>
                    <visible>%(tmdb_shown)s</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloDetailFactsTmdb]</label>
                </control>%(rt_marks)s
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloDetailFactsAfter]</label>
                </control>
            </control>
            <control type="textbox">
                <top>236</top>
                <width>1080</width><height>106</height>
                <animation effect="slide" end="0,40" time="0" condition="%(has_tagline)s">Conditional</animation>
                <font>silo_plot</font>
                <textcolor>%(dim)s</textcolor>
                <label>$VAR[SiloDetailPlot]</label>
            </control>
            <control type="label">
                <top>232</top>
                <width>1200</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_tab</font>
                <textcolor>%(text)s</textcolor>
                <label>$VAR[SiloDetailTagline]</label>
                <visible>%(has_tagline)s</visible>
            </control>
            <control type="label">
                <top>362</top>
                <width>1000</width><height>34</height>
                <font>silo_detail</font>
                <textcolor>B3EDEDED</textcolor>
                <label>$VAR[SiloDetailCredit]</label>
            </control>
            <!-- Silo's Version / Audio / Subtitles line, else the quality badges. -->
            <control type="label">
                <top>400</top>
                <width>%(tech_w)d</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>E6EDEDED</textcolor>
                <label>$VAR[SiloDetailTech]</label>
                <visible>%(has_tech)s</visible>
            </control>
            <control type="grouplist">
                <top>406</top>
                <width>1000</width><height>36</height>
                <orientation>horizontal</orientation>
                <itemgap>12</itemgap>%(badges)s
                <control type="label">
                    <width>auto</width><height>36</height>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>B3EDEDED</textcolor>
                    <label>$VAR[SiloInfoDirector,Directed by ,]</label>
                </control>
                <visible>!%(has_tech)s</visible>
            </control>
            <!-- Actions: Play (or Resume / Browse), then round buttons. -->
            <control type="grouplist" id="5000">
                <top>470</top>
                <width>1200</width><height>64</height>
                <orientation>horizontal</orientation>
                <itemgap>16</itemgap>
                <ondown condition="%(show)s">60</ondown>
                <ondown condition="%(episode)s + %(episode_pills)s">65</ondown>
                <ondown condition="%(episode)s + !%(episode_pills)s + %(has_season)s">64</ondown>
                <ondown condition="%(box_row)s">66</ondown>
                <ondown condition="!%(box_row)s + !%(show)s + ![%(episode)s + %(has_season)s]">70</ondown>
                <!-- A show: Play or Resume its next episode, as in Silo (Kodi's button 8
                     would Browse); Browse once every episode is watched. Kodi reserves
                     ids 5-15 in this window (12 chooses art), so this is 300. -->
                <control type="group" id="1300">
                    <width>340</width><height>64</height>
                    <visible>%(show)s</visible>
                <control type="button" id="300">
                    <width>340</width><height>64</height>
                    <label />
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus border="30" colordiffuse="33FFFFFF">silo/pill.png</texturenofocus>
                    <!-- Another season chosen: its first episode, as Silo's Apple TV app does
                         (its first card you have: missing ones may come first). -->%(play_first)s
                    <onclick condition="!%(other_season)s + %(has_next)s + Integer.IsGreater(Container(62).ListItem.PercentPlayed,0)">PlayMedia($ESCINFO[Container(62).ListItem.FileNameAndPath],resume)</onclick>
                    <onclick condition="!%(other_season)s + %(has_next)s + !Integer.IsGreater(Container(62).ListItem.PercentPlayed,0)">PlayMedia($ESCINFO[Container(62).ListItem.FileNameAndPath],noresume)</onclick>
                    <!-- Nothing to play next (every episode watched): the page's own seasons, not Kodi's folder. -->
                    <onclick condition="!%(other_season)s + !%(has_next)s">SetFocus(60)</onclick>
                    <onclick condition="%(other_season)s | %(has_next)s">Dialog.Close(movieinformation)</onclick>
                </control>%(show_play_face)s
                </control>
                <!-- A Requests card: Request it, or its state when Silo already has it. -->
                <control type="button" id="301">
                    <visible>%(request)s</visible>
                    <width>340</width><height>64</height>
                    <label>$VAR[SiloRequestLabel]</label>
                    <font>silo_tab</font>
                    <textoffsetx>40</textoffsetx>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(text)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                    <texturenofocus border="30" colordiffuse="33FFFFFF">silo/pill.png</texturenofocus>
                    <!-- The plugin first: closing the page first loses its title. -->
                    <onclick condition="String.IsEqual(ListItem.Property(silo.request.requestable),true)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=request&amp;type=$INFO[ListItem.Property(silo.request.type)]&amp;tmdb=$INFO[ListItem.Property(silo.request.tmdb)]&amp;title=$ESCINFO[ListItem.Title])</onclick>
                    <onclick condition="String.IsEqual(ListItem.Property(silo.request.requestable),true)">Dialog.Close(movieinformation)</onclick>
                </control>
                <!-- Play or Resume, with Silo's play icon. Its group has an id: the
                     grouplist moves only between children with ids. -->
                <control type="group" id="1008">
                    <width>340</width><height>64</height>
                    <visible>!%(show)s + !%(request)s + !%(box_set)s</visible>
                    <!-- Not Kodi's Play button (id 8), which asks whether to resume:
                         Resume resumes, as in Silo, and Start over plays from the start. -->
                    <control type="button" id="308">
                        <width>340</width><height>64</height>
                        <label />
                        <onclick condition="ListItem.IsResumable">PlayMedia($ESCINFO[ListItem.FileNameAndPath],resume)</onclick>
                        <onclick condition="!ListItem.IsResumable">PlayMedia($ESCINFO[ListItem.FileNameAndPath],noresume)</onclick>
                        <onclick>Dialog.Close(movieinformation)</onclick>
                        <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                        <texturenofocus border="30" colordiffuse="33FFFFFF">silo/pill.png</texturenofocus>
                    </control>
                    <!-- The label beside the icon (a button's own label is inset on
                         both sides, and scrolled when it didn't fit). -->
                    <control type="label">
                        <left>78</left><width>250</width><height>64</height>
                        <aligny>center</aligny>
                        <font>silo_tab</font>
                        <textcolor>FF000000</textcolor>
                        <label>$VAR[SiloDetailPlayLabel]</label>
                        <visible>Control.HasFocus(308)</visible>
                    </control>
                    <control type="label">
                        <left>78</left><width>250</width><height>64</height>
                        <aligny>center</aligny>
                        <font>silo_tab</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$VAR[SiloDetailPlayLabel]</label>
                        <visible>!Control.HasFocus(308)</visible>
                    </control>
                    <control type="image">
                        <left>36</left><top>18</top><width>28</width><height>28</height>
                        <texture colordiffuse="FF000000">silo/icon_play.png</texture>
                        <visible>Control.HasFocus(308)</visible>
                    </control>
                    <control type="image">
                        <left>36</left><top>18</top><width>28</width><height>28</height>
                        <texture colordiffuse="%(text)s">silo/icon_play.png</texture>
                        <visible>!Control.HasFocus(308)</visible>
                    </control>
                    <!-- Resume, as Apple TV's: the time left at the pill's end and how far in
                         along its foot (KodiConnectForSilo's silo.left_short, "32m"). -->
                    <control type="label">
                        <left>200</left><width>116</width><height>58</height>
                        <align>right</align><aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>FF000000</textcolor>
                        <label>$INFO[ListItem.Property(silo.left_short)]</label>
                        <visible>ListItem.IsResumable + !String.IsEmpty(ListItem.Property(silo.left_short)) + Control.HasFocus(308)</visible>
                    </control>
                    <control type="progress">
                        <left>36</left><top>52</top><width>268</width><height>4</height>
                        <info>ListItem.PercentPlayed</info>
                        <texturebg colordiffuse="40000000">colors/white.png</texturebg>
                        <midtexture colordiffuse="FF000000">colors/white.png</midtexture>
                        <visible>ListItem.IsResumable + !String.IsEmpty(ListItem.Property(silo.left_short)) + Control.HasFocus(308)</visible>
                    </control>
                    <control type="label">
                        <left>200</left><width>116</width><height>58</height>
                        <align>right</align><aligny>center</aligny>
                        <font>silo_detail</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Property(silo.left_short)]</label>
                        <visible>ListItem.IsResumable + !String.IsEmpty(ListItem.Property(silo.left_short)) + !Control.HasFocus(308)</visible>
                    </control>
                    <control type="progress">
                        <left>36</left><top>52</top><width>268</width><height>4</height>
                        <info>ListItem.PercentPlayed</info>
                        <texturebg colordiffuse="40FFFFFF">colors/white.png</texturebg>
                        <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                        <visible>ListItem.IsResumable + !String.IsEmpty(ListItem.Property(silo.left_short)) + !Control.HasFocus(308)</visible>
                    </control>
                </control>
                <!-- A box set: Play (or Resume) its first unwatched film, named, as Silo's. -->
                <control type="group" id="1018">
                    <width>860</width><height>64</height>
                    <visible>%(box_set)s</visible>
                    <control type="button" id="318">
                        <width>auto</width><height>64</height>
                        <!-- Room for the play icon before the label (the pill fits the label). -->
                        <label>      $INFO[ListItem.Property(silo.boxset.play_label)]</label>
                        <font>silo_tab</font>
                        <textoffsetx>40</textoffsetx>
                        <aligny>center</aligny>
                        <textcolor>%(text)s</textcolor>
                        <focusedcolor>FF000000</focusedcolor>
                        <texturefocus border="30" colordiffuse="%(text)s">silo/pill.png</texturefocus>
                        <texturenofocus border="30" colordiffuse="33FFFFFF">silo/pill.png</texturenofocus>
                        <onclick condition="String.IsEqual(ListItem.Property(silo.boxset.resume),true)">PlayMedia($ESCINFO[ListItem.Property(silo.boxset.play)],resume)</onclick>
                        <onclick condition="!String.IsEqual(ListItem.Property(silo.boxset.resume),true)">PlayMedia($ESCINFO[ListItem.Property(silo.boxset.play)],noresume)</onclick>
                        <onclick>Dialog.Close(movieinformation)</onclick>
                    </control>
                    <control type="image">
                        <left>36</left><top>18</top><width>28</width><height>28</height>
                        <texture colordiffuse="FF000000">silo/icon_play.png</texture>
                        <visible>Control.HasFocus(318)</visible>
                    </control>
                    <control type="image">
                        <left>36</left><top>18</top><width>28</width><height>28</height>
                        <texture colordiffuse="%(text)s">silo/icon_play.png</texture>
                        <visible>!Control.HasFocus(318)</visible>
                    </control>
                </control>%(start_over)s%(previous)s%(shuffle)s%(trailer)s%(silo_trailer)s%(watchlist)s%(rate)s%(audio)s%(subtitles)s%(versions)s%(more)s
            </control>
        </control>

        <!-- A show's next episode: from where you are in it, specials aside. Off
             screen rather than hidden, so Kodi loads it. -->
        <control type="list" id="62">
            <left>-3000</left><top>0</top>
            <width>10</width><height>10</height>
            <content target="videos">%(next_path)s</content>
            <itemlayout width="10" height="10" />
            <focusedlayout width="10" height="10" />
            <visible>%(show)s</visible>
        </control>
        <!-- The season each episode row lists, as labels: Kodi keeps a $VAR in a label
             up to date, but reads one in a list's path only as the page opens. -->
        <control type="label" id="%(show_folder)d">
            <left>-3000</left><top>0</top><width>10</width><height>10</height>
            <label>$VAR[SiloShowFolder]</label>
        </control>
        <control type="label" id="%(episode_folder)d">
            <left>-3000</left><top>0</top><width>10</width><height>10</height>
            <label>$VAR[SiloEpisodeFolder]</label>
        </control>
        <!-- What each row lists: the season as Kodi has it, at once, then with Silo's
             missing and upcoming episodes if it has any (the list at the end asks). An open
             page keeps the add-on busy, so a row of its own is a while in coming. -->
        <control type="label" id="%(show_row)d">
            <left>-3000</left><top>0</top><width>10</width><height>10</height>
            <label>$VAR[SiloShowRow]</label>
        </control>
        <control type="label" id="%(episode_row)d">
            <left>-3000</left><top>0</top><width>10</width><height>10</height>
            <label>$VAR[SiloEpisodeRow]</label>
        </control>

        <!-- Below the actions: a show's seasons and episodes, then the cast;
             the column scrolls to whichever has focus. -->
        <control type="grouplist" id="7000">
            <top>%(lower_top)d</top>
            <!-- Not in the first view: faded, not hidden, so that the rows are in by the time they're asked for. -->
            %(rest_rows_fade)s
            %(rest_rows)s
            <!-- A show's seasons and episodes, the box set, Trailers &amp; More, More Like This
                 and Also In fill the screen to its edge: the page slides up so a focused
                 card's title and year stay on screen. -->
%(opens)s
            <animation effect="slide" end="0,-%(lift)d" time="300" tween="cubic" easing="out" condition="Control.HasFocus(60) | Control.HasFocus(61) | Control.HasFocus(64) | Control.HasFocus(65) | Control.HasFocus(63) | Control.HasFocus(66) | Control.HasFocus(71) | Control.HasFocus(72) | Control.HasFocus(73)">Conditional</animation>
            <width>1920</width><height>%(lower_h)d</height>
            <orientation>vertical</orientation>
            <itemgap>0</itemgap>
            <scrolltime tween="cubic" easing="out">300</scrolltime>
            <!-- The column's top: focused as the page opens, so the column scrolls up. -->
            <control type="button" id="7001">
                <width>1</width><height>1</height>
                <texturefocus /><texturenofocus />
                <!-- The page's first focus (and Up from the column's first row):
                     Kodi runs these after every onload, so they live here. -->
                <onfocus>SetFocus(308)</onfocus>
                <onfocus condition="%(show)s">SetFocus(300)</onfocus>
                <onfocus condition="%(request)s">SetFocus(301)</onfocus>
                <onfocus condition="%(box_set)s">SetFocus(318)</onfocus>
                <onfocus condition="String.IsEqual(Window(home).Property(silo.from_rail),1) + Integer.IsGreater(Container(70).NumItems,0)">SetFocus(70)</onfocus>
                <onfocus condition="String.IsEqual(Window(home).Property(silo.from_rail),1)">SetFocus(5000)</onfocus>
                <onfocus>ClearProperty(silo.from_rail,home)</onfocus>
            </control>
            <!-- Seasons (Kodi's own season folders), then the chosen season's episodes. -->
            <control type="group">
                <height>%(episodes_h)d</height>
                <visible>%(show)s</visible>
                <control type="list" id="60">
                    <left>%(lx)d</left><top>0</top>
                    <width>%(lw)d</width><height>56</height>
                    <orientation>horizontal</orientation>
                    <!-- The page is reused: until this show's seasons are in, the last
                         show's stay in the list. Faded, not hidden (Kodi never loads a
                         hidden list whose path changed). -->
                    <animation effect="fade" start="100" end="0" time="0" condition="!String.IsEqual(Container(60).ListItem.TVShowTitle,ListItem.Title)">Conditional</animation>
                    <onup>5000</onup>
                    <ondown>61</ondown>
                    <scrolltime tween="cubic" easing="out">200</scrolltime>
                    <content target="videos" sortby="episode" sortorder="ascending">videodb://tvshows/titles/$INFO[ListItem.DBID]/</content>
                    <itemlayout width="%(pill_item)d" height="56">%(season)s
                    </itemlayout>
                    <focusedlayout width="%(pill_item)d" height="56">%(season_focused)s
                    </focusedlayout>
                </control>
                <control type="list" id="61">
                    <left>%(lx)d</left><top>76</top>
                    <width>%(lw)d</width><height>%(episode_h)d</height>
                    <orientation>horizontal</orientation>
                    <animation effect="fade" start="100" end="0" time="0" condition="!String.IsEqual(Container(61).ListItem.TVShowTitle,ListItem.Title) | [%(moving_61)s]">Conditional</animation>
                    <onup>60</onup>
%(down_own)s
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
                    <!-- As the Play button: resume where it was left, else from the start
                         (a bare PlayMedia raised Kodi's Resume from... / Play from beginning). -->
                    <onclick condition="%(gap)s + !String.IsEmpty(ListItem.Property(silo.gap.action))">RunPlugin($ESCINFO[ListItem.Property(silo.gap.action)])</onclick>
                    <onclick condition="!%(gap)s + ListItem.IsResumable">PlayMedia($ESCINFO[ListItem.FileNameAndPath],resume)</onclick>
                    <onclick condition="!%(gap)s + !ListItem.IsResumable">PlayMedia($ESCINFO[ListItem.FileNameAndPath],noresume)</onclick>
                    <onclick condition="!%(gap)s">Dialog.Close(movieinformation)</onclick>
                    <content target="videos" sortby="episode" sortorder="ascending">$INFO[Control.GetLabel(%(show_row)d)]</content>
                    <itemlayout width="%(episode_item)d" height="%(episode_h)d">%(episode_card)s
                    </itemlayout>
                    <focusedlayout width="%(episode_item)d" height="%(episode_h)d">%(episode_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- An episode: the rest of its season, as in Silo, on the current one. -->
            <control type="group">
                <height>%(episodes_h)d</height>
                <!-- Shown while the pills load too: the rail loads from them, and Kodi
                     doesn't load a list inside a hidden group. -->
                <visible>%(episode)s + [%(has_season)s | Container(64).IsUpdating | Integer.IsGreater(Container(65).NumItems,0) | Container(65).IsUpdating]</visible>
                <!-- Silo's season pills when the show has more than one season, else
                     the season's name. -->
%(show_pill)s
                <control type="list" id="65">
                    <visible>%(episode)s + !String.IsEmpty(ListItem.Property(silo.show_path))</visible>
                    <animation effect="fade" start="0" end="0" time="0" condition="!%(episode_pills)s">Conditional</animation>
                    <left>%(pills_x)d</left><top>0</top>
                    <onleft>309</onleft>
                    <width>%(lw)d</width><height>56</height>
                    <orientation>horizontal</orientation>
                    <onup>5000</onup>
                    <ondown>64</ondown>
                    <scrolltime tween="cubic" easing="out">200</scrolltime>
                    <!-- In season order: Kodi lists seasons in the order they were added. -->
                    <content target="videos" sortby="episode" sortorder="ascending">$INFO[ListItem.Property(silo.show_path)]</content>
                    <itemlayout width="%(pill_item)d" height="56">%(episode_season)s
                    </itemlayout>
                    <focusedlayout width="%(pill_item)d" height="56">%(episode_season_focused)s
                    </focusedlayout>
                </control>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1000</width><height>56</height>
                    <aligny>center</aligny>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloEpisodeSeason]</label>
                    <visible>!%(episode_pills)s</visible>
                </control>
                <control type="list" id="64">
                    <visible>%(episode)s</visible>
                    <animation effect="fade" start="100" end="0" time="0" condition="!String.IsEqual(Container(64).ListItem.TVShowTitle,ListItem.TVShowTitle) | [%(moving_64)s]">Conditional</animation>
                    <left>%(lx)d</left><top>76</top>
                    <width>%(lw)d</width><height>%(episode_h)d</height>
                    <orientation>horizontal</orientation>
                    <onup condition="%(episode_pills)s">65</onup>
                    <onup condition="!%(episode_pills)s">5000</onup>
%(down_own)s
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
                    <!-- As the Play button: resume where it was left, else from the start
                         (a bare PlayMedia raised Kodi's Resume from... / Play from beginning). -->
                    <onclick condition="%(gap)s + !String.IsEmpty(ListItem.Property(silo.gap.action))">RunPlugin($ESCINFO[ListItem.Property(silo.gap.action)])</onclick>
                    <onclick condition="!%(gap)s + ListItem.IsResumable">PlayMedia($ESCINFO[ListItem.FileNameAndPath],resume)</onclick>
                    <onclick condition="!%(gap)s + !ListItem.IsResumable">PlayMedia($ESCINFO[ListItem.FileNameAndPath],noresume)</onclick>
                    <onclick condition="!%(gap)s">Dialog.Close(movieinformation)</onclick>
                    <!-- $INFO, not a $VAR: Kodi reads a $VAR here only when the page opens. -->
                    <content target="videos" sortby="episode" sortorder="ascending">$INFO[Control.GetLabel(%(episode_row)d)]</content>
                    <itemlayout width="%(episode_item)d" height="%(episode_h)d">%(season_card)s
                    </itemlayout>
                    <focusedlayout width="%(episode_item)d" height="%(episode_h)d">%(season_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- A box set's films in release order: on its page ("Movies") and on
                 each film's (the box set's name), the film itself outlined. -->
            <control type="group">
                <height>%(similar_h)d</height>
                <visible>%(box_row)s</visible>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1400</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$VAR[SiloDetailBoxSetRow]</label>
                </control>
                <control type="list" id="66">
                    <left>%(lx)d</left><top>56</top>
                    <width>%(lw)d</width><height>%(similar_item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
                    <onup>5000</onup>
%(down_own)s
                    <!-- Another film: this page closes and KodiConnectForSilo opens its page. -->
                    <onclick condition="!String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.page_dbid)) | %(box_set_page)s">SetProperty(silo.from_rail,1,home)</onclick>
                    <!-- Where it was picked, for Back from its page (KodiConnectForSilo's infotrail). -->
                    <onclick condition="!String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.page_dbid)) | %(box_set_page)s">SetProperty(silo.trail.from,$INFO[Window(movieinformation).Property(silo.page_token)]|66|$INFO[Container(66).CurrentItem],home)</onclick>
                    <onclick condition="!String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.page_dbid)) | %(box_set_page)s">Dialog.Close(movieinformation)</onclick>
                    <onclick condition="!String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.page_dbid)) | %(box_set_page)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=movie&amp;dbid=$INFO[ListItem.DBID])</onclick>
                    <onclick condition="String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.page_dbid)) + !%(box_set_page)s">SetFocus(5000)</onclick>
                    <content target="videos" sortby="year" sortorder="ascending">$INFO[ListItem.Property(silo.set_id),videodb://movies/sets/,/]</content>
                    <itemlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(box_card)s
                    </itemlayout>
                    <focusedlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(box_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- Cast & crew: Kodi fills list 50. -->
            <control type="group">
                <height>%(cast_h)d</height>
                <!-- From the title's own cast, not list 50's items: Kodi doesn't
                     refresh a list inside a hidden group. -->
                <visible>Integer.IsGreater(Container(70).NumItems,0) | !String.IsEmpty(ListItem.Cast)</visible>
                <control type="grouplist">
                    <left>%(x)d</left>
                    <width>1700</width><height>46</height>
                    <orientation>horizontal</orientation>
                    <itemgap>28</itemgap>
                    <control type="label">
                        <width max="1000">auto</width><height>46</height>
                        <font>silo_row</font>
                        <textcolor>%(text)s</textcolor>
                        <label>Cast &amp; Crew</label>
                    </control>
                    <!-- What Down shows: the highlighted one's other titles. -->
                    <control type="group">
                        <width>900</width><height>46</height>
                        <visible>Control.HasFocus(70) + %(has_with)s</visible>
                        <animation effect="fade" start="0" end="100" time="150">Visible</animation>
                        <control type="image">
                            <left>0</left><top>16</top><width>20</width><height>20</height>
                            <aspectratio>keep</aspectratio>
                            <texture colordiffuse="%(dim)s">silo/arrow_down.png</texture>
                        </control>
                        <control type="label">
                            <left>30</left><top>4</top><width>860</width><height>42</height>
                            <font>silo_meta</font>
                            <textcolor>%(dim)s</textcolor>
                            <label>$INFO[Container(70).ListItem.Property(silo.with.count)]$INFO[Container(70).ListItem.Label, with ,]</label>
                        </control>
                    </control>
                </control>
                <control type="list" id="70">
                    <!-- Not Kodi's cast list (control 50), which searches the library for a
                         chosen name: KodiConnectForSilo's, so a name opens the person page. -->
                    <content target="videos">$VAR[SiloInfoCastPath]</content>
                    <left>%(lx)d</left><top>60</top>
                    <width>%(lw)d</width><height>280</height>
                    <orientation>horizontal</orientation>
%(up_70)s
                    <!-- A cast member's page (KodiConnectForSilo: Silo's person, their titles here). -->
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=person&amp;id=$INFO[Window(movieinformation).Property(silo.content_id)]&amp;name=$INFO[ListItem.Label])</onclick>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
%(down_70)s
                    <itemlayout width="220" height="280">%(person)s
                    </itemlayout>
                    <focusedlayout width="220" height="280">%(person_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- More with the cast member highlighted above: what else in the library they're
                 in, newest first (KodiConnectForSilo's silo.with.file, a list for each written as
                 the page opens). It follows the highlight, so it's there when Down is pressed. -->
            <control type="group">
                <height>%(similar_h)d</height>
                <visible>%(has_with)s</visible>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1500</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>More with $INFO[Container(70).ListItem.Label]</label>
                </control>
                <control type="list" id="73">
                    <left>%(lx)d</left><top>56</top>
                    <width>%(lw)d</width><height>%(similar_item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
%(up_73)s
%(down_73)s
                    <!-- As More Like This: this page closes and the chosen title's opens; Back
                         comes here again, on this title of the same person's. -->
                    <onclick>SetProperty(silo.from_rail,1,home)</onclick>
                    <onclick>SetProperty(silo.trail.from,$INFO[Window(movieinformation).Property(silo.page_token)]|73|$INFO[Container(73).CurrentItem]|$INFO[Container(70).CurrentItem],home)</onclick>
                    <onclick>Dialog.Close(movieinformation)</onclick>
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.Property(home.type)]&amp;dbid=$INFO[ListItem.Property(home.dbid)])</onclick>
                    <content target="videos">$INFO[Container(70).ListItem.Property(silo.with.file)]</content>
                    <itemlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(also_card)s
                    </itemlayout>
                    <focusedlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(with_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- Trailers & More: the title's YouTube videos from Silo (KodiConnectForSilo),
                 as Silo's Apple TV app; one plays as the Trailer button's does. -->
            <control type="group">
                <height>%(videos_h)d</height>
                <visible>%(has_videos)s | Container(71).IsUpdating</visible>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1000</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>Trailers &amp; More</label>
                </control>
                <control type="list" id="71">
                    <content target="videos">$VAR[SiloInfoVideosPath]</content>
                    <left>%(lx)d</left><top>56</top>
                    <width>%(lw)d</width><height>%(video_item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
%(up_71)s
%(down_71)s%(video_play)s
                    <itemlayout width="%(video_item_w)d" height="%(video_item_h)d">%(video_card)s
                    </itemlayout>
                    <focusedlayout width="%(video_item_w)d" height="%(video_item_h)d">%(video_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- More Like This: same-genre titles from the library, best rated
                 first (KodiConnectForSilo's silo.similar). The list sorts and keeps
                 20 itself (browse="never": no "More..." card after them): Kodi
                 drops a film query's own order and limit (its GetMoviesByWhere
                 sorts with the caller's), and listed all 427 dramas, fetching
                 each one's art. -->
            <control type="group">
                <height>%(similar_h)d</height>
                <visible>%(has_similar)s | Container(63).IsUpdating</visible>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1000</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>More Like This</label>
                </control>
                <control type="list" id="63">
                    <visible>%(has_similar)s | Container(63).IsUpdating</visible>
                    <left>%(lx)d</left><top>56</top>
                    <width>%(lw)d</width><height>%(similar_item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
%(up_63)s
%(down_63)s
                    <!-- Kodi can't open an info page from inside one: close this one and
                         have KodiConnectForSilo open the chosen title's. That page opens with
                         the column below still scrolled to this rail; silo.from_rail has
                         its onload scroll it back to the top. -->
                    <onclick>SetProperty(silo.from_rail,1,home)</onclick>
                    <!-- Where it was picked, for Back from its page (KodiConnectForSilo's infotrail). -->
                    <onclick>SetProperty(silo.trail.from,$INFO[Window(movieinformation).Property(silo.page_token)]|63|$INFO[Container(63).CurrentItem],home)</onclick>
                    <onclick>Dialog.Close(movieinformation)</onclick>
                    <onclick condition="String.IsEmpty(ListItem.Property(silo.request.tmdb))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=info&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID])</onclick>
                    <onclick condition="!String.IsEmpty(ListItem.Property(silo.request.tmdb))">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=request_info&amp;type=$INFO[ListItem.Property(silo.request.type)]&amp;tmdb=$INFO[ListItem.Property(silo.request.tmdb)])</onclick>
                    <content target="videos" sortby="rating" sortorder="descending" limit="20" browse="never">$INFO[ListItem.Property(silo.similar)]</content>
                    <itemlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(similar_card)s
                    </itemlayout>
                    <focusedlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(similar_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- Also in: the library collections a film or series is in, as Silo's
                 title page lists them (KodiConnectForSilo's also_in); one opens
                 the collection's titles. -->
            <control type="group">
                <height>%(similar_h)d</height>
                <visible>%(has_also)s | Container(72).IsUpdating</visible>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1000</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>Also In</label>
                </control>
                <control type="list" id="72">
                    <visible>%(has_also)s | Container(72).IsUpdating</visible>
                    <left>%(lx)d</left><top>56</top>
                    <width>%(lw)d</width><height>%(similar_item_h)d</height>
                    <orientation>horizontal</orientation>
                    <scrolltime tween="cubic" easing="out">280</scrolltime>
%(up_72)s
%(down_72)s
                    <onclick>Dialog.Close(movieinformation)</onclick>
                    <!-- From the add-on's file (silo.also_file) a card names its collection (silo.open). -->
                    <onclick condition="!String.IsEmpty(ListItem.Property(silo.open))">ActivateWindow(Videos,$ESCINFO[ListItem.Property(silo.open)],return)</onclick>
                    <onclick condition="String.IsEmpty(ListItem.Property(silo.open))">ActivateWindow(Videos,$ESCINFO[ListItem.FolderPath],return)</onclick>
                    <content target="videos">$VAR[SiloInfoAlsoPath]</content>
                    <itemlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(also_card)s
                    </itemlayout>
                    <focusedlayout width="%(similar_item_w)d" height="%(similar_item_h)d">%(also_card_focused)s
                    </focusedlayout>
                </control>
            </control>
            <!-- Details, as Silo's Apple TV app ends a title's page: director, writers,
                 studio or network, country, release (KodiConnectForSilo's silo.fact.*).
                 One quiet button over it, so the column can scroll to it. -->
            <control type="group">
                <height>%(details_h)d</height>
                <visible>%(has_facts)s</visible>
                <control type="label">
                    <left>%(x)d</left>
                    <width>1000</width><height>46</height>
                    <font>silo_row</font>
                    <textcolor>%(text)s</textcolor>
                    <label>Details</label>
                </control>
                <control type="button" id="7090">
                    <left>%(details_x)d</left><top>64</top>
                    <width>%(details_w)d</width><height>%(details_rows_h)d</height>
                    <label />
                    <texturefocus />
                    <texturenofocus />
%(details_up)s
                </control>%(details_rows)s
            </control>
        </control>
        <!-- Shown while the episode row is still to be put on the page's episode, one for each
             page's: KodiConnectForSilo moves it as soon as it's in (its pagerow.py), sooner
             than the timers can. Not a label with a $VAR: an add-on that asks for one while
             the page is drawn can crash Kodi. -->%(row_moves)s
        <!-- Asks whether the season listed has missing or upcoming episodes, once its row is
             in: last here, as Kodi loads only a few lists at a time. -->
        <control type="label" id="%(gaps_path)d">
            <left>-3000</left><top>0</top><width>10</width><height>10</height>
            <label>$VAR[SiloSeasonGaps]</label>
        </control>
        <control type="list" id="%(gaps_list)d">
            <left>-3000</left><top>0</top>
            <width>10</width><height>10</height>
            <content target="videos">$INFO[Control.GetLabel(%(gaps_path)d)]</content>
            <itemlayout width="10" height="10" />
            <focusedlayout width="10" height="10" />
        </control>
    </controls>
</window>
''' % {'background': BACKGROUND, 'x': SAFE_X, 'top': TOP, 'text': TEXT, 'rest_view': rest_view(),
       # The text and the rows move together, as one page.
       'rest_text': rest_move('slide', '0,0', '0,%d' % REST_DROP), 'rest_rows': rest_move('slide', '0,0', '0,%d' % REST_DROP),
       'rest_rows_fade': rest_move('fade', 100, 0, 'out'), 'rest_art': rest_move('zoom', 100, '142.857'), 'rest_grows': REST_GROWS, 'page_comes': PAGE_COMES, 'from_full': FROM_FULL_NAME, 'plain': ' + '.join('String.IsEmpty(ListItem.Art(%s))' % art for art in ART), 'dim': TEXT_DIM, 'has_logo': has_logo, 'opens': arrives().lstrip('\n'),
       'rt_marks': rt_marks(), 'facts_dot': FACTS_DOT, 'imdb_shown': split_ratings(VARIABLES)[1], 'tmdb_shown': split_ratings(VARIABLES)[2], 'other_season': OTHER_SEASON, 'play_first': play_first(),
       'mpaa': badge('$VAR[SiloDetailMpaa]', '[!String.IsEmpty(ListItem.Mpaa) | '
                     '!String.IsEmpty(ListItem.Property(silo.mpaa))]', 'silo_badge', 34).replace(
                         '<height>34</height>', '<top>3</top><height>34</height>', 1),
       'badges': badges, 'pills_x': SAFE_X - 6 + PILL_ITEM_W - 50, 'pill_item': PILL_ITEM_W, 'show_pill': show_pill(),
       'has_tagline': HAS_TAGLINE, 'tech_w': 1920 - 2 * SAFE_X,
       'has_tech': '[!String.IsEmpty(ListItem.Property(silo.version)) | !String.IsEmpty(ListItem.Property(silo.audio)) | %s]' % 'Control.HasFocus(64) | Control.HasFocus(65) | Control.HasFocus(61) | Control.HasFocus(60)',
       # Play from the beginning, when Play would resume (Silo's More menu has it;
       # here it's a button, as there's no other way to it).
       'start_over': round_button(304, 'silo/start_over.png', '!%s + %s + ListItem.IsResumable' % (SHOW, NOT_REQUEST),
                                  'PlayMedia($ESCINFO[ListItem.FileNameAndPath],noresume)</onclick>\n'
                                  '                    <onclick>Dialog.Close(movieinformation)'),
       # Shuffle, as Netflix's "Play something": a random episode of the show
       # (unwatched first), or a random film of the box set (KodiConnectForSilo).
       'shuffle': round_button(305, 'silo/icon_shuffle.png', '[%s | %s] + System.AddonIsEnabled(plugin.video.kodiconnectforsilo)' % (SHOW, BOX_SET),
                               'noop</onclick>\n'
                               '                    <onclick condition="String.IsEqual(ListItem.DBType,set)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/'
                               '?mode=shuffle&amp;scope=set&amp;id=$INFO[ListItem.DBID])</onclick>\n'
                               '                    <onclick condition="!String.IsEqual(ListItem.DBType,set)">RunPlugin(plugin://plugin.video.kodiconnectforsilo/'
                               '?mode=shuffle&amp;scope=tvshow&amp;id=$INFO[ListItem.DBID])'),
       'previous': round_button(302, 'silo/icon_previous.png', 'String.IsEqual(ListItem.DBType,episode)',
                                'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=previous&amp;dbid=$INFO[ListItem.DBID])'),
       # Watched (a show: every episode), a toggle as Watchlist's and Rate's: a
       # tick in a ring, filled once watched (KodiConnectForSilo's mark tells the page).
       'more': round_button(303, '$VAR[SiloWatchedIcon]',
                            '[String.IsEqual(ListItem.DBType,episode) | String.IsEqual(ListItem.DBType,movie) | String.IsEqual(ListItem.DBType,tvshow)] + String.IsEmpty(ListItem.Property(silo.request.tmdb))',
                            'noop</onclick>\n'
                            '                    <onclick condition="%s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/'
                            '?mode=mark&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID]&amp;action=unwatched)</onclick>\n'
                            '                    <onclick condition="!%s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/'
                            '?mode=mark&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID]&amp;action=watched)' % (WATCHED, WATCHED)),
       # Kodi's own (the library's trailer), which doesn't come back to the
       # page: only when Silo gave the page none.
       'trailer': round_button(11, 'silo/icon_trailer.png',
                               '!String.IsEmpty(ListItem.Trailer) + !%s' % told('trailer')),
       # Silo's trailer (KodiConnectForSilo's silo.trailer, a YouTube id):
       # played by the YouTube add-on, which it offers to install when it's
       # missing.
       'silo_trailer': round_button(
           351, 'silo/icon_trailer.png',
           told('trailer'),
           'noop</onclick>\n'
           # The page closes for the trailer and KodiConnectForSilo reopens it
           # when the trailer stops, ends or never starts (silokodi.trailer_return).
           # Meanwhile the window under it shows a cover with the title's
           # fanart (SiloTrailerCover, while silokodi.trailer_playing is set);
           # the page clears it as it opens.
           '                    <onclick condition="System.HasAddon(plugin.video.youtube)">'
           'SetProperty(silokodi.trailer_art,$INFO[ListItem.Art(fanart)],home)</onclick>\n'
           '                    <onclick condition="System.HasAddon(plugin.video.youtube)">'
           'SetProperty(silokodi.trailer_return,$INFO[ListItem.DBType]|$INFO[ListItem.DBID],home)</onclick>\n'
           '                    <onclick condition="System.HasAddon(plugin.video.youtube)">'
           'SetProperty(silokodi.trailer_focus,351|,home)</onclick>\n'
           '                    <onclick condition="System.HasAddon(plugin.video.youtube)">'
           'SetProperty(silokodi.trailer_playing,1,home)</onclick>\n'
           '                    <onclick condition="System.HasAddon(plugin.video.youtube)">'
           'PlayMedia(plugin://plugin.video.youtube/play/?video_id=$INFO[ListItem.Property(silo.trailer)]$INFO[' + LATE % 'trailer' + '])</onclick>\n'
           # Closed, so the player's own controls get the remote (left open,
           # even unseen, the page takes OK).
           '                    <onclick condition="System.HasAddon(plugin.video.youtube)">Dialog.Close(movieinformation)</onclick>\n'
           '                    <onclick condition="!System.HasAddon(plugin.video.youtube)">InstallAddon(plugin.video.youtube)'),
       # Silo's watchlist, for a film or series: a filled bookmark when on it.
       'watchlist': round_button(
           352, '$VAR[SiloWatchlistIcon]', told('watchlist'),
           'noop</onclick>\n'
           '                    <onclick condition="$EXP[SiloOnWatchlist]">RunPlugin(plugin://plugin.video.kodiconnectforsilo/'
           '?mode=watchlist&amp;id=$INFO[ListItem.Property(silo.content_id)]&amp;add=0)</onclick>\n'
           '                    <onclick condition="!$EXP[SiloOnWatchlist]">RunPlugin(plugin://plugin.video.kodiconnectforsilo/'
           '?mode=watchlist&amp;id=$INFO[ListItem.Property(silo.content_id)]&amp;add=1)'),
       # Silo's rating, for a film or series (KodiConnectForSilo's silo.myrating,
       # '0' not rated): a filled star once rated; OK chooses the stars.
       'rate': round_button(
           353, '$VAR[SiloRateIcon]', told('myrating'),
           'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=rate'
           '&amp;id=$INFO[ListItem.Property(silo.content_id)]&amp;current=$VAR[SiloMyRating])'),
       # Audio and Subtitles, as Silo's Apple TV app has them: a list of the
       # tracks of the file Play starts (a show's: its next episode's); the
       # choice is kept on Silo for the film or the whole show.
       'audio': round_button(354, 'silo/icon_audio.png', TRACKS, track_choice('audio')),
       'subtitles': round_button(355, 'silo/icon_subtitles.png', TRACKS, track_choice('subtitles')),
       'versions': round_button(14, 'silo/icon_versions.png',
                                'String.IsEqual(ListItem.DBType,movie) + Integer.IsGreater(ListItem.VideoVersionsCount,1)'),
       'lx': SAFE_X - 6, 'lw': 1920 - SAFE_X + 6, 'person': person(False), 'person_focused': person(True),
       'has_similar': HAS_SIMILAR, 'similar_h': SECTION_H,
       'has_facts': HAS_FACTS, 'details_h': SECTION_H, 'details_rows': details_rows(),
       'details_x': SAFE_X - 28, 'details_w': DETAILS_W + 56, 'details_rows_h': DETAILS_TOP - 64 + FACT_H * MAX_FACTS + 14,
       'details_up': up_from(7090), 'page_copies': page_copies(), 'row_places': row_places(), 'down_own': down_from(61),
       **{'%s_%d' % (move, row): moves(row) for row in (70, 73, 71, 63, 72) for move, moves in (('up', up_from), ('down', down_from))},
       'lift': LIFT, 'has_videos': HAS_VIDEOS, 'videos_h': SECTION_H, 'video_play': video_play(),
       'video_item_w': VIDEO_W + 40, 'video_item_h': VIDEO_H + 12 + 84,
       'video_card': video_card(False), 'video_card_focused': video_card(True),
       'similar_item_w': POSTER['width'] + POSTER['gap'], 'similar_item_h': POSTER['height'] + 12 + 76,
       'similar_card': card_layout(POSTER, False), 'similar_card_focused': card_layout(POSTER, True, 63),
       'also_card': card_layout(POSTER, False), 'also_card_focused': card_layout(POSTER, True, 72),
       'with_card_focused': card_layout(POSTER, True, 73), 'has_with': HAS_WITH,
       'has_also': HAS_ALSO,
       'show_play_face': play_face(300, '$VAR[SiloDetailNextLabel]').replace('%(text)s', TEXT),
       'box_card': box_card(False), 'box_card_focused': box_card(True), 'box_set': BOX_SET, 'box_row': BOX_ROW,
       'box_set_page': 'String.IsEqual(Window(movieinformation).Property(silo.page_type),set)',
       'has_season': HAS_SEASON, 'episode_pills': EPISODE_PILLS,
       'episode_season': season(False, 65), 'episode_season_focused': season(True, 65),
       'season_card': episode_card(False, 64), 'season_card_focused': episode_card(True, 64, CURRENT),
       'request': '!String.IsEmpty(ListItem.Property(silo.request.tmdb))', 'episode': episode, 'show': SHOW, 'has_next': HAS_NEXT, 'next_path': NEXT_EPISODE, 'lower_top': LOWER_TOP, 'lower_h': SECTION_H,
       'episodes_h': SECTION_H, 'episode_h': EPISODE_H, 'show_row': SHOW_ROW, 'episode_row': EPISODE_ROW, 'row_moves': row_moves(), 'gaps_path': GAPS_PATH, 'gaps_list': GAPS_LIST, 'show_folder': SHOW_FOLDER, 'episode_folder': EPISODE_FOLDER,
       'moving_61': moving(61), 'moving_64': moving(64), 'gap': GAP, 'episode_item': EPISODE_ITEM, 'cast_h': SECTION_H,
       'season': season(False), 'season_focused': season(True),
       'episode_card': episode_card(False), 'episode_card_focused': episode_card(True)}


# A series Silo can request is a tvshow to Kodi too, but has no library
# seasons or episodes: those sections are for library shows only.
NOT_REQUEST = 'String.IsEmpty(ListItem.Property(silo.request.tmdb))'
# The Audio and Subtitles buttons: a Silo film, show or episode in the library.
TRACKS = ('!String.IsEmpty(ListItem.Property(silo.content_id)) + %s + [String.IsEqual(ListItem.DBType,movie) | '
          'String.IsEqual(ListItem.DBType,tvshow) | String.IsEqual(ListItem.DBType,episode)]' % NOT_REQUEST)


def track_choice(kind):
    return ('RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=track_choice&amp;kind=%s'
            '&amp;id=$INFO[ListItem.Property(silo.content_id)]&amp;type=$INFO[ListItem.DBType]'
            '&amp;dbid=$INFO[ListItem.DBID])' % kind)
# Silo's box sets, as Kodi's movie sets (KodiConnectForSilo): a box set's page, and
# the row of a box set's films on its page and on each film's (silo.set_id).
BOX_SET = 'String.IsEqual(ListItem.DBType,set)'
BOX_ROW = '!String.IsEmpty(ListItem.Property(silo.set_id))'
SHOW = '[String.IsEqual(ListItem.DBType,tvshow) + %s]' % NOT_REQUEST
EPISODE_PILLS = '[Integer.IsGreater(Container(65).NumItems,1) | Container(65).IsUpdating]'
# On an episode's page: the episode opened (silo.episode_id, set on load).
CURRENT = 'String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.episode_id))'
HAS_NEXT = '[Integer.IsGreater(Container(62).NumItems,0) + %s]' % NOT_REQUEST


def rule(field, operator, value):
    return {'field': field, 'operator': operator, 'value': [value]}


# The first unwatched episode after the place KodiConnectForSilo says is just before a show's
# next one (its plugin.next_episode); without a place (0 before nothing), or once the page's
# Mark unwatched has set silo.from_start, the first unwatched of all. Specials aside.
AFTER = {'SEASON': '0$INFO[ListItem.Property(silo.after_season)]', 'EPISODE': '0$INFO[ListItem.Property(silo.after_episode)]',
         'START': '0$INFO[Window(movieinformation).Property(silo.from_start)]'}
NEXT_EPISODE = 'videodb://tvshows/titles/$INFO[ListItem.DBID]/-1/?xsp=' + quote(json.dumps(
    {'type': 'episodes', 'order': {'method': 'episode', 'direction': 'ascending'}, 'limit': 1,
     'rules': {'and': [rule('playcount', 'is', '0'), rule('season', 'greaterthan', '0'),
                       {'or': [rule('season', 'greaterthan', '{SEASON}'), rule('season', 'lessthan', '{START}'),
                               {'and': [rule('season', 'is', '{SEASON}'), rule('episode', 'greaterthan', '{EPISODE}')]}]}]}},
    separators=(',', ':')), safe='')
for _name, _value in AFTER.items():
    NEXT_EPISODE = NEXT_EPISODE.replace(quote('{%s}' % _name, safe=''), _value)
LOWER_TOP = 676
# An episode card: a still as Silo's Apple TV app's (480x270, 54 apart), then
# "S1 E2 · Title" and its runtime. Taller than the column shows: the page
# slides up (LIFT) while a show's seasons or episodes have focus.
EPISODE_W, EPISODE_STILL_H = 480, 270
# A show's episode rows: KodiConnectForSilo's season listing (the season's
# folder last, as Kodi writes it), read again when the library changes.
SEASON_ROW = ('plugin://plugin.video.kodiconnectforsilo/?mode=episodes'
              '&amp;v=$INFO[Window(home).Property(silokodi.library_updated)]&amp;folder=')
# An empty folder of KodiConnectForSilo's (its rows.py): Kodi logs an error for a list whose path becomes empty.
NOTHING = 'special://profile/addon_data/plugin.video.kodiconnectforsilo/info/empty/'
SEASON_GAPS = SEASON_ROW.replace('mode=episodes', 'mode=season_gaps')  # an empty list: it answers in Home's silokodi.gaps_in
# A missing or upcoming episode's card (KodiConnectForSilo's silo.gap).
GAP = '!String.IsEmpty(ListItem.Property(silo.gap))'
# Its tag's text width in silo_badge, measured; the chip adds 22.
GAP_TAG_W = {'UPCOMING': 112, 'MISSING': 86, 'REQUESTED': 119}
REQUEST_W = (194, 207)     # "REQUEST SEASON 1", "REQUEST SEASON 10"
EPISODE_ITEM = EPISODE_W + 54
EPISODE_H = EPISODE_STILL_H + 12 + 76
# How far the page slides up while a lower row that reaches the screen's edge
# has focus.
LIFT = 64
# Each section below the actions is exactly as tall as the column, so the
# column scrolls a whole section at a time: no strip of the one above. Both
# reach LIFT below the screen: the column clips what it shows and slides up
# with the page, so slid up it still reaches the screen's bottom edge.
SECTION_H = 1080 - LOWER_TOP + LIFT


# The Details section (KodiConnectForSilo's pagefacts: six facts at most).
MAX_FACTS = 6
FACT_H = 54                # a fact's row
DETAILS_TOP = 78           # the first row, under the heading
DETAILS_W = 1400           # as wide as Silo's (a 260 label column, then the value)
FACT = 'Window(movieinformation).Property(silo.fact.%d.%s)'
HAS_FACTS = '!String.IsEmpty(%s)' % (FACT % (1, 'label'))


# A page doesn't wait for Silo: what KodiConnectForSilo hears after it opened
# comes as this window's properties (its pageanswers.py), as a button's own
# change does. These bring a button the page opened without.
LATE = 'Window(movieinformation).Property(silo.late.%s)'


def told(name):
    """Whether Silo has told of a title's trailer, watchlist or rating."""
    return '[!String.IsEmpty(ListItem.Property(silo.%s)) | !String.IsEmpty(%s)]' % (name, LATE % name)


def page_copies():
    """The page's own copies of its facts and colours: with a row focused,
    ListItem is the row's item (a cast member, a trailer)."""
    names = ['silo.tint.base', 'silo.tint.accent', 'silo.tint.shadow']
    names += ['silo.fact.%d.%s' % (n, part) for n in range(1, MAX_FACTS + 1) for part in ('label', 'value')]
    # $ESCINFO: quoted, as a value's commas would split SetProperty's arguments.
    return ''.join('    <onload>SetProperty(%s,$ESCINFO[ListItem.Property(%s)],movieinformation)</onload>\n' % (name, name)
                   for name in names)


def details_rows():
    """Label and value per fact, a hairline between them, as Silo's grid;
    with focus, a faint box round the rows there are."""
    out = ''
    for n in range(1, MAX_FACTS + 1):
        last = '!String.IsEmpty(%s)' % (FACT % (n, 'label'))
        if n < MAX_FACTS:
            last += ' + String.IsEmpty(%s)' % (FACT % (n + 1, 'label'))
        out += """
                <control type="image">
                    <left>%(x)d</left><top>%(top)d</top>
                    <width>%(w)d</width><height>%(h)d</height>
                    <texture border="20" colordiffuse="0FFFFFFF">silo/card_landscape_mask.png</texture>
                    <visible>Control.HasFocus(7090) + %(last)s</visible>
                </control>""" % {'x': SAFE_X - 28, 'top': DETAILS_TOP - 14, 'w': DETAILS_W + 56, 'h': n * FACT_H + 28,
                                   'last': last}
    for n in range(1, MAX_FACTS + 1):
        top = DETAILS_TOP + (n - 1) * FACT_H
        shown = '!String.IsEmpty(%s)' % (FACT % (n, 'label'))
        if n > 1:
            out += """
                <control type="image">
                    <left>%(x)d</left><top>%(line)d</top>
                    <width>%(w)d</width><height>1</height>
                    <texture colordiffuse="14FFFFFF">colors/white.png</texture>
                    <visible>%(shown)s</visible>
                </control>""" % {'x': SAFE_X, 'line': top, 'w': DETAILS_W, 'shown': shown}
        out += """
                <control type="label">
                    <left>%(x)d</left><top>%(top)d</top>
                    <width>260</width><height>%(h)d</height>
                    <aligny>center</aligny>
                    <font>silo_badge</font>
                    <textcolor>80EDEDED</textcolor>
                    <label>$INFO[%(label)s]</label>
                    <visible>%(shown)s</visible>
                </control>
                <control type="label">
                    <left>%(vx)d</left><top>%(top)d</top>
                    <width>%(vw)d</width><height>%(h)d</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>$INFO[%(value)s]</label>
                    <visible>%(shown)s</visible>
                </control>""" % {'x': SAFE_X, 'vx': SAFE_X + 324, 'vw': DETAILS_W - 324, 'top': top, 'h': FACT_H,
                                 'text': TEXT, 'label': FACT % (n, 'label'), 'value': FACT % (n, 'value'),
                                 'shown': shown}
    return out


# The column under the action row, top to bottom. First the title's own row,
# where Up from below lands: a show's episodes (under its seasons), an
# episode's season (under its pills) or a box set's films, one at most, by
# the title's type. Then the rows any title can have, each shown while it
# has items, and Details last. Up and Down go to the nearest row that shows.
HAS_CAST = 'Integer.IsGreater(Container(70).NumItems,0)'
# The cast member highlighted (70) is in others of your titles.
HAS_WITH = '!String.IsEmpty(Container(70).ListItem.Property(silo.with.file))'
HAS_SIMILAR = 'Integer.IsGreater(Container(63).NumItems,0)'
HAS_ALSO = 'Integer.IsGreater(Container(72).NumItems,0)'
EPISODE = 'String.IsEqual(ListItem.DBType,episode)'
HAS_SEASON = 'Integer.IsGreater(Container(64).NumItems,0)'
OWN_ROWS = ((61, SHOW), (64, '%s + %s' % (EPISODE, HAS_SEASON)), (66, BOX_ROW))


def lower_rows():
    """The rows under the title's own, top to bottom: (id, shown)."""
    return ((70, HAS_CAST), (73, HAS_WITH), (71, HAS_VIDEOS), (63, HAS_SIMILAR), (72, HAS_ALSO), (7090, HAS_FACTS))


def negated(condition):
    """!condition, in brackets when it is more than one term."""
    single = ' + ' not in condition or (condition.startswith('[') and condition.endswith(']'))
    return '!' + (condition if single else '[%s]' % condition)


def nearest(move, rows, own=False):
    """move (onup/ondown) to the first of rows (id, shown) that shows; with own,
    else the title's own row, else the action row."""
    rules, passed = [], []
    for row, shown in rows:
        rules.append((passed + [shown], row))
        passed = passed + [negated(shown)]
    if own:
        rules += [(passed + [shown], row) for row, shown in OWN_ROWS]
        rules.append((passed + [negated(shown) for _, shown in OWN_ROWS], 5000))
    return '\n'.join('                    <%s condition="%s">%d</%s>' % (move, ' + '.join(terms), row, move)
                     for terms, row in rules)


def up_from(row):
    """Up from a lower row: the nearest row above it that shows."""
    rows = lower_rows()
    return nearest('onup', rows[:[other for other, _ in rows].index(row)][::-1], own=True)


def down_from(row):
    """Down from a row of the column (the title's own: into the lower rows)."""
    rows = lower_rows()
    ids = [other for other, _ in rows]
    return nearest('ondown', rows[ids.index(row) + 1:] if row in ids else rows)


PILL_W, PILL_ITEM_W = 168, 184  # a season pill, and its slot with the gap


def box_card(focused):
    """A box set row's poster (More Like This's), the film whose page this is outlined."""
    this = ('String.IsEqual(ListItem.DBID,Window(movieinformation).Property(silo.page_dbid)) + '
            'String.IsEqual(Window(movieinformation).Property(silo.page_type),movie)')
    return card_layout(POSTER, focused, 66) + '''
                    <control type="image">
                        <left>6</left><top>6</top><width>%d</width><height>%d</height>
                        <texture colordiffuse="FFEDEDED">silo/card_poster_rim.png</texture>
                        <visible>%s</visible>
                    </control>''' % (POSTER['width'], POSTER['height'], this)


def show_pill():
    """Silo's Show pill before an episode's season pills: the series page."""
    return '''
                <control type="button" id="309">
                    <left>%(x)d</left><top>0</top>
                    <width>118</width><height>56</height>
                    <label>Show</label>
                    <font>silo_meta</font>
                    <align>center</align><aligny>center</aligny>
                    <textcolor>%(dim)s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="28" colordiffuse="%(text)s">silo/pill_28.png</texturefocus>
                    <texturenofocus border="28" colordiffuse="59FFFFFF">silo/season_ring.png</texturenofocus>
                    <onup>5000</onup>
                    <onright>65</onright>
                    <ondown>64</ondown>
                    <onclick>SetProperty(silo.from_rail,1,home)</onclick>
                    <onclick>SetProperty(silo.trail.from,$INFO[Window(movieinformation).Property(silo.page_token)]|309|,home)</onclick>
                    <!-- The episode's id while this page is open (RunPlugin runs later). -->
                    <onclick>RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=show&amp;episode=$INFO[ListItem.DBID])</onclick>
                    <onclick>Dialog.Close(movieinformation)</onclick>
                    <visible>%(episode)s + %(pills)s</visible>
                </control>''' % {'x': SAFE_X, 'dim': TEXT_DIM, 'text': TEXT, 'episode': 'String.IsEqual(ListItem.DBType,episode)',
                         'pills': EPISODE_PILLS}


def season(focused, list_id=60):
    """A season pill as Silo's Apple TV app draws them: a faint chip, the
    chosen season a lighter one, and white with dark text while focused.
    Until the pills are put on the page's season (jump_timers), it's lit as
    the chosen one."""
    def pill(texture, colour, visible=''):
        return '''
                        <control type="image">
                            <width>%(w)d</width><height>56</height>
                            <texture border="28" colordiffuse="%(colour)s">%(texture)s</texture>%(visible)s
                        </control>''' % {'w': PILL_W, 'colour': colour, 'texture': texture,
                                         'visible': '<visible>%s</visible>' % visible if visible else ''}

    def label(colour, visible=''):
        return '''
                        <control type="label">
                            <width>%(w)d</width><height>56</height>
                            <align>center</align><aligny>center</aligny>
                            <font>silo_meta</font>
                            <textcolor>%(colour)s</textcolor>
                            <label>$VAR[SiloSeasonLabel]</label>%(visible)s
                        </control>''' % {'w': PILL_W, 'colour': colour,
                                         'visible': '<visible>%s</visible>' % visible if visible else ''}
    has = 'Control.HasFocus(%d)' % list_id
    early, its = '[%s]' % unplaced(list_id), 'String.IsEqual(ListItem.Season,%s)' % PAGE_SEASON[list_id]
    if focused:
        return (pill('silo/pill_28.png', TEXT, has) + label('FF000000', has) +
                pill('silo/pill_28.png', '38FFFFFF', '!%s + [!%s | %s]' % (has, early, its)) +
                pill('silo/pill_28.png', '14FFFFFF', '!%s + %s + !%s' % (has, early, its)) + label(TEXT, '!' + has))
    return (pill('silo/pill_28.png', '14FFFFFF', '!%s | !%s' % (early, its)) +
            pill('silo/pill_28.png', '38FFFFFF', '%s + %s' % (early, its)) + label(TEXT))


def episode_title(scroll, visible):
    """An episode card's "S1 E1 · Title": scrolling only while its row has focus."""
    return '''
                        <control type="label">
                            <left>6</left><top>%(top)d</top>
                            <width>%(w)d</width><height>34</height>
                            <font>silo_card_title</font>
                            <textcolor>%(text)s</textcolor>
                            <label>$VAR[SiloEpisodeCardCode]$INFO[ListItem.Title, · ,]</label>%(scroll)s%(visible)s
                        </control>''' % {'text': TEXT, 'top': EPISODE_STILL_H + 20, 'w': EPISODE_W,
                                         'scroll': '\n                            <scroll>true</scroll><scrollspeed>50</scrollspeed>'
                                                   '<scrollsuffix>     ·     </scrollsuffix>' if scroll else '',
                                         'visible': '\n                            <visible>%s</visible>' % visible if visible else ''}


def gap_chip(text, width, visible, light=False):
    """A tag on a gap card: dark as the cards' quality chips, or light (OK requests)."""
    return '''
                            <control type="group">
                                <visible>%(visible)s</visible>
                                <control type="image">
                                    <width>%(w)d</width><height>30</height>
                                    <texture border="8" colordiffuse="%(bg)s">silo/badge_solid.png</texture>
                                </control>
                                <control type="label">
                                    <width>%(w)d</width><height>30</height>
                                    <align>center</align><aligny>center</aligny>
                                    <font>silo_badge</font>
                                    <textcolor>%(fg)s</textcolor>
                                    <label>%(text)s</label>
                                </control>
                            </control>''' % {'visible': visible, 'w': width + 22, 'text': text,
                                               'bg': 'F2FFFFFF' if light else 'CC16181C', 'fg': 'FF16181C' if light else TEXT}


def gap_look(lit):
    """A missing or upcoming episode's card: its still dimmed, UPCOMING,
    MISSING or REQUESTED on it; with focus, a season OK requests says so."""
    request = '!String.IsEmpty(ListItem.Property(silo.gap.focus_tag))'
    asking = '%s + %s' % (lit, request) if lit else ''
    chips = ''.join(gap_chip(text, width, 'String.IsEqual(ListItem.Property(silo.gap.tag),%s)%s'
                             % (text, ' + ![%s]' % asking if asking else ''))
                    for text, width in sorted(GAP_TAG_W.items()))
    if asking:
        chips += gap_chip('$INFO[ListItem.Property(silo.gap.focus_tag)]', REQUEST_W[0],
                          '%s + !Integer.IsGreater(ListItem.Season,9)' % asking, light=True)
        chips += gap_chip('$INFO[ListItem.Property(silo.gap.focus_tag)]', REQUEST_W[1],
                          '%s + Integer.IsGreater(ListItem.Season,9)' % asking, light=True)
    return '''
                        <control type="group">
                            <visible>%(gap)s</visible>
                            <control type="image">
                                <left>6</left><top>6</top>
                                <width>%(w)d</width><height>%(h)d</height>
                                <texture diffuse="silo/card_landscape_mask.png" colordiffuse="A6000000">colors/white.png</texture>
                            </control>
                            <control type="group">
                                <left>22</left><top>22</top>%(chips)s
                            </control>
                        </control>''' % {'gap': GAP, 'w': EPISODE_W, 'h': EPISODE_STILL_H, 'chips': chips}


def episode_card(focused, list_id=61, current='String.IsEqual(ListItem.DBID,Container(62).ListItem.DBID)'):
    """An episode card: a still with progress and watched marks, then
    "S1 E2 · Title" and the runtime. `current` marks Silo's current episode
    (the next one on a show's page, the opened one on an episode's)."""
    lit = 'Control.HasFocus(%d)' % list_id
    zoom = focus_zoom(lit) if focused else ''
    # Focus as on Silo's Apple TV app; Silo's current episode keeps the rim alone.
    sheen = (focus_sheen(EPISODE_W, EPISODE_STILL_H, 'silo/card_landscape_mask.png', 'silo/card_landscape_rim.png', lit) + '''
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%d</width><height>%d</height>
                            <texture colordiffuse="33FFFFFF">silo/card_landscape_rim.png</texture>
                            <visible>!%s + %s</visible>
                        </control>''' % (EPISODE_W, EPISODE_STILL_H, lit, current)) if focused else ''
    return '''
                    <control type="group">%(zoom)s
                        <control type="image">
                            <left>6</left><top>6</top>
                            <width>%(w)d</width><height>%(h)d</height>
                            <aspectratio>scale</aspectratio>
                            <texture background="true" diffuse="silo/card_landscape_mask.png" fallback="DefaultTVShows.png">$INFO[ListItem.Art(thumb)]</texture>
                        </control>
                        <control type="progress">
                            <left>18</left><top>%(bar_top)d</top>
                            <width>%(bar_w)d</width><height>6</height>
                            <info>ListItem.PercentPlayed</info>
                            <texturebg colordiffuse="66FFFFFF">colors/white.png</texturebg>
                            <midtexture colordiffuse="%(text)s">colors/white.png</midtexture>
                            <visible>Integer.IsGreater(ListItem.PercentPlayed,0)</visible>
                        </control>
%(sheen)s%(watched)s%(gap_look)s
%(titles)s
                        <control type="label">
                            <left>6</left><top>%(meta_top)d</top>
                            <width>%(w)d</width><height>30</height>
                            <font>silo_detail</font>
                            <textcolor>%(hint)s</textcolor>
                            <label>$INFO[ListItem.Art(siloaired)]$VAR[SiloLength, · ,]</label>
                        </control>
                    </control>''' % {'hint': HINT_DIM, 'zoom': zoom, 'sheen': sheen, 'text': TEXT, 
                                         'w': EPISODE_W, 'h': EPISODE_STILL_H, 'bar_top': EPISODE_STILL_H - 10,
                                         'bar_w': EPISODE_W - 24, 'meta_top': EPISODE_STILL_H + 54,
                                         'gap_look': gap_look(lit if focused else ''),
                                         'watched': watched_mark(EPISODE_W, EPISODE_STILL_H, 'silo/card_landscape_mask.png', 'Integer.IsGreater(ListItem.PlayCount,0)',
                                                                lit if focused else ''),
                                         'titles': ''.join(episode_title(scroll, visible) for scroll, visible in
                                                           (((True, lit), (False, '!' + lit)) if focused else ((False, ''),)))}



HAS_VIDEOS = 'Integer.IsGreater(Container(71).NumItems,0)'
VIDEO_W, VIDEO_H = 448, 252     # Silo's Apple TV trailer cards, 16:9
PAGE = 'Window(movieinformation).Property(silo.page_%s)'


def video_card(focused):
    """A Trailers & More card: YouTube's thumbnail with a play icon, its name
    and "YouTube" under it, centred; focus as the other cards."""
    lit = 'Control.HasFocus(71)'
    return '''
                    <control type="group">%(zoom)s
                        <control type="image">
                            <left>6</left><top>6</top><width>%(w)d</width><height>%(h)d</height>
                            <!-- YouTube's thumbnails are 4:3: cropped to the card, the mask
                                 stays the card's size (scalediffuse="false") so the corners
                                 stay round; scaled with the picture they were cut off. -->
                            <aspectratio scalediffuse="false">scale</aspectratio>
                            <texture background="true" diffuse="silo/card_landscape_mask.png" fallback="silo/card_empty.png">$INFO[ListItem.Property(silo.thumb)]</texture>
                        </control>
                        <control type="image">
                            <left>%(px)d</left><top>%(py)d</top><width>56</width><height>56</height>
                            <texture colordiffuse="E6FFFFFF">silo/play_circle.png</texture>
                        </control>%(sheen)s
                        <control type="label">
                            <left>6</left><top>%(t1)d</top><width>%(w)d</width><height>34</height>
                            <align>center</align>
                            <font>silo_card_title</font>
                            <textcolor>%(title)s</textcolor>
                            <label>$INFO[ListItem.Label]</label>
                        </control>
                        <control type="label">
                            <left>6</left><top>%(t2)d</top><width>%(w)d</width><height>30</height>
                            <align>center</align>
                            <font>silo_card_sub</font>
                            <textcolor>%(hint)s</textcolor>
                            <label>YouTube</label>
                        </control>
                    </control>''' % {'hint': HINT_DIM, 'zoom': focus_zoom(lit) if focused else '', 'w': VIDEO_W, 'h': VIDEO_H,
                                      'px': 6 + VIDEO_W // 2 - 28, 'py': 6 + VIDEO_H // 2 - 28,
                                      'sheen': focus_sheen(VIDEO_W, VIDEO_H, 'silo/card_landscape_mask.png',
                                                           'silo/card_landscape_rim.png', lit) if focused else '',
                                      't1': VIDEO_H + 20, 't2': VIDEO_H + 54, 'title': TEXT}


def video_play():
    """A video's onclick: the Trailer button's way (tools: silo_trailer), with
    the page's own title and art, as ListItem is the video here."""
    youtube = 'System.HasAddon(plugin.video.youtube)'
    steps = [('SetProperty(silokodi.trailer_art,$INFO[%s],home)' % (PAGE % 'fanart')),
             ('SetProperty(silokodi.trailer_return,$INFO[%s]|$INFO[%s],home)' % (PAGE % 'type', PAGE % 'dbid')),
             'SetProperty(silokodi.trailer_focus,71|$INFO[Container(71).CurrentItem],home)',
             'SetProperty(silokodi.trailer_playing,1,home)',
             'PlayMedia(plugin://plugin.video.youtube/play/?video_id=$INFO[ListItem.Property(silo.video.key)])',
             'Dialog.Close(movieinformation)']
    out = ''.join('\n                    <onclick condition="%s">%s</onclick>' % (youtube, step) for step in steps)
    return out + '\n                    <onclick condition="!%s">InstallAddon(plugin.video.youtube)</onclick>' % youtube


def person(focused):
    # Silo's Apple TV app grows the photo on focus; no ring.
    zoom = focus_zoom('Control.HasFocus(70)', 20) if focused else ''
    return '''
                    <control type="image">
                        <left>20</left><top>6</top>
                        <width>172</width><height>172</height>
                        <!-- Cropped to fill the circle; scalediffuse="false" keeps the round
                             mask on the control instead of stretching it with the photo. -->
                        <aspectratio scalediffuse="false">scale</aspectratio>
                        <texture background="true" diffuse="silo/person_mask.png" fallback="silo/person_placeholder.png">$INFO[ListItem.Property(silo.thumb)]</texture>%(zoom)s
                    </control>
                    <control type="label">
                        <left>0</left><top>196</top>
                        <width>212</width><height>34</height>
                        <align>center</align>
                        <font>silo_card_title</font>
                        <textcolor>%(text)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>
                    </control>
                    <control type="label">
                        <left>0</left><top>230</top>
                        <width>212</width><height>32</height>
                        <align>center</align>
                        <font>silo_card_sub</font>
                        <textcolor>%(dim)s</textcolor>
                        <label>$INFO[ListItem.Property(silo.role)]</label>
                    </control>''' % {'zoom': zoom, 'text': TEXT, 'dim': TEXT_DIM}


VARIABLES = '''
    <!-- Silo Skyline detail (tools/build_info.py) -->
    <!-- The Cast & Crew and Trailers & More rows: playlists KodiConnectForSilo
         writes as it opens the page, so they show with it (its plugin lists
         each waited for a Python start, 0.3 s on a TV box, after the page
         opened); the plugin's lists for a page opened without them. Their
         cards read silo.thumb and silo.role, which both have. -->
    <variable name="SiloInfoCastPath">
        <value condition="!String.IsEmpty(ListItem.Property(silo.cast_file))">$INFO[ListItem.Property(silo.cast_file)]</value>
        <value>plugin://plugin.video.kodiconnectforsilo/?mode=cast&amp;type=$INFO[ListItem.DBType]&amp;dbid=$INFO[ListItem.DBID]&amp;rtype=$INFO[ListItem.Property(silo.request.type)]&amp;tmdb=$INFO[ListItem.Property(silo.request.tmdb)]</value>
    </variable>
    <variable name="SiloInfoVideosPath">
        <value condition="!String.IsEmpty(ListItem.Property(silo.videos_file))">$INFO[ListItem.Property(silo.videos_file)]</value>
        <value>plugin://plugin.video.kodiconnectforsilo/?mode=videos&amp;id=$INFO[Window(movieinformation).Property(silo.content_id)]</value>
    </variable>
    <variable name="SiloInfoAlsoPath">
        <value condition="!String.IsEmpty(ListItem.Property(silo.also_file))">$INFO[ListItem.Property(silo.also_file)]</value>
        <value>plugin://plugin.video.kodiconnectforsilo/?mode=also_in&amp;id=$INFO[Window(movieinformation).Property(silo.content_id)]</value>
    </variable>
    <!-- ART, in its order. -->
    <variable name="SiloDetailArt">
        <value condition="!String.IsEmpty(ListItem.Art(fanart))">$INFO[ListItem.Art(fanart)]</value>
        <value condition="!String.IsEmpty(ListItem.Art(tvshow.fanart))">$INFO[ListItem.Art(tvshow.fanart)]</value>
        <value>$INFO[ListItem.Art(landscape)]</value>
    </variable>
    <variable name="SiloDetailLogo">
        <value condition="!String.IsEmpty(ListItem.Art(clearlogo))">$INFO[ListItem.Art(clearlogo)]</value>
        <value>$INFO[ListItem.Art(tvshow.clearlogo)]</value>
    </variable>
    <variable name="SiloDetailTitle">
        <value condition="String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.TVShowTitle]</value>
        <value>$INFO[ListItem.Title]</value>
    </variable>
    <variable name="SiloRequestLabel">
        <value condition="String.IsEqual(ListItem.Property(silo.request.requestable),true)">Request</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.request.label))">$INFO[ListItem.Property(silo.request.label)]</value>
        <value>Not available to request</value>
    </variable>
    <variable name="SiloDetailMpaa">
        <value condition="!String.IsEmpty(ListItem.Mpaa)">$INFO[ListItem.Mpaa]</value>
        <value>$INFO[ListItem.Property(silo.mpaa)]</value>
    </variable>
    <variable name="SiloDetailBoxSetRow">
        <value condition="String.IsEqual(ListItem.DBType,set)">Movies</value>
        <value>$INFO[ListItem.Property(silo.set_title)]</value>
    </variable>
    <!-- When it came out: the day, else the year (KodiConnectForSilo's silo.premiered). -->
    <variable name="SiloDetailDate">
        <value condition="!String.IsEmpty(ListItem.Property(silo.premiered))">$INFO[ListItem.Property(silo.premiered)]</value>
        <value>$INFO[ListItem.Year]</value>
    </variable>
%(lengths)s    <variable name="SiloDetailFacts">
        <value condition="String.IsEqual(ListItem.DBType,set)">Box set$INFO[ListItem.Property(silo.boxset.count), · ,]$INFO[ListItem.Property(silo.boxset.years), · ,]</value>
        <value condition="Control.HasFocus(64) | [Control.HasFocus(65) + Integer.IsGreater(Container(64).NumItems,0)]">$INFO[Container(64).ListItem.Art(siloaired)]$VAR[SiloLength64, · ,]$VAR[SiloEnds64, · Ends ,]$INFO[Container(64).ListItem.Rating(imdb), · [COLOR BFEDEDED]IMDb[/COLOR] [B],[/B]]$INFO[Container(64).ListItem.Rating(themoviedb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$INFO[Container(64).ListItem.Season, · S,]$INFO[Container(64).ListItem.Episode, E,]</value>
        <value condition="Control.HasFocus(61) | [Control.HasFocus(60) + Integer.IsGreater(Container(61).NumItems,0)]">$INFO[Container(61).ListItem.Art(siloaired)]$VAR[SiloLength61, · ,]$VAR[SiloEnds61, · Ends ,]$INFO[Container(61).ListItem.Rating(imdb), · [COLOR BFEDEDED]IMDb[/COLOR] [B],[/B]]$INFO[Container(61).ListItem.Rating(themoviedb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$INFO[Container(61).ListItem.Season, · S,]$INFO[Container(61).ListItem.Episode, E,]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.request.tmdb)) + !String.IsEmpty(ListItem.Property(silo.request.seasons))">$INFO[ListItem.Year]$VAR[SiloDetailSeasons]$INFO[ListItem.Property(silo.status), · ,]$INFO[ListItem.Property(silo.rating.tmdb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$VAR[SiloDetailGenres]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.request.tmdb))">$INFO[ListItem.Year]$VAR[SiloLength, · ,]$INFO[ListItem.Property(silo.rating.tmdb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$VAR[SiloDetailGenres]</value>
        <!-- Silo's order: date · runtime · IMDb · TMDB · season and episode (S2 E4, short so Rotten Tomatoes' score fits). -->
        <value condition="String.IsEqual(ListItem.DBType,episode) + !String.IsEmpty(ListItem.Property(silo.air_date))">$INFO[ListItem.Property(silo.air_date)]$VAR[SiloLength, · ,]$VAR[SiloEnds, · Ends ,]$INFO[ListItem.Property(silo.rating.imdb), · [COLOR BFEDEDED]IMDb[/COLOR] [B],[/B]]$INFO[ListItem.Property(silo.rating.tmdb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$INFO[ListItem.Season, · S,]$INFO[ListItem.Episode, E,]</value>
        <value condition="String.IsEqual(ListItem.DBType,movie) + [!String.IsEmpty(ListItem.Property(silo.rating.imdb)) | !String.IsEmpty(ListItem.Property(silo.rating.tmdb))]">$VAR[SiloDetailDate]$VAR[SiloLength, · ,]$VAR[SiloEnds, · Ends ,]$INFO[ListItem.Property(silo.rating.imdb), · [COLOR BFEDEDED]IMDb[/COLOR] [B],[/B]]$INFO[ListItem.Property(silo.rating.tmdb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$VAR[SiloDetailGenres]</value>
        <value condition="String.IsEqual(ListItem.DBType,tvshow) + [!String.IsEmpty(ListItem.Property(silo.rating.imdb)) | !String.IsEmpty(ListItem.Property(silo.rating.tmdb))]">$INFO[ListItem.Year]$VAR[SiloDetailSeasons]$INFO[ListItem.Property(silo.status), · ,]$INFO[ListItem.Property(silo.rating.imdb), · [COLOR BFEDEDED]IMDb[/COLOR] [B],[/B]]$INFO[ListItem.Property(silo.rating.tmdb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]$VAR[SiloDetailGenres]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode) + !String.IsEmpty(ListItem.Property(silo.code))">$INFO[ListItem.Property(silo.code)]$INFO[ListItem.Title, · ,]$INFO[ListItem.Property(silo.aired), · ,]$VAR[SiloLength, · ,]$VAR[SiloEnds, · Ends ,]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.Season,S,]$INFO[ListItem.Episode, E,]$INFO[ListItem.Title, · ,]$INFO[ListItem.Art(siloaired), · ,]$VAR[SiloLength, · ,]$VAR[SiloEnds, · Ends ,]</value>
        <value condition="String.IsEqual(ListItem.DBType,tvshow) + !String.IsEmpty(ListItem.Property(silo.genre))">$INFO[ListItem.Year]$INFO[ListItem.Property(silo.genre), · ,]$INFO[ListItem.Property(silo.rating), · ,]$INFO[ListItem.Property(TotalEpisodes), · , episodes]</value>
        <value condition="!String.IsEqual(ListItem.DBType,tvshow) + !String.IsEmpty(ListItem.Property(silo.genre))">$VAR[SiloDetailDate]$VAR[SiloLength, · ,]$VAR[SiloEnds, · Ends ,]$INFO[ListItem.Property(silo.genre), · ,]$INFO[ListItem.Property(silo.rating), · ,]</value>
        <value condition="String.IsEqual(ListItem.DBType,tvshow)">$INFO[ListItem.Year]$INFO[ListItem.Genre, · ,]$VAR[SiloDetailRating]$VAR[SiloDetailSeasons]$INFO[ListItem.Property(silo.status), · ,]</value>
        <value>$INFO[ListItem.Year]$VAR[SiloLength, · ,]$VAR[SiloEnds, · Ends ,]$INFO[ListItem.Genre, · ,]$VAR[SiloDetailRating]</value>
    </variable>
    <variable name="SiloDetailPlot">
        <value condition="Control.HasFocus(64) | [Control.HasFocus(65) + Integer.IsGreater(Container(64).NumItems,0)]">$INFO[Container(64).ListItem.Title]$INFO[Container(64).ListItem.Plot, · ,]</value>
        <value condition="Control.HasFocus(61) | [Control.HasFocus(60) + Integer.IsGreater(Container(61).NumItems,0)]">$INFO[Container(61).ListItem.Title]$INFO[Container(61).ListItem.Plot, · ,]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode)">$INFO[ListItem.Title]$INFO[ListItem.Plot, · ,]</value>
        <value>$INFO[ListItem.Plot]</value>
    </variable>
    <variable name="SiloDetailTech">
        <!-- A missing or upcoming episode's card: no file, so nothing. -->
        <value condition="[Control.HasFocus(64) + !String.IsEmpty(Container(64).ListItem.Property(silo.gap))] | [Control.HasFocus(61) + !String.IsEmpty(Container(61).ListItem.Property(silo.gap))]"></value>
        <value condition="Control.HasFocus(64) | [Control.HasFocus(65) + Integer.IsGreater(Container(64).NumItems,0)]">$INFO[Container(64).ListItem.VideoResolution,[COLOR 8CEDEDED]VERSION[/COLOR]  ,]$VAR[SiloFocusHdr]       [COLOR 8CEDEDED]AUDIO[/COLOR]  $VAR[SiloFocusAudio]</value>
        <value condition="Control.HasFocus(61) | [Control.HasFocus(60) + Integer.IsGreater(Container(61).NumItems,0)]">$INFO[Container(61).ListItem.VideoResolution,[COLOR 8CEDEDED]VERSION[/COLOR]  ,]$VAR[SiloFocusHdr61]       [COLOR 8CEDEDED]AUDIO[/COLOR]  $VAR[SiloFocusAudio61]</value>
        <value>$VAR[SiloInfoDirector,[COLOR 8CEDEDED]DIRECTOR[/COLOR]  ,       ]$VAR[SiloInfoVersion,[COLOR 8CEDEDED]VERSION[/COLOR]  ,       ]$VAR[SiloInfoAudio,[COLOR 8CEDEDED]AUDIO[/COLOR]  ,       ]$VAR[SiloInfoSubtitles,[COLOR 8CEDEDED]SUBTITLES[/COLOR]  ,]</value>
    </variable>
    <!-- The tech line's Audio and Subtitles: a track chosen with the Audio or
         Subtitles button (KodiConnectForSilo: silo.<kind>.now as just chosen on
         this page, silo.<kind>.choice as kept on Silo), else the file's own. -->
    <variable name="SiloInfoAudio">
        <value condition="String.IsEqual(Window(movieinformation).Property(silo.audio.for),ListItem.Property(silo.content_id)) + !String.IsEmpty(Window(movieinformation).Property(silo.audio.now))">$INFO[Window(movieinformation).Property(silo.audio.now)]</value>
        <value condition="String.IsEqual(Window(movieinformation).Property(silo.audio.for),ListItem.Property(silo.content_id))">$INFO[ListItem.Property(silo.audio)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.audio.choice))">$INFO[ListItem.Property(silo.audio.choice)]</value>
        <value>$INFO[ListItem.Property(silo.audio)]</value>
    </variable>
    <variable name="SiloInfoSubtitles">
        <value condition="String.IsEqual(Window(movieinformation).Property(silo.subtitles.for),ListItem.Property(silo.content_id)) + !String.IsEmpty(Window(movieinformation).Property(silo.subtitles.now))">$INFO[Window(movieinformation).Property(silo.subtitles.now)]</value>
        <value condition="String.IsEqual(Window(movieinformation).Property(silo.subtitles.for),ListItem.Property(silo.content_id))">$INFO[ListItem.Property(silo.subtitles)]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.subtitles.choice))">$INFO[ListItem.Property(silo.subtitles.choice)]</value>
        <value>$INFO[ListItem.Property(silo.subtitles)]</value>
    </variable>
    <!-- The episode row's focused card: its formats, as the tech line names them. -->
    <variable name="SiloFocusHdr">
        <value condition="String.IsEqual(Container(64).ListItem.HdrType,dolbyvision)"> · Dolby Vision</value>
        <value condition="String.IsEqual(Container(64).ListItem.HdrType,hdr10plus)"> · HDR10+</value>
        <value condition="String.IsEqual(Container(64).ListItem.HdrType,hdr10)"> · HDR10</value>
        <value condition="String.IsEqual(Container(64).ListItem.HdrType,hlg)"> · HLG</value>
    </variable>
    <variable name="SiloFocusHdr61">
        <value condition="String.IsEqual(Container(61).ListItem.HdrType,dolbyvision)"> · Dolby Vision</value>
        <value condition="String.IsEqual(Container(61).ListItem.HdrType,hdr10plus)"> · HDR10+</value>
        <value condition="String.IsEqual(Container(61).ListItem.HdrType,hdr10)"> · HDR10</value>
        <value condition="String.IsEqual(Container(61).ListItem.HdrType,hlg)"> · HLG</value>
    </variable>
    <variable name="SiloFocusAudio">
        <value condition="String.IsEqual(Container(64).ListItem.AudioCodec,eac3_ddp_atmos)">EAC3 Atmos$VAR[SiloFocusLayout]</value>
        <value condition="String.IsEqual(Container(64).ListItem.AudioCodec,truehd_atmos)">TrueHD Atmos$VAR[SiloFocusLayout]</value>
        <value condition="String.IsEqual(Container(64).ListItem.AudioCodec,dtshd_ma)">DTS-HD MA$VAR[SiloFocusLayout]</value>
        <value condition="String.IsEqual(Container(64).ListItem.AudioCodec,dca)">DTS$VAR[SiloFocusLayout]</value>
        <value>[UPPERCASE]$INFO[Container(64).ListItem.AudioCodec][/UPPERCASE]$VAR[SiloFocusLayout]</value>
    </variable>
    <variable name="SiloFocusAudio61">
        <value condition="String.IsEqual(Container(61).ListItem.AudioCodec,eac3_ddp_atmos)">EAC3 Atmos$VAR[SiloFocusLayout61]</value>
        <value condition="String.IsEqual(Container(61).ListItem.AudioCodec,truehd_atmos)">TrueHD Atmos$VAR[SiloFocusLayout61]</value>
        <value condition="String.IsEqual(Container(61).ListItem.AudioCodec,dtshd_ma)">DTS-HD MA$VAR[SiloFocusLayout61]</value>
        <value condition="String.IsEqual(Container(61).ListItem.AudioCodec,dca)">DTS$VAR[SiloFocusLayout61]</value>
        <value>[UPPERCASE]$INFO[Container(61).ListItem.AudioCodec][/UPPERCASE]$VAR[SiloFocusLayout61]</value>
    </variable>
    <variable name="SiloFocusLayout">
        <value condition="Integer.IsEqual(Container(64).ListItem.AudioChannels,2)"> · 2.0</value>
        <value condition="Integer.IsEqual(Container(64).ListItem.AudioChannels,6)"> · 5.1</value>
        <value condition="Integer.IsEqual(Container(64).ListItem.AudioChannels,8)"> · 7.1</value>
        <value>$INFO[Container(64).ListItem.AudioChannels, · , ch]</value>
    </variable>
    <variable name="SiloFocusLayout61">
        <value condition="Integer.IsEqual(Container(61).ListItem.AudioChannels,2)"> · 2.0</value>
        <value condition="Integer.IsEqual(Container(61).ListItem.AudioChannels,6)"> · 5.1</value>
        <value condition="Integer.IsEqual(Container(61).ListItem.AudioChannels,8)"> · 7.1</value>
        <value>$INFO[Container(61).ListItem.AudioChannels, · , ch]</value>
    </variable>
    <!-- A film's or show's tagline, over its plot. The rails' and pills' episode has the plot's place whole. -->
    <variable name="SiloDetailTagline">
        <value condition="!String.IsEmpty(ListItem.Tagline)">$INFO[ListItem.Tagline]</value>
        <value>$INFO[ListItem.Art(silotagline)]</value>
    </variable>
    <!-- Its director moves beside the formats, first (a long line cuts the subtitles' end): the tagline takes the
         credit's line. -->
    <variable name="SiloInfoDirector">
        <value condition="%(tagline)s">$INFO[ListItem.Director]</value>
    </variable>
    <variable name="SiloDetailCredit">
        <value condition="%(has_tagline)s"></value>
        <value condition="!String.IsEqual(ListItem.DBType,movie) + !String.IsEmpty(ListItem.Property(silo.cast))">Starring $INFO[ListItem.Property(silo.cast)]</value>
        <value condition="!String.IsEmpty(ListItem.Director)">Directed by $INFO[ListItem.Director]</value>
        <value condition="!String.IsEmpty(ListItem.Property(silo.cast))">Starring $INFO[ListItem.Property(silo.cast)]</value>
        <value>$INFO[ListItem.Studio]</value>
    </variable>
    <variable name="SiloDetailPlayLabel">
        <value condition="String.IsEqual(ListItem.DBType,tvshow) | String.IsEqual(ListItem.DBType,season)">$LOCALIZE[1024]</value>
        <!-- The time left takes the pill's end: "Resume S2 E10" would run under it. -->
        <value condition="ListItem.IsResumable + !String.IsEmpty(ListItem.Property(silo.left_short))">Resume</value>
        <value condition="String.IsEqual(ListItem.DBType,episode) + ListItem.IsResumable">Resume S$INFO[ListItem.Season] E$INFO[ListItem.Episode]</value>
        <value condition="String.IsEqual(ListItem.DBType,episode)">Play S$INFO[ListItem.Season] E$INFO[ListItem.Episode]</value>
        <value condition="ListItem.IsResumable">Resume</value>
        <value>$LOCALIZE[208]</value>
    </variable>
    <variable name="SiloDetailResolutionSuffix">
        <value condition="String.IsEqual(ListItem.VideoResolution,4K)"></value>
        <value>P</value>
    </variable>
    <!-- On the watchlist: a toggle on this page (KodiConnectForSilo sets
         Window(movieinformation) silo.watchlist.for/.now), else as it opened. -->
    <expression name="SiloOnWatchlist">[String.IsEqual(Window(movieinformation).Property(silo.watchlist.for),ListItem.Property(silo.content_id)) + String.IsEqual(Window(movieinformation).Property(silo.watchlist.now),true)] | [!String.IsEqual(Window(movieinformation).Property(silo.watchlist.for),ListItem.Property(silo.content_id)) + String.IsEqual(ListItem.Property(silo.watchlist),true)]</expression>
    <variable name="SiloWatchlistIcon">
        <value condition="$EXP[SiloOnWatchlist]">silo/menu_watchlist.png</value>
        <value>silo/menu_watchlist_add.png</value>
    </variable>
    <!-- The profile's stars for the title: as just rated on this page
         (Window(movieinformation) silo.myrating.for/.now), else as it opened. -->
    <variable name="SiloMyRating">
        <value condition="String.IsEqual(Window(movieinformation).Property(silo.myrating.for),ListItem.Property(silo.content_id))">$INFO[Window(movieinformation).Property(silo.myrating.now)]</value>
        <value>$INFO[ListItem.Property(silo.myrating)]</value>
    </variable>
    <variable name="SiloRateIcon">
        <value condition="[String.IsEqual(Window(movieinformation).Property(silo.myrating.for),ListItem.Property(silo.content_id)) + Integer.IsGreater(Window(movieinformation).Property(silo.myrating.now),0)] | [!String.IsEqual(Window(movieinformation).Property(silo.myrating.for),ListItem.Property(silo.content_id)) + Integer.IsGreater(ListItem.Property(silo.myrating),0)]">silo/menu_rated.png</value>
        <value>silo/menu_rate.png</value>
    </variable>
    <!-- Dolby Vision with its profile (KodiConnectForSilo 0.21.3+), when the skin
         setting SkylineHideDVProfile is off (the default): silo.dv from the add-on's own lists, the
         silodv extra from Kodi's library ("DOLBY VISION 7"). -->
    <variable name="SiloDetailHdr">
        <value condition="String.IsEqual(ListItem.HdrType,dolbyvision) + !Skin.HasSetting(SkylineHideDVProfile) + !String.IsEmpty(ListItem.Property(silo.dv))">DOLBY VISION $INFO[ListItem.Property(silo.dv)]</value>
        <value condition="String.IsEqual(ListItem.HdrType,dolbyvision) + !Skin.HasSetting(SkylineHideDVProfile) + !String.IsEmpty(ListItem.Art(silodv))">DOLBY VISION $INFO[ListItem.Art(silodv)]</value>
        <value condition="String.IsEqual(ListItem.HdrType,dolbyvision)">DOLBY VISION</value>
        <value condition="String.IsEqual(ListItem.HdrType,hdr10plus)">HDR10+</value>
        <value condition="String.IsEqual(ListItem.HdrType,hdr10)">HDR10</value>
        <value condition="String.IsEqual(ListItem.HdrType,hlg)">HLG</value>
        <value>$INFO[ListItem.HdrType]</value>
    </variable>
    <!-- Kodi's stream details as Silo's badge: "DTS 5.1", not "dts 6". -->
    <variable name="SiloDetailAudio">
        <value>$VAR[SiloDetailAudioCodec]$VAR[SiloDetailAudioLayout]</value>
    </variable>
    <variable name="SiloDetailAudioCodec">
        <value condition="String.IsEqual(ListItem.AudioCodec,eac3_ddp_atmos) | String.IsEqual(ListItem.AudioCodec,truehd_atmos)">ATMOS</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,eac3)">DD+</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,ac3)">DD</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,truehd)">TRUEHD</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,dtshd_ma)">DTS-HD MA</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,dtshd_hra)">DTS-HD</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,dca)">DTS</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,dts)">DTS</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,aac)">AAC</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,flac)">FLAC</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,opus)">OPUS</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,mp3)">MP3</value>
        <value condition="String.IsEqual(ListItem.AudioCodec,pcm)">PCM</value>
        <value>$INFO[ListItem.AudioCodec]</value>
    </variable>
    <variable name="SiloDetailAudioLayout">
        <value condition="Integer.IsEqual(ListItem.AudioChannels,1)"> 1.0</value>
        <value condition="Integer.IsEqual(ListItem.AudioChannels,2)"> 2.0</value>
        <value condition="Integer.IsEqual(ListItem.AudioChannels,6)"> 5.1</value>
        <value condition="Integer.IsEqual(ListItem.AudioChannels,8)"> 7.1</value>
        <value>$INFO[ListItem.AudioChannels, ,]</value>
    </variable>
    <!-- The rating named by its source, as Silo shows it (KodiConnectForSilo stores
         IMDb's, else TMDB's): a source hidden in Skin settings isn't shown, and
         Kodi's unnamed rating only for a title with neither (an add-on's). -->
    <variable name="SiloDetailRating">
        <value condition="!String.IsEmpty(ListItem.Rating(imdb)) + !Skin.HasSetting(SkylineHideImdb)">$INFO[ListItem.Rating(imdb), · [COLOR BFEDEDED]IMDb[/COLOR] [B],[/B]]</value>
        <value condition="!String.IsEmpty(ListItem.Rating(themoviedb)) + !Skin.HasSetting(SkylineHideTmdb)">$INFO[ListItem.Rating(themoviedb), · [COLOR BFEDEDED]TMDB[/COLOR] [B],[/B]]</value>
        <value condition="String.IsEmpty(ListItem.Rating(imdb)) + String.IsEmpty(ListItem.Rating(themoviedb))">$INFO[ListItem.Rating, · ★ ,]</value>
    </variable>
    <variable name="SiloDetailSeasons">
        <value condition="Integer.IsEqual(ListItem.Property(TotalSeasons),1)"> · 1 Season</value>
        <value condition="Integer.IsGreater(ListItem.Property(TotalSeasons),1)">$INFO[ListItem.Property(TotalSeasons), · , Seasons]</value>
        <!-- Kodi gives this page no TotalSeasons: count its season pills. -->
        <value condition="String.IsEqual(ListItem.DBType,tvshow) + Integer.IsEqual(Container(60).NumItems,1)"> · 1 Season</value>
        <value condition="String.IsEqual(ListItem.DBType,tvshow) + Integer.IsGreater(Container(60).NumItems,1)">$INFO[Container(60).NumItems, · , Seasons]</value>
    </variable>
    <!-- The Watched button: its icon and name (a show's marks every episode). -->
    <variable name="SiloWatchedIcon">
        <value condition="''' + WATCHED + '''">silo/watched_on.png</value>
        <value>silo/watched.png</value>
    </variable>
    <!-- Silo's first two genres ("Drama, Crime"), from KodiConnectForSilo. -->
    <variable name="SiloDetailGenres">
        <value condition="!String.IsEmpty(ListItem.Property(silo.genres))">$INFO[ListItem.Property(silo.genres), · ,]</value>
        <value>$INFO[ListItem.Property(silo.genre), · ,]</value>
    </variable>
    <!-- An info page's episode card: a folded run of missing ones has its own (S1 E5–E12). -->
    <variable name="SiloEpisodeCardCode">
        <value condition="!String.IsEmpty(ListItem.Property(silo.gap.code))">$INFO[ListItem.Property(silo.gap.code)]</value>
        <value>S$INFO[ListItem.Season] E$INFO[ListItem.Episode]</value>
    </variable>
    <variable name="SiloDetailNextLabel">
%(first_labels)s        <value condition="Integer.IsGreater(Container(62).NumItems,0) + Integer.IsGreater(Container(62).ListItem.PercentPlayed,0)">Resume S$INFO[Container(62).ListItem.Season] E$INFO[Container(62).ListItem.Episode]</value>
        <value condition="Integer.IsGreater(Container(62).NumItems,0)">Play S$INFO[Container(62).ListItem.Season] E$INFO[Container(62).ListItem.Episode]</value>
        <value condition="Container(62).IsUpdating">$LOCALIZE[208]</value>
        <value>$LOCALIZE[1024]</value>
    </variable>
    <variable name="SiloEpisodeSeason">
        <value condition="Integer.IsEqual(ListItem.Season,0)">Specials</value>
        <value>Season $INFO[ListItem.Season]</value>
    </variable>
    <!-- A season pill: its number, as Netflix's and Apple TV's, not the name
         TVDB may give it (Strike's are its books', The Cuckoo's Calling...). -->
    <variable name="SiloSeasonLabel">
        <value condition="String.StartsWith(ListItem.Label,*)">All episodes</value>
        <value condition="Integer.IsEqual(ListItem.Season,0)">Specials</value>
        <value condition="Integer.IsGreater(ListItem.Season,0)">Season $INFO[ListItem.Season]</value>
        <value>$INFO[ListItem.Label]</value>
    </variable>
    <!-- end Silo Skyline detail -->
'''


FACTS_DOT = '  [COLOR 80EDEDED]·[/COLOR]  '


def rating_mark(source):
    # The score's info label alone: no brackets, so it can't reach back into the labels before it.
    return re.compile(r'\$INFO\[([^,\[\]$]+), · \[COLOR BFEDEDED\]%s\[/COLOR\] \[B\],\[/B\]\]' % source)


IMDB_MARK, TMDB_MARK = rating_mark('IMDb'), rating_mark('TMDB')
# The rails and pills show their episode's facts: no Rotten Tomatoes there.
ON_RAILS = 'Control.HasFocus(60) | Control.HasFocus(61) | Control.HasFocus(64) | Control.HasFocus(65)'


# The tagline shows: the title has one, and the page isn't on the rails or pills, which show their episode's facts.
HAS_TAGLINE = '!String.IsEqual(ListItem.DBType,episode) + ![%s] + %s' % (ON_RAILS, has_tagline('ListItem'))


def lengths():
    """How long the page's title and its rails' focused episodes run, and when each would end if played now (Kodi's own:
    from where it was left). A missing or upcoming episode has no file to play."""
    out = ''
    for suffix, item in (('', 'ListItem'), ('61', 'Container(61).ListItem'), ('64', 'Container(64).ListItem')):
        out += length_variable('SiloLength' + suffix, item)
        out += ('    <variable name="SiloEnds%s">\n        <value condition="!String.IsEmpty(%s.Duration) + '
                'String.IsEmpty(%s.Property(silo.gap))">$INFO[%s.EndTimeResume]</value>\n    </variable>\n'
                % (suffix, item, item, item))
    return out


def rt_marks():
    """Rotten Tomatoes' critics' mark after TMDB's: the Fresh tomato (60%
    and up) or Rotten splat, then the percentage. KodiConnectForSilo's property
    (an episode shows its series'), else its art extra (a title Kodi opened
    itself): one of them, as a title can have both."""
    out = ''
    for key, art, fresh, rotten in (('rtcritic', 'silortcritic', 'silo/rt_fresh.png', 'silo/rt_rotten.png'),):
        sources = ('ListItem.Property(silo.rating.%s)' % key, 'ListItem.Art(%s)' % art)
        shown = '![%s] + [%s] + %s' % (ON_RAILS, ' | '.join('!String.IsEmpty(%s)' % v for v in sources),
                                       RATING_SHOWN['rottentomatoes'])
        high = ' | '.join('Integer.IsGreaterOrEqual(%s,60)' % v for v in sources)
        out += """
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label>%(dot)s</label>
                    <visible>%(shown)s</visible>
                </control>
                <control type="image">
                    <top>4</top><width>32</width><height>32</height>
                    <texture>%(fresh)s</texture>
                    <visible>%(shown)s + [%(high)s]</visible>
                </control>
                <control type="image">
                    <top>4</top><width>32</width><height>32</height>
                    <texture>%(rotten)s</texture>
                    <visible>%(shown)s + ![%(high)s]</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label> [B]$INFO[%(own)s]%%[/B]</label>
                    <visible>%(shown)s + !String.IsEmpty(%(own)s)</visible>
                </control>
                <control type="label">
                    <width>auto</width><height>40</height>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%(text)s</textcolor>
                    <label> [B]$INFO[%(extra)s]%%[/B]</label>
                    <visible>%(shown)s + String.IsEmpty(%(own)s)</visible>
                </control>""" % {'text': TEXT, 'dot': FACTS_DOT, 'shown': shown, 'high': high, 'fresh': fresh,
                                 'rotten': rotten, 'own': sources[0], 'extra': sources[1]}
    return out


def split_ratings(variables):
    """The facts line around the rating sources' marks (images): SiloDetailFacts
    up to IMDb's, SiloDetailFactsImdb from its score up to TMDB's,
    SiloDetailFactsTmdb from that score on; and when each mark shows (the
    value Kodi picks has that score, and its source isn't turned off in the
    skin settings: then its score goes too, the rest of the line stays)."""
    block = re.search(r'    <variable name="SiloDetailFacts">\n(.*?)    </variable>\n', variables, re.S)
    parts = ([], [], [], [])
    shown = {'imdb': [], 'tmdb': []}
    earlier = []
    for condition, value in re.findall(r'        <value(?: condition="([^"]*)")?>(.*)</value>\n', block.group(1)):
        attribute = ' condition="%s"' % condition if condition else ''
        imdb, tmdb = IMDB_MARK.search(value), TMDB_MARK.search(value)
        pieces = ['', '', '', '']
        hidden = {}  # a part's value while its source is turned off
        rest = value
        if tmdb:
            pieces[2] = '$INFO[%s,  [B],[/B]]' % tmdb.group(1)
            hidden[2] = ('SkylineHideTmdb', '')
            pieces[3] = rest[tmdb.end():]
            rest = rest[:tmdb.start()]
        if imdb:
            pieces[1] = '$INFO[%s,  [B],[/B]]%s' % (imdb.group(1), rest[imdb.end():])
            hidden[1] = ('SkylineHideImdb', rest[imdb.end():])
            rest = rest[:imdb.start()]
        pieces[0] = rest
        for index, (part, piece) in enumerate(zip(parts, pieces)):
            if index in hidden:
                setting, without = hidden[index]
                off = ((condition + ' + ') if condition else '') + 'Skin.HasSetting(%s)' % setting
                part.append('        <value condition="%s">%s</value>\n' % (off, without))
            part.append('        <value%s>%s</value>\n' % (attribute, piece))
        for key, mark in (('imdb', imdb), ('tmdb', tmdb)):
            if mark:
                terms = (['[%s]' % condition] if condition else []) + ['![%s]' % c for c in earlier] + \
                    ['!String.IsEmpty(%s)' % mark.group(1)]
                shown[key].append('[%s]' % ' + '.join(terms))
        if condition:
            earlier.append(condition)
    replaced = ''.join('    <variable name="%s">\n%s    </variable>\n' % (name, ''.join(part)) for name, part in
                       zip(('SiloDetailFacts', 'SiloDetailFactsImdb', 'SiloDetailFactsTmdb', 'SiloDetailFactsAfter'),
                           parts))
    variables = variables.replace(block.group(0), replaced)
    # Silo's facts separator: a dim dot in wide gaps (measured on its Apple TV app).
    for name in ('SiloDetailFacts', 'SiloDetailFactsImdb', 'SiloDetailFactsTmdb', 'SiloDetailFactsAfter', 'SiloDetailSeasons',
                 'SiloDetailGenres', 'SiloDetailRating'):
        found = re.search(r'    <variable name="%s">\n.*?    </variable>\n' % name, variables, re.S).group(0)
        variables = variables.replace(found, found.replace(' · ', FACTS_DOT))
    return (variables,
            '[%s] + %s' % (' | '.join(shown['imdb']) or 'false', RATING_SHOWN['imdb']),
            '[%s] + %s' % (' | '.join(shown['tmdb']) or 'false', RATING_SHOWN['themoviedb']))


# The badges and the Version line from KodiConnectForSilo's properties, with
# Dolby Vision's profile (silo.dv) when the skin setting says (skyline_common.dv_values).
VARIABLES = VARIABLES.replace('    <variable name="SiloDetailHdr">', property_badge_variables(
    'SiloInfoBadge', 'ListItem.Property(silo.badge%d)', 'ListItem.Property(silo.dv)') + dv_variable('SiloInfoVersion', [
        ('%s + String.Contains(ListItem.Property(silo.version),Dolby Vision) + !String.IsEmpty(ListItem.Property(silo.dv))'
         % DV_PROFILE, '$INFO[ListItem.Property(silo.version)] $INFO[ListItem.Property(silo.dv)]'),
        (None, '$INFO[ListItem.Property(silo.version)]')]) + '    <variable name="SiloDetailHdr">', 1)


def add_variables():
    end = '    <!-- end Silo Skyline detail -->'
    assert VARIABLES.count(end) == 1
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), '<!-- Silo Skyline detail (tools/build_info.py) -->', '<!-- end Silo Skyline detail -->',
                  split_ratings(VARIABLES.replace('%(first_labels)s', first_labels())
                                .replace('%(lengths)s', lengths()).replace('%(has_tagline)s', HAS_TAGLINE)
                                .replace('%(tagline)s', has_tagline('ListItem')).replace(end, folder_variables() + end))[0], '</includes>')


JUMP = 'Window(movieinformation).Property(silo.jump)'          # the season pills are on the page's season
JUMP_ROW = 'Window(movieinformation).Property(silo.jump_row)'  # its episode row is on the page's episode
SEASON_FOLDER = 'Window(movieinformation).Property(silo.season_folder)'  # an episode's page: its season
PAGE_SHOW = 'Window(movieinformation).Property(silo.page_show)'
# A show's page with a season chosen other than its next episode's (or with
# no next episode): Play plays that season's first episode.
OTHER_SEASON = ('[Integer.IsGreater(Container(61).NumItems,0) + '
                '!String.IsEqual(Container(61).ListItemAbsolute(0).Season,Container(62).ListItem.Season)]')
NEXT = 'Container(62).ListItem'
# A season's row may start with missing episodes' cards (KodiConnectForSilo's
# gaps; more than three in a row are one card): its first episode you have is
# among its first few cards.
FIRST_CARDS = 6


def first_is(k):
    """Card k of a season's row is the first one you have."""
    gap = '!String.IsEmpty(Container(61).ListItemAbsolute(%d).Property(silo.gap))'
    return ' + '.join(['String.IsEmpty(Container(61).ListItemAbsolute(%d).Property(silo.gap))' % k]
                      + [gap % j for j in range(k)])


def play_first():
    return ''.join('\n                    <onclick condition="%s + %s">PlayMedia($ESCINFO[Container(61).ListItemAbsolute(%d).FileNameAndPath],noresume)</onclick>'
                   % (OTHER_SEASON, first_is(k), k) for k in range(FIRST_CARDS))


def first_labels():
    return ''.join('        <value condition="%s + %s">Play S$INFO[Container(61).ListItemAbsolute(%d).Season] E$INFO[Container(61).ListItemAbsolute(%d).Episode]</value>\n'
                   % (OTHER_SEASON, first_is(k), k, k) for k in range(FIRST_CARDS))
MAX_SEASONS, MAX_EPISODES = 40, 60


SHOW_FOLDER, EPISODE_FOLDER = 6210, 6211  # the labels holding the season each row lists
SHOW_ROW, EPISODE_ROW = 6212, 6213  # the labels holding its path
ROW_MOVES = {64: 6217, 61: 6218}  # each episode row, and the control asking the add-on to move it
GAPS_PATH, GAPS_LIST = 6214, 6215  # the list asking for its missing and upcoming episodes, and its path
# A page's season pills and the season it opens on: a show's next episode's, an episode's own.
PAGE_SEASON = {60: NEXT + '.Season', 65: 'Window(movieinformation).Property(silo.episode_season)'}


def unplaced(pills):
    """The pills aren't on the page's season yet (jump_timers). A show with
    every episode watched has no next one: it opens on its first season."""
    return 'String.IsEmpty(%s)' % JUMP + (' + Integer.IsGreater(Container(62).NumItems,0)' if pills == 60 else '')


def holds(container):
    """A list has loaded, and for this page's show rather than the last page's."""
    return ('Integer.IsGreater(Container(%d).NumItems,0) + !Container(%d).IsUpdating + '
            'String.IsEqual(Container(%d).ListItem.TVShowTitle,%s)' % (container, container, container, PAGE_SHOW))


def to_row(row):
    """An episode row still to be put on the page's episode (jump_timers)."""
    page, season = (300, PAGE_SEASON[60]) if row == 61 else (308, PAGE_SEASON[65])
    return ('Control.HasFocus(%d) + String.IsEmpty(%s) + %s%s + String.IsEqual(Container(%d).ListItemAbsolute(0).Season,%s)'
            % (page, JUMP_ROW, holds(62) + ' + ' if row == 61 else '', holds(row), row, season))


def moving(row):
    """The same, while that episode isn't among the three cards shown whole:
    the row isn't drawn then, to come in at the right place."""
    its = NEXT + '.DBID' if row == 61 else 'Window(movieinformation).Property(silo.episode_id)'
    return to_row(row) + ''.join(' + !String.IsEqual(Container(%d).ListItemPosition(%d).DBID,%s)' % (row, k, its) for k in range(3))


def row_places():
    """A page's episode row put on its episode as the page opens, by its number,
    from where the last page left the row: back to the first card and on from
    there, never round the end, which slides the row along a card. Kodi reads
    every onload's condition before it runs any."""
    lines = []
    for row, number in ((64, 'ListItem.Episode'), (61, 'ListItem.Property(silo.next_episode)')):
        at = 'Container(%d).CurrentItem' % row
        move = '    <onload condition="String.IsEqual(%s,%%d) + !String.IsEqual(%s,%s)">Control.Move(%d,%%d)</onload>'
        lines += [move % (at, at, number, row) % (k, 1 - k) for k in range(2, MAX_EPISODES + 1)]
        lines += [move % (number, at, number, row) % (k, k - 1) for k in range(2, MAX_EPISODES + 1)]
    return '\n'.join(lines)


def folder_variables():
    """The season an episode row lists, as Kodi names its folder: the page's
    own from the start, without waiting for the season pills to load and be
    put on it (the row listed the first season, then the one wanted), and
    once they are, the pill chosen."""
    show_id = '$INFO[Window(movieinformation).Property(silo.page_dbid)]'
    chosen = '$INFO[Container(%d).ListItem.FolderPath]'
    return '''    <variable name="SiloShowFolder">
        <value condition="!%(show)s"></value>
        <value condition="Integer.IsEqual(Container(60).NumItems,1) + %(seasons)s">%(pill)s</value>
        <value condition="String.IsEmpty(%(jump)s) + !String.IsEmpty(%(own)s)">$INFO[%(own)s]</value>
        <value condition="%(early)s + %(next)s">videodb://tvshows/titles/%(id)s/$INFO[%(season)s]/?tvshowid=%(id)s</value>
        <value condition="[!String.IsEmpty(%(jump)s) | [!Integer.IsGreater(Container(62).NumItems,0) + !Container(62).IsUpdating]] + String.IsEqual(Container(60).ListItem.TVShowTitle,%(page_show)s)">%(pill)s</value>
    </variable>
    <variable name="SiloEpisodeFolder">
        <value condition="!%(episode)s"></value>
        <value condition="String.IsEmpty(%(jump)s)">$INFO[%(own)s]</value>
        <value>%(episode_pill)s</value>
    </variable>
%(rows)s''' % {'rows': ''.join('''    <variable name="%s">
        <value condition="!%s + !String.IsEmpty(%s)">$INFO[%s]</value>
        <value condition="!String.IsEmpty(Window(home).Property(silokodi.gaps_in)) + String.IsEqual(Window(home).Property(silokodi.gaps_in),Control.GetLabel(%d))">%s$INFO[Control.GetLabel(%d)]</value>
        <value condition="!String.IsEmpty(Control.GetLabel(%d))">$INFO[Control.GetLabel(%d)]</value>
        <value>%s</value>
    </variable>
''' % (name, PAGE_IS % kind, LAST_ROW % kind, LAST_ROW % kind, folder, SEASON_ROW, folder, folder, folder, NOTHING)
               for name, kind, folder in (('SiloShowRow', 'tvshow', SHOW_FOLDER), ('SiloEpisodeRow', 'episode', EPISODE_FOLDER)))
       + '''    <variable name="SiloSeasonGaps">
%s        <value>%s</value>
    </variable>
''' % (''.join('''        <value condition="%s + %s + !String.IsEqual(Window(home).Property(silokodi.gaps_in),Control.GetLabel(%d))">%s$INFO[Control.GetLabel(%d)]</value>
''' % (PAGE_IS % kind, holds(row), folder, SEASON_GAPS, folder) for kind, row, folder in (('tvshow', 61, SHOW_FOLDER), ('episode', 64, EPISODE_FOLDER))), NOTHING),
       'show': PAGE_IS % 'tvshow', 'episode': PAGE_IS % 'episode', 'early': unplaced(60), 'next': holds(62), 'seasons': holds(60), 'id': show_id,
       'season': PAGE_SEASON[60], 'jump': JUMP, 'page_show': PAGE_SHOW, 'pill': chosen % 60, 'episode_pill': chosen % 65, 'own': SEASON_FOLDER}


def row_moves():
    return ''.join('''
        <control type="label" id="%d">
            <left>-3000</left><top>0</top><width>10</width><height>10</height>
            <visible>%s</visible>
            <label></label>
        </control>''' % (control, moving(row)) for row, control in ROW_MOVES.items())


PAGE_IS = 'String.IsEqual(Window(movieinformation).Property(silo.page_type),%s)'
# What each kind of page's row listed as its last page closed: it keeps that while another kind shows.
LAST_ROW = 'Window(movieinformation).Property(silo.row.%s)'


def jump_timers():
    """Skin timers that open a show's page on its next episode, as Silo does,
    and an episode's page on that episode: the season pills, once loaded, are
    put on its season (by its number, so an "All seasons" or Specials pill
    doesn't throw it off), and the episode row, which lists that season from
    the start (folder_variables), on the episode by its number. Focus goes
    back to Play/Resume each time, and each runs once per opening (silo.jump,
    silo.jump_row), never while you are moving around the page. Kodi looks at
    timers about twice a second: what the page shows first doesn't wait for one."""
    active = 'Window.IsActive(movieinformation)'

    def timer(name, start, actions):
        return ('    <timer>\n        <name>%s</name>\n'
                '        <description>Open a title\'s page on its episode (tools/build_info.py)</description>\n'
                '        <start reset="true">%s</start>\n'
                '        <stop>Integer.IsGreaterOrEqual(Skin.TimerElapsedSecs(%s),0)</stop>\n%s    </timer>\n'
                % (name, start, name, ''.join('        <onstart condition="Window.IsActive(movieinformation)%s">%s</onstart>\n'
                                              % (' + ' + c if c else '', action) for c, action in actions)))

    def season(name, pills, button, also):
        # And without giving focus back, when Down was pressed before it ran.
        return ''.join(timer(
            name + suffix, '%s + Control.HasFocus(%d) + String.IsEmpty(%s) + %s + %s' % (active, focused, JUMP, holds(pills), also),
            [('String.IsEqual(Container(%d).ListItemAbsolute(%d).Season,%s)' % (pills, k, PAGE_SEASON[pills]),
              'SetFocus(%d,%d,absolute)' % (pills, k)) for k in range(MAX_SEASONS)]
            + [('', 'SetProperty(silo.jump,done,movieinformation)'), ('', 'SetFocus(%d)' % focused)])
            for suffix, focused in (('', button), ('_pills', pills)))

    def episode(name, row, button, number):
        return timer(name, '%s + %s' % (active, to_row(row)),
                     [('String.IsEqual(Container(%d).ListItemAbsolute(%d).Episode,%s)' % (row, k, number),
                       'SetFocus(%d,%d,absolute)' % (row, k)) for k in range(MAX_EPISODES)]
                     + [('', 'SetProperty(silo.jump_row,done,movieinformation)'), ('', 'SetFocus(%d)' % button)])
    return (TIMER_START + season('silo_next_season', 60, 300, holds(62)) + episode('silo_next_episode', 61, 300, NEXT + '.Episode')
            + season('silo_this_season', 65, 308, 'Integer.IsGreater(Container(65).NumItems,1)')
            + episode('silo_this_episode', 64, 308, 'Window(movieinformation).Property(silo.episode_number)') + TIMER_END)


TIMER_START, TIMER_END = '    <!-- Silo Skyline detail (tools/build_info.py) -->\n', '    <!-- end Silo Skyline detail -->\n'


def add_timers():
    write_section(os.path.join(ROOT, 'xml', 'Timers.xml'), TIMER_START, TIMER_END, jump_timers(), '</timers>')


# The action row's buttons in order, with the control whose visibility counts
# (round buttons and Play sit in groups, which Kodi's grouplist can't move
# between, so each button names its neighbours): a show's Play, Request, Play,
# a box set's Play, then every round button (round_button's group: id + 1000).
ACTIONS = [(300, 1300), (301, 301), (308, 1008), (318, 1018)] + [(button, button + 1000) for button, _ in ROUND_BUTTONS]


def row_buttons(xml):
    """The action row's buttons (grouplist 5000), in order."""
    row = next(control for control in ElementTree.fromstring(xml.encode('utf-8')).iter('control')
               if control.get('id') == '5000')
    return [int(control.get('id')) for control in row.iter('control') if control.get('type') == 'button']


def with_action_moves(xml):
    # A button left out of ACTIONS gets no Left or Right, and the remote can't reach it.
    assert row_buttons(xml) == [button for button, _ in ACTIONS], 'ACTIONS must list the action row\'s buttons in order'
    # Down (and Up) as the action row's own: Kodi moves from the focused
    # button, and a button inside a group has none of its own.
    row = re.search(r'<control type="grouplist" id="5000">(.*?)<control type="button"', xml, re.S).group(1)
    vertical = ''.join('\n                    ' + move for move in re.findall(r'<(?:ondown|onup)[^>]*>[^<]*</(?:ondown|onup)>', row))
    for index, (control_id, _) in enumerate(ACTIONS):
        moves = vertical
        for action, others in (('onright', ACTIONS[index + 1:]), ('onleft', ACTIONS[:index][::-1])):
            skipped = []
            for target, shown in others:
                condition = ' + '.join(['Control.IsVisible(%d)' % shown] +
                                       ['!Control.IsVisible(%d)' % k for k in skipped])
                moves += '\n                    <%s condition="%s">SetFocus(%d)</%s>' % (action, condition, target, action)
                skipped.append(shown)
        opening = '<control type="button" id="%d">' % control_id
        assert xml.count(opening) == 1, control_id
        xml = xml.replace(opening, opening + moves)
    return xml


INFO_BACK = 1194
TRAIL_PAGE = ('[!String.IsEmpty(Window(Home).Property(silokodi.trail_token)) + '
              'String.IsEqual(Window(Home).Property(silokodi.trail_token),Window(movieinformation).Property(silo.page_token))]')
INFO_BACK_WINDOW = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_info.py: edit that, not this. -->
<!-- Back on an info page (KodiConnectForSilo's zz_skyline_infoback.xml keymap): on a
     page reached from another (More Like This, a box set's films, an episode's Show,
     a person's titles), this page closes and KodiConnectForSilo opens that one again,
     with the card picked there focused (its infotrail.py); on any other page, Kodi's
     own Back. Decided here, in the skin, so a plain Back waits for no Python. -->
<window type="dialog" id="%(id)d">
    <onload>Dialog.Close(%(id)d,true)</onload>
    <onload condition="!%(trail)s">Action(Back)</onload>
    <onload condition="%(trail)s">Dialog.Close(movieinformation)</onload>
    <onload condition="%(trail)s">RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=infoback)</onload>
    <controls />
</window>
''' % {'id': INFO_BACK, 'trail': TRAIL_PAGE}


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'DialogVideoInfo.xml'), 'w', encoding='utf-8') as handle:
        handle.write(with_action_moves(build()))
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloInfoBack.xml' % INFO_BACK), 'w', encoding='utf-8') as handle:
        handle.write(INFO_BACK_WINDOW)
    add_variables()
    add_timers()
    print('Wrote xml/DialogVideoInfo.xml, its variables in xml/Variables.xml and its timers in xml/Timers.xml')
