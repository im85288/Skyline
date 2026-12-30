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
  a hint keyed on it never changes;
- no condition names something Kodi doesn't have (NOT_KODIS): it reads
  false, with nothing in the log. System.HasModalDialog did, so a guard
  "not under a dialog" never held back the guide's focus timer;
- a variable inside a variable shares no test of a window's own lists and
  controls with a texture's colour or a timer: Kodi keeps one answer a frame
  for each test's text there, and those two ask for the window on top. Under
  a menu, Home's artwork, logo and details went (build_home.py own_answers);
- a variable or an expression is defined once. Written outside its section's
  end marker, it is added again by each build, which never comes out the same.

    python3 tools/check_refs.py
"""
import collections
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
# What a test asks of the window it is read for.
OWN_TEST = re.compile(r'\b(?:Container|ListItem|Control|ControlGroup)\b', re.IGNORECASE)
# Names Kodi doesn't have (each reads false, unlogged), with what to use instead.
NOT_KODIS = {'System.HasModalDialog': 'System.HasActiveModalDialog (or System.HasVisibleModalDialog)'}


def not_kodis(raw):
    return [(None, '%s isn\'t Kodi\'s, so it always reads false: use %s' % (wrong, right))
            for wrong, right in NOT_KODIS.items()
            if re.search(r'(?<![\w.])%s(?!\w)' % re.escape(wrong), raw, re.IGNORECASE)]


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


def defined_twice():
    """A message for each variable or expression with more than one definition."""
    seen = collections.Counter((kind, item.get('name')) for path in xml_files()
                               for kind in ('variable', 'expression')
                               for item in ElementTree.parse(path).getroot().iter(kind))
    return ['%s %s is defined %d times' % (kind, name, count) for (kind, name), count in sorted(seen.items()) if count > 1]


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
        list_id = list_id.lstrip('0')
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


def tests(condition, expressions):
    """The parts of a condition that ask about the window's own lists and controls, as Kodi keeps them."""
    while EXP_USE.search(condition):
        condition = EXP_USE.sub(lambda m: '[%s]' % expressions.get(m.group(1), ''), condition)
    parts, depth, part = [], 0, ''
    for letter in condition:
        depth += (letter == '(') - (letter == ')')
        if not depth and letter in '[]|+!':
            parts.append(part)
            part = ''
        else:
            part += letter
    return {p.strip().lower() for p in parts + [part] if OWN_TEST.search(p)}


def shared_answers():
    """A message for each colour or timer that shares tests with variables inside variables."""
    variables, expressions, inside, colours = {}, {}, set(), set()
    for path in xml_files():
        raw = open(path, encoding='utf-8').read()
        colours |= set(re.findall(r'colordiffuse="\$VAR\[(\w+)', raw))
        root = ElementTree.fromstring(raw.encode('utf-8'))
        expressions.update((e.get('name'), e.text or '') for e in root.iter('expression'))
        for variable in root.iter('variable'):
            values = [(v.get('condition') or '', VAR_USE.findall(v.text or '')) for v in variable.findall('value')]
            variables[variable.get('name')] = values
            inside.update(name for _, names_in in values for name in names_in)
    asked = {}
    for colour in colours:
        waiting, seen = [colour], set()
        while waiting:
            name = waiting.pop()
            if name in seen:
                continue
            seen.add(name)
            for condition, names_in in variables.get(name, ()):
                waiting += names_in
                for test in tests(condition, expressions):
                    asked.setdefault(test, 'the colour %s' % colour)
        inside -= seen  # a colour's own are asked by it alone
    for timer in ElementTree.parse(os.path.join(ROOT, 'xml', 'Timers.xml')).getroot().iter('timer'):
        for part in timer:
            condition = part.get('condition') or '' if part.tag in ('onstart', 'onstop') else part.text or ''
            if part.tag in ('start', 'stop', 'onstart', 'onstop'):
                for test in tests(condition, expressions):
                    asked.setdefault(test, 'the timer %s' % timer.findtext('name'))
    shared = {}
    for name in sorted(inside):
        for condition, _ in variables.get(name, ()):
            for test in tests(condition, expressions):
                if test in asked:
                    shared.setdefault(asked[test], []).append((name, test))
    return ['%d tests of variables inside variables are shared with %s, so under a menu they read the menu\'s answer: '
            '$VAR[%s]\'s %s, say' % (len(set(found)), who, *found[0]) for who, found in sorted(shared.items())]


def main():
    defs = includes()
    defined_fonts = fonts()
    variables, expressions, named = definitions()
    problems = []
    for path in xml_files():
        name = os.path.basename(path)
        raw = open(path, encoding='utf-8').read()
        root = ElementTree.parse(path).getroot()
        found = names(root, defined_fonts, variables, expressions, named) + item_properties(root) + not_kodis(raw)
        if '<window' in raw:
            found += list(control_ids(path, raw, defs))
        problems += ['%s: %s' % (name, message) for _, message in found]
    problems += ['Variables.xml: %s' % message for message in shared_answers() + defined_twice()]
    if problems:
        sys.stderr.write('\n'.join(problems) + '\n')
        return 1
    print('Every condition, font, variable, include and list item property names something that exists, once.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
