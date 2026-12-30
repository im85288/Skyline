#!/usr/bin/env python3
"""Write the menu editor for the user's own menu items (Skin Shortcuts).

Skin Shortcuts opens xml/script-skinshortcuts.xml as its management dialog
and acts on its buttons by id: 211 the items, 301 add, 302 delete, 303/304
move, 305 rename, 307 change the action, 313 show or hide, 401 choose what
an item opens and 405 its submenu.

One editor for both of its versions, 2 (Kodi 21's) and 3 (Kodi 22's), which
share those ids and little else:
- 2 reads shortcuts/overrides.xml and the *.DATA.xml files. 312 chooses a
  widget (widgetID picks widget 2 and on), and a button named in
  propertySettings offers that property's values.
- 3 reads shortcuts/menus.xml, widgets.xml and properties.xml, which names the
  buttons that choose a widget; its 312 puts an item back as it was, so
  only 2 may be sent that click. It offers only what menus.xml and
  widgets.xml list, calls a widget's name widgetLabel (widgetName in 2),
  and lists a "New Item" row, saved only once edited, in an empty menu.
A menu made in 2 isn't carried over to 3: it can't read 2's files.

Also writes those files and the editor's variables.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_home import CUSTOM_SLOTS, SHORTCUTS, WIDGETS  # noqa: E402
from skyline_common import HINT_DIM, ROOT, TEXT, TEXT_DIM, empty_message, write_section  # noqa: E402

ITEM = 'Container(211).ListItem'
WIDGET_BUTTON = 9450   # + n: choose widget n
STYLE_BUTTON = 9470    # + n: widget n's card style
STYLES = (('poster', 'Poster'), ('landscape', 'Landscape'))
ICON_BUTTON = 9480     # a submenu entry's icon in its tab's dropdown
# (value, label): the icons a submenu entry can have (Skin Shortcuts lists
# them; its own "None" leaves the default, a list mark).
ICONS = (('silo/menu_default.png', 'List'), ('silo/menu_recommended.png', 'Sparkle'),
         ('silo/menu_browse.png', 'Grid'),
         ('silo/menu_collections.png', 'Collection'), ('silo/play_circle.png', 'Play'),
         ('icons/search.png', 'Search'), ('icons/sidemenu/movies.png', 'Movie'),
         ('icons/sidemenu/tv.png', 'TV'), ('icons/sidemenu/favourites.png', 'Star'))
# The same dialog edits a submenu (group = the item's id), which has no
# widgets or options of its own. Version 2 names the menu in groupname, 3 in
# menuname.
V2 = '!String.IsEmpty(Window.Property(groupname))'
MAIN_MENU = '[String.IsEqual(Window.Property(groupname),mainmenu) | String.IsEqual(Window.Property(menuname),mainmenu)]'


def suffix(n):
    return '' if n == 1 else '.%d' % n


def has_widget(n):
    return '!String.IsEmpty(%s.Property(widgetPath%s))' % (ITEM, suffix(n))


def widget_name(item, n):
    """Widget n's name, in either version."""
    return '$INFO[%s.Property(widgetName%s)]$INFO[%s.Property(widgetLabel%s)]' % (item, suffix(n), item, suffix(n))


# Version 3's "New Item" row in an empty menu: it opens nothing yet.
def unset_row():
    return '[String.IsEmpty(Window.Property(groupname)) + String.IsEmpty(%s.Property(action)) + %s]' % (
        ITEM, ' + '.join('!' + has_widget(n) for n in range(1, WIDGETS + 1)))


def row(control_id, label, value='', onclicks=(), visible='', indent=False, title=''):
    """A row of the right-hand list. A row that starts a section is taller
    and carries the section's title in its top 50 px: a title of its own
    between rows would stop up/down there (Kodi's grouplist stops at any
    control between buttons, even a disabled one)."""
    clicks = ''.join('\n                    <onclick%s>%s</onclick>' % (' condition="%s"' % when if when else '', action)
                     for when, action in onclicks)
    height, top = (120, 50) if title else (70, 0)
    return '''
                <control type="group" id="%(group)d">
                    <width>1060</width><height>%(height)d</height>%(visible)s
                    <control type="label">
                        <left>32</left><width>1000</width><height>44</height>
                        <aligny>bottom</aligny>
                        <font>silo_badge</font>
                        <textcolor>8CEDEDED</textcolor>
                        <label>%(title)s</label>
                    </control>
                    <control type="button" id="%(id)d">
                        <top>%(top)d</top>
                        <include>SiloShortcutButton</include>
                        <label>%(label)s</label>
                        <label2>%(value)s</label2>
                        <textoffsetx>%(offset)d</textoffsetx>%(clicks)s
                        <onleft>211</onleft>
                        <!--MOVES %(id)d-->
                    </control>
                </control>''' % {'id': control_id, 'label': label, 'value': value, 'clicks': clicks,
                                 'offset': 64 if indent else 32, 'title': title, 'height': height, 'top': top,
                                 # The grouplist moves only between children with ids.
                                 'group': control_id + 20000,
                                 'visible': '\n                    <visible>%s</visible>' % visible if visible else ''}


def widget_rows():
    out = ''
    for n in range(1, WIDGETS + 1):
        # Version 2's own chooser (3 opens its own on this button: properties.xml).
        # Widget 1 is the item's own widget properties: no widgetID.
        pick = [(V2, 'ClearProperty(widgetID)' if n == 1 else 'SetProperty(widgetID,%d)' % n), (V2, 'SendClick(312)')]
        shown = MAIN_MENU if n == 1 else '%s + [%s | %s]' % (MAIN_MENU, has_widget(n - 1), has_widget(n))
        out += row(WIDGET_BUTTON + n, 'Widget %d' % n, '$VAR[SiloShortcutWidget%d]' % n, pick, shown,
                   title='WIDGETS' if n == 1 else '')
        out += row(STYLE_BUTTON + n, 'Card style', '$VAR[SiloShortcutStyle%d]' % n,
                   visible='%s + %s' % (MAIN_MENU, has_widget(n)), indent=True)
    return out


def dialog():
    rows = (row(313, 'Status', '$VAR[SiloShortcutStatus]', title='THIS ITEM') +
            row(401, 'Choose what it opens') +
            row(307, 'Action', '$VAR[SiloShortcutAction]') +
            row(305, 'Label', '$INFO[%s.Label]' % ITEM) +
            widget_rows() +
            row(405, 'Submenu', 'Edit', visible=MAIN_MENU, title='OPTIONS') +
            # A submenu entry's icon in its item's dropdown on Home.
            row(ICON_BUTTON, 'Icon', '$VAR[SiloShortcutIcon]', visible='!' + MAIN_MENU, title='OPTIONS'))
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_shortcuts.py: Skin Shortcuts' manager for the
     user's own menu items, in the shared frame. -->
<window>
    <defaultcontrol always="true">211</defaultcontrol>
    <!-- Skin Shortcuts fills the item list just after the window opens, so the
         default focus finds it empty and nothing has focus: the first key
         press was lost. Focus it again once it has items. -->
    <onload>AlarmClock(silo_editor_focus,SetFocus(399),00:01,silent)</onload>
    <include>Animation_DialogPopupOpenClose</include>
    <controls>
        <!-- The shared frame (tools/build_frame.py): a page of its own, as Settings. -->
        <include>SiloPage</include>
        <include content="SiloFrame">
            <param name="title">Customise menu</param>
            <param name="sub">Your items sit after Requests. An item with widgets shows them as rows on its own page.</param>
        </include>
        <include>SiloPanel</include>
        <control type="group">
            <left>74</left><top>96</top>
            <width>1600</width><height>940</height>

            <!-- The items. -->
            <control type="list" id="211">
                <left>36</left><top>140</top>
                <width>560</width><height>504</height>
                <orientation>vertical</orientation>
                <onright>9000</onright>
                <ondown>301</ondown>
                <scrolltime tween="cubic" easing="out">200</scrolltime>
                <itemlayout width="560" height="84">%(item)s
                </itemlayout>
                <focusedlayout width="560" height="84">%(item_focused)s
                </focusedlayout>
            </control>
%(empty)s

            <!-- The menu's own actions, under the items. -->
            <control type="grouplist" id="9010">
                <left>36</left><top>620</top>
                <width>560</width><height>300</height>
                <orientation>vertical</orientation>
                <itemgap>8</itemgap>
                <onup>211</onup>
                <onright>9000</onright>%(actions)s
            </control>

            <!-- The selected item: its settings, widgets and options. -->
            <control type="image">
                <left>618</left><top>130</top><width>2</width><height>770</height>
                <texture colordiffuse="14FFFFFF">colors/white.png</texture>
            </control>
            <control type="grouplist" id="9000">
                <left>644</left><top>120</top>
                <width>1060</width><height>790</height>
                <orientation>vertical</orientation>
                <itemgap>0</itemgap>
                <onleft>211</onleft>
                <scrolltime tween="cubic" easing="out">200</scrolltime>%(rows)s
            </control>
            <!-- The first focus, once the items are in: the list if it has any,
                 else Add (an alarm can't choose; this off-screen button does). -->
            <control type="button" id="399">
                <left>-3000</left><top>0</top><width>10</width><height>10</height>
                <texturefocus /><texturenofocus />
                <onfocus condition="Integer.IsGreater(Container(211).NumItems,0)">SetFocus(211)</onfocus>
                <onfocus condition="!Integer.IsGreater(Container(211).NumItems,0)">SetFocus(301)</onfocus>
            </control>
            <!-- Version 2's widget chooser, clicked by the Widget buttons. -->
            <control type="button" id="312">
                <left>-3000</left><top>0</top><width>10</width><height>10</height>
                <texturefocus /><texturenofocus />
            </control>
        </control>
    </controls>
</window>
''' % {'empty': empty_message(60, 160, 520, 'No items yet', 'Choose Add an item.', '!Integer.IsGreater(Container(211).NumItems,0)', indent=12),
       'rows': rows, 'actions': menu_actions(), 'item': item_layout(False), 'item_focused': item_layout(True)}


def menu_actions():
    """Add, move and delete, beside the items they act on. The menu bar has
    room for CUSTOM_SLOTS items, so Add goes once the main menu has that many
    (a submenu has no such limit), with a note in its place. Add and Delete go
    too while version 3's own "New Item" row waits to be filled in."""
    full = '[%s + Integer.IsGreaterOrEqual(Container(211).NumItems,%d)]' % (MAIN_MENU, CUSTOM_SLOTS)
    out = ''
    for control_id, label, visible in ((301, 'Add an item', '!%s + !%s' % (full, unset_row())),
                                       (303, 'Move up', 'Integer.IsGreater(Container(211).NumItems,1)'),
                                       (304, 'Move down', 'Integer.IsGreater(Container(211).NumItems,1)'),
                                       (302, 'Delete', 'Integer.IsGreater(Container(211).NumItems,0) + !%s' % unset_row())):
        out += '''
                <control type="button" id="%d">
                    <width>560</width><height>68</height>
                    <textoffsetx>28</textoffsetx>
                    <aligny>center</aligny>
                    <font>silo_meta</font>
                    <textcolor>%s</textcolor>
                    <focusedcolor>FF000000</focusedcolor>
                    <texturefocus border="30" colordiffuse="%s">silo/pill.png</texturefocus>
                    <texturenofocus border="30" colordiffuse="14FFFFFF">silo/pill.png</texturenofocus>
                    <label>%s</label>%s
                </control>''' % (control_id, TEXT, TEXT, label, '\n                    <visible>%s</visible>' % visible if visible else '')
    out += '''
                <control type="label">
                    <width>560</width><height>68</height>
                    <textoffsetx>28</textoffsetx>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>%s</textcolor>
                    <label>The menu bar has room for %d items</label>
                    <visible>%s</visible>
                </control>''' % (TEXT_DIM, CUSTOM_SLOTS, full)
    return out


def item_layout(focused):
    """An item: its label, then its widgets or what it opens; dimmed if hidden."""
    pill = ''
    if focused:
        pill = '''
                    <control type="image">
                        <width>560</width><height>84</height>
                        <texture border="30" colordiffuse="%s">silo/pill.png</texture>
                        <visible>Control.HasFocus(211)</visible>
                    </control>
                    <control type="image">
                        <width>560</width><height>84</height>
                        <texture border="30" colordiffuse="2EFFFFFF">silo/pill.png</texture>
                        <visible>!Control.HasFocus(211)</visible>
                    </control>''' % TEXT
    labels = ''
    for selected in ((True, False) if focused else (False,)):
        condition = 'Control.HasFocus(211)' if selected else ('!Control.HasFocus(211)' if focused
                                                                        else '')
        visible = '\n                        <visible>%s</visible>' % condition if condition else ''
        labels += '''
                    <control type="label">
                        <left>28</left><top>8</top><width>504</width><height>38</height>
                        <font>silo_meta</font>
                        <textcolor>%(main)s</textcolor>
                        <label>$INFO[ListItem.Label]</label>%(visible)s
                    </control>
                    <control type="label">
                        <left>28</left><top>44</top><width>504</width><height>32</height>
                        <font>silo_detail</font>
                        <textcolor>%(sub)s</textcolor>
                        <label>$VAR[SiloShortcutDetail]</label>%(visible)s
                    </control>''' % {'main': 'FF000000' if selected else TEXT,
                                     'sub': 'B3000000' if selected else HINT_DIM, 'visible': visible}
    return '''
                    <control type="group">
                        <animation effect="fade" start="100" end="45" time="0" condition="String.IsEqual(ListItem.Property(skinshortcuts-disabled),True)">Conditional</animation>%s%s
                    </control>''' % (pill, labels)


def variables():
    widget = [widget_name('ListItem', n) for n in (1, 2, 3)]
    after = ''.join(name.replace(')]', '), · ,]') for name in widget[1:])
    out = '''    <variable name="SiloShortcutDetail">
        <value condition="String.IsEqual(ListItem.Property(skinshortcuts-disabled),True)">Hidden%(hidden)s</value>
        <value condition="!String.IsEmpty(ListItem.Property(widgetPath))">%(first)s%(after)s</value>
        <value condition="!String.IsEmpty(ListItem.Property(widgetPath.2))">%(second)s%(last)s</value>
        <value condition="!String.IsEmpty(ListItem.Property(widgetPath.3))">%(third)s</value>
        <!-- Version 3 says what the item runs, 2 what kind of thing it is. -->
        <value condition="String.IsEmpty(ListItem.Label2) | String.IsEqual(ListItem.Property(action),noop)">Choose what it opens</value>
        <value condition="!String.IsEmpty(ListItem.Property(action))">$INFO[ListItem.Property(path)]</value>
        <value>$INFO[ListItem.Label2]</value>
    </variable>
    <!-- What OK on the item runs: in version 3 path is only the address in it. -->
    <variable name="SiloShortcutAction">
        <value condition="String.IsEqual(%(item)s.Property(action),noop)">None</value>
        <value condition="!String.IsEmpty(%(item)s.Property(action))">$INFO[%(item)s.Property(action)]</value>
        <value>$INFO[%(item)s.Property(path)]</value>
    </variable>
    <variable name="SiloShortcutStatus">
        <value condition="String.IsEqual(%(item)s.Property(skinshortcuts-disabled),True)">Hidden</value>
        <value>Shown</value>
    </variable>
''' % {'item': ITEM, 'hidden': widget[0].replace(')]', '), · ,]'), 'first': widget[0], 'after': after, 'second': widget[1],
           'last': widget[2].replace(')]', '), · ,]'), 'third': widget[2]}
    out += '    <variable name="SiloShortcutIcon">\n' + ''.join(
        '        <value condition="String.IsEqual(%s.Property(siloIcon),%s)">%s</value>\n' % (ITEM, value, label)
        for value, label in ICONS) + '        <value>Default</value>\n    </variable>\n'
    for n in range(1, WIDGETS + 1):
        s = suffix(n)
        out += '''    <variable name="SiloShortcutWidget%(n)d">
        <value condition="%(has)s">%(name)s</value>
        <value>None</value>
    </variable>
    <variable name="SiloShortcutStyle%(n)d">
        <value condition="String.IsEqual(%(item)s.Property(widgetStyle%(s)s),poster)">Poster</value>
        <value condition="String.IsEqual(%(item)s.Property(widgetStyle%(s)s),landscape)">Landscape</value>
        <value>Auto</value>
    </variable>
''' % {'n': n, 's': s, 'item': ITEM, 'has': has_widget(n), 'name': widget_name(ITEM, n)}
    return out


def overrides():
    settings = ''
    for n in range(1, WIDGETS + 1):
        prop = 'widgetStyle' + suffix(n)
        settings += ('    <propertySettings property="%s" buttonID="%d" title="Card style" />\n'
                     % (prop, STYLE_BUTTON + n))
        for value, label in STYLES:
            settings += '    <property property="%s" label="%s">%s</property>\n' % (prop, label, value)
    settings += '    <propertySettings property="siloIcon" buttonID="%d" title="Icon" />\n' % ICON_BUTTON
    for value, label in ICONS:
        settings += '    <property property="siloIcon" label="%s">%s</property>\n' % (label, value)
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_shortcuts.py: Skin Shortcuts 2 (Kodi 21) reads it. -->
<overrides>
    <!-- Widgets may be playlists. -->
    <widgetPlaylists>True</widgetPlaylists>
    <!-- Silo Skyline's own menu, starting empty: not the menu another skin
         left in Skin Shortcuts' shared files. -->
    <doNotShareMenu />
    <!-- Each widget's card style: Poster or Landscape; Skin Shortcuts' own
         "None" leaves it to what the widget lists (shown as Auto). -->
%s</overrides>
''' % settings


HEADER = '<?xml version="1.0" encoding="UTF-8"?>\n<!-- Generated by tools/build_shortcuts.py: Skin Shortcuts 3 (Kodi 22) reads it. -->\n'


def properties():
    """Version 3's buttons: which widget each Widget row chooses, and the values of the others."""
    def prop(name, values):
        return '    <property name="%s" type="options">\n        <options>\n%s        </options>\n    </property>\n' % (
            name, ''.join('            <option value="%s" label="%s" />\n' % value for value in values))

    def button(control_id, name, heading, more=''):
        return '        <button id="%d" property="%s" heading="%s" showIcons="false"%s />\n' % (control_id, name, heading, more)
    slots = range(1, WIDGETS + 1)
    return HEADER + '<properties>\n%s%s    <buttons>\n%s%s    </buttons>\n</properties>\n' % (
        ''.join(prop('widgetStyle' + suffix(n), STYLES) for n in slots), prop('siloIcon', ICONS),
        ''.join(button(WIDGET_BUTTON + n, 'widget' + suffix(n), 'Widget %d' % n, ' type="widget"').replace(' showIcons="false"', '')
                + button(STYLE_BUTTON + n, 'widgetStyle' + suffix(n), 'Card style') for n in slots),
        button(ICON_BUTTON, 'siloIcon', 'Icon'))


def group(name, label, icon, body, visible=''):
    return '<group name="%s" label="%s" icon="%s"%s>\n%s</group>\n' % (
        name, label, icon, ' visible="%s"' % visible if visible else '', indented(body))


def indented(text, by=4):
    return ''.join(' ' * by + line + '\n' for line in text.splitlines())


def content(source, target='', folder='', icon=''):
    return '<content source="%s"%s />\n' % (source, ''.join(
        ' %s="%s"' % pair for pair in (('target', target), ('folder', folder), ('icon', icon)) if pair[1]))


def shortcut(name, label, icon, action, visible=''):
    return '<shortcut name="%s" label="%s" icon="%s"%s>\n    <action>%s</action>\n</shortcut>\n' % (
        name, label, icon, ' visible="%s"' % visible if visible else '', action)


def addons(target, label, icon):
    return group('addons-' + target, label, icon, '<content source="addons" target="%s" label="%s" />\n' % (target, label))


# The kinds of add-on, as both of version 3's lists offer them. Kodi's own names: 1037 Video add-ons...
ADDON_GROUPS = (addons('video', '$LOCALIZE[1037]', 'DefaultAddonVideo.png')
                + addons('music', '$LOCALIZE[1038]', 'DefaultAddonMusic.png')
                + addons('pictures', '$LOCALIZE[1039]', 'DefaultAddonPicture.png')
                + addons('programs', '$LOCALIZE[10001]', 'DefaultAddonProgram.png'))


def media(kind, label, icon):
    """The video or music library, its playlists and its folders."""
    return group(kind, label, icon,
                 content('nodes', kind) + content('playlists', kind, '$LOCALIZE[136]', 'DefaultPlaylist.png')
                 + content('sources', kind, '$LOCALIZE[20094]', 'DefaultFolder.png'))


def menus():
    """Version 3's menu file: the user's menu, empty until they add to it, and what an item may open (what
    version 2 offers by itself)."""
    common = ''.join(shortcut(*entry) for entry in (
        ('movies', '$LOCALIZE[342]', 'DefaultMovies.png', 'ActivateWindow(Videos,videodb://movies/titles/,return)',
         'Library.HasContent(movies)'),
        ('tvshows', '$LOCALIZE[20343]', 'DefaultTVShows.png', 'ActivateWindow(Videos,videodb://tvshows/titles/,return)',
         'Library.HasContent(tvshows)'),
        ('musicvideos', '$LOCALIZE[20389]', 'DefaultMusicVideos.png',
         'ActivateWindow(Videos,videodb://musicvideos/titles/,return)', 'Library.HasContent(musicvideos)'),
        ('music', '$LOCALIZE[2]', 'DefaultMusicAlbums.png', 'ActivateWindow(Music,library://music/,return)'),
        ('pictures', '$LOCALIZE[1]', 'DefaultPicture.png', 'ActivateWindow(Pictures)'),
        ('games', '$LOCALIZE[15016]', 'DefaultAddonGame.png', 'ActivateWindow(Games)'),
        ('programs', '$LOCALIZE[10001]', 'DefaultAddonProgram.png', 'ActivateWindow(Programs,Addons,return)'),
        ('weather', '$LOCALIZE[8]', 'DefaultAddonWeather.png', 'ActivateWindow(Weather)'),
        ('favourites', '$LOCALIZE[1036]', 'DefaultFavourites.png', 'ActivateWindow(FavouritesBrowser)'),
        ('files', '$LOCALIZE[7]', 'DefaultFolder.png', 'ActivateWindow(FileManager)'),
        ('settings', '$LOCALIZE[5]', 'DefaultAddonService.png', 'ActivateWindow(Settings)')))

    def live(kind, label, window, named):
        return group(kind, label, 'DefaultPVRChannels.png', ''.join(
            shortcut('%s-%s' % (kind, name), '$LOCALIZE[%d]' % string, icon, 'ActivateWindow(%s%s)' % (window, view))
            for name, string, icon, view in (
                ('guide', 19069, 'DefaultPVRGuide.png', 'Guide'), ('channels', 19019, 'DefaultPVRChannels.png', 'Channels'),
                ('recordings', 19017, 'DefaultPVRRecordings.png', 'Recordings')))
            + content('pvr', kind, '$LOCALIZE[%d]' % named), 'PVR.Has%sChannels' % window)
    choices = (group('common', 'Pages', 'DefaultFolder.png', common)
               + media('video', '$LOCALIZE[3]', 'DefaultVideo.png') + media('music', '$LOCALIZE[2]', 'DefaultMusicAlbums.png')
               + live('tv', '$LOCALIZE[19020]', 'TV', 19023) + live('radio', '$LOCALIZE[19021]', 'Radio', 19024)
               + group('pictures', '$LOCALIZE[1]', 'DefaultPicture.png', content('sources', 'pictures'))
               + group('addons', '$LOCALIZE[24001]', 'DefaultAddon.png', ADDON_GROUPS)
               + group('favourites', '$LOCALIZE[1036]', 'DefaultFavourites.png', content('favourites'))
               + group('settings', '$LOCALIZE[5]', 'DefaultAddonService.png', content('settings'))
               + group('commands', 'Power and updates', 'DefaultAddonNone.png', content('commands')))
    return HEADER + '''<menus>
    <!-- container: Home's hidden list of these items, which picks whose submenu shows. -->
    <menu name="mainmenu" container="%d">
        <allow backgrounds="false" />
    </menu>
    <!-- The item list has no menu of its own: every action has a button. -->
    <contextmenu>false</contextmenu>
    <groupings>
%s    </groupings>
</menus>
''' % (SHORTCUTS, indented(choices, 8))


def widgets():
    """What a widget may list, in version 3."""
    def widget(name, label, kind, icon, path, target='videos', visible=''):
        return '<widget name="%s" label="%s" type="%s" target="%s" icon="%s"%s>\n    <path>%s</path>\n</widget>\n' % (
            name, label, kind, target, icon, ' visible="%s"' % visible if visible else '', path)
    rows = (widget('recent-movies', '$LOCALIZE[20386]', 'movies', 'DefaultRecentlyAddedMovies.png',
                   'videodb://recentlyaddedmovies/', visible='Library.HasContent(movies)')
            + widget('recent-episodes', '$LOCALIZE[20387]', 'episodes', 'DefaultRecentlyAddedEpisodes.png',
                     'videodb://recentlyaddedepisodes/', visible='Library.HasContent(tvshows)')
            + widget('inprogress-tvshows', '$LOCALIZE[626]', 'tvshows', 'DefaultInProgressShows.png',
                     'videodb://inprogresstvshows/', visible='Library.HasContent(tvshows)')
            + widget('favourites', '$LOCALIZE[1036]', 'videos', 'DefaultFavourites.png', 'favourites://'))
    return HEADER + '<widgets>\n%s</widgets>\n' % indented(
        rows + media('video', '$LOCALIZE[3]', 'DefaultVideo.png') + media('music', '$LOCALIZE[2]', 'DefaultMusicAlbums.png')
        + group('pictures', '$LOCALIZE[1]', 'DefaultPicture.png', content('sources', 'pictures'))
        + group('addons', '$LOCALIZE[24001]', 'DefaultAddon.png', ADDON_GROUPS))


START, END = '    <!-- Silo Skyline menu editor (tools/build_shortcuts.py) -->\n', '    <!-- end Silo Skyline menu editor -->\n'


def add_variables():
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), START, END, START + variables() + END, '</includes>')


def with_moves(xml):
    """Up and down for each row's button: the next or previous row shown.
    Its button sits in a group (for its section title), so the grouplist's
    own moves never reach it."""
    import re
    ids = [int(found) for found in re.findall(r'<!--MOVES (\d+)-->', xml)]
    for index, control_id in enumerate(ids):
        moves = ''
        for action, others in (('ondown', ids[index + 1:]), ('onup', ids[:index][::-1])):
            skipped = []
            for target in others:
                condition = ' + '.join(['Control.IsVisible(%d)' % (target + 20000)] +
                                       ['!Control.IsVisible(%d)' % (k + 20000) for k in skipped])
                moves += '\n                        <%s condition="%s">SetFocus(%d)</%s>' % (action, condition, target,
                                                                                        action)
                skipped.append(target)
        xml = xml.replace('\n                        <!--MOVES %d-->' % control_id, moves)
    return xml


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'script-skinshortcuts.xml'), 'w', encoding='utf-8') as handle:
        handle.write(with_moves(dialog()))
    files = {'overrides': overrides, 'menus': menus, 'widgets': widgets, 'properties': properties}
    for name, build in files.items():
        with open(os.path.join(ROOT, 'shortcuts', name + '.xml'), 'w', encoding='utf-8') as handle:
            handle.write(build())
    add_variables()
    print('Wrote xml/script-skinshortcuts.xml, %s and their variables in xml/Variables.xml'
          % ', '.join('shortcuts/%s.xml' % name for name in files))
