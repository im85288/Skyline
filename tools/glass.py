"""Live TV's frosted glass, as Sky Stream's banner: one recipe shared by the
banner, the mini guide, the overlay's options sheet, channel number entry and
notices over live TV (tools/build_tv.py, build_options.py, build_glass.py)."""

GLASS = '80485A78'           # the banner's frosted blue-grey (50 per cent)
GLASS_TEXT = 'B3' + GLASS[2:]  # less see-through (70 per cent), for a panel of text

# Shown over live TV only: elsewhere these keep the skin's usual panels.
LIVE = 'VideoPlayer.Content(LiveTV) + Window.IsActive(fullscreenvideo)'
# ... and over the match's clips a live channel gives way to for a while
# (build_catchmeup.py): plain videos to Kodi, still live TV to the viewer.
LIVE_OR_CLIPS = ('Window.IsActive(fullscreenvideo) + '
                 '[VideoPlayer.Content(LiveTV) | !String.IsEmpty(Window(Home).Property(silokodi.cmu.state))]')


def raised_glass(x, y, w, h, fill=GLASS, visible=None, indent='        '):
    """A card of raised glass: a dark hairline just outside, the frosted fill,
    a soft glow down from the top edge and a bright rim."""
    p = indent
    out = '''
%(p)s<control type="group">%(visible)s
%(p)s    <left>%(x)d</left><top>%(y)d</top>
%(p)s    <control type="image">
%(p)s        <left>-2</left><top>-2</top><width>%(w4)d</width><height>%(h4)d</height>
%(p)s        <texture border="8" colordiffuse="8C000000">silo/guide_rim.png</texture>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <texture border="8" colordiffuse="%(fill)s">silo/guide_cell.png</texture>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <left>3</left><top>3</top><width>%(w6)d</width><height>40</height>
%(p)s        <texture flipy="true" colordiffuse="1AFFFFFF">silo/scrim_bottom_white.png</texture>
%(p)s    </control>
%(p)s    <control type="image">
%(p)s        <width>%(w)d</width><height>%(h)d</height>
%(p)s        <texture border="8" colordiffuse="B3E6EEFF">silo/guide_rim.png</texture>
%(p)s    </control>
%(p)s</control>'''
    return out % {'p': p, 'x': x, 'y': y, 'w': w, 'h': h, 'w4': w + 4, 'h4': h + 4, 'w6': w - 6, 'fill': fill,
                  'visible': '\n%s    <visible>%s</visible>' % (p, visible) if visible else ''}


def popup_panel(x, y, w, h, indent='\t\t\t'):
    """The panel of a small pop-up: the skin's usual one, or over live TV (or a
    match's clips before it) the raised glass."""
    p = indent
    return '''
%(p)s<control type="image">
%(p)s	<left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
%(p)s	<texture border="28" colordiffuse="SkylineGlass">silo/menu_panel.png</texture>
%(p)s	<visible>![%(live)s]</visible>
%(p)s</control>''' % {'p': p, 'x': x, 'y': y, 'w': w, 'h': h, 'live': LIVE_OR_CLIPS} + raised_glass(
        x, y, w, h, GLASS_TEXT, LIVE_OR_CLIPS, indent=indent)


def side_panel(x, w, extra=''):
    """The panel down the screen's right side, as Live TV's options, so the picture shows beside it: its slide, a
    click outside it closing the window, and its glass. For the start of a group; extra: more of the group's own tags."""
    return '''			<left>%(x)d</left><top>0</top><width>%(w)d</width><height>1080</height>
			<animation effect="slide" start="%(w)d,0" end="0,0" time="260" tween="cubic" easing="out">WindowOpen</animation>
			<animation effect="slide" start="0,0" end="%(w)d,0" time="200" tween="cubic" easing="in">WindowClose</animation>%(extra)s
			<control type="button">
				<left>-%(x)d</left><top>0</top><width>1920</width><height>1080</height>
				<texturefocus /><texturenofocus />
				<onclick>Action(close)</onclick>
			</control>
			<control type="image">
				<width>%(w)d</width><height>1080</height>
				<texture colordiffuse="SkylineGlass">silo/menu_panel_flat.png</texture>
				<visible>![%(live)s]</visible>
			</control>
			<control type="image">
				<width>%(w)d</width><height>1080</height>
				<texture colordiffuse="SkylineLiveGlassText">colors/white.png</texture>
				<visible>%(live)s</visible>
			</control>
''' % {'x': x, 'w': w, 'live': LIVE_OR_CLIPS, 'extra': extra}
