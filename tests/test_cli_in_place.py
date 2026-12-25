"""The ``-i`` defect of pysrt's ``srt``: the backup is made, the original ends up empty."""

import os
import subprocess
import sys
from typing import Any

import pytest

pytest.importorskip('chardet')

PACKAGE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'python'))
CUE = b'1\n00:00:01,000 --> 00:00:02,000\nHello\n'


def _srt(cwd: Any, *argv: str) -> 'subprocess.CompletedProcess[bytes]':
    env = dict(os.environ, PYTHONPATH=PACKAGE_ROOT)
    program = "import sys; sys.argv[0] = 'srt'; import cuemark.commands as c; c.main()"
    return subprocess.run([sys.executable, '-c', program] + list(argv), cwd=str(cwd),
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          stdin=subprocess.DEVNULL, timeout=120)


@pytest.mark.parametrize('command', [['shift', '1s'], ['rate', '23.976', '25'], ['break', '10']])
def test_in_place_leaves_an_empty_original_and_a_full_backup(tmp_path: Any, command: Any) -> None:
    (tmp_path / 'movie.srt').write_bytes(CUE)
    completed = _srt(tmp_path, '-i', *command, 'movie.srt')
    assert completed.returncode == 0 and completed.stdout == b''
    assert (tmp_path / 'movie.srt').read_bytes() == b''
    assert (tmp_path / 'movie.srt.bak').read_bytes() == CUE


def test_shift_to_stdout(tmp_path: Any) -> None:
    (tmp_path / 'movie.srt').write_bytes(CUE)
    completed = _srt(tmp_path, 'shift', '1s', 'movie.srt')
    assert completed.stdout == b'1\n00:00:02,000 --> 00:00:03,000\nHello\n\n'
