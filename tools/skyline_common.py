"""The one way a builder writes its section of a shared skin file.

A section is a run of whole lines from a start marker comment to its end
marker comment (Variables.xml, Timers.xml, Font.xml and the hand-written
windows a builder adds to). put_section replaces a section where it already
is, so each builder only ever touches its own lines and the sections keep
their places whatever order the builders run in; a section not there yet
goes next to its anchor. drop_section takes one out.
"""
import os


def _comment(marker):
    """The marker's comment alone: no indent, no newline."""
    return marker.strip()


def _span(text, start, end, at=0):
    """(from, to, inline) of the first section at or after at, or None.
    from/to take in the whole lines the markers are on when nothing else is on
    them; inline is True when other text shares the start marker's line."""
    start, end = _comment(start), _comment(end)
    s = text.find(start, at)
    if s < 0:
        return None
    e = text.index(end, s + len(start)) + len(end)
    line = text.rfind('\n', 0, s) + 1
    inline = bool(text[line:s].strip())
    a = s if inline else line
    stop = text.find('\n', e)
    stop = len(text) if stop < 0 else stop
    b = stop + 1 if not text[e:stop].strip() and stop < len(text) else e
    return a, b, inline


def _block(block):
    """block as whole lines: no blank lines before it, a newline after it."""
    return block.lstrip('\n').rstrip(' \t\n') + '\n'


def put_section(text, start, end, block, anchor, before=True, last=False, every=False):
    """text with the section between start and end set to block (which holds
    both markers). Where the section is already, it is replaced in place;
    else it goes on its own lines before the line anchor starts (or after the
    line anchor ends, before=False); last uses anchor's last occurrence. every
    does the same for each copy (Font.xml has one per fontset)."""
    block = _block(block)
    out, at, done = '', 0, False
    while True:
        span = _span(text, start, end, at)
        if span is None:
            break
        a, b, inline = span
        out += text[at:a] + ('\n' if inline else '') + block
        at, done = b, True
        if not every:
            break
    if done:
        return out + text[at:]
    positions = []
    index = text.rfind(anchor) if last else text.find(anchor)
    if index < 0:
        raise ValueError('no %r to put %s next to' % (anchor, _comment(start)))
    while index >= 0:
        positions.append(index)
        index = text.find(anchor, index + len(anchor)) if every and not last else -1
    for index in reversed(positions):
        if before:
            line = text.rfind('\n', 0, index) + 1
            if text[line:index].strip():
                text = text[:index] + '\n' + block + text[index:]
            else:
                text = text[:line] + block + text[line:]
        else:
            stop = text.find('\n', index + len(anchor))
            stop = len(text) if stop < 0 else stop + 1
            text = text[:stop] + block + text[stop:]
    return text


def drop_section(text, start, end, every=True):
    """text without the section between start and end (every copy)."""
    while True:
        span = _span(text, start, end)
        if span is None:
            return text
        a, b, inline = span
        text = text[:a] + ('\n' if inline and text[b - 1] == '\n' else '') + text[b:]
        if not every:
            return text


def edit_file(path, change):
    """Rewrites path with change(text), only when that changes it."""
    with open(path, encoding='utf-8') as handle:
        text = handle.read()
    new = change(text)
    if new != text:
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(new)


def write_section(path, start, end, block, anchor, **options):
    """put_section on a file."""
    edit_file(path, lambda text: put_section(text, start, end, block, anchor, **options))


def remove_section(path, start, end):
    """drop_section on a file."""
    if os.path.exists(path):
        edit_file(path, lambda text: drop_section(text, start, end))
