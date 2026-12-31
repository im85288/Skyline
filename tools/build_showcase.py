#!/usr/bin/env python3
"""Skyline's Showcase player style, the default, with Silo's as the other
choice (skin settings, Player, Player style):

    python3 tools/build_showcase.py

Silo's player chrome (DialogSeekBar.xml, hand-written) shows an eyebrow and
the title over the bar. Showcase puts the title's logo there with the episode
line and the hero's badges (age, resolution, HDR, audio: what's playing, as
Netflix's and Apple's players lead with; the ratings wait for the pause
screen), marks the bar's chapters and adds a clock. The bar comes in first,
the title after it, then the OSD's buttons (VideoOSD.xml). A skip brings up
the bar alone, with where it lands and how far that is in a bubble over it.
After ten seconds paused with no key pressed, the OSD closes and a pause
screen ("You're watching") takes over: the title glides up from the controls
to its place, over the frame the video stopped on, shaded in the title's
colour. The OSD's Audio & subtitles button lists the video's tracks in a
panel over the buttons (tracks_panel). It is in DialogSeekBar.xml too, which Kodi
opens while paused: in VideoFullScreen.xml its pictures loaded as a 4K film
started, and the SHIELD (2 GB) killed Kodi for memory.

Only the art Silo gives is used: clearlogo, fanart and an episode's still; the title's text stands in for a missing logo.

Each part goes between its own markers, so running this again replaces it.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import length_variable, BACKGROUND, CLOCK_W, clock, outlined_badge, HERO_META, property_badge_variables, RATING_SHOWN, ROOT, TEXT, TEXT_DIM, edit_file, put_section  # noqa: E402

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
# The strips over the OSD's buttons: Episodes, Cast, and the audio and subtitle tracks (VideoOSD.xml).
STRIPS = ('episodes', 'cast', 'tracks')
NO_STRIP = ' + '.join('String.IsEmpty(Window(Home).Property(silo.osd.%s))' % strip for strip in STRIPS)
# Showcase's bar and title: not under a strip or the pause screen.
SHOWN = '%s + !$EXP[SiloPauseScreen] + %s' % (ON, NO_STRIP)
# What brings up the whole player. Everything else this dialog opens for (a skip, fast forward, a time being typed)
# has the bar alone.
FULL = ('[Window.IsVisible(videoosd) | Player.Paused | $EXP[SiloShowInfo] | Window.IsActive(fullscreeninfo) | '
        'Player.ShowTime | Window.IsActive(playerprocessinfo)]')
# Fast forward or rewind at any speed (the remote's keys; Kodi's 2x to 32x).
WINDING = '[Player.Forwarding | Player.Rewinding]'
SPEEDS = (2, 4, 8, 16, 32)
# The bubble over the bar, two seconds more once the skip has landed (the bar alone closes a second after that, and
# the bubble goes with it). With the controls open the title makes way for it.
SKIPPED = '[Player.Seeking | Player.HasPerformedSeek(2) | Player.HasPerformedSeek(3) + !$EXP[SiloPlayerFull]]'
MOVING = '[%s | %s | !String.IsEmpty(Player.SeekNumeric)]' % (SKIPPED, WINDING)
# The bar with nothing else, until the dialog closes. Named, so it doesn't flash as Play on the pause screen closes it.
ALONE = '!$EXP[SiloPlayerFull] + [$EXP[SiloPlayerMoving] | Player.HasPerformedSeek(3)]'


# A piece of the player makes way for a strip quicker than it leaves otherwise, so the two don't mix.
STRIP_LEAVE = 70


def moves(fade, rise, time, wait=0, leave=160, drop=20, indent=4, hidden='', strips=True):
    """A piece of the player comes up the last few pixels as it fades in, wait ms after the first, and leaves faster:
    both as the dialog opens or closes and as the piece shows or goes while it's open. hidden: when it leaves so;
    strips: whether it's one that makes way for them."""
    pad = '\t' * indent
    out = ''
    for kind in ('WindowOpen', 'Visible'):
        out += '\n%s<animation type="%s" reversible="false"><effect type="fade" start="0" end="100" time="%d" delay="%d" />' % (pad, kind, fade, wait)
        if rise:
            out += '<effect type="slide" start="0,%d" end="0,0" time="%d" delay="%d" tween="cubic" easing="out" />' % (rise, time, wait)
        out += '</animation>'
    if strips:
        # Not a second Hidden: Kodi resets only the one whose condition holds as the piece comes back.
        out += '\n%s<animation effect="fade" start="100" end="0" time="%d" condition="![%s]">Conditional</animation>' % (
            pad, STRIP_LEAVE, NO_STRIP)
    for kind in ('WindowClose', 'Hidden'):
        out += '\n%s<animation type="%s" reversible="false"%s><effect type="fade" start="100" end="0" time="%d" />' % (
            pad, kind, ' condition="%s"' % hidden if hidden and kind == 'Hidden' else '', leave)
        if drop:
            out += '<effect type="slide" start="0,0" end="0,%d" time="%d" tween="cubic" easing="out" />' % (drop, leave)
        out += '</animation>'
    return out


# KodiConnectForSilo's details of what's playing, as its hero and info page show
# them: an episode's series' ratings and age rating, Silo's badges (Atmos too)
# and air date. Kodi's player has no rating source, Atmos or Silo's dates.
PLAYING = 'Window(Home).Property(silokodi.playing.%s)'


def block(name):
    return ('<!-- Silo Skyline %s (tools/build_showcase.py) -->' % name,
            '<!-- end Silo Skyline %s -->' % name)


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


# Kodi's skip steps (its Skip steps setting's choices), in seconds.
SKIPS = tuple((n, '%d s' % n) for n in (10, 30)) + tuple((n * 60, '%d min' % n) for n in (1, 3, 5, 10, 30))


# The YouTube add-on sets this Home property to 1 while a live stream plays.
YOUTUBE_LIVE = 'String.IsEqual(Window(Home).Property(plugin.video.youtube.live),1)'


def variables():
    def variable(name, values):
        return '    <variable name="%s">\n%s    </variable>\n' % (name, ''.join(
            '        <value%s>%s</value>\n' % (' condition="%s"' % c if c else '', v) for c, v in values))
    # What's playing's badges, with Dolby Vision's profile when the skin setting says.
    out = property_badge_variables('SiloShowcaseBadge', PLAYING % 'badge%d', PLAYING % 'dv')
    # Under the logo: "S3 E5 · Unbowed and Unbent", or a film's year and genres.
    # Catch-up (a programme from Live TV's archive): "Catch up · Sky Sports Main Event · 7:00 – 7:30";
    # Kodi's genre for it is the guide's (Live), and it has no year.
    out += variable('SiloShowcaseLine', [
        ('PVR.IsPlayingEpgTag', 'Catch up$INFO[VideoPlayer.ChannelName, · ,]$INFO[VideoPlayer.StartTime, · ,]$INFO[VideoPlayer.EndTime, – ,]'),
        ('!String.IsEmpty(VideoPlayer.TVShowTitle)',
         '$INFO[VideoPlayer.Season,S,]$INFO[VideoPlayer.Episode, E,]$INFO[VideoPlayer.Title, · ,]'),
        (None, '$INFO[VideoPlayer.Year]$INFO[VideoPlayer.Genre, · ,]')])
    # The same on the pause screen, where a film's year is with its length below.
    # What's next in the playlist (the Info view).
    after = 'VideoPlayer.offset(1).%s'
    out += variable('SiloInfoNext', [
        ('!String.IsEmpty(%s)' % after % 'TVShowTitle', 'Next: $INFO[%s]$INFO[%s, · S,]$INFO[%s, E,]$INFO[%s, · ,]' % tuple(
            after % field for field in ('TVShowTitle', 'Season', 'Episode', 'Title'))),
        (None, '$INFO[%s,Next: ,]' % after % 'Title')])
    out += variable('SiloPauseLine', [
        ('PVR.IsPlayingEpgTag | !String.IsEmpty(VideoPlayer.TVShowTitle)', '$VAR[SiloShowcaseLine]'),
        (None, '$INFO[VideoPlayer.Genre]')])
    # The pause screen's colour: the title's own (an episode's is its show's), as its page has.
    out += variable('SiloPauseTint', [
        ('!String.IsEmpty(%s)' % PLAYING % 'tint', '$INFO[%s]' % PLAYING % 'tint'), (None, BACKGROUND)])
    # Times as they're said: 1:14:57, 14:57.
    for name, info in (('SiloPlayerLeft', 'Player.TimeRemaining'), ('SiloPlayerLanding', 'Player.SeekTime')):
        out += variable(name, ([('!String.IsEmpty(Player.SeekNumeric)', '$INFO[Player.SeekNumeric]')]
                               if name == 'SiloPlayerLanding' else []) + [
            ('Integer.IsGreater(%s(h),0)' % info, '$INFO[%s(h:mm:ss)]' % info),
            ('!String.IsEmpty(%s)' % info, '$INFO[%s(mm:ss)]' % info)])
    # How far the skip is: Kodi's own steps in words as they add up (+10 s, −1 min); a jump to a place (an intro
    # skipped) as Kodi gives it once it has landed. By its text: Kodi's number tests can't read a leading plus.
    step = 'Player.SeekStepSize'
    out += variable('SiloPlayerSkip', [
        ('Player.Seeking + %sString.StartsWith(%s,-) + String.EndsWith(%s,%02d:%02d)' % ((back, step, step) + divmod(size, 60)), sign + words)
        for size, words in SKIPS for back, sign in (('!', '+'), ('', '−'))] + [
        ('Player.Seeking', '$INFO[%s]' % step), (None, '$INFO[Player.SeekOffset]')])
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
    out += length_variable('SiloPlayerLength', 'VideoPlayer')
    # The pause screen's facts: "19 Jul 2026 · 1 h" (a film: its year).
    out += variable('SiloShowcaseFacts', [
        ('PVR.IsPlayingEpgTag', '$VAR[SiloPlayerLength]'),
        ('!String.IsEmpty(VideoPlayer.TVShowTitle) + !String.IsEmpty(%s)' % PLAYING % 'air_date',
         '$INFO[%s]$VAR[SiloPlayerLength, · ,]' % PLAYING % 'air_date'),
        ('!String.IsEmpty(VideoPlayer.TVShowTitle) + !String.IsEmpty(Player.Art(siloaired))',
         '$INFO[Player.Art(siloaired)]$VAR[SiloPlayerLength, · ,]'),
        ('String.IsEmpty(VideoPlayer.TVShowTitle) + !String.IsEmpty(VideoPlayer.Year)',
         '$INFO[VideoPlayer.Year]$VAR[SiloPlayerLength, · ,]'),
        (None, '$VAR[SiloPlayerLength]')])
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
        ('Control.HasFocus(70053) + !String.IsEmpty(Window(Home).Property(silo.osd.cast))', 'Hide cast'),
        ('Control.HasFocus(70053)', 'Cast'),
        ('Control.HasFocus(70050) + !String.IsEmpty(%s)' % PLAYING % 'next_label',
         'Next episode  ·  $INFO[%s]' % PLAYING % 'next_label'),
        ('Control.HasFocus(70050)', 'Next episode'),
        ('Control.HasFocus(70046)', 'Audio and subtitles'),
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
    out += '    <expression name="SiloPlayerFull">%s</expression>\n' % FULL
    out += '    <expression name="SiloPlayerMoving">%s</expression>\n' % MOVING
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


def logo(left, top, width, height, font, name_width=None, logo_moves='', name_moves='', name_narrow=None):
    """The clearlogo, or the name in its place: up to two lines, from the
    bottom up (a long catch-up programme's name was cut off on one), as wide
    as name_width (the clearlogo's box keeps width). Each may have its own
    movement. name_narrow: (condition, width), the name's width while it holds."""
    names = [(name_width or width, '')]
    if name_narrow:
        names = [(name_width or width, ' + ![%s]' % name_narrow[0]), (name_narrow[1], ' + ' + name_narrow[0])]
    name = '''
			<!-- A list with one text box: a label can't be aligned to the bottom in Kodi 21. -->
			<control type="grouplist">%(name_moves)s
				<left>%(x)d</left><top>%(y)d</top><width>%(nw)d</width><height>%(h)d</height>
				<orientation>vertical</orientation>
				<align>bottom</align>
				<itemgap>0</itemgap>
				<visible>String.IsEmpty(Player.Art(clearlogo)) + String.IsEmpty(Player.Art(tvshow.clearlogo))%(when)s</visible>
				<control type="textbox">
					<width>%(nw)d</width><height min="20" max="%(h)d">auto</height>
					<font>%(font)s</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloShowcaseName]</label>
					<shadowcolor>99000000</shadowcolor>
				</control>
			</control>'''
    return '''
			<control type="image">%(logo_moves)s
				<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
				<aspectratio align="left" aligny="bottom">keep</aspectratio>
				<texture>$VAR[PlayerClearLogoVar]</texture>
			</control>''' % {'x': left, 'y': top, 'w': width, 'h': height, 'logo_moves': logo_moves} + ''.join(
        name % {'x': left, 'y': top, 'h': height, 'nw': wide, 'when': when, 'font': font, 'text': TEXT,
                'name_moves': name_moves} for wide, when in names)


# Catch-up's channel logo (KodiConnectForSilo publishes it while a programme
# plays from catch-up, else '').
CATCHUP_LOGO = 'Window(Home).Property(silokodi.tv.catchup_logo)'
# The catch-up line's text after the logo's box. A logo that doesn't fill the box's width leaves a gap: Kodi can't
# size an image to its picture.
CATCHUP_LINE_X = 96 + 340 + 20


# The title's place over the bar (left, top, width, height), and on the pause screen, where it glides to.
TITLE_PLACE = (96, 588, 720, 120)
PAUSE_PLACE = (120, 196, 900, 190)


def shade():
    """The darkening under Showcase's text, only as much as what's shown needs: the whole player's from under the logo
    down, with more in the title's corner and the clock's (over a white scene the title's line reads at 4.5 to 1); the
    bar alone's under the bar."""
    def image(left, top, width, height, texture, look=''):
        return '''
				<control type="image">
					<left>%d</left><top>%d</top><width>%d</width><height>%d</height>
					<texture%s>silo/%s</texture>
				</control>''' % (left, top, width, height, look, texture)
    return '''
			<control type="group">
				<visible>%(full)s</visible>%(moves)s%(under)s
			</control>
			<control type="group">
				<visible>%(alone)s</visible>%(moves)s%(bar)s
			</control>''' % {
        'full': SHOWN + ' + $EXP[SiloPlayerFull]', 'alone': '%s + %s' % (SHOWN, ALONE), 'moves': moves(220, 0, 0, drop=0),
        'under': image(0, 440, 1920, 640, 'scrim_bottom.png')
        # A second pass: the times stay readable over bright pictures.
        + image(0, 640, 1920, 440, 'scrim_bottom.png', ' colordiffuse="B3FFFFFF"')
        + image(0, 0, 1920, 1080, 'corner_shade.png')
        + image(1240, 0, 680, 380, 'corner_shade.png', ' flipx="true" flipy="true"'),
        'bar': image(0, 540, 1920, 540, 'scrim_bottom.png')}


# The remote's Info key over a video: what it's about, beside Showcase's title, or over the Silo style's.
INFO = '[$EXP[SiloShowInfo] | Window.IsActive(fullscreeninfo)] + !Window.IsActive(playerprocessinfo)'
INFO_X = 900


def info_text(left, top, width, height, plot, align='left', indent=4):
    """The tagline, the plot (a long one scrolls) and what's next in the playlist, as many as there are."""
    out = '''
<control type="grouplist">
	<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
	<orientation>vertical</orientation>
	<align>%(align)s</align>
	<itemgap>4</itemgap>
	<control type="label">
		<width>%(w)d</width><height>40</height>
		<aligny>center</aligny>
		<font>silo_meta</font>
		<textcolor>%(text)s</textcolor>
		<label>[B]$INFO[VideoPlayer.Tagline][/B]</label>
		<shadowcolor>99000000</shadowcolor>
		<visible>!String.IsEmpty(VideoPlayer.Tagline)</visible>
	</control>
	<control type="textbox">
		<width>%(w)d</width><height min="34" max="%(plot)d">auto</height>
		<font>silo_plot</font>
		<textcolor>%(text)s</textcolor>
		<label fallback="10005">$INFO[VideoPlayer.Plot]</label>
		<shadowcolor>99000000</shadowcolor>
		<autoscroll delay="5000" time="2000" repeat="7500">true</autoscroll>
	</control>
	<control type="label">
		<width>%(w)d</width><height>34</height>
		<aligny>center</aligny>
		<font>silo_detail</font>
		<textcolor>%(dim)s</textcolor>
		<label>$VAR[SiloInfoNext]</label>
		<shadowcolor>99000000</shadowcolor>
		<visible>!String.IsEmpty(VideoPlayer.offset(1).Title)</visible>
	</control>
</control>''' % {'x': left, 'y': top, 'w': width, 'h': height, 'plot': plot, 'align': align, 'text': TEXT, 'dim': TEXT_DIM}
    return out.replace('\n', '\n' + '\t' * indent)


def info_shade():
    """The Silo style's title and Info's text over it, over a bright picture: under them both."""
    return '''
			<control type="group">
				<visible>Skin.HasSetting(%s) + %s</visible>
				<animation effect="fade" time="200">VisibleChange</animation>
				<control type="image">
					<left>0</left><top>240</top><width>1920</width><height>840</height>
					<texture>silo/scrim_bottom.png</texture>
				</control>
				<control type="image">
					<left>0</left><top>0</top><width>1920</width><height>1080</height>
					<texture>silo/corner_shade.png</texture>
				</control>
			</control>''' % (SETTING, INFO)


def info():
    """What Info adds to the player: in Showcase to the right of the title, whose own lines keep to their half
    meanwhile (overlay); in the Silo style above its title, which is the screen's width."""
    return '''
			<control type="group">
				<visible>%(shown)s</visible>%(moves)s
				<control type="image">
					<left>0</left><top>0</top><width>1920</width><height>1080</height>
					<texture flipx="true">silo/corner_shade.png</texture>
				</control>%(beside)s
			</control>
			<control type="group">
				<visible>Skin.HasSetting(%(setting)s) + %(info)s + %(still)s</visible>
				<animation effect="fade" time="200">VisibleChange</animation>
%(over)s
			</control>''' % {
        'shown': '%s + %s + !$EXP[SiloPlayerMoving]' % (SHOWN, INFO), 'moves': moves(240, 26, 340, 70, drop=0),
        'setting': SETTING, 'info': INFO, 'still': NO_STRIP,
        'beside': info_text(INFO_X, TITLE_PLACE[1], 1824 - INFO_X, 260, 178),
        'over': info_text(96, 404, 1200, 260, 178, align='bottom')}


def overlay():
    """Screen 1, over Silo's bar: logo, line and badges; a clock. The logo leaves at once for the pause screen, whose
    own glides on from its place."""
    return '''
			<control type="group">
				<visible>%(shown)s</visible>%(logo_moves)s%(logo)s
			</control>
			<control type="group">
				<visible>%(shown)s</visible>%(moves)s
				<control type="label">
					<left>96</left><top>720</top><width>1500</width><height>44</height>
					<font>silo_meta</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloShowcaseLine]</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>String.IsEmpty(%(chlogo)s) + ![%(info)s]</visible>
				</control>
				<!-- With Info's text beside it. -->
				<control type="label">
					<left>96</left><top>720</top><width>%(half)d</width><height>44</height>
					<font>silo_meta</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloShowcaseLine]</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>String.IsEmpty(%(chlogo)s) + %(info)s</visible>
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
					<visible>!String.IsEmpty(%(chlogo)s) + ![%(info)s]</visible>
				</control>
				<control type="label">
					<left>%(after_logo)d</left><top>720</top><width>%(after_logo_half)d</width><height>44</height>
					<font>silo_meta</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloShowcaseLine]</label>
					<shadowcolor>99000000</shadowcolor>
					<visible>!String.IsEmpty(%(chlogo)s) + %(info)s</visible>
				</control>
				<control type="grouplist">
					<left>96</left><top>776</top><width>1728</width><height>40</height>
					<orientation>horizontal</orientation>
					<itemgap>10</itemgap>
					<usecontrolcoords>true</usecontrolcoords>%(badges)s
				</control>
			</control>
			<!-- The clock doesn't move: it fades, faster than its shadow could be seen without it. -->
			<control type="group">
				<visible>%(clock_shown)s</visible>%(clock_moves)s
				<!-- Its right edge is the player's (the time left's below it), 8 px in from the other screens'. -->%(clock)s
			</control>''' % {
        'shown': '%s + $EXP[SiloPlayerFull] + !$EXP[SiloPlayerMoving]' % SHOWN, 'clock_shown': '%s + $EXP[SiloPlayerFull]' % SHOWN,
        'logo_moves': moves(240, 26, 340, 70, drop=0, hidden='!$EXP[SiloPauseScreen]'), 'moves': moves(240, 26, 340, 70, drop=0),
        'clock_moves': moves(240, 0, 0, 70, drop=0, leave=120),
        'info': INFO, 'half': INFO_X - 96 - 24, 'after_logo_half': INFO_X - CATCHUP_LINE_X - 24,
        'text': TEXT, 'clock': clock(1824 - CLOCK_W, indent=16), 'chlogo': CATCHUP_LOGO, 'after_logo': CATCHUP_LINE_X, 'after_logo_w': 1596 - CATCHUP_LINE_X,
        'logo': logo(*TITLE_PLACE, font='silo_osd_title', name_width=1200, name_narrow=(INFO, INFO_X - 96 - 24)).replace('\n\t\t\t', '\n\t\t\t\t'),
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
MARKERS = tuple((name, '99FFFFFF') for name in ('intro', 'recap', 'credits', 'preview'))


def bar():
    """Track, buffered, played, Silo's marker bands, chapter ticks, the handle, the times, and the skip's bubble."""
    place = '<left>%d</left><top>%d</top><width>%d</width><height>%d</height>' % (BAR_X, BAR_TOP, BAR_W, BAR_H)
    middle = BAR_TOP + BAR_H // 2
    out = '''
			<control type="group">
				<visible>%(on)s</visible>%(moves)s
				<control type="image">
					%(place)s
					<texture colordiffuse="33FFFFFF">colors/white.png</texture>
				</control>''' % {'on': '%s + [$EXP[SiloPlayerFull] | %s]' % (SHOWN, ALONE), 'place': place, 'moves': moves(180, 34, 300)}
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
    out += '''
				<control type="label">
					<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>36</height>
					<align>right</align><aligny>center</aligny>
					<font>silo_detail</font>
					<textcolor>%(text)s</textcolor>
					<label>$VAR[SiloPlayerLeft,−,]</label>
					<shadowcolor>99000000</shadowcolor>
				</control>''' % {'x': 1824 - TIME_W, 'y': middle - 18, 'w': TIME_W, 'text': TEXT}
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
				</control>%(bubble)s
			</control>
			''' % {'x': PLAY_X, 'y': middle - PLAY_SIZE // 2, 's': PLAY_SIZE, 'winding': WINDING, 'bx': PLAY_X,
                   'ends': ENDS_TOP, 'text': TEXT, 'bubble': bubble()}
    return out


# The skip's bubble: over the bar, its middle on the handle.
BUBBLE_W, BUBBLE_H, BUBBLE_GAP = 200, 58, 28
BUBBLE_TOP = BAR_TOP - BUBBLE_GAP - BUBBLE_H
# How far the skip is, in a small dark pill over the bubble (it reads over any picture).
SKIP_W, SKIP_H, SKIP_GAP = 116, 36, 10


def bubble():
    """Where a skip lands, following the handle, and how far that is. A place per percent, each a short move, so the
    bubble glides along the bar. The places go on a group inside: Kodi checks a control's animation conditions every
    frame, shown or not."""
    places = ''.join('\n\t\t\t\t\t\t<animation effect="slide" end="%d,0" time="140" condition="Integer.IsEqual(Player.SeekBar,%d)">'
                     'Conditional</animation>' % (round(BAR_W * n / 100.0), n) for n in range(1, 101))
    return '''
				<control type="group">
					<left>%(x)d</left><top>%(y)d</top>
					<visible>$EXP[SiloPlayerMoving]</visible>%(moves)s
					<control type="group">%(places)s
						<control type="image">
							<width>%(w)d</width><height>%(h)d</height>
							<texture border="29" colordiffuse="F2EDEDED">silo/pill_29.png</texture>
						</control>
						<control type="label">
							<width>%(w)d</width><height>%(h)d</height>
							<align>center</align><aligny>center</aligny>
							<font>silo_card_title</font>
							<textcolor>FF0F1114</textcolor>
							<label>$VAR[SiloPlayerLanding]</label>
						</control>
						<control type="group">
							<left>%(skip_x)d</left><top>%(skip_y)d</top>
							<!-- Not over a picture of the place (tools/build_youtube.py). -->
							<visible>%(skipped)s + [Player.Seeking + String.IsEmpty(Window(Home).Property(plugin.video.youtube.seek_preview)) + String.IsEmpty(Window(Home).Property(silokodi.seek.picture)) | !Player.Seeking + !String.IsEmpty(Player.SeekOffset)]</visible>
							<control type="image">
								<width>%(sw)d</width><height>%(sh)d</height>
								<texture border="18" colordiffuse="A6000000">silo/pill_18.png</texture>
							</control>
							<control type="label">
								<width>%(sw)d</width><height>%(sh)d</height>
								<align>center</align><aligny>center</aligny>
								<font>silo_detail</font>
								<textcolor>%(text)s</textcolor>
								<label>$VAR[SiloPlayerSkip]</label>
							</control>
						</control>
					</control>
				</control>''' % {'x': BAR_X - BUBBLE_W // 2, 'y': BUBBLE_TOP, 'w': BUBBLE_W, 'h': BUBBLE_H, 'moves': moves(120, 14, 180, leave=140, drop=8, indent=5, strips=False),
                                 'places': places, 'skip_x': (BUBBLE_W - SKIP_W) // 2, 'skip_y': -SKIP_GAP - SKIP_H, 'sw': SKIP_W, 'sh': SKIP_H,
                                 'skipped': SKIPPED, 'text': TEXT}


# How much of the title's colour each of the pause screen's shades has over the page's near-black: together, behind
# the text, about what its full-screen artwork on Home has (Kodi fades a group's pieces one by one, not as a whole).
PAUSE_TINT = 28  # %


def pause_screen():
    """Screen 2: after ten idle seconds paused, what's playing over the frame it stopped on. The title glides up from
    the controls to its place; the rest comes in once it has passed. Each piece has the pause screen's condition
    itself: Kodi plays a control's Visible and Hidden animations only for its own."""
    leaves = '\n\t\t\t\t<animation effect="fade" start="100" end="0" time="180">Hidden</animation>'

    def after(wait):
        return ('\n\t\t\t\t<visible>$EXP[SiloPauseScreen]</visible>'
                '\n\t\t\t\t<animation type="Visible" reversible="false"><effect type="fade" start="0" end="100" time="260" delay="%(wait)d" />'
                '<effect type="slide" start="0,24" end="0,0" time="380" delay="%(wait)d" tween="cubic" easing="out" /></animation>' % {'wait': wait} + leaves)

    def shades(colour):
        """Over the whole frame, most behind the text (make_textures.pause_shade), and at the foot behind the bar."""
        return ''.join('''
				<control type="image">
					<left>0</left><top>%d</top><width>%d</width><height>%d</height>
					<texture colordiffuse="%s">%s</texture>%s
				</control>''' % (top, width, height, colour, texture, fade) for top, width, height, texture, fade in (
            (0, 1920, 1080, 'silo/pause_shade.png', ''),
            (640, 1920, 440, 'silo/scrim_bottom_white.png', '\n\t\t\t\t\t<animation effect="fade" start="70" end="70" time="0" condition="true">Conditional</animation>')))
    glide = 'time="620" tween="cubic" easing="inout"'
    logo_glides = ('\n\t\t\t\t<visible>$EXP[SiloPauseScreen]</visible>\n\t\t\t\t<animation type="Visible" reversible="false">'
                   '<effect type="zoom" start="%s" end="%s" %s /></animation>' % (
                       ','.join(map(str, TITLE_PLACE)), ','.join(map(str, PAUSE_PLACE)), glide)) + leaves
    # A title with no logo keeps its size: from the bottom left of one place to the other's.
    name_glides = '\n\t\t\t\t<visible>$EXP[SiloPauseScreen]</visible>\n\t\t\t\t<animation type="Visible" reversible="false"><effect type="slide" start="%d,%d" end="0,0" %s /></animation>' % (
        TITLE_PLACE[0] - PAUSE_PLACE[0], TITLE_PLACE[1] + TITLE_PLACE[3] - PAUSE_PLACE[1] - PAUSE_PLACE[3], glide) + leaves
    return '''
		<control type="group">
			<visible>%(details)s</visible>
			<!-- The page's near-black, then the title's colour over it. -->
			<control type="group">
				<visible>$EXP[SiloPauseScreen]</visible>
				<animation type="Visible" reversible="false"><effect type="fade" start="0" end="100" time="420" /></animation>%(leaves)s%(dark)s
			</control>
			<control type="group">
				<visible>$EXP[SiloPauseScreen]</visible>
				<animation type="Visible" reversible="false"><effect type="fade" start="0" end="100" time="420" /></animation>%(leaves)s
				<animation effect="fade" start="%(strength)d" end="%(strength)d" time="0" condition="true">Conditional</animation>%(tint)s
			</control>
			<control type="label">%(after_440)s
				<left>120</left><top>150</top><width>900</width><height>32</height>
				<font>silo_badge</font>
				<textcolor>%(dim)s</textcolor>
				<label>YOU'RE WATCHING</label>
			</control>%(logo)s
			<control type="label">%(after_470)s
				<left>120</left><top>404</top><width>900</width><height>50</height>
				<font>silo_row</font>
				<textcolor>%(text)s</textcolor>
				<label>$VAR[SiloPauseLine]</label>
			</control>
			<control type="grouplist">%(after_510)s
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
			<control type="textbox">%(after_550)s
				<left>120</left><top>520</top><width>900</width><height>250</height>
				<font>silo_detail</font>
				<textcolor>%(plot)s</textcolor>
				<label>$INFO[VideoPlayer.Plot]</label>
			</control>
			<!-- Where playback is. -->
			<control type="group">
				<visible>$EXP[SiloPauseScreen]</visible>
				<animation type="Visible" reversible="false"><effect type="fade" start="0" end="100" time="420" /></animation>%(leaves)s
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
					<label>$VAR[SiloPlayerLeft,, left]</label>
				</control>
				<control type="label">
					<left>1000</left><top>980</top><width>800</width><height>36</height>
					<align>right</align>
					<font>silo_detail</font>
					<textcolor>%(dim)s</textcolor>
					<label>$INFO[Player.FinishTime,Ends ,]</label>
				</control>
			</control>
		</control>
		''' % dict({'after_%d' % wait: after(wait) for wait in (440, 470, 510, 550)}, **{
        'leaves': leaves, 'dim': HERO_META, 'text': TEXT, 'plot': TEXT_DIM, 'details': PAUSE_DETAILS, 'strength': PAUSE_TINT,
        'dark': shades(BACKGROUND), 'tint': shades('$VAR[SiloPauseTint]'),
        'logo': logo(*PAUSE_PLACE, font='silo_osd_title', name_width=1200, logo_moves=logo_glides, name_moves=name_glides), 'ratings': ratings('\t\t\t\t')})


# ----- The OSD's audio and subtitle tracks (VideoOSD.xml), in a panel over its buttons as Episodes and Cast are:
# KodiConnectForSilo lists them (its tracks.py). OK switches at once; Down past the last, or Back, goes back to the
# button. Kodi's own settings for each (delay, volume, looking for subtitles) are its last row.
AUDIO_LIST, SUBTITLE_LIST = 7120, 7121
TRACKS_BUTTONS = (('!$EXP[ShowcaseOSD]', 70046), ('$EXP[ShowcaseOSD]', 70063))
TRACK_W, TRACK_H, TRACK_ROWS, TRACK_GAP = 800, 56, 7, 60
TRACKS_TOP = 624
CLOSE_TRACKS = 'ClearProperty(silo.osd.tracks,home)'


def track_list(list_id, left, heading, kind, count, settings, window, sideways):
    """A column: its heading, then the tracks with the current one ticked."""
    prop = 'Window(Home).Property(silo.tracks.%s.%%d.%%s)' % kind
    place = 'Window(Home).Property(silo.tracks.%s.place)' % kind
    items, row = '', 0

    def item(label, detail, onclicks, visible=None):
        # Its place ("row3"), to compare with the current track's: Kodi reads a fixed list's texts again only once
        # a second, a condition every frame, so the tick moves as the track changes.
        return '''
					<item>
						<label>%s</label>
						<label2>%s</label2>
						<property name="place">row%d</property>%s%s
					</item>''' % (label, detail, row, ''.join('\n\t\t\t\t\t\t<onclick%s>%s</onclick>' % (' condition="%s"' % when if when else '', action) for when, action in onclicks),
                             '\n\t\t\t\t\t\t<visible>%s</visible>' % visible if visible else '')
    if kind == 'sub':
        items += item('Off', '', [('', 'NotifyAll(silokodi,tracks.sub.off)')])
        row += 1
    for n in range(1, count + 1):
        label, detail, index = ('$INFO[%s]' % prop % (n, field) for field in ('label', 'detail', 'index'))
        items += item(label, detail, [('', 'NotifyAll(silokodi,tracks.%s.%s)' % (kind, index))], '!String.IsEmpty(%s)' % prop % (n, 'label'))
        row += 1
    row = 99
    items += item(settings, '', [('', CLOSE_TRACKS)] + [(when, 'SetFocus(%d)' % button) for when, button in TRACKS_BUTTONS] + [('', 'ActivateWindow(%s)' % window)])
    lit = 'Control.HasFocus(%d)' % list_id

    def texts(colour, dim, visible):
        return '''
						<control type="image">
							<left>22</left><top>14</top><width>28</width><height>28</height>
							<texture colordiffuse="%(colour)s">OverlayWatched.png</texture>
							<visible>String.IsEqual(ListItem.Property(place),%(place)s)%(and_visible)s</visible>
						</control>
						<control type="label">
							<left>64</left><width>250</width><height>%(h)d</height>
							<aligny>center</aligny>
							<font>silo_card_title</font>
							<textcolor>%(colour)s</textcolor>
							<label>$INFO[ListItem.Label]</label>%(visible)s
						</control>
						<control type="label">
							<left>324</left><width>%(dw)d</width><height>%(h)d</height>
							<align>right</align><aligny>center</aligny>
							<font>silo_detail</font>
							<textcolor>%(dim)s</textcolor>
							<label>$INFO[ListItem.Label2]</label>%(visible)s
						</control>''' % {
            'colour': colour, 'dim': dim, 'place': place, 'h': TRACK_H, 'dw': TRACK_W - 324 - 28,
            'and_visible': ' + ' + visible if visible else '',
            'visible': '\n\t\t\t\t\t\t\t<visible>%s</visible>' % visible if visible else ''}
    back = ''.join('\n\t\t\t\t<onback condition="%s">%d</onback>' % button for button in TRACKS_BUTTONS)
    down = ''.join('\n\t\t\t\t<ondown condition="%s">%d</ondown>' % button for button in TRACKS_BUTTONS)
    return '''
			<control type="label">
				<left>%(hx)d</left><top>560</top><width>%(w)d</width><height>50</height>
				<font>silo_row</font>
				<textcolor>%(text)s</textcolor>
				<label>%(heading)s</label>
			</control>
			<control type="list" id="%(id)d">
				<left>%(x)d</left><top>%(top)d</top><width>%(w)d</width><height>%(lh)d</height>
				<orientation>vertical</orientation>
				<scrolltime tween="cubic" easing="out">200</scrolltime>
				%(sideways)s
				<onup>noop</onup>
				<ondown>%(close)s</ondown>%(down)s
				<onback>%(close)s</onback>%(back)s
				<itemlayout width="%(w)d" height="%(h)d">%(rest)s
				</itemlayout>
				<focusedlayout width="%(w)d" height="%(h)d">
						<control type="image">
							<width>%(w)d</width><height>%(h)d</height>
							<texture border="28" colordiffuse="SkylineFocus">silo/pill_28.png</texture>
							<visible>%(lit)s</visible>
						</control>%(focused)s
				</focusedlayout>
				<content>%(items)s
				</content>
			</control>''' % {
        'hx': left + 10, 'x': left, 'w': TRACK_W, 'h': TRACK_H, 'lh': TRACK_H * TRACK_ROWS, 'top': TRACKS_TOP, 'text': TEXT,
        'heading': heading, 'id': list_id, 'sideways': sideways, 'close': CLOSE_TRACKS, 'back': back, 'down': down,
        'lit': lit, 'rest': texts(TEXT, '99EDEDED', ''),
        'focused': texts('SkylineFocusText', '99000000', lit) + texts(TEXT, '99EDEDED', '!' + lit), 'items': items}


def tracks_panel():
    return '''
		<control type="group">
			<visible>$EXP[SiloVideoPlayer] + !String.IsEmpty(Window(Home).Property(silo.osd.tracks))</visible>
			<include>PlayerStrip</include>%s%s
		</control>
		''' % (
        track_list(AUDIO_LIST, 86, 'Audio', 'audio', 10, 'Audio settings', 'osdaudiosettings',
                   '<onleft>noop</onleft>\n\t\t\t\t<onright>%d</onright>' % SUBTITLE_LIST),
        track_list(SUBTITLE_LIST, 86 + TRACK_W + TRACK_GAP, 'Subtitles', 'sub', 30, 'Subtitle settings', 'osdsubtitlesettings',
                   '<onleft>%d</onleft>\n\t\t\t\t<onright>noop</onright>' % AUDIO_LIST))


TIMER = '''
    <timer>
        <name>silo_pause_screen</name>
        <description>Showcase's pause screen: ten seconds paused with no key pressed closes the OSD so it can show (tools/build_showcase.py)</description>
        <start>%s + Player.Paused + System.IdleTime(%d) + Window.IsActive(videoosd) + !Window.IsActive(1180) + !Window.IsVisible(1195) + !Window.IsVisible(movieinformation) + [%s | System.IdleTime(30)]</start>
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
    ''' % (ON, PAUSE_IDLE, NO_STRIP, ON, VIDEO_PLAYER, PAUSE_DETAILS, PAUSE_IDLE, ON, VIDEO_PLAYER, PAUSE_DETAILS, PAUSE_IDLE, CLEARED, CLEARED)

# A Live TV note showing (KodiConnectForSilo's Coming up next, Skyline's
# window 1182): Back dismisses it, not the channel.
LIVE_NOTE = '!String.IsEmpty(Window(Home).Property(silokodi.next.title))'

# Kodi's Live TV banner showing (Info, a channel change or browsing), and
# not hidden (by Back, or as a channel starts: tools/build_tv.py LIVE_HIDDEN).
LIVE_BANNER = ('[[Player.ShowInfo | Player.ChannelPreviewActive] + '
               '!String.IsEqual(Window(Home).Property(silo.live.hidden),VideoPlayer.ChannelName) + '
               'String.IsEmpty(Window(Home).Property(silokodi.live.switched))]')

PAUSE_BACK_WINDOW = '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_showcase.py: edit that, not this. -->
<!-- Back in the video window (KodiConnectForSilo's player keymap) stops what is playing,
     back to wherever it was started, as Silo's and Netflix's apps do: a film or
     episode, catch-up, BBC iPlayer, YouTube and Live TV alike. Kodi's own Back left
     a film playing behind the menus. Back only dismisses Showcase's pause screen
     when it has shown since the video paused, a Live TV note or Kodi's banner (the
     banner is hidden: Kodi's can only time out, after Display channel info's
     seconds), and a game keeps Kodi's Back. -->
<window type="dialog" id="%(id)d">
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown)">Dialog.Close(%(id)d,true)</onload>
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown) + Player.HasGame">Action(Back)</onload>
    <!-- A video with no pause screen (YouTube, a file), paused with its controls
         showing: Back clears them (the picture as the pause screen's time leaves it). -->
    <onload condition="%(clear)s">SetProperty(silo.pause.clear,1,home)</onload>
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown) + !VideoPlayer.Content(LiveTV) + !Player.HasGame + !%(clear)s">PlayerControl(Stop)</onload>
    <onload condition="!Skin.TimerIsRunning(silo_pause_shown) + VideoPlayer.Content(LiveTV) + !%(note)s + !%(banner)s">PlayerControl(Stop)</onload>
    <onload condition="VideoPlayer.Content(LiveTV) + %(note)s">ClearProperty(silokodi.next.title,home)</onload>
    <onload condition="VideoPlayer.Content(LiveTV) + !%(note)s + %(banner)s">SetProperty(silo.live.hidden,$INFO[VideoPlayer.ChannelName],home)</onload>
    <onload>ClearProperty(silo.tv.fromcard,home)</onload>
    <onload condition="Skin.TimerIsRunning(silo_pause_shown)">Skin.TimerStop(silo_pause_shown)</onload>
    <onload>Dialog.Close(%(id)d,true)</onload>
    <controls />
</window>
''' % {'id': PAUSE_BACK, 'note': LIVE_NOTE, 'banner': LIVE_BANNER, 'clear': CLEAR_ON_BACK}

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
        edit_file(os.path.join(ROOT, 'xml', name), change)

    def seekbar(text):
        # Silo's eyebrow and title give way to Showcase's, and the chrome to the pause screen.
        for label in ('<label>[UPPERCASE]$VAR[SiloPlayerEyebrow][/UPPERCASE]</label>',
                      '<label>$INFO[VideoPlayer.Title]</label>\n\t\t\t\t<shadowcolor>99000000</shadowcolor>'):
            # Silo's eyebrow and title show only with Silo's player (any visible
            # line an earlier build put after them goes).
            text = re.sub(re.escape(label) + r'(\n\t\t\t\t<visible>[^<]*</visible>)*',
                          lambda m: label + '\n\t\t\t\t<visible>Skin.HasSetting(%s)</visible>' % SETTING, text, count=1)
        # Before the bar's track; the shade first, under the rest.
        text = put(text, 'Showcase overlay', overlay() + '\n\t\t\t', '\t\t\t<!-- The bar: track, buffered, played. -->')
        text = put(text, 'Info shade', info_shade() + '\n\t\t\t', '\t\t\t<control type="label">\n\t\t\t\t<left>96</left><top>684</top>')
        text = put(text, 'Info', info() + '\n\t\t\t', '\t\t\t' + block('Showcase overlay')[0])
        text = put(text, 'Showcase shade', shade() + '\n\t\t\t', '\t\t\t' + block('Info')[0])
        return put(text, 'Showcase bar', bar(), "\t\t\t<!-- Showcase's bar. -->", before=False)

    edit('DialogSeekBar.xml', seekbar)
    edit('DialogSeekBar.xml', lambda text: put(text, 'Showcase pause screen', pause_screen(),
                                               "\t\t<!-- Silo Skyline: Silo's player chrome for video."))
    edit('VideoOSD.xml', lambda text: put(text, 'tracks panel', tracks_panel(),
                                          '\t\t<!-- Silo Skyline: Episodes, the playing season over the buttons; OK plays'))
    edit('Timers.xml', lambda text: put(text, 'Showcase timer', TIMER, '</timers>'))
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloPauseBack.xml' % PAUSE_BACK), 'w', encoding='utf-8') as handle:
        handle.write(PAUSE_BACK_WINDOW)
    style = ('\n    <variable name="SkylinePlayerStyle">\n        <value condition="%s">Showcase</value>\n'
             '        <value>Silo</value>\n    </variable>\n    ' % ON)
    edit('Variables.xml', lambda text: put(text, 'Showcase', variables() + style.lstrip(' '), '</includes>'))
    # First in Player (build_frame.skyline_options), above the OSD's auto-close.
    edit('SkinSettings.xml', lambda text: put(text, 'player style', SETTING_BUTTON,
                                               '\t\t\t\t<control type="radiobutton" id="623">'))
    print('Wrote the Showcase player style into DialogSeekBar.xml, VideoOSD.xml, Timers.xml, Variables.xml and SkinSettings.xml')


if __name__ == '__main__':
    main()
