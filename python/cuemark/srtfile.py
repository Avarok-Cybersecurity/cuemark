"""A SubRip file: a list of SubRipItem with reading, writing and editing."""

import codecs  # noqa: F401
import os
import sys
from collections import UserList
from copy import copy  # noqa: F401
from itertools import chain  # noqa: F401
from typing import (Any, Dict, Iterable, Iterator, List, Optional, Tuple,
                    Type, TypeVar)

from . import _fast
from ._streamio import codecs_open
from .compat import str
from .srtexc import Error, InvalidItem, InvalidTimeString  # noqa: F401
from .srtitem import SubRipItem
from .srttime import SubRipTime

_F = TypeVar('_F', bound='SubRipFile')

BOMS = ((codecs.BOM_UTF32_LE, 'utf_32_le'),
        (codecs.BOM_UTF32_BE, 'utf_32_be'),
        (codecs.BOM_UTF16_LE, 'utf_16_le'),
        (codecs.BOM_UTF16_BE, 'utf_16_be'),
        (codecs.BOM_UTF8, 'utf_8'))
CODECS_BOMS = dict((name, '\ufeff') for _bom, name in BOMS)
BIGGER_BOM = max(len(bom) for bom, _name in BOMS)


def _parse_lines_into(target: 'SubRipFile', lines: Iterable[Any],
                      error_handling: Any) -> None:
    """Seam: parse ``lines`` and append the items to ``target``."""
    target.extend(target.stream(lines, error_handling=error_handling))


def _write_items_into(output_file: Any, items: Iterable[Any], eol: Any) -> None:
    """Seam: write each element, ``\n`` replaced by ``eol``, then ``eol`` unless it ends in two."""
    if _fast.write_items(output_file, items, eol):
        return
    blank_line = eol * 2
    for item in items:
        rendered = str(item).replace('\n', eol)
        output_file.write(rendered)
        if not rendered.endswith(blank_line):
            output_file.write(eol)


def _shift_items(items: Iterable[Any], args: Tuple[Any, ...],
                 kwargs: Dict[str, Any]) -> None:
    """Seam: ``item.shift(*args, **kwargs)`` for every element, in order."""
    if _fast.shift(items, args, kwargs):
        return
    for item in items:
        item.shift(*args, **kwargs)


class SubRipFile(UserList):  # type: ignore[type-arg]
    """SubRipFile(items, eol, path, encoding).

    ``items`` is a list of SubRipItem (empty by default); ``eol`` the line
    terminator used when writing (the one detected on reading, otherwise
    ``os.linesep``); ``path`` and ``encoding`` are what ``save()`` uses when it
    is given none.
    """

    ERROR_PASS = 0
    ERROR_LOG = 1
    ERROR_RAISE = 2

    DEFAULT_ENCODING = 'utf_8'

    def __init__(self, items: Optional[Iterable[Any]] = None, eol: Any = None,
                 path: Any = None, encoding: Any = 'utf-8') -> None:
        UserList.__init__(self, items)
        self._eol = eol
        self.path = path
        self.encoding = encoding

    def _get_eol(self) -> Any:
        return self._eol or os.linesep

    def _set_eol(self, eol: Any) -> None:
        if not self._eol:
            self._eol = eol

    eol = property(_get_eol, _set_eol)

    def slice(self: _F, starts_before: Any = None, starts_after: Any = None,
              ends_before: Any = None, ends_after: Any = None) -> _F:
        """Items matching every given bound (strict comparisons); falsy
        bounds are ignored. The new file shares the item objects."""
        kept: List[Any] = list(self.data)
        if starts_before:
            limit = SubRipTime.coerce(starts_before)
            kept = [item for item in kept if item.start < limit]
        if starts_after:
            limit = SubRipTime.coerce(starts_after)
            kept = [item for item in kept if item.start > limit]
        if ends_before:
            limit = SubRipTime.coerce(ends_before)
            kept = [item for item in kept if item.end < limit]
        if ends_after:
            limit = SubRipTime.coerce(ends_after)
            kept = [item for item in kept if item.end > limit]
        return self.__class__(kept, eol=self._eol, path=self.path,
                              encoding=self.encoding)

    def at(self: _F, timestamp: Any = None, **kwargs: Any) -> _F:
        """Items displayed at ``timestamp`` (or at the keyword components)."""
        time = timestamp or kwargs
        return self.slice(starts_before=time, ends_after=time)

    def shift(self, *args: Any, **kwargs: Any) -> None:
        """Shift every item; see SubRipTime.shift for the arguments."""
        _shift_items(self, args, kwargs)

    def clean_indexes(self) -> None:
        """Sort the items and renumber them from 1."""
        self.sort()
        for position, item in enumerate(self, 1):
            item.index = position

    @property
    def text(self) -> str:
        return '\n'.join(item.text for item in self)

    @classmethod
    def open(cls: Type[_F], path: Any = '', encoding: Any = None,
             error_handling: Any = ERROR_PASS) -> _F:
        """Read a file. Without ``encoding`` a byte order mark decides,
        otherwise UTF-8 is assumed."""
        opened = _fast.open_file(cls, path, encoding, error_handling, CODECS_BOMS)
        if opened:
            return opened[0]
        source_file, encoding = cls._open_unicode_file(path, claimed_encoding=encoding)
        try:
            new_file = cls(path=path, encoding=encoding)
            new_file.read(source_file, error_handling=error_handling)
        finally:
            source_file.close()
        return new_file

    @classmethod
    def from_string(cls: Type[_F], source: Any, **kwargs: Any) -> _F:
        """Parse a str; keywords other than ``error_handling`` go to the
        constructor."""
        error_handling = kwargs.pop('error_handling', cls.ERROR_PASS)
        new_file = cls(**kwargs)
        if not _fast.read_text(new_file, source, error_handling):
            new_file.read(source.splitlines(True), error_handling=error_handling)
        return new_file

    def read(self: _F, source_file: Iterable[Any],
             error_handling: Any = ERROR_PASS) -> _F:
        """Parse the lines of ``source_file`` and append the items."""
        self.eol = self._guess_eol(source_file)
        _parse_lines_into(self, source_file, error_handling)
        return self

    @classmethod
    def stream(cls, source_file: Iterable[Any],
               error_handling: Any = ERROR_PASS) -> Iterator[SubRipItem]:
        """Yield each item as soon as its block has been read."""
        block: List[Any] = []
        last_line = 0
        for line_number, line in enumerate(source_file, 1):
            if line.strip():
                block.append(line)
                last_line = line_number
            elif block:
                item = cls._parse_block(block, error_handling, last_line)
                block = []
                if item is not None:
                    yield item
        if block:
            item = cls._parse_block(block, error_handling, last_line)
            if item is not None:
                yield item

    @classmethod
    def _parse_block(cls, block: List[Any], error_handling: Any,
                     line_number: int) -> Optional[SubRipItem]:
        try:
            return SubRipItem.from_lines(block)
        except (InvalidItem, InvalidTimeString) as caught:
            error = type(caught)(line_number, ''.join(block))
        cls._handle_error(error, error_handling, line_number)
        return None

    def write_into(self, output_file: Any, eol: Any = None) -> None:
        """Write the SubRip text into any object with a ``write`` method."""
        _write_items_into(output_file, self, eol or self.eol)

    def save(self, path: Any = None, encoding: Any = None, eol: Any = None) -> None:
        """Write to ``path`` or ``self.path`` in ``encoding`` or ``self.encoding``."""
        path = path or self.path
        encoding = encoding or self.encoding
        save_file = codecs_open(path, 'w+', encoding=encoding)
        try:
            if not _fast.save_into(self, save_file, encoding, eol, _write_items_into):
                self.write_into(save_file, eol=eol)
        finally:
            save_file.close()

    @classmethod
    def _guess_eol(cls, string_iterable: Iterable[Any]) -> Any:
        first_line = cls._get_first_line(string_iterable)
        for eol in ('\r\n', '\r', '\n'):
            if first_line.endswith(eol):
                return eol
        return os.linesep

    @classmethod
    def _get_first_line(cls, string_iterable: Iterable[Any]) -> Any:
        position = string_iterable.tell() if hasattr(string_iterable, 'tell') else 0
        first_line = next(iter(string_iterable), '')
        if hasattr(string_iterable, 'seek'):
            string_iterable.seek(position)
        return first_line

    @classmethod
    def _detect_encoding(cls, path: Any) -> str:
        with open(path, 'rb') as stream:
            head = stream.read(BIGGER_BOM)
        for bom, encoding in BOMS:
            if head.startswith(bom):
                return encoding
        return cls.DEFAULT_ENCODING

    @classmethod
    def _open_unicode_file(cls, path: Any, claimed_encoding: Any = None) -> Tuple[Any, Any]:
        encoding = claimed_encoding or cls._detect_encoding(path)
        source_file = codecs_open(path, 'r', encoding=encoding)
        bom = CODECS_BOMS.get(encoding)
        if bom is not None and source_file.read(len(bom)) != bom:
            source_file.seek(0)
        return source_file, encoding

    @classmethod
    def _handle_error(cls, error: Exception, error_handling: Any, index: Any) -> None:
        if error_handling == cls.ERROR_RAISE:
            raise error
        if error_handling == cls.ERROR_LOG:
            stderr = sys.stderr
            stderr.write('PySRT-%s(line %s): \n' % (type(error).__name__, index))
            stderr.write(error.args[1].encode('ascii', 'replace'))
            stderr.write('\n')


_fast.bind(SubRipFile)
