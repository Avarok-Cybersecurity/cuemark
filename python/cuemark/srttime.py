"""SubRip timestamps: a millisecond ordinal with hour/minute/second/ms views."""

import re
from datetime import time
from typing import Any, Callable, Iterator, Optional, Type, TypeVar

from .comparablemixin import ComparableMixin
from .compat import basestring, str
from .srtexc import InvalidTimeString

_T = TypeVar('_T', bound='SubRipTime')


class TimeItemDescriptor(object):
    """One component (hours, minutes, ...) of an object's ``ordinal``.

    ``ratio`` is the component's length in milliseconds; ``super_ratio`` the
    length of the next larger component (0 for the largest).
    """

    def __init__(self, ratio: Any, super_ratio: Any = 0) -> None:
        self.ratio = ratio
        self.super_ratio = super_ratio

    def _component(self, instance: Any) -> Any:
        if self.super_ratio:
            return (instance.ordinal % self.super_ratio) // self.ratio
        return instance.ordinal // self.ratio

    def __get__(self, instance: Any, klass: Optional[type] = None) -> Any:
        if instance is None:
            raise AttributeError
        return self._component(instance)

    def __set__(self, instance: Any, value: Any) -> None:
        instance.ordinal += value * self.ratio - self._component(instance) * self.ratio


class SubRipTime(ComparableMixin):
    """A SubRip timestamp; every argument is optional and defaults to 0.

    The only state is ``ordinal``, the total number of milliseconds.
    """

    TIME_PATTERN = '%02d:%02d:%02d,%03d'
    TIME_REPR = 'SubRipTime(%d, %d, %d, %d)'
    RE_TIME_SEP = re.compile(r'\:|\.|\,')
    RE_INTEGER = re.compile(r'^(\d+)')
    SECONDS_RATIO = 1000
    MINUTES_RATIO = SECONDS_RATIO * 60
    HOURS_RATIO = MINUTES_RATIO * 60

    hours = TimeItemDescriptor(HOURS_RATIO)
    minutes = TimeItemDescriptor(MINUTES_RATIO, HOURS_RATIO)
    seconds = TimeItemDescriptor(SECONDS_RATIO, MINUTES_RATIO)
    milliseconds = TimeItemDescriptor(1, SECONDS_RATIO)

    def __init__(self, hours: Any = 0, minutes: Any = 0, seconds: Any = 0,
                 milliseconds: Any = 0) -> None:
        self.ordinal = (hours * self.HOURS_RATIO
                        + minutes * self.MINUTES_RATIO
                        + seconds * self.SECONDS_RATIO
                        + milliseconds)

    def __repr__(self) -> str:
        return self.TIME_REPR % tuple(self)

    def __str__(self) -> str:
        if self.ordinal < 0:
            return self.TIME_PATTERN % (0, 0, 0, 0)
        return self.TIME_PATTERN % tuple(self)

    def __iter__(self) -> Iterator[Any]:
        yield self.hours
        yield self.minutes
        yield self.seconds
        yield self.milliseconds

    def _cmpkey(self) -> Any:
        return self.ordinal

    def _compare(self, other: Any, method: Callable[[Any, Any], Any]) -> Any:
        return method(self.ordinal, self.coerce(other).ordinal)

    def __add__(self: _T, other: Any) -> _T:
        return self.from_ordinal(self.ordinal + self.coerce(other).ordinal)

    def __iadd__(self: _T, other: Any) -> _T:
        self.ordinal += self.coerce(other).ordinal
        return self

    def __sub__(self: _T, other: Any) -> _T:
        return self.from_ordinal(self.ordinal - self.coerce(other).ordinal)

    def __isub__(self: _T, other: Any) -> _T:
        self.ordinal -= self.coerce(other).ordinal
        return self

    def __mul__(self: _T, ratio: Any) -> _T:
        return self.from_ordinal(round(self.ordinal * ratio))

    def __imul__(self: _T, ratio: Any) -> _T:
        self.ordinal = int(round(self.ordinal * ratio))
        return self

    def shift(self, *args: Any, **kwargs: Any) -> None:
        """Add ``SubRipTime(*args, **kwargs)`` in place.

        A ``ratio`` keyword, if given, first multiplies the time by it.
        """
        if 'ratio' in kwargs:
            self *= kwargs.pop('ratio')
        self += SubRipTime(*args, **kwargs)

    @classmethod
    def coerce(cls: Type[_T], other: Any) -> _T:
        """Build a time from a SubRipTime, str, int (ms), datetime.time,
        mapping of components or iterable of components."""
        if isinstance(other, SubRipTime):
            return other  # type: ignore[return-value]
        if isinstance(other, basestring):
            return cls.from_string(other)
        if isinstance(other, int):
            return cls.from_ordinal(other)
        if isinstance(other, time):
            return cls.from_time(other)
        try:
            return cls(**other)
        except TypeError:
            return cls(*other)

    @classmethod
    def from_ordinal(cls: Type[_T], ordinal: Any) -> _T:
        """Build a time from a number of milliseconds."""
        return cls(milliseconds=int(ordinal))

    @classmethod
    def from_string(cls: Type[_T], source: Any) -> _T:
        """Parse ``HH:MM:SS,mmm``; any of ``:``, ``.`` or ``,`` separates.

        Raises InvalidTimeString unless there are exactly four fields.
        """
        fields = cls.RE_TIME_SEP.split(source)
        if len(fields) != 4:
            raise InvalidTimeString
        return cls(*(cls.parse_int(field) for field in fields))

    @classmethod
    def parse_int(cls, digits: Any) -> int:
        """``int(digits)``, else the leading digits, else 0."""
        try:
            return int(digits)
        except ValueError:
            match = cls.RE_INTEGER.match(digits)
            if match:
                return int(match.group(1))
            return 0

    @classmethod
    def from_time(cls: Type[_T], source: Any) -> _T:
        """Build a time from a ``datetime.time``."""
        return cls(source.hour, source.minute, source.second,
                   source.microsecond // 1000)

    def to_time(self) -> time:
        """Convert to a ``datetime.time``."""
        return time(self.hours, self.minutes, self.seconds,
                    self.milliseconds * 1000)
