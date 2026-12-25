"""Python 2/3 names that pysrt exposed; on Python 3 they are the built-ins."""

import sys
from io import open as io_open

_ver = sys.version_info
is_py2 = _ver[0] == 2
is_py3 = _ver[0] == 3

str = str
basestring = (str, bytes)
open = io_open
