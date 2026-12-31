#!/usr/bin/env python3
"""Write xml/Custom_1174_SiloMenu.xml, the Customise menu page: what Home's bar
shows, and what the viewer's own items in it open.

    python3 tools/build_menu.py

At the top, the bar as Home draws it, with whatever is being changed lit. At
the left, Skyline's own tabs that can be hidden and the viewer's items, which
Right moves; at the right, the chosen item: what it opens, its name, its icon,
the rows on its page (each renamed, restyled, moved or taken out where it is)
and its submenu, which opens in the same place. Under them, what the power
button opens (build_power.py): its entries at the right, each switched on or
off and moved, with the viewer's own among them.

The tabs are skin settings, so they work without KodiConnectForSilo. The items
are its: it keeps the menu, hands it over as Home properties (silokodi.menu.*,
its menu.py) and does each press (mode=menu&do=...), so a change shows here and
on Home at once and nothing reloads. The ids of the items' controls are known
to it, as it puts the focus where a change leaves it (menu.line_id).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_home import (MUSIC_SHOWN, MUSIC_THERE, BAR_GAP, BAR_LEFT, BAR_RIGHT, BAR_TABS, BAR_TEXT, CAMERAS_SHOWN, CUSTOM_ICON_W, CUSTOM_SLOTS,  # noqa: E402
                        CUSTOM_SUB_MAX, HIDE_RECENTS, HIDE_REQUESTS, HIDE_TV, HIDE_MUSIC, HIDE_YOUTUBE, HOUSE_SHOWN, MENU_BACK, TAB_ICONS,
                        TAB_LABELS, WIDGETS, YOUTUBE_LABEL, YOUTUBE_SHOWN, YOUTUBE_WIDTH, custom_label, custom_prop,
                        custom_shown, custom_width, prop, tab_shown, tab_width)
from build_power import SLOTS, is_entry, power_prop, there as entry_there  # noqa: E402
from skyline_common import (HINT_DIM, ROOT, SAFE_X, TEXT, TEXT_DIM, YOUTUBE_TV, empty_message,  # noqa: E402
                            write_section)

WINDOW = 1174  # menu.EDITOR
START, END = '    <!-- Silo Skyline menu editor (tools/build_menu.py) -->\n', '    <!-- end Silo Skyline menu editor -->\n'
SILO = 'System.AddonIsEnabled(plugin.video.kodiconnectforsilo)'
CHOSEN = 'silokodi.menu.item'  # the item at the right: its place, from 1
VIEW = 'silokodi.menu.view'    # 'sub' while its submenu shows in place of its settings
COUNT, FULL = prop('silokodi.menu.count'), '!String.IsEmpty(%s)' % prop('silokodi.menu.full')
BLACK = 'FF000000'

PANEL_X, PANEL_W = SAFE_X, 1920 - 2 * SAFE_X
BAR_PANEL_Y, BAR_PANEL_H = 160, 104
MAIN_Y, MAIN_H = 284, 656
SPLIT = PANEL_X + 580
LEFT_X, LEFT_W = PANEL_X + 24, SPLIT - PANEL_X - 48
RIGHT_X, RIGHT_W = SPLIT + 24, PANEL_X + PANEL_W - SPLIT - 48
PAD = 28  # a line's text from its pill's end
LINE_H, PITCH = 60, 62
CAPTION_H = 44  # a caption over a line, part of the line below it: it scrolls into view with that
PART = 44  # an arrow or a cross on a line, and its room

PREVIEW, TABS_LIST = 11700, 11720
TAB_LINES = 11730  # +1 to 5
ITEM_LINES, ADD_ITEM = 11740, 11749  # +1 to 2 (menu.EDITOR * 10)
ITEM_ARROWS = 11750  # +1 and 2: the first item's Down, the second's Up
WAY_BACK = 11770  # +1 and 2 (way_back)
POWER_LINE, POWER_PANE = 11760, 30999
POWER = 'power'  # CHOSEN's value for the power button's menu
POWER_THERE = '!String.IsEmpty(%s)' % prop('silokodi.power.on')


def pane_id(place, sub=False):
    return place * 10000 + (1999 if sub else 999)


def setting_id(place, n):
    """A line of an item's own settings: 1 Opens, 2 Name, 3 In the bar, 4 Shown, 5 Submenu, 6 Delete."""
    return place * 10000 + 500 + n


def line_id(place, sub, n, part=0):
    """A row's line (or a submenu entry's): 0 itself, 1 its cards, 2 up, 3 down, 4 take out. n 9: the line that adds one."""
    return place * 10000 + (1000 if sub else 0) + n * 10 + part


def power_id(n, part=0):
    """A line of the power menu's: 0 itself, 2 up, 3 down, 4 take out (powermenu.PANE). The two after the last: add one,
    and put it back."""
    return 30000 + n * 10 + part


ADD_ENTRY, PUT_BACK = power_id(SLOTS + 1), power_id(SLOTS + 2)


def run(do, place=None, **more):
    query = ''.join('&amp;%s=%s' % pair for pair in ([('item', place)] if place else []) + sorted(more.items()))
    return 'RunPlugin(plugin://plugin.video.kodiconnectforsilo/?mode=menu&amp;do=%s%s)' % (do, query)


def tags(name, actions):
    """<onclick>...: each a string, or (condition, string)."""
    out = ''
    for action in actions if isinstance(actions, (list, tuple)) and not (
            isinstance(actions, tuple) and len(actions) == 2 and isinstance(actions[0], str) and isinstance(actions[1], str)) else [actions]:
        if isinstance(action, tuple):
            out += '\n                        <%s condition="%s">%s</%s>' % (name, action[0], action[1], name)
        else:
            out += '\n                        <%s>%s</%s>' % (name, action, name)
    return out


def to_first(name, targets, condition=''):
    """Focus the first of targets that shows: [(id, when it shows)], None for always."""
    out, before = [], [condition] if condition else []
    for target, shown in targets:
        terms = before + ([shown] if shown else [])
        out.append((' + '.join(terms), 'SetFocus(%d)' % target) if terms else 'SetFocus(%d)' % target)
        if not shown:
            break
        before = before + ['![%s]' % shown]
    return tags(name, out)


def image(x, y, w, h, texture, visible=None, border=None):
    colour, picture = texture
    return '''
                    <control type="image">
                        <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                        <aspectratio>%s</aspectratio>
                        <texture%s colordiffuse="%s">%s</texture>%s
                    </control>''' % (x, y, w, h, 'stretch' if border else 'keep', ' border="%d"' % border if border else '', colour,
                                     picture, '\n                        <visible>%s</visible>' % visible if visible else '')


def text(x, y, w, label, colour, visible=None, font='silo_meta', align='left', h=LINE_H):
    return '''
                    <control type="label">
                        <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                        <align>%s</align><aligny>center</aligny>
                        <font>%s</font>
                        <textcolor>%s</textcolor>
                        <label>%s</label>%s
                    </control>''' % (x, y, w, h, align, font, colour, label,
                                     '\n                        <visible>%s</visible>' % visible if visible else '')


def both(draw, focused):
    """draw(colour, when): once dark on the focused line's white pill, once light."""
    return draw(BLACK, focused) + draw(TEXT, '!' + focused)


def caption(label, w):
    return text(PAD, 0, w - 2 * PAD, '[UPPERCASE]%s[/UPPERCASE]' % label, HINT_DIM, font='silo_badge', h=36)


def pill(w, top, focused, marked=None):
    """A line's white pill while it (or an arrow on it) has focus, and a faint one while it's the item at the right."""
    out = image(0, top, w, LINE_H, (TEXT, 'silo/pill.png'), focused, 30)
    return out + (image(0, top, w, LINE_H, ('2EFFFFFF', 'silo/pill.png'), '!%s + %s' % (focused, marked), 30) if marked else '')


def button(control_id, x, y, w, h, clicks, moves, visible=None, texture=None):
    """A button with nothing of its own to see but, for an arrow, its circle while it has focus."""
    return '''
                    <control type="button" id="%d">
                        <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
                        <label />
                        %s
                        <texturenofocus />%s%s%s
                    </control>''' % (control_id, x, y, w, h,
                                     '<texturefocus colordiffuse="%s">%s</texturefocus>' % texture if texture else '<texturefocus />',
                                     '\n                        <visible>%s</visible>' % visible if visible else '',
                                     tags('onclick', clicks), moves)


def mark(control_id, x, y, icon, focused, possible=None, clicks=(), moves='', faint=True):
    """An arrow or a cross on a line: seen while the line has focus, faint when there's nowhere to go. The button
    itself, unseen, is there whenever it can be used: KodiConnectForSilo focuses the one a move leaves."""
    out = button(control_id, x, y, 40, 40, clicks, moves, possible, ('FF0D0F12', 'silo/round_button.png'))
    # Faint with nowhere to go, dark on the white pill, light in its own dark circle.
    states = [(BLACK, '%s + !Control.HasFocus(%d)' % (focused, control_id) + (' + %s' % possible if possible else '')),
              (TEXT, 'Control.HasFocus(%d)' % control_id)]
    if possible and faint:
        states.append(('4D000000', '%s + ![%s]' % (focused, possible)))
    # The cross fills about a third of its picture, an arrow most of its own.
    size = 56 if icon.endswith('close.png') else 20
    return out + ''.join(image(x + 20 - size // 2, y + 20 - size // 2, size, size, (colour, icon), when) for colour, when in states)


def group(control_id, w, body, visible=None, top=None, h=LINE_H):
    return '''
                <control type="group" id="%d">%s
                    <width>%d</width><height>%d</height>%s%s
                </control>''' % (control_id, '\n                    <top>%d</top>' % top if top is not None else '', w, h,
                                 '\n                    <visible>%s</visible>' % visible if visible else '', body)


# ----- the bar as it will look -----

def lit(control_id):
    return 'ControlGroup(%d).HasFocus()' % control_id


def item_lit(place):
    """The item is what's being changed: its line, or its settings at the right."""
    return '[%s | %s | %s]' % (lit(ITEM_LINES + place + 100), lit(pane_id(place)), lit(pane_id(place, True)))


def preview():
    def piece(w, body, visible, when):
        shown = '\n                    <visible>%s</visible>' % visible if visible else ''
        light = image(0, 0, w, 60, (TEXT, 'silo/pill.png'), when, 30) if when else ''
        return '''
                <control type="group">
                    <width>%d</width><height>60</height>%s%s%s
                </control>''' % (w, shown, light, body)

    def picture(w, icon, when=None):
        x = (w - 32) // 2
        if not when:
            return image(x, 14, 32, 32, (BAR_TEXT, icon))
        return image(x, 14, 32, 32, (BLACK, icon), when) + image(x, 14, 32, 32, (BAR_TEXT, icon), '!' + when)

    def name(w, label, when=None):
        def draw(colour, visible):
            return text(0, 0, w, label, colour, visible, 'silo_tab', 'center')
        return draw(BLACK, when) + draw(BAR_TEXT, '!' + when) if when else draw(BAR_TEXT, None)

    out = piece(60, picture(60, 'icons/search.png'), None, None)
    for page in BAR_TABS:
        number = [key for key, *_ in TABS].index(page) + 1 if page in [key for key, *_ in TABS] else 0
        when = lit(TAB_LINES + number + 100) if number else None
        width = tab_width(page)
        out += piece(width, picture(width, TAB_ICONS[page], when) if page in TAB_ICONS else name(width, TAB_LABELS[page], when),
                     tab_shown(page), when)
    when = lit(TAB_LINES + 4 + 100)
    out += piece(YOUTUBE_WIDTH, name(YOUTUBE_WIDTH, YOUTUBE_LABEL, when), YOUTUBE_SHOWN, when)
    for slot in range(CUSTOM_SLOTS):
        when, icon = item_lit(slot + 1), custom_prop(slot, 'icon')
        out += piece(CUSTOM_ICON_W, picture(CUSTOM_ICON_W, '$INFO[%s]' % icon, when),
                     '%s + !String.IsEmpty(%s)' % (custom_shown(slot), icon), when)
        # As wide as its name, as in the bar: only a button can be, one that never takes focus here.
        out += '''
                <control type="button">
                    <visible>%s + String.IsEmpty(%s)</visible>
                    <width max="%d">auto</width><height>60</height>
                    <enable>false</enable>
                    <label>$VAR[%s]</label>
                    <font>silo_tab</font>
                    <textoffsetx>24</textoffsetx>
                    <align>center</align><aligny>center</aligny>
                    <disabledcolor>$VAR[SiloMenuName%d]</disabledcolor>
                    <texturefocus />
                    <texturenofocus border="30" colordiffuse="$VAR[SiloMenuPill%d]">silo/pill.png</texturenofocus>
                </control>''' % (custom_shown(slot), icon, custom_width(), custom_label(slot), slot + 1, slot + 1)
    when = lit(TAB_LINES + 5 + 100)
    out += piece(60, picture(60, TAB_ICONS['music'], when), MUSIC_SHOWN, when)
    out += piece(60, picture(60, 'silo/camera_icon.png'), CAMERAS_SHOWN, None)
    out += piece(60, picture(60, 'silo/house_icon.png'), HOUSE_SHOWN, None)
    when = '[%s | %s]' % (lit(POWER_LINE + 100), lit(POWER_PANE))
    out += piece(60, picture(60, 'icons/settings.png'), None, None) + piece(60, picture(60, 'icons/power.png', when), None, when)
    return '''
        <!-- Home's bar as it will look: its own room and widths, so one too full for it is cut off here as it scrolls there. -->
        <control type="grouplist" id="%d">
            <left>%d</left><top>%d</top><width>%d</width><height>60</height>
            <orientation>horizontal</orientation>
            <align>center</align>
            <itemgap>%d</itemgap>%s
        </control>''' % (PREVIEW, BAR_LEFT, BAR_PANEL_Y + 22, BAR_RIGHT - BAR_LEFT, BAR_GAP, out)


# ----- the left: tabs and items -----

# Skyline's tabs that can be hidden: (page, name, icon, the skin setting that hides it, when it's there to hide).
TABS = (('recents', 'Recents', TAB_ICONS['recents'], HIDE_RECENTS, '!String.IsEmpty(%s)' % prop('silo.recents.1.path')),
        ('requests', 'Requests', 'silo/bar_sparkle.png', HIDE_REQUESTS, 'System.HasAddon(plugin.video.kodiconnectforsilo)'),
        ('tv', 'TV', 'silo/bar_tv.png', HIDE_TV, 'PVR.HasTVChannels'),
        ('youtube', YOUTUBE_LABEL, 'silo/bar_play.png', HIDE_YOUTUBE, YOUTUBE_TV),
        ('music', 'Music', TAB_ICONS['music'], HIDE_MUSIC, MUSIC_THERE))


def item_there(place):
    return 'Integer.IsGreaterOrEqual(%s,%d)' % (COUNT, place)


ROOM = '%s + String.IsEmpty(%s)' % (SILO, prop('silokodi.menu.full'))


def left_lines():
    """[(button id, when it shows)] of the left side, top to bottom."""
    return ([(TAB_LINES + n, shown) for n, (_, _, _, _, shown) in enumerate(TABS, 1)]
            + [(ITEM_LINES + place, item_there(place)) for place in range(1, CUSTOM_SLOTS + 1)] + [(ADD_ITEM, ROOM), (POWER_LINE, POWER_THERE)])


def up_down(control_id):
    lines = left_lines()
    at = [line for line, _ in lines].index(control_id)
    return to_first('onup', lines[:at][::-1]) + to_first('ondown', lines[at + 1:])


def to_item():
    """Right: the chosen item's settings, or its submenu while that shows; the power menu's entries while they do."""
    out = tags('onright', [('String.IsEqual(%s,%s)' % (prop(CHOSEN), POWER), 'SetFocus(%d)' % POWER_PANE)])
    for place in range(1, CUSTOM_SLOTS + 1):
        here = 'String.IsEqual(%s,%d) + %s' % (prop(CHOSEN), place, item_there(place))
        out += tags('onright', [(here, 'SetFocus(%d)' % setting_id(place, 1))])
    return out


def switch(x, y, on):
    return image(x, y, 58, 29, (TEXT, 'silo/switch_on.png'), on) + image(x, y, 58, 29, (TEXT, 'silo/switch_off.png'), '![%s]' % on)


def dark_switch(x, y, on, focused):
    """A line's switch, dark on its white pill."""
    return ''.join(image(x, y, 58, 29, (colour, 'silo/switch_%s.png' % state), '%s + %s' % (when, shows))
                   for colour, when in ((BLACK, focused), (TEXT, '!' + focused))
                   for state, shows in (('on', on), ('off', '![%s]' % on)))


def left_side():
    y = MAIN_Y + 20
    out = text(LEFT_X + PAD, y, LEFT_W - PAD, "[UPPERCASE]Skyline's tabs[/UPPERCASE]", HINT_DIM, font='silo_badge', h=36)
    y += 36
    body = ''
    for n, (_, label, icon, hide, shown) in enumerate(TABS, 1):
        control_id = TAB_LINES + n
        focused = 'Control.HasFocus(%d)' % control_id
        body += group(control_id + 100, LEFT_W, pill(LEFT_W, 0, focused)
                      + both(lambda c, when: image(PAD, 14, 32, 32, (c, icon), when) + text(PAD + 52, 0, 300, label, c, when), focused)
                      + dark_switch(LEFT_W - PAD - 58, 15, '!Skin.HasSetting(%s)' % hide, focused)
                      + button(control_id, 0, 0, LEFT_W, LINE_H, 'Skin.ToggleSetting(%s)' % hide, up_down(control_id) + to_item()),
                      shown)
    # Those not here (no TV channels, no YouTube) leave no gap: a grouplist closes it, the items below following.
    items = ''
    for place in range(1, CUSTOM_SLOTS + 1):
        slot, control_id = place - 1, ITEM_LINES + place
        arrow_id = ITEM_ARROWS + place
        focused = lit(control_id + 100)
        two = item_there(2)
        chosen = 'String.IsEqual(%s,%d) + [%s | %s]' % (prop(CHOSEN), place, lit(pane_id(place)), lit(pane_id(place, True)))
        icon = custom_prop(slot, 'icon')
        moves = up_down(control_id) + tags('onright', [(two, 'SetFocus(%d)' % arrow_id), ('![%s]' % two, 'SetFocus(%d)' % setting_id(place, 1))])
        chooses = tags('onfocus', ['SetProperty(%s,%d,home)' % (CHOSEN, place), 'ClearProperty(%s,home)' % VIEW])
        moves += chooses
        arrows = ''
        for direction, x in (('up', LEFT_W - 16 - 2 * PART), ('down', LEFT_W - 16 - PART)):
            texture = 'silo/arrow_%s.png' % direction
            if (direction == 'down') == (place == 1):
                arrows += mark(arrow_id, x, 10, texture, focused, two, run('move', place, by=direction),
                               up_down(control_id) + tags('onleft', 'SetFocus(%d)' % control_id)
                               + tags('onright', 'SetFocus(%d)' % setting_id(place, 1)) + chooses, faint=False)
            else:
                arrows += image(x + 10, 20, 20, 20, ('4D000000', texture), '%s + %s' % (focused, two))
        body_line = pill(LEFT_W, 0, focused, chosen) + both(
            lambda c, when: image(PAD, 14, 32, 32, (c, '$INFO[%s]' % icon), '%s + !String.IsEmpty(%s)' % (when, icon))
            + image(PAD, 14, 32, 32, (c, 'silo/bar_list.png'), '%s + String.IsEmpty(%s)' % (when, icon))
            + text(PAD + 52, 0, 270, '$INFO[%s]' % custom_prop(slot, 'name'), c, when), focused)
        body_line += text(LEFT_W - PAD - 150, 0, 150, '$VAR[SiloMenuItem%d]' % place, HINT_DIM, '!' + focused, 'silo_detail', 'right')
        body_line += button(control_id, 0, 0, LEFT_W, LINE_H, 'SetFocus(%d)' % setting_id(place, 1), moves) + arrows
        items += group(control_id + 100, LEFT_W, body_line, item_there(place))
    focused = 'Control.HasFocus(%d)' % ADD_ITEM
    items += group(ADD_ITEM + 100, LEFT_W, pill(LEFT_W, 0, focused) + both(
        lambda c, when: text(PAD, 0, 32, '+', c, when, align='center') + text(PAD + 52, 0, 400, 'Add an item', c, when), focused)
        + button(ADD_ITEM, 0, 0, LEFT_W, LINE_H, run('add'), up_down(ADD_ITEM) + to_item()), ROOM)
    note = lambda label, when: '''
                <control type="label">
                    <width>%d</width><height>44</height>
                    <textoffsetx>%d</textoffsetx>
                    <aligny>center</aligny>
                    <font>silo_detail</font>
                    <textcolor>%s</textcolor>
                    <label>%s</label>
                    <visible>%s</visible>
                </control>''' % (LEFT_W, PAD, HINT_DIM, label, when)
    yours = '''
                <control type="label">
                    <width>%d</width><height>48</height>
                    <textoffsetx>%d</textoffsetx>
                    <aligny>center</aligny>
                    <font>silo_badge</font>
                    <textcolor>%s</textcolor>
                    <label>[UPPERCASE]Yours[/UPPERCASE]</label>
                </control>''' % (LEFT_W, PAD, HINT_DIM)
    return out + '''
        <control type="grouplist" id="%d">
            <left>%d</left><top>%d</top><width>%d</width><height>%d</height>
            <orientation>vertical</orientation>
            <itemgap>%d</itemgap>%s%s%s%s%s%s
        </control>''' % (TABS_LIST, LEFT_X, y, LEFT_W, MAIN_Y + MAIN_H - 20 - y, PITCH - LINE_H, body, yours, items,
                         note('Your two places are used.', '%s + %s' % (SILO, FULL)),
                         note('Your own items need KodiConnectForSilo.', '!' + SILO), power_button())


def power_button():
    """The power menu's line, under the items, with its own caption."""
    focused = 'Control.HasFocus(%d)' % POWER_LINE
    chosen = 'String.IsEqual(%s,%s) + %s' % (prop(CHOSEN), POWER, lit(POWER_PANE))
    body = caption('The power button', LEFT_W) + pill(LEFT_W, CAPTION_H, focused, chosen)
    body += both(lambda c, when: image(PAD, CAPTION_H + 14, 32, 32, (c, 'icons/power.png'), when)
                 + text(PAD + 52, CAPTION_H, 270, 'Power menu', c, when), focused)
    body += text(LEFT_W - PAD - 150, CAPTION_H, 150, '$INFO[%s] shown' % prop('silokodi.power.shown'), HINT_DIM, '!' + focused,
                 'silo_detail', 'right')
    moves = up_down(POWER_LINE) + tags('onright', 'SetFocus(%d)' % POWER_PANE)
    moves += tags('onfocus', ['SetProperty(%s,%s,home)' % (CHOSEN, POWER), 'ClearProperty(%s,home)' % VIEW])
    body += button(POWER_LINE, 0, CAPTION_H, LEFT_W, LINE_H, 'SetFocus(%d)' % POWER_PANE, moves)
    return group(POWER_LINE + 100, LEFT_W, body, POWER_THERE, h=LINE_H + CAPTION_H)


# ----- the right: the chosen item -----

def pane_line(place, control_id, w, body, moves, clicks, title='', visible=None):
    """A whole line of the right side: a caption over it when it starts a part."""
    top = CAPTION_H if title else 0
    focused = 'Control.HasFocus(%d)' % control_id
    inside = (caption(title, w) if title else '') + pill(w, top, focused) + body(top, focused)
    return group(control_id + 200, w, inside + button(control_id, 0, top, w, LINE_H, clicks, moves), visible, h=LINE_H + top)


def value(label, colour_dim=True):
    """A line's name at the left and what it's set to at the right."""
    def draw(name, setting):
        def body(top, focused):
            return both(lambda c, when: text(PAD, top, 420, name, c, when), focused) + ''.join(
                text(RIGHT_W - PAD - 620, top, 620, setting, c, when, align='right')
                for c, when in ((BLACK, focused), (TEXT_DIM, '!' + focused)))
        return body
    return draw(*label)


def there(place, sub, n):
    return '!String.IsEmpty(%s)' % custom_prop(place - 1, ('sub.%d.name' if sub else 'row.%d.path') % n)


def to_settings(place):
    """Back in an item's submenu: its settings again (WAY_BACK)."""
    return tags('onback', '%d' % (WAY_BACK + place))


def way_back(place):
    """An unseen button between the submenu and the settings: Kodi closes the page on a Back that doesn't name a
    control it can focus there and then, and the settings show a frame later. SetFocus, from here, doesn't mind."""
    return '''
        <control type="button" id="%d">
            <left>-20</left><top>-20</top><width>1</width><height>1</height>
            <texturefocus /><texturenofocus />%s
        </control>''' % (WAY_BACK + place, tags('onfocus', ['ClearProperty(%s,home)' % VIEW, 'SetFocus(%d)' % setting_id(place, 5)]))


def listed_line(place, sub, n, count, above, below):
    """A row on the item's page, or an entry of its submenu: OK on it, then Right to its cards, arrows and cross."""
    slot = place - 1
    title = '' if n > 1 else ('$INFO[%s]' % custom_prop(slot, 'name') + "'s submenu" if sub else 'Rows on its page')
    top = CAPTION_H if title else 0
    main, cards, up, down, cross = (line_id(place, sub, n, part) for part in range(5))
    focused = lit(line_id(place, sub, n, 9))
    of = {'of': 'sub'} if sub else {}
    can_up, can_down = ('true' if n > 1 else 'false'), there(place, sub, n + 1) if n < count else 'false'
    vertical = above + below
    back = to_settings(place) if sub else ''
    x_cross, x_down, x_up = (RIGHT_W - 16 - PART * k for k in (1, 2, 3))
    chip_w = 176
    x_chip = x_up - 12 - chip_w
    first = [(cards, None)] if not sub else [(up, can_up), (down, can_down), (cross, None)]
    drop = lambda targets: [(target, None if shown == 'true' else shown) for target, shown in targets if shown != 'false']
    moves = {
        main: tags('onleft', 'SetFocus(%d)' % (ITEM_LINES + place)) + to_first('onright', drop(first)),
        cards: tags('onleft', 'SetFocus(%d)' % main) + to_first('onright', drop([(up, can_up), (down, can_down), (cross, None)])),
        up: tags('onleft', 'SetFocus(%d)' % (main if sub else cards)) + to_first('onright', drop([(down, can_down), (cross, None)])),
        down: to_first('onleft', drop([(up, can_up), (main if sub else cards, None)])) + tags('onright', 'SetFocus(%d)' % cross),
        cross: to_first('onleft', drop([(down, can_down), (up, can_up), (main if sub else cards, None)])) + tags('onright', 'noop')}
    moves = {key: found + vertical + back for key, found in moves.items()}
    name = '$INFO[%s]' % custom_prop(slot, ('sub.%d.name' if sub else 'row.%d.title') % n)
    room = (RIGHT_W - 2 * PAD - 48 - chip_w - 3 * PART - 24) if not sub else 460
    out = (caption(title, RIGHT_W) if title else '') + pill(RIGHT_W, top, focused)
    out += both(lambda c, when: text(PAD, top, 40, '$NUMBER[%d]' % n, '99000000' if c == BLACK else HINT_DIM, when)
                + text(PAD + 48, top, room, name, c, when), focused)
    if sub:
        out += ''.join(text(RIGHT_W - PAD - 480 - shift, top, 480, '$INFO[%s]' % custom_prop(slot, 'sub.%d.opens' % n), c, when,
                            'silo_detail', 'right')
                       for c, when, shift in (('99000000', focused, 3 * PART), (HINT_DIM, '!' + focused, 0)))
    out += button(main, 0, top, RIGHT_W, LINE_H, run('list_change', place, n=n, **of), moves[main])
    if not sub:
        # How its cards are drawn: at the line's end, or beside the arrows while the line has focus.
        label = '$INFO[%s]' % custom_prop(slot, 'row.%d.cards' % n)
        has = 'Control.HasFocus(%d)' % cards
        for x, colour, when, texture in ((RIGHT_W - PAD - chip_w, TEXT_DIM, '!' + focused, (HINT_DIM, 'silo/chip_ring.png')),
                                         (x_chip, BLACK, '%s + !%s' % (focused, has), ('99000000', 'silo/chip_ring.png')),
                                         (x_chip, TEXT, has, ('FF0D0F12', 'silo/chip.png'))):
            out += image(x, top + 10, chip_w, 40, texture, when, 20) + text(x, top + 10, chip_w, label, colour, when, 'silo_badge', 'center', 40)
        out += button(cards, x_chip, top + 10, chip_w, 40, run('cards', place, n=n), moves[cards])
    for control_id, x, icon, possible, action in (
            (up, x_up, 'silo/arrow_up.png', can_up, run('list_move', place, n=n, by='up', **of)),
            (down, x_down, 'silo/arrow_down.png', can_down, run('list_move', place, n=n, by='down', **of)),
            (cross, x_cross, 'silo/close.png', None, run('list_remove', place, n=n, **of))):
        out += mark(control_id, x, top + 10, icon, focused, None if possible == 'true' else possible, action, moves[control_id])
    return group(line_id(place, sub, n, 9), RIGHT_W, out, there(place, sub, n), h=LINE_H + top)


def add_line(place, sub, count, above, below):
    """Add a row (an entry): while there's room; with the part's caption when it's the only line in it."""
    control_id = line_id(place, sub, 9)
    title = '$INFO[%s]' % custom_prop(place - 1, 'name') + "'s submenu" if sub else 'Rows on its page'
    label = 'Add an entry' if sub else 'Add a row'
    moves = tags('onleft', 'SetFocus(%d)' % (ITEM_LINES + place)) + tags('onright', 'noop') + above + below
    if sub:
        moves += to_settings(place)
    body = lambda top, focused: both(lambda c, when: text(PAD, top, 40, '+', c, when) + text(PAD + 48, top, 600, label, c, when), focused)
    some, room = there(place, sub, 1), '!' + there(place, sub, count)
    clicks = run('list_add', place, **({'of': 'sub'} if sub else {}))
    return (pane_line(place, control_id, RIGHT_W, body, moves, clicks, title, '!' + some)
            + pane_line(place, control_id, RIGHT_W, body, moves, clicks, visible='%s + %s' % (some, room)))


def pane(control_id, body, visible):
    more = 'Container(%d).HasNext' % control_id
    return '''
        <control type="group">
            <visible>%(visible)s</visible>
            <animation effect="fade" start="0" end="100" time="160">Visible</animation>
            <control type="grouplist" id="%(id)d">
                <left>%(x)d</left><top>%(y)d</top><width>%(w)d</width><height>%(h)d</height>
                <orientation>vertical</orientation>
                <scrolltime tween="cubic" easing="out">240</scrolltime>
                <itemgap>%(gap)d</itemgap>%(body)s
            </control>
            <!-- More below. -->
            <control type="image">
                <left>%(cx)d</left><top>%(cy)d</top><width>32</width><height>19</height>
                <texture flipy="true" colordiffuse="%(dim)s">silo/chevron_up.png</texture>
                <visible>%(more)s</visible>
            </control>
        </control>''' % {'visible': visible, 'id': control_id, 'x': RIGHT_X, 'y': MAIN_Y + 20, 'w': RIGHT_W, 'h': MAIN_H - 48,
                     'gap': PITCH - LINE_H, 'body': body, 'cx': RIGHT_X + RIGHT_W // 2 - 16, 'cy': MAIN_Y + MAIN_H - 24,
                     'dim': HINT_DIM, 'more': more}


def right_side(place):
    slot = place - 1
    here = 'String.IsEqual(%s,%d) + %s' % (prop(CHOSEN), place, item_there(place))
    left = tags('onleft', 'SetFocus(%d)' % (ITEM_LINES + place))
    opens, name_line, icon_line, shown_line, sub_line, delete = (setting_id(place, n) for n in range(1, 7))
    rows = [(line_id(place, False, n), there(place, False, n)) for n in range(1, WIDGETS + 1)]
    add_row = (line_id(place, False, 9), '!' + there(place, False, WIDGETS))
    whole = [(opens, None), (name_line, None), (icon_line, None), (shown_line, None)] + rows + [add_row, (sub_line, None)]

    def vertical(control_id):
        at = [line for line, _ in whole].index(control_id)
        return to_first('onup', whole[:at][::-1]) + to_first('ondown', whole[at + 1:])
    icon = custom_prop(slot, 'icon')

    def icon_value(top, focused):
        x = RIGHT_W - PAD - 32
        out = both(lambda c, when: text(PAD, top, 420, 'In the bar', c, when), focused)
        for c, when in ((BLACK, focused), (TEXT_DIM, '!' + focused)):
            out += image(x, top + 14, 32, 32, (c, '$INFO[%s]' % icon), '%s + !String.IsEmpty(%s)' % (when, icon))
            out += text(x - 320, top, 304, 'As an icon', c, '%s + !String.IsEmpty(%s)' % (when, icon), align='right')
            out += text(RIGHT_W - PAD - 320, top, 320, 'As its name', c, '%s + String.IsEmpty(%s)' % (when, icon), align='right')
        return out

    def shown_value(top, focused):
        return (both(lambda c, when: text(PAD, top, 420, 'Shown', c, when), focused)
                + dark_switch(RIGHT_W - PAD - 58, top + 15, 'String.IsEmpty(%s)' % custom_prop(slot, 'hidden'), focused))
    lines = pane_line(place, opens, RIGHT_W, value(('Opens', '$VAR[SiloMenuOpens%d]' % place)), left + tags('onright', 'noop') + vertical(opens),
                      run('opens', place), '$INFO[%s]' % custom_prop(slot, 'name'))
    lines += pane_line(place, name_line, RIGHT_W, value(('Name', '$INFO[%s]' % custom_prop(slot, 'name'))),
                       left + tags('onright', 'noop') + vertical(name_line), run('name', place))
    lines += pane_line(place, icon_line, RIGHT_W, icon_value, left + tags('onright', 'noop') + vertical(icon_line), run('icon', place))
    lines += pane_line(place, shown_line, RIGHT_W, shown_value, left + tags('onright', 'noop') + vertical(shown_line), run('hide', place))
    for n, (control_id, _) in enumerate(rows, 1):
        lines += listed_line(place, False, n, WIDGETS, '', vertical(control_id))
    lines += add_line(place, False, WIDGETS, '', vertical(add_row[0]))
    # The submenu and Delete, side by side.
    half = RIGHT_W // 2 - 8
    last = ''
    entry_lines = [(line_id(place, True, n), there(place, True, n)) for n in range(1, CUSTOM_SUB_MAX + 1)]
    add_entry = (line_id(place, True, 9), '!' + there(place, True, CUSTOM_SUB_MAX))
    # Into the submenu's first line: its button, which can take focus a frame before the view that holds it shows.
    first, some = entry_lines[0]
    into = ['SetProperty(%s,sub,home)' % VIEW, (some, 'SetFocus(%d)' % first), ('!' + some, 'SetFocus(%d)' % add_entry[0])]
    for control_id, x, clicks, body, moves in (
            (sub_line, 0, into,
             lambda c, when: text(PAD, 16, 200, 'Submenu', c, when)
             + text(half - PAD - 260, 16, 260, '$VAR[SiloMenuEntries%d]' % place, c if c == BLACK else TEXT_DIM, when, align='right'),
             left + tags('onright', 'SetFocus(%d)' % delete)),
            (delete, half + 16, run('delete', place), lambda c, when: text(PAD, 16, 400, 'Delete this item', c, when),
             tags('onleft', 'SetFocus(%d)' % sub_line) + tags('onright', 'noop'))):
        focused = 'Control.HasFocus(%d)' % control_id
        inside = pill(half, 16, focused) + both(body, focused)
        inside += button(control_id, 0, 16, half, LINE_H, clicks, moves + vertical(sub_line))
        last += '''
                    <control type="group">
                        <left>%d</left><width>%d</width><height>%d</height>%s
                    </control>''' % (x, half, LINE_H + 16, inside)
    lines += group(line_id(place, False, 0, 8), RIGHT_W, last, h=LINE_H + 16)

    entries = entry_lines + [add_entry]
    sub = ''
    for n, (control_id, _) in enumerate(entry_lines, 1):
        at = n - 1
        sub += listed_line(place, True, n, CUSTOM_SUB_MAX, to_first('onup', entries[:at][::-1]), to_first('ondown', entries[at + 1:]))
    sub += add_line(place, True, CUSTOM_SUB_MAX, to_first('onup', entry_lines[::-1]), '')
    showing_sub = 'String.IsEqual(%s,sub)' % prop(VIEW)
    return (pane(pane_id(place), lines, '%s + !%s' % (here, showing_sub))
            + pane(pane_id(place, True), sub, '%s + %s' % (here, showing_sub)) + way_back(place))


# ----- the right: the power menu -----

def entry_line(n):
    """An entry of the power menu: OK switches one of Skyline's on or off, or changes one of the viewer's own; Right to
    its arrows and, on their own, the cross."""
    main, up, down, cross = (power_id(n, part) for part in (0, 2, 3, 4))
    title = 'What it opens' if n == 1 else ''
    top = CAPTION_H if title else 0
    own, focused = is_entry(n, 'own'), lit(power_id(n, 9))
    can_up, can_down = ('!String.IsEmpty(%s)' % power_prop(n, way) for way in ('up', 'down'))
    # The nearest that applies each way: of a run of entries only three can be missing (build_power.COMES_AND_GOES).
    before = [(power_id(k), entry_there(k)) for k in range(n - 1, max(0, n - 5), -1)]
    after = [(power_id(k), entry_there(k)) for k in range(n + 1, min(SLOTS, n + 4) + 1)]
    after += [(ADD_ENTRY, ENTRY_ROOM), (PUT_BACK, CHANGED)]
    vertical = to_first('onup', before) + to_first('ondown', after)
    moves = {
        main: tags('onleft', 'SetFocus(%d)' % POWER_LINE) + to_first('onright', [(up, can_up), (down, can_down), (cross, own)]),
        up: tags('onleft', 'SetFocus(%d)' % main) + to_first('onright', [(down, can_down), (cross, own)]),
        down: to_first('onleft', [(up, can_up), (main, None)]) + to_first('onright', [(cross, own)]),
        cross: to_first('onleft', [(down, can_down), (up, can_up), (main, None)]) + tags('onright', 'noop')}
    moves = {key: found + vertical for key, found in moves.items()}
    x_end = RIGHT_W - PAD - 58  # a switch's place; the cross goes in the middle of it
    x_down, x_up = x_end - 8 - PART, x_end - 8 - 2 * PART
    icon, name, opens = ('$INFO[%s]' % power_prop(n, field) for field in ('icon', 'name', 'opens'))
    out = (caption(title, RIGHT_W) if title else '') + pill(RIGHT_W, top, focused)
    out += both(lambda c, when: image(PAD, top + 14, 32, 32, (c, icon), when) + text(PAD + 52, top, 460, name, c, when), focused)
    out += ''.join(text(x - 440, top, 440, opens, c, when, 'silo_detail', 'right')
                   for c, when, x in (('99000000', focused, x_up - 16), (HINT_DIM, '!' + focused, RIGHT_W - PAD)))
    out += '''
                    <control type="group">
                        <visible>!%s</visible>%s
                    </control>''' % (own, dark_switch(x_end, top + 15, 'String.IsEmpty(%s)' % power_prop(n, 'hidden'), focused))
    out += button(main, 0, top, RIGHT_W, LINE_H, [('!' + own, run('power_toggle', n=n)), (own, run('power_change', n=n))], moves[main])
    for control_id, x, picture, possible, action in (
            (up, x_up, 'silo/arrow_up.png', can_up, run('power_move', n=n, by='up')),
            (down, x_down, 'silo/arrow_down.png', can_down, run('power_move', n=n, by='down')),
            (cross, x_end + 9, 'silo/close.png', own, run('power_remove', n=n))):
        out += mark(control_id, x, top + 10, picture, focused, possible, action, moves[control_id], faint=control_id != cross)
    return group(power_id(n, 9), RIGHT_W, out, entry_there(n), h=LINE_H + top)


ENTRY_ROOM = 'String.IsEmpty(%s)' % prop('silokodi.power.full')
CHANGED = '!String.IsEmpty(%s)' % prop('silokodi.power.changed')


def power_side():
    lines = [(power_id(n), entry_there(n)) for n in range(1, SLOTS + 1)]
    out = ''.join(entry_line(n) for n in range(1, SLOTS + 1))
    left = tags('onleft', 'SetFocus(%d)' % POWER_LINE) + tags('onright', 'noop')
    for control_id, icon, label, shown, clicks, moves in (
            (ADD_ENTRY, 'silo/bar_star.png', 'Add an entry', ENTRY_ROOM, run('power_add'),
             to_first('onup', lines[::-1]) + to_first('ondown', [(PUT_BACK, CHANGED)])),
            (PUT_BACK, 'icons/infodialogs/update.png', 'Put it back as it was', CHANGED, run('power_reset'),
             to_first('onup', [(ADD_ENTRY, ENTRY_ROOM)] + lines[::-1]))):
        def body(top, focused, icon=icon, label=label):
            sign = (lambda c, when: text(PAD, top, 32, '+', c, when, align='center')) if control_id == ADD_ENTRY else \
                (lambda c, when: image(PAD, top + 14, 32, 32, (c, icon), when))
            return both(lambda c, when: sign(c, when) + text(PAD + 52, top, 600, label, c, when), focused)
        out += pane_line(POWER, control_id, RIGHT_W, body, left + moves, clicks, visible=shown)
    return pane(POWER_PANE, out, 'String.IsEqual(%s,%s) + %s' % (prop(CHOSEN), POWER, POWER_THERE))


# ----- the line at the bottom -----

def help_values():
    def has(*ids):
        found = ' | '.join('Control.HasFocus(%d)' % i for i in ids)
        return '[%s]' % found if len(ids) > 1 else found
    places = range(1, CUSTOM_SLOTS + 1)
    every = lambda pick: [found for place in places for found in pick(place)]
    rows = lambda part: every(lambda p: [line_id(p, False, n, part) for n in range(1, WIDGETS + 1)])
    entries = every(lambda p: [line_id(p, True, n) for n in range(1, CUSTOM_SUB_MAX + 1)])
    return [
        ('Container(%d).HasNext' % PREVIEW, 'The bar is too full, so it scrolls. An icon needs less room than a name. Hiding a tab helps too.'),
        (has(TAB_LINES + 1), 'What you were watching, your channels and the places you opened.'),
        (has(TAB_LINES + 2), 'Find and request movies and shows through Silo.'),
        (has(TAB_LINES + 3), 'Live channels, the guide and catch-up.'),
        (has(TAB_LINES + 4), "Opens the YouTube add-on's own TV screen."),
        (has(TAB_LINES + 5), "Your music add-on's rows, and what's playing."),
        (has(ADD_ITEM), 'A page, an add-on, a folder, a playlist, a channel: anything Kodi can open.'),
        (has(*[ITEM_LINES + p for p in places]) + ' + ' + item_there(2), 'OK changes it. Right moves it along the bar.'),
        (has(*[ITEM_LINES + p for p in places]), 'OK changes it.'),
        (has(*[ITEM_ARROWS + p for p in places]), 'OK moves it along the bar.'),
        (has(*[setting_id(p, 1) for p in places]), 'What OK on it opens. With rows of its own or a submenu, it opens those instead.'),
        (has(*[setting_id(p, 2) for p in places]), 'A longer name than the bar has room for ends in dots.'),
        (has(*[setting_id(p, 3) for p in places]), 'As its name, or as an icon: two icons fit beside every tab.'),
        (has(*[setting_id(p, 4) for p in places]), 'Off: it stays here with its rows and submenu, out of the bar.'),
        (has(*rows(0)), 'OK gives it another name or something else to list. Right: how its cards look, its place, and taking it out.'),
        (has(*rows(1)), 'OK changes how its cards look. Automatic: wide for episodes, posters for the rest.'),
        (has(*every(lambda p: [line_id(p, sub, n, part) for sub, most in ((False, WIDGETS), (True, CUSTOM_SUB_MAX))
                               for n in range(1, most + 1) for part in (2, 3)])), 'OK moves it.'),
        (has(*every(lambda p: [line_id(p, sub, n, 4) for sub, most in ((False, WIDGETS), (True, CUSTOM_SUB_MAX))
                               for n in range(1, most + 1)])), 'OK takes it out.'),
        (has(*every(lambda p: [line_id(p, False, 9)])), 'With rows, the item opens a page of its own, as Movies does.'),
        (has(*[setting_id(p, 5) for p in places]), 'What shows in place of the bar when you press Up on it.'),
        (has(*[setting_id(p, 6) for p in places]), 'Asks first. Its rows and submenu go with it.'),
        (has(*entries), 'OK gives it another name or something else to open. Back returns to the item.'),
        (has(*every(lambda p: [line_id(p, True, 9)])), 'Up to eight. Back returns to the item.'),
        (has(POWER_LINE), 'What the power button opens, in your order, with entries of your own.'),
        (has(ADD_ENTRY), 'A page, an add-on, a folder, a channel or a command, at the top of the menu. Up to eight.'),
        (has(PUT_BACK), 'Asks first. Your own entries go with it.'),
        ('[%s]' % ' | '.join('[%s + %s]' % (has(power_id(n)), is_entry(n, 'own')) for n in range(1, SLOTS + 1)),
         'OK gives it another name or icon, or something else to open. Right moves it or takes it out.'),
        (has(*[power_id(n) for n in range(1, SLOTS + 1)]), 'OK puts it in the menu or leaves it out. Right moves it.'),
        (has(*[power_id(n, part) for n in range(1, SLOTS + 1) for part in (2, 3)]), 'OK moves it.'),
        (has(*[power_id(n, 4) for n in range(1, SLOTS + 1)]), 'OK takes it out.')]


def variables():
    out = '    <variable name="SiloMenuHelp">\n%s        <value>Home changes as you press.</value>\n    </variable>\n' % ''.join(
        '        <value condition="%s">%s</value>\n' % pair for pair in help_values())
    for place in range(1, CUSTOM_SLOTS + 1):
        slot = place - 1
        rows, entries, opens = (custom_prop(slot, field) for field in ('rows', 'entries', 'opens'))
        one = lambda count: 'String.IsEqual(%s,1)' % count
        out += ('    <variable name="SiloMenuName%(p)d">\n        <value condition="%(lit)s">FF000000</value>\n        <value>%(bar)s</value>\n'
                '    </variable>\n'
                '    <variable name="SiloMenuPill%(p)d">\n        <value condition="%(lit)s">%(text)s</value>\n        <value>00FFFFFF</value>\n'
                '    </variable>\n'
                '    <variable name="SiloMenuItem%(p)d">\n        <value condition="!String.IsEmpty(%(hidden)s)">Hidden</value>\n'
                '        <value condition="%(one_row)s">1 row</value>\n        <value condition="!String.IsEmpty(%(rows)s)">$INFO[%(rows)s] rows</value>\n'
                '        <value />\n    </variable>\n'
                '    <variable name="SiloMenuOpens%(p)d">\n        <value condition="%(one_row)s">A page with its row</value>\n'
                '        <value condition="!String.IsEmpty(%(rows)s)">A page with its $INFO[%(rows)s] rows</value>\n'
                '        <value condition="!String.IsEmpty(%(entries)s)">Its submenu</value>\n'
                '        <value condition="!String.IsEmpty(%(opens)s)">$INFO[%(opens)s]</value>\n        <value>Nothing yet</value>\n    </variable>\n'
                '    <variable name="SiloMenuEntries%(p)d">\n        <value condition="%(one_entry)s">1 entry</value>\n'
                '        <value condition="!String.IsEmpty(%(entries)s)">$INFO[%(entries)s] entries</value>\n        <value>None</value>\n'
                '    </variable>\n') % {'p': place, 'lit': item_lit(place), 'bar': BAR_TEXT, 'text': TEXT, 'rows': rows, 'entries': entries,
                                        'opens': opens, 'one_row': one(rows), 'one_entry': one(entries),
                                        'hidden': custom_prop(slot, 'hidden')}
    return out


def build():
    panels = '''
        <include content="SiloPanel"><param name="left">%d</param><param name="top">%d</param><param name="width">%d</param><param name="height">%d</param></include>
        <include content="SiloPanel"><param name="left">%d</param><param name="top">%d</param><param name="width">%d</param><param name="height">%d</param></include>
        <control type="image">
            <left>%d</left><top>%d</top><width>2</width><height>%d</height>
            <texture colordiffuse="1AFFFFFF">colors/white.png</texture>
        </control>''' % (PANEL_X, BAR_PANEL_Y, PANEL_W, BAR_PANEL_H, PANEL_X, MAIN_Y, PANEL_W, MAIN_H, SPLIT, MAIN_Y + 30, MAIN_H - 60)
    none_yet = empty_message(RIGHT_X + PAD, MAIN_Y + 230, RIGHT_W - 2 * PAD, 'Nothing of your own in the bar yet',
                             'Choose Add an item, or hold OK on a folder or an add-on anywhere in Kodi.',
                             '%s + !%s + !String.IsEqual(%s,%s)' % (SILO, item_there(1), prop(CHOSEN), POWER), align='center')
    chosen_gone = 'String.IsEqual(%s,2) + !%s' % (prop(CHOSEN), item_there(2))
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_menu.py: edit that, not this. -->
<window id="%(window)d">
    <defaultcontrol always="true">%(default)d</defaultcontrol>
    <onload>ClearProperty(%(view)s,home)</onload>
    <onload condition="String.IsEmpty(%(chosen)s) | [%(gone)s]">SetProperty(%(chosen_name)s,1,home)</onload>%(focus)s
    <!-- From Home's bar (hold OK on an item) this names the one to open at; chosen here, it only lasts while the page is up. -->
    <!-- And Back returns to the item in the bar: Home focuses it (build_home.menu_onload), wherever it's been moved to. -->
    <onunload condition="!String.IsEmpty(Window(Home).Property(%(from_bar)s))">SetProperty(%(back)s,$INFO[%(chosen_info)s],home)</onunload>
    <onunload>ClearProperty(%(from_bar)s,home)</onunload>
    <onunload>ClearProperty(%(chosen_name)s,home)</onunload>
    <controls>
        <include>SiloPage</include>
        <include content="SiloFrame">
            <param name="title">Customise menu</param>
            <param name="sub">What Home's bar and its power button show, and items of your own.</param>
        </include>%(panels)s%(preview)s%(left)s%(right)s%(none)s
        <control type="group">
            <left>%(x)d</left><top>%(help_y)d</top>
            <control type="image">
                <top>5</top><width>30</width><height>30</height>
                <texture colordiffuse="%(dim)s">silo/icon_info.png</texture>
            </control>
            <control type="label">
                <left>46</left><width>1600</width><height>40</height>
                <aligny>center</aligny>
                <font>silo_detail</font>
                <textcolor>%(dim)s</textcolor>
                <label>$VAR[SiloMenuHelp]</label>
            </control>
        </control>
    </controls>
</window>
''' % {'window': WINDOW, 'default': TABS_LIST, 'view': VIEW, 'chosen': prop(CHOSEN), 'from_bar': 'silokodi.menu.from', 'back': MENU_BACK, 'chosen_info': 'Window(Home).Property(%s)' % CHOSEN, 'chosen_name': CHOSEN, 'gone': chosen_gone,
       # The item it was opened for, else the first line there is.
       'focus': ''.join('\n    <onload condition="String.IsEqual(%s,%d) + %s">SetFocus(%d)</onload>' % (
           prop(CHOSEN), place, item_there(place), ITEM_LINES + place) for place in range(1, CUSTOM_SLOTS + 1))
       + '\n    <onload condition="String.IsEqual(%s,%s) + %s">SetFocus(%d)</onload>' % (prop(CHOSEN), POWER, POWER_THERE, POWER_LINE),
       'panels': panels, 'preview': preview(), 'left': left_side(),
       'right': ''.join(right_side(place) for place in range(1, CUSTOM_SLOTS + 1)) + power_side(), 'none': none_yet,
       'x': PANEL_X + 28, 'help_y': MAIN_Y + MAIN_H + 22, 'dim': TEXT_DIM}


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'Custom_%d_SiloMenu.xml' % WINDOW), 'w', encoding='utf-8') as handle:
        handle.write(build())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), START, END, START + variables() + END, '</includes>')
    print('Wrote xml/Custom_%d_SiloMenu.xml and its variables in xml/Variables.xml' % WINDOW)
