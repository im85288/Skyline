#!/usr/bin/env python3
"""Skyline's Showcase player style, the default, with Silo's as the other
choice (skin settings, Player, Player style):

    python3 tools/build_showcase.py

Silo's player chrome (DialogSeekBar.xml, hand-written) shows an eyebrow and
the title over the bar. Showcase puts the title's logo there with the episode
line and the hero's badges (age, resolution, HDR, audio: what's playing, as
Netflix's and Apple's players lead with; the ratings wait for the pause
screen), marks the bar's chapters with the current one's name under it and adds
a clock; after ten seconds paused with no key pressed, the OSD closes and a
pause screen ("You're watching") shows
the logo, episode, facts, plot and still over the dimmed picture, as
Netflix's and Apple's TV app do. It is in DialogSeekBar.xml too, which Kodi
opens while paused: in VideoFullScreen.xml its pictures loaded as a 4K film
started, and the SHIELD (2 GB) killed Kodi for memory.

Only the art Silo gives is used: clearlogo, fanart and an episode's still; the title's text stands in for a missing logo.

Each part goes between its own markers, so running this again replaces it.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import outlined_badge, HERO_META, property_badge_variables, RATING_SHOWN, ROOT, TEXT, TEXT_DIM, drop_section, put_section  # noqa: E402

# Showcase is the default: the setting (off until chosen) picks Silo's player.
SETTING = 'SkylineSiloOSD'
ON = '!Skin.HasSetting(%s)' % SETTING
# The pause screen, as Netflix's: Showcase, a video paused with no key pressed
# for ten seconds (the OSD closes then, silo_pause_screen); any key hides it.
PAUSE_IDLE = 10
# Back clears the paused picture of a video with no pause screen (PAUSE_DETAILS):
# the property stays until it plays again (timer silo_pause_unclear).
CLEARED = '!String.IsEmpty(Window(Home).Property(silo.pause.clear))'
PAUSE_SCREEN = ('%s + $EXP[SiloVideoPlayer] + Player.Paused + !Window.IsActive(videoosd) + [System.IdleTime(%d) | %s]'
                % (ON, PAUSE_IDLE, CLEARED))
# Back on the pause screen only dismisses it, as Netflix's: KodiConnectForSilo's
# player keymap sends Back in the video window to this dialog, which lets Kodi
# have it (leave the video) unless the pause screen was showing.
PAUSE_BACK = 1188
# A YouTube video playing (the YouTube add-on names its video in a Home property
# while it plays).
YOUTUBE_PLAYING = ('[String.StartsWith(Player.FilenameAndPath,plugin://plugin.video.youtube) | '
                   '!String.IsEmpty(Window(Home).Property(plugin.video.youtube.video_id))]')
# The pause screen (dim, details) is for films and episodes only. Anything else
# (YouTube, a file from a share) keeps a clear picture: the controls still
# close after PAUSE_IDLE, Back while they show clears them, Back once clear
# is Back (YouTube's stops).
PAUSE_DETAILS = '[[VideoPlayer.Content(movies) | VideoPlayer.Content(episodes)] + !%s]' % YOUTUBE_PLAYING
# Back clears the picture: a plain video paused with its controls showing.
CLEAR_ON_BACK = ('[%s + Window.IsActive(fullscreenvideo) + !VideoPlayer.Content(LiveTV) + !Player.HasGame + Player.Paused + '
                 '!%s + !Skin.TimerIsRunning(silo_pause_clear)]' % (ON, PAUSE_DETAILS))
VIDEO_PLAYER = 'Window.IsActive(fullscreenvideo) + !VideoPlayer.Content(LiveTV) + !Player.HasGame'  # SiloVideoPlayer
# KodiConnectForSilo's details of what's playing, as its hero and info page show
# them: an episode's series' ratings and age rating, Silo's badges (Atmos too)
# and air date. Kodi's player has no rating source, Atmos or Silo's dates.
PLAYING = 'Window(Home).Property(silokodi.playing.%s)'


def block(name):
    return ('<!-- Silo Skyline %s (tools/build_showcase.py) -->' % name,
            '<!-- end Silo Skyline %s -->' % name)


def drop(text, name):
    """text without name's block, if it has one."""
    return drop_section(text, *block(name))


def put(text, name, content, anchor, before=True):
    """text with name's block (content) in place of the old one, or next to anchor.
    Both markers take the indent content ends with (its last line's)."""
    start, end = block(name)
    indent = content[content.rfind('\n') + 1:]
    indent = '' if indent.strip() else indent
    piece = indent + start + content.rstrip(' \t') + indent + end
    return put_section(text, start, end, piece, anchor, before=before)


# Kodi's own names for what's playing, as KodiConnectForSilo's badges name them
# (mapping.quality_badges): resolution, then dynamic range, then audio.
RESOLUTIONS = (('4K', '4K'), ('2160', '4K'), ('1080', '1080P'), ('720', '720P'))
HDR = (('dolbyvision', 'DOLBY VISION'), ('hdr10plus', 'HDR10+'), ('hdr10', 'HDR10'), ('hlg', 'HLG'))
AUDIO = (('eac3_ddp_atmos', 'ATMOS'), ('truehd_atmos', 'ATMOS'), ('truehd', 'TRUEHD'), ('eac3', 'EAC3'),
         ('ac3', 'AC3'), ('dtshd_ma', 'DTS-HD MA'), ('dts', 'DTS'), ('dca', 'DTS'), ('aac', 'AAC'),
         ('flac', 'FLAC'), ('opus', 'OPUS'), ('mp3', 'MP3'))
CHANNELS = (('8', ' 7.1'), ('7', ' 6.1'), ('6', ' 5.1'), ('2', ' 2.0'), ('1', ' MONO'))


# The YouTube add-on sets this Home property to 1 while a live stream plays.
YOUTUBE_LIVE = 'String.IsEqual(Window(Home).Property(plugin.video.youtube.live),1)'


def variables():
    def variable(name, values):
        return '    <variable name="%s">\n%s    </variable>\n' % (name, ''.join(
            '        <value%s>%s</value>\n' % (' condition="%s"' % c if c else '', v) for c, v in values))
    # What's playing's badges, with Dolby Vision's profile when the skin setting says.
    out = property_badge_variables('SiloShowcaseBadge', PLAYING % 'badge%d', PLAYING % 'dv')
    # The pause screen's picture: an episode's still, else the film's backdrop.
    out += variable('SiloShowcaseStill', [
        ('PVR.IsPlayingEpgTag', '$INFO[Player.Icon]'),  # catch-up: the programme's picture
        ('!String.IsEmpty(VideoPlayer.TVShowTitle) + !String.IsEmpty(Player.Art(thumb))', '$INFO[Player.Art(thumb)]'),
        (None, '$INFO[Player.Art(fanart)]')])
    # Under the logo: "S3 E5 · Unbowed and Unbent", or a film's year and genres.
    # Catch-up (a programme from Live TV's archive): "Catch up · Sky Sports Main Event · 7:00 – 7:30";
    # Kodi's genre for it is the guide's (Live), and it has no year.
    out += variable('SiloShowcaseLine', [
        ('PVR.IsPlayingEpgTag', 'Catch up$INFO[VideoPlayer.ChannelName, · ,]$INFO[VideoPlayer.StartTime, · ,]$INFO[VideoPlayer.EndTime, – ,]'),
        ('!String.IsEmpty(VideoPlayer.TVShowTitle)',
         '$INFO[VideoPlayer.Season,S,]$INFO[VideoPlayer.Episode, E,]$INFO[VideoPlayer.Title, · ,]'),
        (None, '$INFO[VideoPlayer.Year]$INFO[VideoPlayer.Genre, · ,]')])
    # The logo's stand-in: the show's or the film's name.
    out += variable('SiloShowcaseName', [
        ('!String.IsEmpty(VideoPlayer.TVShowTitle)', '$INFO[VideoPlayer.TVShowTitle]'),
        (None, '$INFO[VideoPlayer.Title]')])
    out += variable('SiloShowcaseResolution', [
        ('String.IsEqual(VideoPlayer.VideoResolution,%s)' % kodi, label) for kodi, label in RESOLUTIONS] + [
        ('!String.IsEmpty(VideoPlayer.VideoResolution)', 'SD')])
    out += variable('SiloShowcaseHdr', [
        ('String.IsEqual(VideoPlayer.HdrType,%s)' % kodi, label) for kodi, label in HDR])
    out += variable('SiloShowcaseAudio', [
        ('String.IsEqual(VideoPlayer.AudioCodec,%s) + String.IsEqual(VideoPlayer.AudioChannels,%s)' % (codec, n),
         label + layout) for codec, label in AUDIO for n, layout in CHANNELS] + [
        ('String.IsEqual(VideoPlayer.AudioCodec,%s)' % codec, label) for codec, label in AUDIO] + [
        (None, '[UPPERCASE]$INFO[VideoPlayer.AudioCodec][/UPPERCASE]')])
    out += variable('SiloShowcaseMpaa', [
        ('!String.IsEmpty(%s)' % PLAYING % 'mpaa', '$INFO[%s]' % PLAYING % 'mpaa'), (None, '$INFO[VideoPlayer.mpaa]')])
    # The pause screen's facts: "Jul 19, 2026 · 60 min" (a film: its year).
    out += variable('SiloShowcaseFacts', [
        ('PVR.IsPlayingEpgTag', 'Catch up$INFO[VideoPlayer.ChannelName, · ,]$INFO[VideoPlayer.StartTime, · ,]'
         '$INFO[VideoPlayer.EndTime, – ,]$INFO[VideoPlayer.Duration(mins), · , min]'),
        ('!String.IsEmpty(VideoPlayer.TVShowTitle) + !String.IsEmpty(%s)' % PLAYING % 'air_date',
         '$INFO[%s]$INFO[VideoPlayer.Duration(mins), · , min]' % PLAYING % 'air_date'),
        ('!String.IsEmpty(VideoPlayer.TVShowTitle)', '$INFO[Player.Art(siloaired)]$INFO[VideoPlayer.Duration(mins), · , min]'),
        (None, '$INFO[VideoPlayer.Year]$INFO[VideoPlayer.Duration(mins), · , min]')])
    # The player's Play/Pause in Skyline's line (Kodi's Estuary icon elsewhere).
    out += variable('SiloOSDPlayIcon', [('Player.Playing', 'silo/osd_pause.png'), (None, 'silo/osd_play.png')])
    # Fast forward or rewind's speed, in the bar's play button, and its name beside it.
    out += variable('SiloOSDSpeed', [('Player.%s%dx' % (way, n), '%s%d×' % (mark, n))
                                     for way, mark in (('Forwarding', ''), ('Rewinding', '−')) for n in SPEEDS])
    out += variable('SiloOSDSpeedName', [('Player.Forwarding', 'Fast forward'), ('Player.Rewinding', 'Rewind')])
    # The focused player button's name, under its row (VideoOSD.xml).
    out += variable('SiloOSDLeftName', [
        ('Control.HasFocus(609)', 'Back 10 seconds'),
        ('Control.HasFocus(602) + Player.Paused', 'Play'),
        ('Control.HasFocus(602)', 'Pause'),
        ('Control.HasFocus(610)', 'Forward 30 seconds')])
    # The YouTube button's name in the showcase player: a live stream opens its chat (VideoOSD.xml 70065).
    out += variable('SiloOSDYouTubeTalk', [(YOUTUBE_LIVE, 'Live chat'), (None, 'Comments')])
    out += variable('SiloOSDRightName', [
        ('Control.HasFocus(70051) + !String.IsEmpty(Window(Home).Property(silo.osd.episodes))', 'Hide episodes'),
        ('Control.HasFocus(70051)', 'Episodes'),
        ('Control.HasFocus(70050) + !String.IsEmpty(%s)' % PLAYING % 'next_label',
         'Next episode  ·  $INFO[%s]' % PLAYING % 'next_label'),
        ('Control.HasFocus(70050)', 'Next episode'),
        ('Control.HasFocus(70046)', 'Subtitles'),
        ('Control.HasFocus(70052) + %s' % YOUTUBE_LIVE, 'Live chat'),
        ('Control.HasFocus(70052)', 'Comments'),
        ('Control.HasFocus(70066) + String.IsEqual(Window(Home).Property(plugin.video.youtube.like_status),LIKE)',
         'Liked  ·  press again to remove'),
        ('Control.HasFocus(70066)', 'Like'),
        ('Control.HasFocus(70067) + String.IsEqual(Window(Home).Property(plugin.video.youtube.like_status),DISLIKE)',
         'Disliked  ·  press again to remove'),
        ('Control.HasFocus(70067)', 'Dislike'),
        ('Control.HasFocus(70048)', 'Options'),
        ('Control.HasFocus(70049)', 'Close'),
        ('Control.HasFocus(804)', 'Disc menu'),
        ('Control.HasFocus(70042)', 'Playlist'),
        ('Control.HasFocus(70045)', 'Teletext'),
        ('Control.HasFocus(70047)', '3D')])
    out += '    <expression name="SiloPauseScreen">%s</expression>\n' % PAUSE_SCREEN
    # Kodi's info flag (Player.ShowInfo), not during catch-up: there it can only be
    # Live TV's left over (Info opens DialogFullScreenInfo instead), from a banner's
    # programme played from catch-up, and showed the player's info over it for 15 s.
    out += '    <expression name="SiloShowInfo">[Player.ShowInfo + !PVR.IsPlayingEpgTag]</expression>\n'
    return '\n' + out + '    '


def badge(label, visible):
    return outlined_badge(label, visible, indent='\t' * 5, step='\t')


def ratings(indent='\t\t\t\t\t'):
    """The IMDb, TMDB and Rotten Tomatoes marks with their scores, as the hero has them."""
    out = ''
    for rating, mark, width, height, top in (('imdb', 'silo/imdb.png', 60, 28, 4), ('tmdb', 'silo/tmdb.png', 165, 30, 3)):
        score = PLAYING % ('rating.' + rating)
        shown = '!String.IsEmpty(%s) + %s' % (score, RATING_SHOWN['themoviedb' if rating == 'tmdb' else rating])
        out += '''
%(i)s<control type="image">
%(i)s	<top>%(top)d</top><width>%(w)d</width><height>%(h)d</height>
%(i)s	<texture>%(mark)s</texture>
%(i)s	<visible>%(shown)s</visible>
%(i)s</control>
%(i)s<control type="label">
%(i)s	<width>auto</width><height>36</height>
%(i)s	<aligny>center</aligny>
%(i)s	<font>silo_meta</font>
%(i)s	<textcolor>%(text)s</textcolor>
%(i)s	<label> [B]$INFO[%(score)s][/B]  </label>
%(i)s	<visible>%(shown)s</visible>
%(i)s</control>''' % {'i': indent, 'top': top, 'w': width, 'h': height, 'mark': mark, 'shown': shown,
                       'score': score, 'text': TEXT}
    # Rotten Tomatoes' critics': the Fresh tomato (60% and up) or the Rotten splat.
    for rating, fresh, rotten in (('rtcritic', 'silo/rt_fresh.png', 'silo/rt_rotten.png'),):
        score = PLAYING % ('rating.' + rating)
        shown = '!String.IsEmpty(%s) + %s' % (score, RATING_SHOWN['rottentomatoes'])
        for mark, condition in ((fresh, 'Integer.IsGreaterOrEqual(%s,60)' % score),
                                (rotten, '!Integer.IsGreaterOrEqual(%s,60)' % score)):
            out += '''
%(i)s<control type="image">
%(i)s	<top>2</top><width>32</width><height>32</height>
%(i)s	<texture>%(mark)s</texture>
%(i)s	<visible>%(shown)s + %(condition)s</visible>
%(i)s</control>''' % {'i': indent, 'mark': mark, 'shown': shown, 'condition': condition}
        out += '''
%(i)s<control type="label">
%(i)s	<width>auto</width><height>36</height>
%(i)s	<aligny>center</aligny>
%(i)s	<font>silo_meta</font>
%(i)s	<textcolor>%(text)s</textcolor>
%(i)s	<label> [B]$INFO[%(score)s]%%[/B]  </label>
%(i)s	<visible>%(shown)s</visible>
%(i)s</control>''' % {'i': indent, 'shown': shown, 'score': score, 'text': TEXT}
    return out


def logo(left, top, width, height, font, name_width=None):
    """The clearlogo, or the name in its place: up to two lines, from the
    bottom up (a long catch-up programme's name was cut off on one), as wide
    as name_width (the clearlogo's box keeps width)."""
    return '''
			<control type="image">
				<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
				<aspectratio align="left" aligny="bottom">keep</aspectratio>
				<texture>$VAR[PlayerClearLogoVar]</texture>
			</control>
			<control type="label">
				<left>%(x)d</left><top>%(y)d</top><width>%(nw)d</width><height>%(h)d</height>
				<aligny>bottom</aligny>
				<wrapmultiline>true</wrapmultiline>
				<font>%(font)s</font>
				<textcolor>%(text)s</textcolor>
				<label>$VAR[SiloShowcaseName]</label>
				<shadowcolor>99000000</shadowcolor>
				<visible>String.IsEmpty(Player.Art(clearlogo)) + String.IsEmpty(Player.Art(tvshow.clearlogo))</visible>
			</control>''' % {'x': left, 'y': top, 'w': width, 'h': height, 'nw': name_width or width, 'font': font,
                       'text': TEXT}


# Catch-up's channel logo (KodiConnectForSilo publishes it while a programme
# plays from catch-up, else '').
CATCHUP_LOGO = 'Window(Home).Property(silokodi.tv.catchup_logo)'
# The catch-up line's text after the logo's box. A logo that doesn't fill the box's width leaves a gap: Kodi can't
# size an image to its picture.
CATCHUP_LINE_X = 96 + 340 + 20


def overlay():
    """Screen 1, over Silo's bar: logo, line and badges; a clock."""
    return '''
			<control type="group">
				<visible>%(on)s</visible>%(logo)s
				<control type="label">
					<left>96</left><top>720</top><width>1500</width><height>44</height>
					<font>silo_meta</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloShowcaseLine]</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>String.IsEmpty(%(chlogo)s)</visible>
				</control>
				<!-- Catch-up: the channel's logo first (KodiConnectForSilo's tv.catchup_logo;
				     Kodi's icon for it is the programme's picture), the line after it. -->
				<!-- A wide box: channel logos are strips (600 x 85); 120 px wide drew them 12-17 px tall. -->
				<control type="image">
					<left>96</left><top>720</top><width>340</width><height>44</height>
					<aspectratio align="left">keep</aspectratio>
					<texture>$INFO[%(chlogo)s]</texture>
					<visible>!String.IsEmpty(%(chlogo)s)</visible>
				</control>
				<control type="label">
					<left>%(after_logo)d</left><top>720</top><width>%(after_logo_w)d</width><height>44</height>
					<font>silo_meta</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloShowcaseLine]</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>!String.IsEmpty(%(chlogo)s)</visible>
				</control>
				<control type="grouplist">
					<left>96</left><top>776</top><width>1728</width><height>40</height>
					<orientation>horizontal</orientation>
					<itemgap>10</itemgap>
					<usecontrolcoords>true</usecontrolcoords>%(badges)s
				</control>
				<control type="label">
					<left>1424</left><top>40</top><width>400</width><height>60</height>
					<!-- The window slides down as it closes (Animation_BottomSlide); the clock,
					     at the top, stays put and is gone first: fading over the window's 300 ms,
					     alone and unmoving, its shadow stayed after its light text had faded
					     into a bright picture, a dark clock left on the screen. -->
					<animation type="WindowOpen" reversible="False"><effect type="slide" start="0,-200" end="0,0" time="300" tween="cubic" easing="out" /></animation>
					<animation type="WindowClose" reversible="False"><effect type="slide" start="0,0" end="0,-200" time="300" tween="cubic" easing="out" /><effect type="fade" start="100" end="0" time="120" /></animation>
					<align>right</align>
					<font>silo_osd_title</font>
					<textcolor>%(text)s</textcolor>
					<label>$INFO[System.Time]</label>
					<shadowcolor>99000000</shadowcolor>
				</control>
			</control>''' % {
        'on': ON, 'text': TEXT, 'chlogo': CATCHUP_LOGO, 'after_logo': CATCHUP_LINE_X, 'after_logo_w': 1596 - CATCHUP_LINE_X,
        'logo': logo(96, 588, 720, 120, 'silo_osd_title', 1200).replace('\n\t\t\t', '\n\t\t\t\t'),
        # KodiConnectForSilo's badges for what's playing, else Kodi's player's own.
        'badges': badge('$VAR[SiloShowcaseMpaa]', '[!String.IsEmpty(%s) | !String.IsEmpty(VideoPlayer.mpaa)]' % PLAYING % 'mpaa')
        + ''.join(badge('$VAR[SiloShowcaseBadge%d]' % n, '!String.IsEmpty(%s)' % PLAYING % ('badge%d' % n))
                  for n in (1, 2, 3))
        + ''.join(badge(label, 'String.IsEmpty(%s) + !String.IsEmpty(%s)' % (PLAYING % 'badge1', shown)) for label, shown in (
            ('$VAR[SiloShowcaseResolution]', 'VideoPlayer.VideoResolution'), ('$VAR[SiloShowcaseHdr]', 'VideoPlayer.HdrType'),
            ('$VAR[SiloShowcaseAudio]', 'VideoPlayer.AudioCodec')))}


# Showcase's bar, as Netflix's: play/pause at its left end (the OSD's button
# 602 sits there, VideoOSD.xml), the time left at its right end, the OSD's
# named buttons under it with the end time at that row's right.
PLAY_X, PLAY_SIZE = 96, 74
BAR_X, BAR_TOP, BAR_H = 198, 896, 8
TIME_W = 140   # −1:57:33
HANDLE = 22    # the handle, under three times the bar, as Netflix's (Silo's is 30)
ENDS_TOP = 974  # centred on the OSD's button row (VideoOSD.xml, 962 to 1022)
BAR_W = 1824 - TIME_W - 24 - BAR_X
# Silo's marker bands (KodiConnectForSilo): plain white over the track, as
# the rest of Showcase's player; where a band sits says what it is. Silo's
# player style keeps Silo's colours (DialogSeekBar.xml).
# Fast forward or rewind at any speed (the remote's keys; Kodi's 2x to 32x).
WINDING = '[Player.Forwarding | Player.Rewinding]'
SPEEDS = (2, 4, 8, 16, 32)
MARKERS = tuple((name, '99FFFFFF') for name in ('intro', 'recap', 'credits', 'preview'))


def bar():
    """Track, buffered, played, Silo's marker bands, chapter ticks, the handle and the times."""
    place = '<left>%d</left><top>%d</top><width>%d</width><height>%d</height>' % (BAR_X, BAR_TOP, BAR_W, BAR_H)
    middle = BAR_TOP + BAR_H // 2
    out = '''
			<control type="group">
				<visible>%(on)s</visible>
				<control type="image">
					%(place)s
					<texture colordiffuse="33FFFFFF">colors/white.png</texture>
				</control>''' % {'on': ON, 'place': place}
    for info, colour in (('Player.ProgressCache', '33FFFFFF'), ('Player.Progress', 'FFEDEDED')):
        out += '''
				<control type="progress">
					%s
					<info>%s</info>
					<texturebg colordiffuse="00FFFFFF">colors/white.png</texturebg>
					<midtexture colordiffuse="%s">colors/white.png</midtexture>
				</control>''' % (place, info, colour)
    for name, colour in MARKERS:
        out += '''
				<control type="ranges">
					%s
					<texturebg colordiffuse="00FFFFFF">colors/white.png</texturebg>
					<lefttexture />
					<midtexture colordiffuse="%s">colors/white.png</midtexture>
					<righttexture />
					<info>Window(Home).Property(silokodi.markers.%s)</info>
				</control>''' % (place, colour, name)
    out += '''
				<!-- The chapters' starts, ticks on the bar. -->
				<control type="ranges">
					<left>%(x)d</left><top>%(tick)d</top><width>%(w)d</width><height>16</height>
					<texturebg colordiffuse="00FFFFFF">colors/white.png</texturebg>
					<lefttexture />
					<midtexture colordiffuse="00FFFFFF">colors/white.png</midtexture>
					<righttexture colordiffuse="CCFFFFFF">colors/white.png</righttexture>
					<info>Player.Chapters</info>
				</control>''' % {'x': BAR_X, 'w': BAR_W, 'tick': middle - 8}
    for info, shows in (('Player.Progress', '!Player.Seeking'), ('Player.SeekBar', 'Player.Seeking')):
        out += '''
				<control type="slider">
					<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
					<info>%(info)s</info>
					<texturesliderbar colordiffuse="00FFFFFF">silo/avatar_mask.png</texturesliderbar>
					<textureslidernib>silo/avatar_mask.png</textureslidernib>
					<textureslidernibfocus>silo/avatar_mask.png</textureslidernibfocus>
					<visible>%(shows)s</visible>
				</control>''' % {'x': BAR_X - HANDLE // 2, 'y': middle - HANDLE // 2, 'w': BAR_W + HANDLE, 'h': HANDLE,
                                'info': info, 'shows': shows}
    for label, shows in (('$INFO[Player.TimeRemaining,−,]', '!Player.Seeking + String.IsEmpty(Player.SeekNumeric)'),
                         ('$INFO[Player.SeekTime]', 'Player.Seeking | !String.IsEmpty(Player.SeekNumeric)')):
        out += '''
				<control type="label">
					<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>36</height>
					<align>right</align><aligny>center</aligny>
					<font>silo_detail</font>
					<textcolor>%(text)s</textcolor>
					<label>%(label)s</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>%(shows)s</visible>
				</control>''' % {'x': 1824 - TIME_W, 'y': middle - 18, 'w': TIME_W, 'text': TEXT, 'label': label,
                                 'shows': shows}
    out += '''
				<control type="label">
					<left>1224</left><top>%(y)d</top><width>600</width><height>36</height>
					<align>right</align><aligny>center</aligny>
					<font>silo_detail</font>
					<textcolor>%(dim)s</textcolor>
					<label>$INFO[Player.FinishTime,Ends ,]</label>
					<shadowcolor>99000000</shadowcolor>
				</control>''' % {'y': ENDS_TOP, 'dim': HERO_META}
    # Play/pause at the bar's left end while the OSD (whose button it is) is closed.
    out += '''
				<control type="group">
					<left>%(x)d</left><top>%(y)d</top>
					<visible>!Window.IsVisible(videoosd)</visible>
					<control type="image">
						<width>%(s)d</width><height>%(s)d</height>
						<texture>silo/osd_button_rest.png</texture>
					</control>
					<control type="image">
						<width>%(s)d</width><height>%(s)d</height>
						<texture colordiffuse="FFEDEDED">$VAR[SiloOSDPlayIcon]</texture>
						<visible>!%(winding)s</visible>
					</control>
					<!-- Fast forward or rewind (the remote's keys): its speed in the button. -->
					<control type="label">
						<width>%(s)d</width><height>%(s)d</height>
						<align>center</align><aligny>center</aligny>
						<font>silo_detail</font>
						<textcolor>FFEDEDED</textcolor>
						<label>$VAR[SiloOSDSpeed]</label>
						<visible>%(winding)s</visible>
					</control>
				</control>
				<!-- ... and what it is, where the OSD's button names go. -->
				<control type="label">
					<left>%(bx)d</left><top>%(ends)d</top><width>600</width><height>36</height>
					<aligny>center</aligny>
					<font>silo_detail</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloOSDSpeedName]</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>%(winding)s + !Window.IsVisible(videoosd)</visible>
				</control>
			</control>
			''' % {'x': PLAY_X, 'y': middle - PLAY_SIZE // 2, 's': PLAY_SIZE, 'winding': WINDING, 'bx': PLAY_X,
                   'ends': ENDS_TOP, 'text': TEXT}
    return out


def pause_screen():
    """Screen 2: after ten idle seconds paused, what's playing over the dimmed picture."""
    return '''
		<control type="group">
			<visible>$EXP[SiloVideoPlayer]</visible>
			<visible>$EXP[SiloPauseScreen] + %(details)s</visible>
			<animation effect="fade" start="0" end="100" time="400">Visible</animation>
			<animation effect="fade" start="100" end="0" time="200">Hidden</animation>
			<control type="image">
				<left>0</left><top>0</top><width>1920</width><height>1080</height>
				<texture colordiffuse="B3000000">colors/white.png</texture>
			</control>
			<control type="label">
				<left>120</left><top>150</top><width>900</width><height>32</height>
				<font>silo_badge</font>
				<textcolor>%(dim)s</textcolor>
				<label>YOU'RE WATCHING</label>
			</control>%(logo)s
			<control type="label">
				<left>120</left><top>404</top><width>900</width><height>50</height>
				<font>silo_row</font>
				<textcolor>%(text)s</textcolor>
				<label>$VAR[SiloShowcaseLine]</label>
			</control>
			<control type="grouplist">
				<left>120</left><top>462</top><width>900</width><height>40</height>
				<orientation>horizontal</orientation>
				<usecontrolcoords>true</usecontrolcoords>
				<control type="label">
					<width>auto</width><height>36</height>
					<aligny>center</aligny>
					<font>silo_meta</font>
					<textcolor>%(dim)s</textcolor>
					<label>$VAR[SiloShowcaseFacts]  </label>
				</control>%(ratings)s
			</control>
			<control type="textbox">
				<left>120</left><top>520</top><width>900</width><height>250</height>
				<font>silo_detail</font>
				<textcolor>%(plot)s</textcolor>
				<label>$INFO[VideoPlayer.Plot]</label>
			</control>
			<control type="image">
				<left>1160</left><top>160</top><width>640</width><height>360</height>
				<aspectratio scalediffuse="false">scale</aspectratio>
				<texture background="true" diffuse="silo/card_landscape_mask.png">$VAR[SiloShowcaseStill]</texture>
			</control>
			<!-- Where playback is. -->
			<control type="image">
				<left>120</left><top>960</top><width>1680</width><height>6</height>
				<texture colordiffuse="40FFFFFF">colors/white.png</texture>
			</control>
			<control type="progress">
				<left>120</left><top>960</top><width>1680</width><height>6</height>
				<info>Player.Progress</info>
				<texturebg colordiffuse="00FFFFFF">colors/white.png</texturebg>
				<midtexture colordiffuse="FFEDEDED">colors/white.png</midtexture>
			</control>
			<control type="label">
				<left>120</left><top>980</top><width>800</width><height>36</height>
				<font>silo_detail</font>
				<textcolor>%(dim)s</textcolor>
				<label>$INFO[Player.Time]$INFO[Player.Duration, / ,]</label>
			</control>
			<control type="label">
				<left>1000</left><top>980</top><width>800</width><height>36</height>
				<align>right</align>
				<font>silo_detail</font>
				<textcolor>%(dim)s</textcolor>
				<label>$INFO[Player.FinishTime,Ends ,]</label>
			</control>
		</control>
		''' % {'dim': HERO_META, 'text': TEXT, 'plot': TEXT_DIM, 'details': PAUSE_DETAILS, 'logo': logo(120, 196, 900, 190, 'silo_osd_title'),
               'ratings': ratings('\t\t\t\t')}


TIMER = '''
    <timer>
        <name>silo_pause_screen</name>
        <description>Showcase's pause screen: ten seconds paused with no key pressed closes the OSD so it can show (tools/build_showcase.py)</description>
        <start>%s + Player.Paused + System.IdleTime(%d) + Window.IsActive(videoosd) + !Window.IsActive(1180)</start>
        <onstart>Dialog.Close(videoosd)</onstart>
        <stop>!Window.IsActive(videoosd) | !Player.Paused</stop>
    </timer>
    <timer>
        <name>silo_pause_shown</name>
        <description>Showcase's pause screen has shown since the video paused: Back dismisses it (window 1188, tools/build_showcase.py)</description>
        <start reset="true">%s + %s + %s + Player.Paused + !Window.IsActive(videoosd) + System.IdleTime(%d)</start>
        <stop>!Player.Paused | Window.IsActive(videoosd)</stop>
    </timer>
    <timer>
        <name>silo_pause_clear</name>
        <description>A video with no pause screen (YouTube, a file) paused and clear of its controls: Back is Back, not clear (window 1188, tools/build_showcase.py)</description>
        <start reset="true">%s + %s + !%s + Player.Paused + !Window.IsActive(videoosd) + [System.IdleTime(%d) | %s]</start>
        <stop>!Player.Paused | Window.IsActive(videoosd) | Player.Seeking | Player.HasPerformedSeek(3)</stop>
    </timer>
    <timer>
        <name>silo_pause_unclear</name>
        <description>The video Back cleared plays again (or stopped): its controls show as usual (tools/build_showcase.py)</description>
        <start>%s + !Player.Paused</start>
        <onstart>ClearProperty(silo.pause.clear,home)</onstart>
        <stop>String.IsEmpty(Window(Home).Property(silo.pause.clear))</stop>
    </timer>
    ''' % (ON, PAUSE_IDLE, ON, VIDEO_PLAYER, PAUSE_DETAILS, PAUSE_IDLE, ON, VIDEO_PLAYER, PAUSE_DETAILS, PAUSE_IDLE, CLEARED, CLEARED)

# A Live TV note showing (KodiConnectForSilo's Coming up next, Skyline's
# window 1182): Back dismisses it, not the channel.
LIVE_NOTE = '!String.IsEmpty(Window(Home).Property(silokodi.next.title))'

# Kodi's Live TV banner showing (Info, a channel change or browsing), and
# not hidden (by Back, or as a channel starts: tools/build_tv.py LIVE_HIDDEN).
LIVE_BANNER = ('[[Player.ShowInfo | Player.ChannelPreviewActive] + '
               '!String.IsEqual(Window(Home).Property(silo.live.hidden),VideoPlayer.ChannelName) + '
               'String.IsEmpty(Window(Home).Property(silokodi.live.switched))]')

# What Back stops rather than leaves playing: catch-up, BBC iPlayer and YouTube (the
# YouTube add-on names its playing video in a Home property while it plays).
STOPS_ON_BACK = ('[PVR.IsPlayingEpgTag | String.StartsWith(Player.FilenameAndPath,plugin://plugin.video.iplayerwww) | '
                 '%s]' % YOUTUBE_PLAYING[1:-1])

PAUSE_BACK_WINDOW = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_showcase.py: edit that, not this. -->
<!-- Back in the video window (KodiConnectForSilo's player keymap): Kodi's own Back
     (leave the video for the menus), unless Showcase's pause screen has shown
     since the video paused, which Back only dismisses. From Live TV, Back
     stops the channel (back to wherever it was started), unless a Live TV
     note or Kodi's banner shows, which Back dismisses (the banner is hidden:
     Kodi's can only time out, after Display channel info's seconds). -->
<window type="dialog" id="%(id)d">
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown)">Dialog.Close(%(id)d,true)</onload>
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown) + !VideoPlayer.Content(LiveTV) + !%(stops)s + !%(clear)s">Action(Back)</onload>
    <!-- A video with no pause screen (YouTube, a file), paused with its controls
         showing: Back clears them (the picture as the pause screen's time leaves it). -->
    <onload condition="%(clear)s">SetProperty(silo.pause.clear,1,home)</onload>
    <!-- A programme from catch-up or BBC iPlayer (iPlayer WWW; the guide's Restart what's on now, the TV page's
         Catch up): stopped, as Live TV is; Kodi's Back went to the guide with it
         still playing, and the guide's Back went back to it. A YouTube video too:
         stopped, back to the YouTube screen it was started from (Kodi's Back left
         it playing behind the YouTube add-on's TV interface). -->
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown) + !VideoPlayer.Content(LiveTV) + %(stops)s + !%(clear)s">PlayerControl(Stop)</onload>
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown) + VideoPlayer.Content(LiveTV) + !%(note)s + !%(banner)s">PlayerControl(Stop)</onload>
    <onload condition="VideoPlayer.Content(LiveTV) + %(note)s">ClearProperty(silokodi.next.title,home)</onload>
    <onload condition="VideoPlayer.Content(LiveTV) + !%(note)s + %(banner)s">SetProperty(silo.live.hidden,$INFO[VideoPlayer.ChannelName],home)</onload>
    <onload>ClearProperty(silo.tv.fromcard,home)</onload>
    <onload condition="Skin.TimerIsRunning(silo_pause_shown)">Skin.TimerStop(silo_pause_shown)</onload>
    <onload>Dialog.Close(%(id)d,true)</onload>
    <controls />
</window>
''' % {'id': PAUSE_BACK, 'note': LIVE_NOTE, 'banner': LIVE_BANNER, 'stops': STOPS_ON_BACK, 'clear': CLEAR_ON_BACK}

SETTING_BUTTON = '''
				<control type="button" id="793">
					<label>Player style</label>
					<label2>$VAR[SkylinePlayerStyle]</label2>
					<include>DefaultSettingButton</include>
					<onclick>Skin.ToggleSetting(%s)</onclick>
				</control>
				''' % SETTING


def main():
    def edit(name, change):
        path = os.path.join(ROOT, 'xml', name)
        text = open(path, encoding='utf-8').read()
        open(path, 'w', encoding='utf-8').write(change(text))

    def seekbar(text):
        # Silo's eyebrow and title give way to Showcase's, and the chrome to the pause screen.
        for label in ('<label>[UPPERCASE]$VAR[SiloPlayerEyebrow][/UPPERCASE]</label>',
                      '<label>$INFO[VideoPlayer.Title]</label>\n\t\t\t\t<shadowcolor>99000000</shadowcolor>'):
            # Silo's eyebrow and title show only with Silo's player (any visible
            # line an earlier build put after them goes).
            text = re.sub(re.escape(label) + r'(\n\t\t\t\t<visible>[^<]*</visible>)*',
                          lambda m: label + '\n\t\t\t\t<visible>Skin.HasSetting(%s)</visible>' % SETTING, text, count=1)
        chrome = '<visible>$EXP[SiloVideoPlayer]</visible>\n\t\t\t<animation effect="fade" start="0" end="100" time="200">Visible</animation>'
        if '!$EXP[SiloPauseScreen]' not in text:
            text = text.replace(chrome, chrome.replace('</visible>', ' + !$EXP[SiloPauseScreen]</visible>', 1), 1)
        # The chrome steps aside while the OSD's Episodes strip is open (VideoOSD.xml).
        episodes = ' + String.IsEmpty(Window(Home).Property(silo.osd.episodes))'
        paused = chrome.replace('</visible>', ' + !$EXP[SiloPauseScreen]</visible>', 1)
        if episodes not in text:
            text = text.replace(paused, paused.replace('</visible>', episodes + '</visible>', 1), 1)
        text = put(text, 'Showcase overlay', overlay() + '\n\t\t\t', '\t\t\t<!-- The bar: track, buffered, played. -->')
        text = drop(text, 'Showcase chapters')  # now on Showcase's own bar
        return put(text, 'Showcase bar', bar(), "\t\t\t<!-- Showcase's bar. -->", before=False)

    edit('DialogSeekBar.xml', seekbar)
    edit('DialogSeekBar.xml', lambda text: put(text, 'Showcase pause screen', pause_screen(),
                                               "\t\t<!-- Silo Skyline: Silo's player chrome for video."))
    edit('VideoFullScreen.xml', lambda text: drop(text, 'Showcase pause screen'))
    edit('Timers.xml', lambda text: put(text, 'Showcase timer', TIMER, '</timers>'))
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloPauseBack.xml' % PAUSE_BACK), 'w', encoding='utf-8') as handle:
        handle.write(PAUSE_BACK_WINDOW)
    style = ('\n    <variable name="SkylinePlayerStyle">\n        <value condition="%s">Showcase</value>\n'
             '        <value>Silo</value>\n    </variable>\n    ' % ON)
    edit('Variables.xml', lambda text: put(text, 'Showcase', variables() + style.lstrip(' '), '</includes>'))
    # First in Player (build_frame.skyline_options), above the OSD's auto-close.
    edit('SkinSettings.xml', lambda text: put(text, 'player style', SETTING_BUTTON,
                                               '\t\t\t\t<control type="radiobutton" id="623">'))
    print('Wrote the Showcase player style into DialogSeekBar.xml, Timers.xml, Variables.xml and SkinSettings.xml')


if __name__ == '__main__':
    main()
