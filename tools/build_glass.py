#!/usr/bin/env python3
"""Live TV's raised glass (tools/glass.py) in hand-written files: behind
channel number entry (Includes_PVR.xml), and behind notices, the volume and the
play speed while live TV, or a match's clips before it, is full screen
(DialogNotification.xml, Includes.xml, Custom_1110_TempoControl.xml; elsewhere they have the usual panel).
Each piece sits between marker comments and is rewritten on every build."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skyline_common import ROOT, write_section  # noqa: E402
from glass import GLASS, popup_panel, raised_glass  # noqa: E402

# Channel number entry: the number on a small card in the middle of the screen.
NUMBER_W, NUMBER_H = 300, 180
NUMBER = ('\n\t\t<!-- Silo glass: number -->' +
          raised_glass((1920 - NUMBER_W) // 2, (1080 - NUMBER_H) // 2, NUMBER_W, NUMBER_H, GLASS,
                       '!String.IsEmpty(PVR.ChannelNumberInput)', indent='\t\t') +
          '\n\t\t<!-- end Silo glass: number -->')

# The small pop-ups: file, marker and size of each.
POPUPS = (('DialogNotification.xml', 'notice', 640, 136), ('Includes.xml', 'volume', 520, 84),
          ('Custom_1110_TempoControl.xml', 'play speed', 840, 84))


def patch(name, key, piece, anchor):
    """Puts piece between its markers, or the first time right after anchor (None: the markers are there)."""
    write_section(os.path.join(ROOT, 'xml', name), '<!-- Silo glass: %s -->' % key, '<!-- end Silo glass: %s -->' % key,
                  piece, anchor, before=False)


if __name__ == '__main__':
    patch('Includes_PVR.xml', 'number', NUMBER, '\t<include name="PVRChannelNumberInput">')
    for name, key, width, height in POPUPS:
        patch(name, key, '\n\t\t\t<!-- Silo glass: %s -->' % key + popup_panel(0, 0, width, height)
              + '\n\t\t\t<!-- end Silo glass: %s -->' % key, None)
    print('Wrote the raised glass into xml/Includes_PVR.xml, and the panels of '
          + ', '.join(name for name, _, _, _ in POPUPS))
