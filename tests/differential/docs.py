"""Seeded random SubRip documents: realistic cues plus injected defects.

Every choice comes from one ``random.Random(seed)``, so a failing case is reproduced by its
seed alone.
"""

import random
from typing import Callable, List

EOLS = ('\n', '\n', '\n', '\r\n', '\r\n', '\r')
ODD_BREAKS = ('\u2028', '\u2029', '\x0c', '\x0b', '\x1c', '\x1d', '\x1e', '\x85')
BLANKS = ('', '', '', ' ', '\t', '\xa0', '\u3000', '  \t')
WORDS = ('Hello', 'world', 'Héllo', 'naïve', '世界', 'Привет', 'ok', '<i>tag</i>', '{\\an8}',
         '--', '♪', 'é', '-->', 'x' * 40, '\U0001f600', 'ß', 'İ', '0', '1')


def _digits(rng: random.Random, low: int, high: int, width: int) -> str:
    return str(rng.randint(low, high)).zfill(width)


def timestamp(rng: random.Random, rate: float) -> str:
    if rng.random() >= rate:
        sep = '.' if rng.random() < 0.05 else ','
        return '%s:%s:%s%s%s' % (_digits(rng, 0, 99, 2), _digits(rng, 0, 59, 2),
                                 _digits(rng, 0, 59, 2), sep, _digits(rng, 0, 999, 3))
    return rng.choice((
        lambda: '0:0:%d,%d' % (rng.randint(0, 9), rng.randint(0, 9)),
        lambda: '00:00:75,1500',
        lambda: '-1:00:00,000',
        lambda: '00:00:02,000abc',
        lambda: '00:00:01',
        lambda: '',
        lambda: '٠٠:٠٠:٠١,٠٠٠',
        lambda: '1_0:00:00,000',
        lambda: '%s:00:00,000' % ('9' * rng.choice((10, 19, 25))),
        lambda: '00:00:00,%s' % ('1' * (5000 if rng.random() < 0.1 else 50)),
        lambda: '00:00:01:000:5',
        lambda: ' 00 : 00 : 01 , 500 ',
        lambda: 'aa:bb:cc,dd',
        lambda: '00:00:%s,000' % ('7' * 18),
    ))()


def timing_line(rng: random.Random, rate: float) -> str:
    start, end = timestamp(rng, rate), timestamp(rng, rate)
    if rng.random() >= rate / 2:
        line = '%s --> %s' % (start, end)
    else:
        line = rng.choice(('%s -> %s' % (start, end), '%s --> %s --> 00:00:01,000' % (start, end),
                           '%s-->%s' % (start, end), '%s  -->  %s' % (start, end),
                           '%s -->' % start, '%s\t-->\t%s' % (start, end)))
    if rng.random() < rate:
        line += rng.choice((' X1:100 X2:200 Y1:10 Y2:20', ' align:start  line:0%', '\t',
                            ' ', ' position:10%,line-left', 'abc', '  junk  '))
    return line + rng.choice(('', '', '', ' ', '\t'))


def index_line(rng: random.Random, number: int, rate: float) -> List[str]:
    roll = rng.random()
    if roll >= rate:
        return [str(number)]
    return [rng.choice(('007', ' 12 ', 'a', '1a', '\ufeff1', '١٢', '1_000', '9' * 25, '-3',
                        '1.0', '+4', '9' * 5000, 'None', '  ', '12\t', 'x' * 3000))] \
        if roll < rate * 0.8 else []


def text_lines(rng: random.Random, rate: float) -> List[str]:
    lines: List[str] = []
    for _ in range(rng.choice((0, 1, 1, 2, 2, 3, 5))):
        words = [rng.choice(WORDS) for _ in range(rng.randint(1, 6))]
        line = ' '.join(words)
        roll = rng.random() / max(rate, 0.01) * 0.1
        if roll < 0.05:
            line += '   '
        elif roll < 0.08:
            line = '  ' + line
        elif roll < 0.10:
            line = rng.choice(ODD_BREAKS).join((line, line))
        elif roll < 0.11:
            line = 'L' * rng.choice((2000, 20000))
        elif roll < 0.13:
            line = rng.choice(BLANKS)
        lines.append(line)
    return lines


def cue(rng: random.Random, number: int, rate: float) -> List[str]:
    lines = index_line(rng, number, rate) + [timing_line(rng, rate)] + text_lines(rng, rate)
    if rng.random() < rate / 5:
        lines = [rng.choice(('junk', 'bad line', '-->'))] + lines[1:]
    if rng.random() < rate / 5:
        del lines[min(1, len(lines) - 1)]
    return lines


def document(seed: int) -> str:
    """A whole document as a str (line breaks included)."""
    rng = random.Random(seed)
    rate = rng.choice((0.0, 0.01, 0.05, 0.1, 0.3))
    eol = rng.choice(EOLS)
    mixed = rng.random() < 0.05
    out: List[str] = []
    if rng.random() < 0.05:
        out.append('\ufeff')
    for _ in range(rng.choice((0, 1, 1, 2, 3, 5, 8, 15, 40))):
        out.append(rng.choice(BLANKS) + eol if rng.random() < 0.03 else '')
    for number in range(1, rng.choice((0, 1, 2, 3, 5, 10, 30, 80)) + 1):
        for line in cue(rng, number, rate):
            out.append(line + (rng.choice(EOLS) if mixed else eol))
        separators = rng.choice((1, 1, 1, 1, 2, 3, 0)) if rng.random() < 0.2 else 1
        for _ in range(separators):
            out.append(rng.choice(BLANKS) + (rng.choice(EOLS) if mixed else eol))
    text = ''.join(out)
    roll = rng.random()
    if roll < 0.1:
        text = text.rstrip('\r\n')
    elif roll < 0.12:
        text = rng.choice(ODD_BREAKS).join(text.split(eol, 1))
    return text


def mutation(rng: random.Random) -> Callable[[object], None]:
    """An edit that makes one item fall back to the pure-Python renderer."""
    def float_ordinal(item: object) -> None:
        item.start.ordinal = float(item.start.ordinal) + 0.5  # type: ignore[attr-defined]

    def bool_index(item: object) -> None:
        item.index = True  # type: ignore[attr-defined]

    def big_index(item: object) -> None:
        item.index = 2 ** 70  # type: ignore[attr-defined]

    def newline_position(item: object) -> None:
        item.position = 'P\n2'  # type: ignore[attr-defined]

    def negative(item: object) -> None:
        item.end.ordinal = -5  # type: ignore[attr-defined]

    def shared(item: object) -> None:
        item.end = item.start  # type: ignore[attr-defined]

    return rng.choice((float_ordinal, bool_index, big_index, newline_position, negative, shared))
