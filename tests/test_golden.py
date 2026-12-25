"""Replay every case of docs/spec/golden.jsonl against cuemark.

See docs/spec/golden-format.md. The only normalisation applied to the recorded
expectations is pysrt.<module>. -> cuemark.<module>. inside exception records.
CLI cases need chardet (7.8.0; 5.2.0 on CPython 3.9) and run only on the CPython
patch release they were recorded with (golden/ops_cli.py).
"""

import json
import os
import sys
from typing import Any, Callable, Dict, List

import pytest

from golden import ops_cli, ops_file, ops_item, ops_time
from golden.values import exception, normalise_expected

GOLDEN = os.path.join(os.path.dirname(__file__), '..', 'docs', 'spec', 'golden.jsonl')
LINESEP_OPS = {'file.eol_property', 'file.guess_eol_from_string', 'file.save_items'}
RUNNERS: Dict[str, Callable[[str, Dict[str, Any], Any], Any]] = {
    'time': ops_time.run, 'item': ops_item.run, 'file': ops_file.run, 'cli': ops_cli.run,
}


def _load() -> List[Dict[str, Any]]:
    with open(GOLDEN, encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


CASES = _load()


def expectation(case: Dict[str, Any]) -> Any:
    return case.get('variants', {}).get(ops_cli.minor(), case['expect'])


def _check_cli_preconditions() -> None:
    if ops_cli.patch() != ops_cli.RECORDED_PATCH.get(ops_cli.minor()):
        pytest.skip('CLI cases were recorded on CPython %s; this is %s (argparse wording '
                    'can change between patch releases)'
                    % (ops_cli.RECORDED_PATCH.get(ops_cli.minor(), 'another minor'),
                       ops_cli.patch()))
    try:
        import chardet
    except ImportError:
        pytest.fail('CLI cases need chardet==%s installed' % ops_cli.required_chardet())
    if chardet.__version__ != ops_cli.required_chardet():
        pytest.fail('CLI cases need chardet==%s, found %s'
                    % (ops_cli.required_chardet(), chardet.__version__))


def _depends_on_linesep(case: Dict[str, Any]) -> bool:
    if case['op'] == 'file.write_into_calls':
        return case['args']['eol'] in ({'t': 'none'}, {'t': 'str', 'v': ''})
    return case['op'] in LINESEP_OPS or '"_eol": null' in json.dumps(case['expect'])


@pytest.mark.parametrize('case', CASES, ids=[case['id'] for case in CASES])
def test_golden(case: Dict[str, Any]) -> None:
    if case['op'] == 'cli':
        _check_cli_preconditions()
    if sys.platform == 'win32' and _depends_on_linesep(case):
        pytest.skip('expectation recorded with os.linesep == "\\n"')
    expect = expectation(case)
    runner = RUNNERS[case['op'].split('.')[0]]
    try:
        actual = {'ok': runner(case['op'], case['args'], expect)}
    except Exception as error:  # the expectation may be an error record
        actual = {'error': exception(error)}
    assert actual == normalise_expected(expect)
