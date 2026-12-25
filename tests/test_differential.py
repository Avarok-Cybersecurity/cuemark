"""Differential tests: cuemark against pysrt 1.1.2 called as a black-box oracle.

Seeded random documents (tests/differential/docs.py) go through both libraries and the
outcomes are compared field by field: item index type and value, ordinals and their type,
position, text, ``str(item)``, ``vars`` order, eol, path, encoding, exceptions (type and args),
stderr writes, ``write`` call lists and saved bytes. CUEMARK_DIFF_DOCS sets the number of
documents (default 150; each yields about 16 cases); CUEMARK_DIFF_SEED the first seed.
"""

import os
import random
import tempfile
from typing import Any, Callable, Dict, List

import pytest

import cuemark
from differential import docs, snap

pysrt = pytest.importorskip('pysrt')
assert cuemark.SubRipFile is not pysrt.SubRipFile, 'pysrt resolves to cuemark (shim on path?)'

DOCS = int(os.environ.get('CUEMARK_DIFF_DOCS', '150'))  # CI default: about 2,400 cases
FIRST = int(os.environ.get('CUEMARK_DIFF_SEED', '1'))
SEEDS = range(FIRST, FIRST + DOCS)
LIBS = (cuemark, pysrt)

OPEN_CASES = (
    ('utf-8', None), ('utf-8', None), ('utf-8-bom', None), ('utf-16-le-bom', None),
    ('utf-16-be-bom', None), ('utf-32-le-bom', None), ('utf-32-be-bom', None),
    ('utf-8-bom', 'utf-8'), ('utf-8-bom', 'utf_8'), ('utf-8-bom', 'utf-8-sig'),
    ('utf-16-le-bom', 'utf-16'), ('utf-16-le-bom', 'utf_16_le'), ('utf-8', 'utf-16'),
    ('cp1252', None), ('cp1252', 'cp1252'), ('latin-1', 'latin-1'), ('utf-8', 'ascii'),
    ('utf-8-corrupt', None), ('utf-8-corrupt', 'utf-8'), ('utf-16-le-bom', 'utf-8'),
    ('utf-8', 'bogus'), ('utf-8', 'UTF-8'), ('koi8-r', 'koi8-r'), ('utf-16-le-bom', 'utf-32'),
)
SAVE_ENCODINGS = (None, 'utf-8', 'utf_8', 'utf-16', 'utf-8-sig', 'latin-1', 'ascii', 'cp1252',
                  'utf_32', 'utf-16-le', 'utf-16-be', 'koi8-r', 'shift_jis', 'bogus')
EOLS = (None, '\n', '\r\n', '\r', 'X', '\n\n', '', 'XY')


class Mismatches:
    def __init__(self) -> None:
        self.cases = 0
        self.found: List[str] = []

    def check(self, what: str, seed: int, ours: Any, theirs: Any) -> None:
        self.cases += 1
        if ours != theirs:
            self.found.append('%s seed=%d\n  cuemark: %.600r\n  pysrt:   %.600r'
                              % (what, seed, ours, theirs))

    def verdict(self, name: str) -> None:
        print('\n%s: %d cases, %d differences' % (name, self.cases, len(self.found)))
        assert not self.found, '\n'.join(self.found[:5])


def both(action: Callable[[Any], Any], snapshot: Callable[[Any], Any]) -> List[Any]:
    return [snap.outcome(lambda lib=lib: action(lib), snapshot) for lib in LIBS]


def encoded(text: str, how: str, rng: random.Random) -> bytes:
    boms = {'utf-8-bom': ('utf-8', b'\xef\xbb\xbf'), 'utf-16-le-bom': ('utf-16-le', b'\xff\xfe'),
            'utf-16-be-bom': ('utf-16-be', b'\xfe\xff'),
            'utf-32-le-bom': ('utf-32-le', b'\xff\xfe\x00\x00'),
            'utf-32-be-bom': ('utf-32-be', b'\x00\x00\xfe\xff')}
    if how in boms:
        codec, bom = boms[how]
        return bom + text.lstrip('\ufeff').encode(codec)
    if how == 'utf-8-corrupt':
        data = bytearray(text.encode('utf-8'))
        data.insert(rng.randint(0, len(data)), rng.choice((0xe9, 0xff, 0xc3, 0x80)))
        return bytes(data)
    return text.encode(how, 'replace')


def parsed(lib: Any, text: str, seed: int) -> Any:
    """A file parsed by ``lib`` and edited the same way for both libraries."""
    rng = random.Random(seed * 7 + 3)
    subtitles = lib.from_string(text)
    if subtitles and rng.random() < 0.3:
        docs.mutation(rng)(subtitles[rng.randrange(len(subtitles))])
    if subtitles and rng.random() < 0.1:
        subtitles.append(subtitles[0])
    if rng.random() < 0.05:
        subtitles.append(rng.choice(('x\n', 'x\n\n', 5, '')))
    return subtitles


def test_from_string_and_read() -> None:
    m = Mismatches()
    for seed in SEEDS:
        text = docs.document(seed)
        for handling in (0, 1, 2):
            m.check('from_string/%d' % handling, seed, *both(
                lambda lib: lib.from_string(text, error_handling=handling), snap.subtitles))
        files = [lib.SubRipFile(eol='\r') for lib in LIBS]
        for existing in files:
            try:
                existing.read(text.splitlines(True), error_handling=2)
            except Exception:  # the partially filled object is what is compared
                pass
        m.check('read/raise', seed, *[snap.subtitles(f) for f in files])
    m.verdict('from_string/read')


def test_stream() -> None:
    m = Mismatches()
    for seed in SEEDS:
        lines = docs.document(seed).splitlines(True)
        for handling in (0, 1, 2):
            m.check('stream/%d' % handling, seed, *both(
                lambda lib: list(lib.stream(lines, error_handling=handling)),
                lambda items: [snap.item(i) for i in items]))
    m.verdict('stream')


def test_open() -> None:
    m = Mismatches()
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, 'in.srt')
        for seed in SEEDS:
            rng = random.Random(seed * 5 + 1)
            text = docs.document(seed)
            for how, encoding in rng.sample(OPEN_CASES, 3):
                with open(path, 'wb') as sink:
                    sink.write(encoded(text, how, rng))
                handling = rng.choice((0, 1, 2))
                kwargs: Dict[str, Any] = {'error_handling': handling}
                if encoding is not None:
                    kwargs['encoding'] = encoding
                m.check('open/%s/%s/%d' % (how, encoding, handling), seed, *both(
                    lambda lib: lib.open(path, **kwargs), snap.subtitles))
    m.verdict('open')


def test_write_into() -> None:
    m = Mismatches()
    for seed in SEEDS:
        text = docs.document(seed)
        for eol in random.Random(seed).sample(EOLS, 2):
            def calls(lib: Any) -> List[Any]:
                recorder = snap.Recorder()
                parsed(lib, text, seed).write_into(recorder, eol=eol)
                return recorder.writes
            m.check('write_into/%r' % eol, seed, *both(calls, lambda writes: writes))
    m.verdict('write_into')


def test_save() -> None:
    m = Mismatches()
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, 'out.srt')
        for seed in SEEDS:
            rng = random.Random(seed * 3 + 2)
            text = docs.document(seed)
            for _ in range(2):
                encoding, eol = rng.choice(SAVE_ENCODINGS), rng.choice(EOLS)
                results = []
                for lib in LIBS:
                    with open(path, 'wb') as sink:
                        sink.write(b'previous content')
                    try:
                        subtitles = parsed(lib, text, seed)
                    except Exception as caught:  # the same document fails to parse in both
                        results.append(snap.error(caught))
                        continue
                    result = snap.outcome(lambda: subtitles.save(path, encoding=encoding,
                                                                 eol=eol), lambda r: r)
                    with open(path, 'rb') as source:
                        results.append((result, source.read(), snap.subtitles(subtitles)))
                m.check('save/%s/%r' % (encoding, eol), seed, *results)
    m.verdict('save')


SHIFTS = (
    ((), {'seconds': 5}), ((), {'milliseconds': -250}), ((), {'minutes': 1, 'ratio': 2}),
    ((), {'ratio': 25 / 23.976}), ((), {'ratio': 0.5}), ((), {'hours': -1}), ((1, 2, 3, 4), {}),
    ((), {'seconds': 1.5}), ((), {'ratio': None}), ((), {'ratio': True}), ((), {'bogus': 1}),
    ((), {'ratio': 1e300}), ((), {'ratio': float('nan')}), ((), {'milliseconds': 2 ** 62}),
    ((), {'ratio': 3, 'seconds': -2}), ((0, 0, 0, 1), {'ratio': -1.5}), ((), {}),
)


def test_shift() -> None:
    m = Mismatches()
    for seed in SEEDS:
        text = docs.document(seed)
        for args, kwargs in random.Random(seed * 11).sample(SHIFTS, 2):
            def shifted(lib: Any) -> Any:
                subtitles = parsed(lib, text, seed)
                try:
                    subtitles.shift(*args, **kwargs)
                except Exception as caught:  # compared with the state it left behind
                    return snap.error(caught), snap.subtitles(subtitles)
                return 'ok', snap.subtitles(subtitles)
            m.check('shift/%r/%r' % (args, kwargs), seed, *both(shifted, lambda r: r))
    m.verdict('shift')


def test_slice() -> None:
    m = Mismatches()
    for seed in SEEDS:
        rng = random.Random(seed * 13)
        text = docs.document(seed)
        bounds = dict((name, rng.choice((None, 0, rng.randint(0, 10 ** 8), '01:00:00,000',
                                         {'minutes': rng.randint(0, 99)})))
                      for name in ('starts_before', 'starts_after', 'ends_before', 'ends_after'))

        def selected(lib: Any) -> Any:
            subtitles = lib.from_string(text)
            chosen = subtitles.slice(**bounds)
            return [next(i for i, x in enumerate(subtitles) if x is c) for c in chosen]
        m.check('slice/%r' % bounds, seed, *both(selected, lambda r: r))
    m.verdict('slice')
