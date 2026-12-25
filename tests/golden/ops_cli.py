"""The ``cli`` operation: run cuemark.commands.main() as the ``srt`` program.

The CLI cases were recorded with chardet 7.8.0 (5.2.0 on CPython 3.9) and with
the exact CPython patch releases listed in RECORDED_PATCH: argparse wording can
change between patch releases, so other patch releases skip these cases.
"""

import base64
import os
import subprocess
import sys
import tempfile
from typing import Any, Dict

RECORDED_PATCH = {
    '3.9': '3.9.25', '3.10': '3.10.22', '3.11': '3.11.18',
    '3.12': '3.12.16', '3.13': '3.13.18', '3.14': '3.14.11',
}
REQUIRED_CHARDET = {'3.9': '5.2.0'}
DEFAULT_CHARDET = '7.8.0'
TRACEBACK_HEADER = 'Traceback (most recent call last):'
PACKAGE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'python'))
PROGRAM = ("import sys; sys.argv[0] = 'srt'; "
           "import cuemark.commands; cuemark.commands.main()")


def minor() -> str:
    return '%d.%d' % sys.version_info[:2]


def patch() -> str:
    return '%d.%d.%d' % sys.version_info[:3]


def required_chardet() -> str:
    return REQUIRED_CHARDET.get(minor(), DEFAULT_CHARDET)


def _environment() -> Dict[str, str]:
    env = dict(os.environ)
    for name in ('FORCE_COLOR', 'COLUMNS', 'LINES'):
        env.pop(name, None)
    env['PYTHON_COLORS'] = '0'
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    existing = env.get('PYTHONPATH')
    env['PYTHONPATH'] = PACKAGE_ROOT + (os.pathsep + existing if existing else '')
    return env


def _stderr(raw: bytes) -> Any:
    text = raw.decode('utf-8', 'replace')
    if TRACEBACK_HEADER not in text:
        return text
    return {'before_traceback': text[:text.index(TRACEBACK_HEADER)],
            'traceback_last_line': text.rstrip('\n').split('\n')[-1]}


def run(op: str, args: Dict[str, Any], expect: Any) -> Any:
    with tempfile.TemporaryDirectory() as directory:
        for name, data in args['files_in_b64'].items():
            with open(os.path.join(directory, name), 'wb') as stream:
                stream.write(base64.b64decode(data))
        completed = subprocess.run([sys.executable, '-c', PROGRAM] + list(args['argv']),
                                   cwd=directory, env=_environment(),
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=120)
        files_out = {}
        for name in sorted(os.listdir(directory)):
            with open(os.path.join(directory, name), 'rb') as stream:
                files_out[name] = base64.b64encode(stream.read()).decode('ascii')
    return {'exit': completed.returncode,
            'stdout_b64': base64.b64encode(completed.stdout).decode('ascii'),
            'stderr': _stderr(completed.stderr), 'files_out_b64': files_out}
