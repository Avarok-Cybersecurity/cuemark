"""Library-independent snapshots of outcomes, so cuemark and pysrt results compare with ==."""

import sys
from typing import Any, Callable, List, Tuple


class Recorder:
    """A writer that records every ``write`` argument (str or bytes) in order."""

    def __init__(self) -> None:
        self.writes: List[Any] = []

    def write(self, value: Any) -> None:
        self.writes.append(value)


def value(obj: Any) -> Tuple[str, Any]:
    return (type(obj).__name__, obj)


def time(t: Any) -> Any:
    return (type(t).__name__, list(vars(t)), value(t.ordinal))


def item(i: Any) -> Any:
    if type(i).__name__ != 'SubRipItem':
        return ('element', value(i))
    return (list(vars(i)), value(i.index), time(i.start), time(i.end), value(i.position),
            value(i.text), str(i))


def subtitles(f: Any) -> Any:
    return ([item(i) for i in f], f._eol, f.path, f.encoding)


def error(e: BaseException) -> Any:
    return ('raised', type(e).__name__, e.args)


def outcome(action: Callable[[], Any], snapshot: Callable[[Any], Any]) -> Any:
    """``(snapshot of the result or of the exception, stderr writes)``."""
    recorder = Recorder()
    saved = sys.stderr
    sys.stderr = recorder  # type: ignore[assignment]
    try:
        result = ('ok', snapshot(action()))
    except Exception as caught:  # compared as type and args, never as a traceback
        result = error(caught)
    finally:
        sys.stderr = saved
    return (result, recorder.writes)
