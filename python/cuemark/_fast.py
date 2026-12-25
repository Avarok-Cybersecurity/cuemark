"""The Rust fast paths behind srtfile's seams (docs/design/02-architecture.md).

Every function here either does the whole job with exactly the observable effects of the
pure-Python path, or does nothing observable and reports so; the caller then runs the
pure-Python path, which is the specified behaviour.
"""

import builtins
import codecs
import os
from collections import UserList
from itertools import chain
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Tuple

from . import _cuemark
from .srtexc import InvalidItem, InvalidTimeString
from .srtitem import SubRipItem
from .srttime import SubRipTime

_cuemark.register(SubRipTime, SubRipItem, InvalidItem, InvalidTimeString)

# Codecs whose one-step decode equals the codecs StreamReader's output whenever it succeeds
# (stateless, or a BOM consumed only at the start); utf-16/utf-32 are left out because their
# StreamReader refuses a BOM-less stream that bytes.decode accepts.
_READ_CODECS = frozenset([
    'utf-8', 'utf-8-sig', 'ascii', 'iso8859-1', 'iso8859-2', 'iso8859-15', 'cp1250', 'cp1251',
    'cp1252', 'cp1253', 'cp1254', 'cp1255', 'cp1256', 'cp1257', 'cp1258', 'mac-roman',
    'koi8-r', 'cp437', 'cp850', 'utf-16-le', 'utf-16-be', 'utf-32-le', 'utf-32-be',
])
# Codecs whose one-step encode equals the concatenation of the StreamWriter's chunks
# (stateless, or a BOM written once by the first chunk).
_WRITE_CODECS = _READ_CODECS | frozenset(['utf-16', 'utf-32'])

_PARSE = ('read', 'stream', '_parse_block', '_guess_eol', '_get_first_line')
_OPEN = _PARSE + ('_open_unicode_file', '_detect_encoding')
_ITERATION = ('__iter__', '__getitem__', '__len__')
_SAVE = ('write_into',) + _ITERATION
_ITEM_NAMES = ('__init__', '__str__', 'from_lines', 'from_string', 'split_timestamps',
               'shift', 'ITEM_PATTERN', 'TIMESTAMP_SEPARATOR')
_TIME_NAMES = ('__init__', '__str__', '__iter__', 'shift', '__imul__', '__iadd__', 'coerce',
               'from_ordinal', 'from_string', 'parse_int', 'TIME_PATTERN', 'RE_TIME_SEP',
               'RE_INTEGER', 'SECONDS_RATIO', 'MINUTES_RATIO', 'HOURS_RATIO', 'hours',
               'minutes', 'seconds', 'milliseconds')
_CLASSES = tuple((klass, name, klass.__dict__[name])
                 for klass, names in ((SubRipItem, _ITEM_NAMES), (SubRipTime, _TIME_NAMES))
                 for name in names)
_I64 = range(-2 ** 63, 2 ** 63)

_file_class: List[type] = []
_file_originals: Dict[str, Any] = {}


def _resolved(cls: type, name: str) -> Any:
    for klass in cls.__mro__:
        if name in klass.__dict__:
            return klass.__dict__[name]
    return None


def bind(file_class: type) -> None:
    """Record SubRipFile and the methods the fast paths stand in for."""
    _file_class.append(file_class)
    for name in set(_OPEN + _SAVE + ('extend',)):
        _file_originals[name] = _resolved(file_class, name)


def _classes_unpatched() -> bool:
    return all(klass.__dict__.get(name) is value for klass, name, value in _CLASSES)


def _plain(cls: type, names: Iterable[str]) -> bool:
    """``cls`` is SubRipFile or a subclass that changes none of ``names``, and neither
    SubRipFile, SubRipItem nor SubRipTime has been patched since import."""
    return (issubclass(cls, _file_class[0])
            and all(_resolved(cls, name) is _file_originals[name] for name in names)
            and _classes_unpatched())


def _first_line(text: str) -> List[str]:
    """``text.splitlines(True)[:1]`` without splitting the whole text."""
    size = 256
    while True:
        head = text[:size]
        lines = head.splitlines(True)
        if len(lines) > 1 or len(head) == len(text):
            return lines[:1]
        size *= 4


def _resolve(cls: Any, results: List[Any], error_handling: Any) -> Iterator[Any]:
    """``cls.stream`` over the blocks parse_text reported, lazily, in block order."""
    for result in results:
        if type(result) is not tuple:
            yield result
            continue
        kind, line, source = result
        if kind is None:
            item = cls._parse_block(source.splitlines(True), error_handling, line)
            if item is not None:
                yield item
        else:
            cls._handle_error(kind(line, source), error_handling, line)


def read_text(target: Any, text: Any, error_handling: Any) -> bool:
    """``target.read(text.splitlines(True), error_handling=error_handling)``."""
    cls = type(target)
    if type(text) is not str or not _plain(cls, _PARSE):
        return False
    parsed = _cuemark.parse_text(text)
    if parsed is None:
        return False
    results, markers = parsed
    target.eol = target._guess_eol(_first_line(text))
    if markers or _resolved(cls, 'extend') is not _file_originals['extend']:
        target.extend(_resolve(cls, results, error_handling))
    else:
        target.extend(results)
    return True


def open_text(cls: Any, path: Any, encoding: Any,
              boms: Dict[str, str]) -> Optional[Tuple[str, Any]]:
    """The text ``cls.open(path, encoding)`` would read and the encoding it would record,
    decoded in one step; None when only the codecs reader gives the exact outcome."""
    if not isinstance(path, (str, bytes, os.PathLike)) or not _plain(cls, _OPEN):
        return None
    try:
        resolved = encoding or cls._detect_encoding(path)
        if codecs.lookup(resolved).name not in _READ_CODECS:
            return None
        with builtins.open(path, 'rb') as stream:
            text = stream.read().decode(resolved)
    except Exception:  # the codecs path raises the same error with its exact arguments
        return None
    bom = boms.get(resolved)
    if bom is not None and text.startswith(bom):
        text = text[len(bom):]
    return text, resolved


def open_file(cls: Any, path: Any, encoding: Any, error_handling: Any,
              boms: Dict[str, str]) -> Optional[Tuple[Any]]:
    """``(cls.open(path, encoding, error_handling),)`` through one decode and one parse."""
    fast = open_text(cls, path, encoding, boms)
    if fast is None:
        return None
    text, resolved = fast
    new_file = cls(path=path, encoding=resolved)
    if not read_text(new_file, text, error_handling):
        new_file.read(text.splitlines(True), error_handling=error_handling)
    return (new_file,)


def write_items(output_file: Any, items: Iterable[Any], eol: Any) -> bool:
    """The ``_write_items_into`` seam, element by element with the same ``write`` calls."""
    if type(eol) is not str or not _classes_unpatched():
        return False
    _cuemark.write_items(output_file, items, eol)
    return True


def save_into(subtitles: Any, save_file: Any, encoding: Any, eol: Any,
              write_elements: Callable[[Any, Any, Any], None]) -> bool:
    """``subtitles.write_into(save_file, eol=eol)`` for a file opened by ``save``: when every
    element renders in Rust and the codec allows it, the text is encoded once and written in
    one call; otherwise ``write_elements`` (the seam) writes it cue by cue."""
    if not encoding or not _plain(type(subtitles), _SAVE) or type(subtitles.data) is not list:
        return False
    if codecs.lookup(encoding).name not in _WRITE_CODECS:
        return False
    output_eol = eol or subtitles.eol
    text = None
    if type(output_eol) is str:
        text = _cuemark.render_text(subtitles.data, output_eol)
    if text:
        try:
            encoded = codecs.lookup(encoding).encode(text, 'strict')[0]
        except UnicodeError:  # the cue-by-cue writer reproduces the partial file and error
            encoded = None
        if encoded is not None:
            save_file.stream.write(encoded)
            return True
    write_elements(save_file, subtitles, output_eol)
    return True


def shift(items: Any, args: Tuple[Any, ...], kwargs: Dict[str, Any]) -> bool:
    """``item.shift(*args, **kwargs)`` for every element, when that is a plain int shift
    (and an int or float ratio) of exact items."""
    if not _plain(type(items), _ITERATION) or type(items.data) is not list:
        return False
    rest = dict(kwargs)
    ratio = rest.pop('ratio', None)
    if 'ratio' in kwargs and type(ratio) not in (int, float):
        return False
    if any(type(value) is not int for value in chain(args, rest.values())):
        return False
    try:
        delta = SubRipTime(*args, **rest).ordinal
    except Exception:  # the pure path raises it after the ratio of the first time
        return False
    if type(delta) is not int or delta not in _I64:
        return False
    return bool(_cuemark.shift_items(items.data, delta, ratio))
