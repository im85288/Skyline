#!/usr/bin/env python3
"""Live TV's raised glass (tools/glass.py) in two hand-written files: behind
channel number entry (Includes_PVR.xml) and behind notices while live TV, or a
match's clips before it, is full screen (DialogNotification.xml, which keeps its usual panel elsewhere).
Each piece sits between marker comments and is rewritten on every build."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import ROOT, edit_file, write_section  # noqa: E402
from glass import GLASS, GLASS_TEXT, LIVE_OR_CLIPS, raised_glass  # noqa: E402

# Channel number entry: the number on a small card in the middle of the screen.
NUMBER_W, NUMBER_H = 300, 180
NUMBER = ('\n\t\t<!-- Silo glass: number -->' +
          raised_glass((1920 - NUMBER_W) // 2, (1080 - NUMBER_H) // 2, NUMBER_W, NUMBER_H, GLASS,
                       '!String.IsEmpty(PVR.ChannelNumberInput)', indent='\t\t') +
          '\n\t\t<!-- end Silo glass: number -->')

# A notice over live TV: the panel's size (640 x 128) in the banner's glass.
NOTICE = ('\n\t\t\t<!-- Silo glass: notice -->' +
          raised_glass(0, 0, 640, 128, GLASS_TEXT, LIVE_OR_CLIPS, indent='\t\t\t') +
          '\n\t\t\t<!-- end Silo glass: notice -->')


def patch(name, key, piece, anchor):
    """Puts piece between its markers, or the first time right after anchor."""
    write_section(os.path.join(ROOT, 'xml', name), '<!-- Silo glass: %s -->' % key, '<!-- end Silo glass: %s -->' % key,
                  piece, anchor, before=False)


if __name__ == '__main__':
    patch('Includes_PVR.xml', 'number', NUMBER, '\t<include name="PVRChannelNumberInput">')
    # The usual panel stays everywhere else; the glass goes over it while watching live TV.
    usual = '<visible>![%s]</visible>\n\t\t\t</control>' % LIVE_OR_CLIPS
    edit_file(os.path.join(ROOT, 'xml', 'DialogNotification.xml'), lambda text: re.sub(
        r'(silo/menu_panel\.png</texture>\n\t\t\t)(?:\t<visible>.*</visible>\n\t\t\t)?</control>',
        lambda found: found.group(1) + '\t' + usual, text, count=1))
    patch('DialogNotification.xml', 'notice', NOTICE, usual)
    print('Wrote the raised glass into xml/Includes_PVR.xml and xml/DialogNotification.xml')
