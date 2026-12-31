#!/usr/bin/env python3
"""A vertical list or grid that names nothing below it stops at its end. Kodi
takes Down on the last title of one without an <ondown> back to its first:
some screens did, some didn't. Runs after the builders in build_all.py, over
generated and hand-written files alike. A list with an <ondown> of its own
keeps it (an add-on's lists go round: build_browse.py), and a wraplist is
meant to go round.

    python3 tools/list_ends.py
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# A list's own tags: from its opening to its first layout.
LIST = re.compile(r'<control type="(?:list|panel|fixedlist)"[^>]*>(?:(?!<itemlayout|</control>).)*(?=<itemlayout)', re.S)
VERTICAL = re.compile(r'\n([ \t]*)<orientation>vertical</orientation>')


def with_ends(text):
    def end(match):
        head = match.group(0)
        if '<ondown' in head:
            return head
        return VERTICAL.sub(r'\g<0>\n\g<1><ondown>noop</ondown>', head, count=1)
    return LIST.sub(end, text)


def main():
    changed = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'xml', '*.xml'))):
        text = open(path, encoding='utf-8').read()
        new = with_ends(text)
        if new != text:
            open(path, 'w', encoding='utf-8').write(new)
            changed.append(os.path.basename(path))
    print('List ends: %d files%s' % (len(changed), ' (%s)' % ', '.join(changed) if changed else ''))


if __name__ == '__main__':
    main()
