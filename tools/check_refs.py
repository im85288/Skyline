#!/usr/bin/env python3
"""Check that what the skin's conditions and labels name exists, as
check_moves.py does for moves. Each of these fails silently on the TV:

- a control id in a window's own conditions and labels (Control.HasFocus(n),
  Control.IsVisible(n), Control.IsEnabled(n), Control.GetLabel(n),
  Container(n), ControlGroup(n)) must be a control in that window, else the
  condition is always false and the label always empty;
- a font must be in every fontset of Font.xml, else Kodi draws it in font13;
- every $VAR, $EXP and include used must be defined;
- a static list's item property that is read must be one its items set:
  Container(n).ListItem.Property(x) anywhere, and ListItem.Property(x) in the
  list's own layouts' conditions or in a condition that holds only while the
  list has focus (a key hint). A property no item sets is always empty, so
  a hint keyed on it never changes.

    python3 tools/check_refs.py
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ElementTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_moves import ID, PARAM_VALUE, ROOT, expanded, includes  # noqa: E402

CONTROL_REF = re.compile(r'\b(?:Control\.(?:HasFocus|IsVisible|IsEnabled|GetLabel)|Container|ControlGroup)\((\d+)\)',
                         re.IGNORECASE)
VAR_USE = re.compile(r'\$(?:ESC)?VAR\[([^\],$]+)')
EXP_USE = re.compile(r'\$EXP\[([^\]$]+)\]')
# An item's property: plain (the focused list's item), or a given list's.
ITEM_PROPERTY = re.compile(r'(?<![\w.])ListItem\.Property\(([^)$]+)\)', re.IGNORECASE)
LIST_PROPERTY = re.compile(r'Container\((\d+)\)\.ListItem(?:\(-?\d+\)|Absolute\(\d+\)|NoWrap\(-?\d+\))?'
                           r'\.Property\(([^)$]+)\)', re.IGNORECASE)

# TEMPORARY: findings fixed on other review branches. Each one still found is
# allowed until those branches are merged; one no longer found is reported,
# so its line can go (then this whole set).
ALLOWED = {
    # review/home: Home.xml's tab pills test focus on ids it doesn't have.
    ('Home.xml', 'id 0'), ('Home.xml', 'id 9203'), ('Home.xml', 'id 9204'), ('Home.xml', 'id 9205'),
    # review/library: the Sports pages' On TV items lack the properties their key hints read.
    ('Custom_1184_SiloSportsHub.xml', 'list 5701 reminded'),
    ('Custom_1186_SiloSports.xml', 'list 5721 play'), ('Custom_1186_SiloSports.xml', 'list 5721 reminded'),
}


def xml_files():
    return sorted(glob.glob(os.path.join(ROOT, 'xml', '*.xml')))


def control_ids(path, raw, defs):
    """(problem key, message) for each control id the window's own text names but doesn't have."""
    ids = set(ID.findall(expanded(raw, defs))) | set(PARAM_VALUE.findall(expanded(raw, defs)))
    for target in sorted(set(CONTROL_REF.findall(raw)) - ids, key=int):
        yield 'id %s' % target, 'names control %s, which it has no control for' % target


def fonts():
    """The font names every fontset has."""
    root = ElementTree.parse(os.path.join(ROOT, 'xml', 'Font.xml')).getroot()
    sets = [set((font.findtext('name') or '').strip().lower() for font in fontset.iter('font'))
            for fontset in root.iter('fontset')]
    return set.intersection(*sets) if sets else set()


def definitions():
    """(variables, expressions, includes) defined anywhere in xml/."""
    variables, expressions, named = set(), set(), set()
    for path in xml_files():
        root = ElementTree.parse(path).getroot()
        variables |= {v.get('name') for v in root.iter('variable') if v.get('name')}
        expressions |= {e.get('name') for e in root.iter('expression') if e.get('name')}
        named |= {i.get('name') for i in root.iter('include') if i.get('name')}
    return variables, expressions, named


def names(root, defined_fonts, variables, expressions, named):
    """(problem key, message) for each font, variable, expression or include used but not defined."""
    used = set()
    for font in root.iter('font'):
        name = (font.text or '').strip()
        if name and '$' not in name and name.lower() not in defined_fonts:
            used.add(('font %s' % name, 'uses font %s, which a fontset lacks (Kodi draws font13)' % name))
    text = ElementTree.tostring(root, encoding='unicode')
    for name in set(VAR_USE.findall(text)) - variables:
        used.add(('var %s' % name, 'uses $VAR[%s], which is not defined' % name))
    for name in set(EXP_USE.findall(text)) - expressions:
        used.add(('exp %s' % name, 'uses $EXP[%s], which is not defined' % name))
    for include in root.iter('include'):
        if include.get('name') or include.get('file'):
            continue  # a definition, or a whole file
        name = (include.get('content') or include.text or '').strip()
        if name and '$' not in name and name not in named:
            used.add(('include %s' % name, 'uses include %s, which is not defined' % name))
    return sorted(used)


def static_lists(root):
    """{list id: (the list, the property names its static items set)}."""
    found = {}
    for control in root.iter('control'):
        content = control.find('content')
        if control.get('id') and content is not None and content.find('item') is not None:
            found[control.get('id')] = (control, {(p.get('name') or '').lower() for item in content.iter('item')
                                                  for p in item.findall('property')})
    return found


def item_properties(root):
    """(problem key, message) for each static list's item property read but never set."""
    lists = static_lists(root)
    if not lists:
        return []
    problems = set()

    def check(list_ids, read, where):
        allowed = set().union(*(lists[i][1] for i in list_ids))
        if read.lower() not in allowed:
            key = 'list %s %s' % ('/'.join(sorted(list_ids)), read)
            problems.add((key, 'reads %s of list %s %s; its items never set it' % (read, '/'.join(sorted(list_ids)),
                                                                                    where)))

    # A given list's item, anywhere.
    text = ElementTree.tostring(root, encoding='unicode')
    for list_id, read in LIST_PROPERTY.findall(text):
        if list_id in lists:
            check([list_id], read, 'by its id')
    # The list's own layouts' conditions.
    for list_id, (control, _) in lists.items():
        for layout in list(control.iter('itemlayout')) + list(control.iter('focusedlayout')):
            for visible in layout.iter('visible'):
                for read in ITEM_PROPERTY.findall(visible.text or ''):
                    check([list_id], read, 'in its layout')
    # Conditions that hold only while static lists have focus (key hints).
    for visible in root.iter('visible'):
        condition = visible.text or ''
        focused = [i for i in lists if re.search(r'(?<!!)Control\.HasFocus\(%s\)' % i, condition, re.IGNORECASE)]
        if focused:
            for read in ITEM_PROPERTY.findall(condition):
                check(focused, read, 'while it has focus')
    return sorted(problems)


def main():
    defs = includes()
    defined_fonts = fonts()
    variables, expressions, named = definitions()
    problems, seen = [], set()
    for path in xml_files():
        name = os.path.basename(path)
        raw = open(path, encoding='utf-8').read()
        root = ElementTree.parse(path).getroot()
        found = names(root, defined_fonts, variables, expressions, named) + item_properties(root)
        if '<window' in raw:
            found += list(control_ids(path, raw, defs))
        for key, message in found:
            if (name, key) in ALLOWED:
                seen.add((name, key))
                continue
            problems.append('%s: %s' % (name, message))
    for name, key in sorted(ALLOWED - seen):
        print('check_refs.py: allowance %s %r is no longer needed' % (name, key))
    if problems:
        sys.stderr.write('\n'.join(problems) + '\n')
        return 1
    print('Every condition, font, variable, include and list item property names something that exists.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
