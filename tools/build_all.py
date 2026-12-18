#!/usr/bin/env python3
"""Rebuild every generated skin file, in the one order that works:

    python3 tools/build_all.py

Each builder writes its own XML and its own section of the shared files
(xml/Variables.xml, Timers.xml, Font.xml), between its marker comments
(tools/skyline_common.py): a section is replaced where it is, so a builder
run alone touches only its own lines. Three passes over everything the
builders wrote go last, in this order: build_colours rewrites colour values,
scroll_gaps gives every scrolling label a gap, and tidy_conditions turns
"!!x" into "x". Then every file must parse, every move must name a control
in its window (check_moves.py), and every control id in a condition, font,
variable, include and list item property read must exist (check_refs.py).
Textures (make_textures.py, make_rating_logos.swift) and art (make_art.py)
are separate and rarely change.
"""
import glob
import os
import subprocess
import sys
import xml.etree.ElementTree as ElementTree

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
BUILDERS = ('build_home', 'build_info', 'build_browse', 'build_search', 'build_upnext', 'build_shortcuts',
            'build_options', 'build_glass', 'build_frame', 'build_library', 'build_person', 'build_favourites', 'build_tv', 'build_hub', 'build_sports', 'build_requests', 'build_showcase', 'build_addons', 'build_playback', 'build_coreelec', 'build_youtube', 'build_cameras', 'build_multiview', 'build_house',
            'build_colours', 'scroll_gaps', 'tidy_conditions')


def main():
    for name in BUILDERS:
        result = subprocess.run([sys.executable, os.path.join(TOOLS, name + '.py')], cwd=ROOT,
                                capture_output=True, text=True)
        if result.returncode:
            sys.stderr.write('%s failed:\n%s%s' % (name, result.stdout, result.stderr))
            return 1
    # Every skin file must still parse (Kodi skips a window that doesn't).
    broken = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'xml', '*.xml'))):
        try:
            ElementTree.parse(path)
        except ElementTree.ParseError as error:
            broken.append('%s: %s' % (os.path.relpath(path, ROOT), error))
    if broken:
        sys.stderr.write('Not well-formed:\n  %s\n' % '\n  '.join(broken))
        return 1
    # Every move must name a control in its window (a wrong id is a dead key press),
    # and every condition, font, variable and item property something that exists.
    for script, heading in (('check_moves.py', 'Moves to missing controls'),
                            ('check_refs.py', 'Names of things that don\'t exist')):
        check = subprocess.run([sys.executable, os.path.join(TOOLS, script)], cwd=ROOT,
                               capture_output=True, text=True)
        if check.returncode:
            sys.stderr.write('%s:\n%s' % (heading, check.stderr))
            return 1
        # Notes that don't fail the build (check_refs.py: an allowance no longer needed).
        sys.stdout.write(''.join(line + '\n' for line in check.stdout.splitlines()
                                 if line.startswith(script + ':')))
    print('Rebuilt the skin (%d builders); every xml/*.xml parses; every move names a control; '
          'every name points at something.' % len(BUILDERS))
    return 0


if __name__ == '__main__':
    sys.exit(main())
