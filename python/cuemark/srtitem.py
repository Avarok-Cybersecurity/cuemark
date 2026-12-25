"""One SubRip cue: index, start and end times, position and text."""

import re
from typing import Any, Iterator, Sequence, Tuple, Type, TypeVar, cast

from .comparablemixin import ComparableMixin
from .compat import is_py2, str  # noqa: F401
from .srtexc import InvalidIndex, InvalidItem  # noqa: F401
from .srttime import SubRipTime

_I = TypeVar('_I', bound='SubRipItem')


class SubRipItem(ComparableMixin):
    """SubRipItem(index, start, end, text, position).

    ``index`` is the cue number (0 by default), ``start`` and ``end`` are
    SubRipTime objects or anything SubRipTime.coerce accepts, ``text`` the cue
    text and ``position`` the raw display-coordinates string that may follow
    the end time.
    """

    ITEM_PATTERN = str('%s\n%s --> %s%s\n%s\n')
    TIMESTAMP_SEPARATOR = '-->'

    def __init__(self, index: Any = 0, start: Any = None, end: Any = None,
                 text: Any = '', position: Any = '') -> None:
        try:
            self.index = int(index)
        except (TypeError, ValueError):
            self.index = index
        self.start = SubRipTime.coerce(start or 0)
        self.end = SubRipTime.coerce(end or 0)
        self.position = str(position)
        self.text = str(text)

    @property
    def duration(self) -> SubRipTime:
        return self.end - self.start

    @property
    def text_without_tags(self) -> str:
        return re.sub(r'<[^>]*>', '', self.text)

    @property
    def characters_per_second(self) -> float:
        characters = len(self.text_without_tags.replace('\n', ''))
        milliseconds = self.duration.ordinal
        if not milliseconds:
            return 0.0
        return cast(float, characters / (milliseconds / 1000.0))

    def __str__(self) -> str:
        position = ' ' + self.position if self.position.strip() else ''
        return self.ITEM_PATTERN % (self.index, self.start, self.end,
                                    position, self.text)

    def _cmpkey(self) -> Tuple[Any, Any]:
        return (self.start, self.end)

    def shift(self, *args: Any, **kwargs: Any) -> None:
        """Shift start then end in place, as SubRipTime.shift does."""
        self.start.shift(*args, **kwargs)
        self.end.shift(*args, **kwargs)

    @classmethod
    def from_string(cls: Type[_I], source: Any) -> _I:
        return cls.from_lines(source.splitlines())

    @classmethod
    def from_lines(cls: Type[_I], lines: Sequence[Any]) -> _I:
        if len(lines) < 2:
            raise InvalidItem()
        lines = [line.rstrip() for line in lines]
        index = None
        if cls.TIMESTAMP_SEPARATOR not in lines[0]:
            index = lines.pop(0)
        start, end, position = cls.split_timestamps(lines[0])
        body = '\n'.join(lines[1:])
        return cls(index, start, end, body, position)

    @classmethod
    def split_timestamps(cls, line: Any) -> Iterator[Any]:
        """Split a timestamp line into (start, end, position), stripped."""
        timestamps = line.split(cls.TIMESTAMP_SEPARATOR)
        if len(timestamps) != 2:
            raise InvalidItem()
        start, end_and_position = timestamps
        end, _, position = end_and_position.strip().partition(' ')
        return (part.strip() for part in (start, end, position))

