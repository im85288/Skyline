#!/usr/bin/env python3
"""Write xml/DialogButtonMenu.xml, the power menu as Silo's Apple TV menus:
under the bar's power button, a glass panel, each row an icon and its name,
the focused row a white bar.

    python3 tools/build_power.py

What it lists is KodiConnectForSilo's (its powermenu.py): Skyline's entries,
those the viewer left on in the order they chose, and their own, as Home
properties (silokodi.power.<n>.*), changed on the Customise menu page
(build_menu.py). Without them (the add-on off, or Kodi just started) it's
Skyline's own list, fixed, so the way to switch off is always there.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_home import prop  # noqa: E402
from skyline_common import ROOT, write_section  # noqa: E402

START, END = '    <!-- Silo Skyline power menu (tools/build_power.py) -->\n', '    <!-- end Silo Skyline power menu -->\n'
SLOTS = 24  # powermenu.SLOTS: Skyline's sixteen and eight of the viewer's own
LIST = 9000
ROW_H, WIDTH, INSET = 64, 520, 12
MOST = 13  # rows before it scrolls
ICON, TEXT = 'FFEDEDED', 'FFEDEDED'
ON = prop('silokodi.power.on')
CLOSE = 'Dialog.Close(shutdownmenu)'
# (key, label, icon, what it does: (condition, action) or an action, when it's there). The keys, the order and what's
# plain are powermenu.ENTRIES' too; what depends on how things are at the press is only here.
ENTRIES = (
    ('quit', '$LOCALIZE[13012]', 'icons/back.png', ['Quit()'], ['System.ShowExitButton']),
    ('reload', 'Reload skin', 'icons/infodialogs/update.png', [CLOSE, 'ReloadSkin()'], []),
    ('skin', '$LOCALIZE[20077]', 'icons/infodialogs/configure.png', [CLOSE, 'ActivateWindow(SkinSettings)'], []),
    ('info', '$LOCALIZE[130]', 'icons/infodialogs/info.png', [CLOSE, 'ActivateWindow(SystemInfo)'], []),
    ('files', '$LOCALIZE[7]', 'icons/filemanager.png', [CLOSE, 'ActivateWindow(FileManager)'], []),
    ('settings', '$LOCALIZE[5]', 'icons/settings.png', [CLOSE, 'ActivateWindow(Settings)'], []),
    ('off', '$LOCALIZE[13016]', 'icons/power.png', ['Powerdown()'], ['System.CanPowerDown']),
    # Asks for how long, or stops the one that's running.
    ('timer', '$LOCALIZE[20150]', 'icons/infodialogs/timer.png',
     [('!System.HasAlarm(shutdowntimer)', 'AlarmClock(shutdowntimer,Shutdown())'),
      ('System.HasAlarm(shutdowntimer)', 'CancelAlarm(shutdowntimer)')],
     ['System.CanPowerDown | System.CanSuspend | System.CanHibernate']),
    ('suspend', '$LOCALIZE[13011]', 'icons/power.png', [CLOSE, 'Suspend()'], ['System.CanSuspend']),
    ('hibernate', '$LOCALIZE[13010]', 'icons/power.png', [CLOSE, 'Hibernate()'], ['System.CanHibernate']),
    ('reboot', '$LOCALIZE[13013]', 'icons/infodialogs/update.png', ['Reset()'], ['System.CanReboot']),
    # CoreELEC dual boot (Android on the box's own storage): its script makes the next start Android's, once.
    ('android', 'Reboot to Android', 'icons/infodialogs/update.png',
     ['System.ExecWait("/usr/sbin/rebootfromnand")', 'Reset()'],
     ['System.CanReboot + System.HasAddon(service.coreelec.settings) + System.PathExist(/dev/system)']),
    ('restart', 'Restart Kodi', 'icons/infodialogs/update.png', ['RestartApp()'],
     ['System.Platform.Linux + !System.Platform.Android']),
    ('user', '$LOCALIZE[20126]', 'silo/menu_profile.png', ['dialog.close(all,true)', 'System.LogOff'],
     ['[System.HasLoginScreen | Integer.IsGreater(System.ProfileCount,1)] + System.Loggedon']),
    ('master', '$LOCALIZE[20045]', 'icons/infodialogs/configure.png', ['mastermode'], ['System.HasLocks']),
    ('idle', '$LOCALIZE[13017]', 'icons/infodialogs/timer.png',
     [('!System.IdleShutdownInhibited', 'InhibitIdleShutdown(true)'),
      ('System.IdleShutdownInhibited', 'InhibitIdleShutdown(false)')], ['System.HasShutdown']))
SKINS = ('timer', 'android', 'user', 'master', 'idle')  # done here: KodiConnectForSilo gives them no action
STAY = ('timer', 'idle', 'master')  # the menu stays up, to show what changed
COMES_AND_GOES = ('user', 'master', 'idle')  # the rest are the device's for good, so it hands over only what's there


def power_prop(n, field):
    return prop('silokodi.power.%d.%s' % (n, field))


def is_entry(n, key):
    return 'String.IsEqual(%s,%s)' % (power_prop(n, 'is'), key)


def there(n):
    """Whether there's an nth entry, and it applies as things are (an expression)."""
    return '$EXP[SiloPower%d]' % n


def item(label, icon, key, clicks, visible):
    def click(action):
        return '\n                        <onclick condition="%s">%s</onclick>' % action if isinstance(action, tuple) \
            else '\n                        <onclick>%s</onclick>' % action
    # The second label isn't drawn: Kodi draws a row again only when something of its own changes, and the names of some
    # (SiloPowerLabel) follow the timer and the locks.
    return '''
                    <item>
                        <label>%s</label>
                        <label2>$INFO[System.AlarmPos]$VAR[SiloPowerState]</label2>
                        <icon>%s</icon>
                        <property name="is">%s</property>%s%s
                    </item>''' % (label, icon, key, ''.join(click(action) for action in clicks),
                                  ''.join('\n                        <visible>%s</visible>' % when for when in visible))


def items():
    out = ''
    for n in range(1, SLOTS + 1):
        action = power_prop(n, 'action')
        clicks = [('![%s]' % ' | '.join(is_entry(n, key) for key in STAY), CLOSE)]
        for key, _, _, does, _ in ENTRIES:
            if key in SKINS:
                for step in does:
                    condition, step = step if isinstance(step, tuple) else ('', step)
                    clicks.append((' + '.join(filter(None, (is_entry(n, key), condition))), step))
        clicks.append(('!String.IsEmpty(%s)' % action, '$INFO[%s]' % action))
        # Not one of the viewer's own on the login screen: it could open what the sign-in keeps.
        out += item('$INFO[%s]' % power_prop(n, 'name'), '$INFO[%s]' % power_prop(n, 'icon'), '$INFO[%s]' % power_prop(n, 'is'),
                    clicks, ['!String.IsEmpty(%s) + %s + String.IsEmpty(%s) + ![%s + !System.Loggedon]' % (
                        ON, there(n), power_prop(n, 'hidden'), is_entry(n, 'own'))])
    for key, label, icon, does, when in ENTRIES:
        out += item(label, icon, key, does, ['String.IsEmpty(%s)' % ON] + when)
    return out


def panel():
    """The glass behind the rows, sized to however many show; past MOST with room for the chevron."""
    out = ''
    for rows in range(1, MOST + 2):
        height = 2 * INSET + min(rows, MOST) * ROW_H + (28 if rows > MOST else 0)
        out += '''
            <control type="image">
                <width>%d</width><height>%d</height>
                <texture border="28" colordiffuse="SkylineGlass">silo/menu_panel.png</texture>
                <visible>Integer.%s(Container(%d).NumItems,%d)</visible>
            </control>''' % (WIDTH, height, 'IsGreaterOrEqual' if rows > MOST else 'IsEqual', LIST, rows)
    return out


def layout():
    """A row; the focused one a white rounded bar, as Silo's menus."""
    def row(colour, when=None):
        shown = '\n                        <visible>%s</visible>' % when if when else ''
        return '''
                    <control type="image">
                        <left>28</left><top>16</top><width>32</width><height>32</height>
                        <aspectratio>keep</aspectratio>
                        <texture colordiffuse="%(colour)s">$INFO[ListItem.Icon]</texture>%(shown)s
                    </control>
                    <control type="label">
                        <left>80</left><width>392</width><height>%(h)d</height>
                        <aligny>center</aligny>
                        <font>silo_meta</font>
                        <textcolor>%(colour)s</textcolor>
                        <label>$VAR[SiloPowerLabel]</label>%(shown)s
                    </control>''' % {'colour': colour, 'shown': shown, 'h': ROW_H}
    size = (WIDTH - 2 * INSET, ROW_H)
    focused = 'Control.HasFocus(%d)' % LIST
    return '''
                <itemlayout width="%d" height="%d">%s
                </itemlayout>
                <focusedlayout width="%d" height="%d">
                    <control type="image">
                        <width>%d</width><height>%d</height>
                        <texture border="20" colordiffuse="SkylineFocus">silo/card_landscape_mask.png</texture>
                        <visible>%s</visible>
                    </control>%s
                </focusedlayout>''' % (size + (row(TEXT),) + size + size + (focused, row('SkylineFocusText', focused) + row(TEXT, '!' + focused)))


def variables():
    listed = lambda key: 'String.IsEqual(ListItem.Property(is),%s)' % key
    out = '''    <variable name="SiloPowerLabel">
        <value condition="%s + System.HasAlarm(shutdowntimer)">$LOCALIZE[20151] $INFO[System.AlarmPos,(,)]</value>
        <value condition="%s">$LOCALIZE[20126] $INFO[system.profilename]</value>
        <value condition="%s + System.IsMaster">$LOCALIZE[20046]</value>
        <value condition="%s + System.IdleShutdownInhibited">$LOCALIZE[13018]</value>
        <value>$INFO[ListItem.Label]</value>
    </variable>
    <variable name="SiloPowerState">
        <value condition="System.IsMaster + System.IdleShutdownInhibited">master, idle</value>
        <value condition="System.IsMaster">master</value>
        <value condition="System.IdleShutdownInhibited">idle</value>
        <value />
    </variable>
''' % tuple(listed(key) for key in ('timer', 'user', 'master', 'idle'))
    when = {key: conditions[0] for key, _, _, _, conditions in ENTRIES if key in COMES_AND_GOES}
    for n in range(1, SLOTS + 1):
        out += '    <expression name="SiloPower%d">!String.IsEmpty(%s)%s</expression>\n' % (n, power_prop(n, 'is'), ''.join(
            ' + ![%s + ![%s]]' % (is_entry(n, key), when[key]) for key in COMES_AND_GOES))
    return out


def build():
    return '''<?xml version="1.0" encoding="UTF-8"?>
<!-- Generated by tools/build_power.py: edit that, not this. -->
<window>
    <defaultcontrol always="true">%(list)d</defaultcontrol>
    <include>Animation_DialogPopupOpenClose</include>
    <controls>
        <control type="group">
            <!-- Under the bar's power button, its right edge with the button's. -->
            <left>1200</left><top>136</top>
            <width>%(w)d</width>%(panel)s
            <control type="list" id="%(list)d">
                <left>%(inset)d</left><top>%(inset)d</top>
                <width>%(row_w)d</width><height>%(h)d</height>
                <orientation>vertical</orientation>
                <ondown>noop</ondown>%(layout)s
                <content>%(items)s
                </content>
            </control>
            <!-- More below. -->
            <control type="image">
                <left>%(cx)d</left><top>%(cy)d</top><width>24</width><height>14</height>
                <texture flipy="true" colordiffuse="99FFFFFF">silo/chevron_up.png</texture>
                <visible>Container(%(list)d).HasNext</visible>
            </control>
        </control>
    </controls>
</window>
''' % {'list': LIST, 'w': WIDTH, 'panel': panel(), 'inset': INSET, 'row_w': WIDTH - 2 * INSET, 'h': MOST * ROW_H,
       'layout': layout(), 'items': items(), 'cx': WIDTH // 2 - 12, 'cy': INSET + MOST * ROW_H + 10}


if __name__ == '__main__':
    with open(os.path.join(ROOT, 'xml', 'DialogButtonMenu.xml'), 'w', encoding='utf-8') as handle:
        handle.write(build())
    write_section(os.path.join(ROOT, 'xml', 'Variables.xml'), START, END, START + variables() + END, '</includes>')
    print('Wrote xml/DialogButtonMenu.xml and its variables in xml/Variables.xml')
