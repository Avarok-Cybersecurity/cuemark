"""Typed-value codec and the time/item/file/exception records of golden-format.md."""

import ast
import base64
import datetime
import io
import math
import os
from typing import Any, Dict, List

from cuemark import SubRipFile, SubRipItem, SubRipTime

_BIG = 2 ** 53
_MODULE_PREFIXES = ('srttime.', 'srtitem.', 'srtfile.')


def decode(value: Any) -> Any:
    """Turn a typed JSON value (golden-format.md section 2) into Python."""
    if isinstance(value, list):
        return [decode(element) for element in value]
    if not isinstance(value, dict):
        return value
    if 'item' in value and 't' not in value:
        return SubRipItem(*value['item'])
    tag = value['t']
    if tag == 'none':
        return None
    if tag in ('bool', 'int', 'str'):
        return value['v']
    if tag == 'bigint':
        return int(value['v'])
    if tag == 'float':
        return float(value['repr'])
    if tag == 'bytes':
        return base64.b64decode(value['b64'])
    if tag == 'tuple':
        return tuple(decode(element) for element in value['v'])
    if tag == 'list':
        return [decode(element) for element in value['v']]
    if tag == 'dict':
        return dict((decode(key), decode(val)) for key, val in value['v'])
    if tag == 'SubRipTime':
        return SubRipTime(milliseconds=decode(value['ordinal']))
    if tag == 'datetime.time':
        return datetime.time(*value['v'])
    raise ValueError('unknown typed value %r' % (value,))


def decode_kwargs(kwargs: Dict[str, Any]) -> Dict[str, Any]:
    return dict((name, decode(value)) for name, value in kwargs.items())


def literal(text: str) -> Any:
    return ast.literal_eval(text)


def encode(value: Any) -> Any:
    """Turn a Python value into the typed JSON form."""
    if value is None:
        return {'t': 'none'}
    if isinstance(value, bool):
        return {'t': 'bool', 'v': value}
    if isinstance(value, int):
        if abs(value) < _BIG:
            return {'t': 'int', 'v': value}
        return {'t': 'bigint', 'v': str(value)}
    if isinstance(value, float):
        if math.isfinite(value):
            return {'t': 'float', 'v': value, 'repr': repr(value)}
        return {'t': 'float', 'repr': repr(value)}
    if isinstance(value, str):
        return {'t': 'str', 'v': value}
    if isinstance(value, bytes):
        return {'t': 'bytes', 'b64': base64.b64encode(value).decode('ascii')}
    if isinstance(value, tuple):
        return {'t': 'tuple', 'v': [encode(element) for element in value]}
    if isinstance(value, list):
        return {'t': 'list', 'v': [encode(element) for element in value]}
    if isinstance(value, dict):
        return {'t': 'dict', 'v': [[encode(k), encode(v)] for k, v in value.items()]}
    if isinstance(value, datetime.time):
        return {'t': 'datetime.time',
                'v': [value.hour, value.minute, value.second, value.microsecond]}
    if isinstance(value, os.PathLike):
        return {'t': 'pathlike', 'v': os.fspath(value)}
    return {'t': 'repr', 'v': repr(value)}


def exception(error: BaseException) -> Dict[str, Any]:
    return {'type': type(error).__name__, 'message': str(error),
            'args': [encode(arg) for arg in error.args]}


def normalise_expected(value: Any) -> Any:
    """Map pysrt.<module>. to cuemark.<module>. inside exception records only."""
    if isinstance(value, list):
        return [normalise_expected(element) for element in value]
    if not isinstance(value, dict):
        return value
    if set(value) == {'type', 'message', 'args'}:
        return {'type': value['type'], 'message': _rename(value['message']),
                'args': [_rename_typed(arg) for arg in value['args']]}
    return dict((key, normalise_expected(val)) for key, val in value.items())


def _rename(text: str) -> str:
    for prefix in _MODULE_PREFIXES:
        text = text.replace('pysrt.' + prefix, 'cuemark.' + prefix)
    return text


def _rename_typed(arg: Any) -> Any:
    if isinstance(arg, dict) and arg.get('t') == 'str':
        return {'t': 'str', 'v': _rename(arg['v'])}
    return arg


def _attempt(record: Dict[str, Any], key: str, compute: Any) -> None:
    try:
        record[key] = compute()
    except Exception as error:  # recorded, compared against the expectation
        record[key + '_error'] = exception(error)


def tinfo(time: Any) -> Dict[str, Any]:
    record: Dict[str, Any] = {'ordinal': encode(time.ordinal)}
    _attempt(record, 'repr', lambda: repr(time))
    _attempt(record, 'str', lambda: str(time))
    _attempt(record, 'parts', lambda: [encode(part) for part in
                                       (time.hours, time.minutes, time.seconds,
                                        time.milliseconds)])
    return record


def _index(value: Any) -> Any:
    if value is None or isinstance(value, (int, str, float)):
        return encode(value)
    return {'t': 'repr', 'v': repr(value)}


def iinfo(item: Any) -> Dict[str, Any]:
    record: Dict[str, Any] = {'index': _index(vars(item)['index']),
                              'start': tinfo(item.start), 'end': tinfo(item.end),
                              'position': item.position, 'text': item.text}
    _attempt(record, 'str', lambda: str(item))
    return record


def write_into_text(subtitles: SubRipFile) -> str:
    output = io.StringIO()
    subtitles.write_into(output)
    return output.getvalue()


def finfo(subtitles: SubRipFile, path: Any) -> Dict[str, Any]:
    record: Dict[str, Any] = {'len': len(subtitles), 'eol': subtitles.eol,
                              '_eol': subtitles._eol, 'path': path,
                              'encoding': encode(subtitles.encoding),
                              'items': [iinfo(item) for item in subtitles]}
    _attempt(record, 'text', lambda: subtitles.text)
    _attempt(record, 'write_into', lambda: write_into_text(subtitles))
    return record


class StderrRecorder(object):
    """Stands in for sys.stderr or a write_into target: records write() arguments as typed values."""

    def __init__(self) -> None:
        self.writes: List[Any] = []

    def write(self, data: Any) -> None:
        self.writes.append(encode(data))

    def flush(self) -> None:
        return None
