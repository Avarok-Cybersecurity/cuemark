"""Differential tests for the conditions under which the fast paths must step aside.

Subclasses that override parsing hooks, writers and ``__str__`` methods with side effects,
item subclasses and lone surrogates: cuemark and pysrt 1.1.2 (the oracle) must agree.
"""

from typing import Any, List

import pytest

import cuemark
from differential import docs, snap
from test_differential import LIBS, SEEDS, Mismatches, both

pysrt = pytest.importorskip('pysrt')


def counting_subclass(lib: Any, calls: List[Any]) -> Any:
    class Counting(lib.SubRipFile):  # type: ignore[name-defined,misc]
        @classmethod
        def stream(cls, source_file: Any, error_handling: Any = 0) -> Any:
            for item in super().stream(source_file, error_handling=error_handling):
                calls.append(str(item))
                yield item
    return Counting


def test_subclass_hooks_are_honoured() -> None:
    m = Mismatches()
    for seed in SEEDS:
        text = docs.document(seed)
        records = []
        for lib in LIBS:
            calls: List[Any] = []
            result = snap.outcome(
                lambda: counting_subclass(lib, calls).from_string(text, error_handling=1),
                snap.subtitles)
            records.append((result, calls))
        m.check('subclass stream', seed, *records)
    m.verdict('subclass hooks')


class Meddling:
    """A writer that edits the file it is writing: each write changes the next element."""

    def __init__(self, subtitles: Any) -> None:
        self.subtitles = subtitles
        self.writes: List[Any] = []

    def write(self, value: Any) -> None:
        self.writes.append(value)
        position = len(self.writes) // 2
        if position < len(self.subtitles):
            target = self.subtitles[position]
            if hasattr(target, 'text'):
                target.text = 'changed %d' % len(self.writes)


def test_writers_with_side_effects() -> None:
    m = Mismatches()
    for seed in SEEDS:
        text = docs.document(seed)

        def calls(lib: Any) -> List[Any]:
            subtitles = lib.from_string(text)
            writer = Meddling(subtitles)
            subtitles.write_into(writer, eol='\r\n')
            return writer.writes
        m.check('meddling writer', seed, *both(calls, lambda writes: writes))
    m.verdict('meddling writer')


def test_item_subclasses_and_surrogates() -> None:
    m = Mismatches()
    for seed in SEEDS:
        text = docs.document(seed)
        if seed % 3 == 0:
            text = text.replace('o', '\udc80', 1)

        def rendered(lib: Any) -> Any:
            class Loud(lib.SubRipItem):  # type: ignore[name-defined,misc]
                def __str__(self) -> str:
                    return super().__str__().upper()
            subtitles = lib.from_string(text)
            if subtitles and seed % 2:
                first = subtitles[0]
                subtitles[0] = Loud(first.index, first.start, first.end, first.text)
            recorder = snap.Recorder()
            subtitles.write_into(recorder)
            return snap.subtitles(subtitles), recorder.writes
        m.check('item subclass / surrogate', seed, *both(rendered, lambda r: r))
    m.verdict('item subclasses and surrogates')


def test_the_extension_is_in_use() -> None:
    assert cuemark.srtfile._fast._cuemark.parse_text('1\n00:00:01,000 --> 00:00:02,000\nA\n')
