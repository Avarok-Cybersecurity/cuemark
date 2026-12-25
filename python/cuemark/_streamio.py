"""File opening with the observable behaviour of ``codecs.open``.

``codecs.open`` is deprecated from CPython 3.14 on. cuemark keeps its exact
semantics (binary file underneath, codec looked up after the file is opened,
StreamReaderWriter on top, the built-in text ``open`` when ``encoding`` is
None) without calling it, so no DeprecationWarning reaches users and no global
warning filter has to be touched.
"""

import builtins
import codecs
from typing import IO, Any, Optional, Union


def codecs_open(path: Any, mode: str,
                encoding: Optional[str]) -> Union[codecs.StreamReaderWriter, IO[Any]]:
    """``codecs.open(path, mode, encoding)``: strict errors, default buffering."""
    if encoding is not None and 'b' not in mode:
        mode = mode + 'b'
    file = builtins.open(path, mode, -1)
    if encoding is None:
        return file
    try:
        info = codecs.lookup(encoding)
        stream = codecs.StreamReaderWriter(file, info.streamreader,
                                           info.streamwriter, 'strict')
        setattr(stream, 'encoding', encoding)
    except BaseException:
        file.close()
        raise
    return stream
