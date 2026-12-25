"""The core's per-item write rule (cuemark-core ``write_item``, used by ``save``'s one-step
rendering) against every recorded ``file.write_into_calls`` case whose elements are all
items: the text it renders must equal the recorded ``write`` arguments joined
(05-serialisation §2 as corrected by the addendum in docs/spec/SOURCES.md)."""

from typing import Any, Dict, List

import pytest

from cuemark import srtfile
from golden.ops_file import _elements
from golden.values import decode
from test_golden import CASES

WRITE_CASES = [case for case in CASES if case['op'] == 'file.write_into_calls'
               and all('index' in spec for spec in case['args']['items'])
               and decode(case['args']['eol']) not in (None, '')]


def _plain(item: Any) -> bool:
    return (type(item.index) in (int, str, type(None))
            and type(item.start.ordinal) is int and type(item.end.ordinal) is int
            and all(-2 ** 63 <= value < 2 ** 63 for value in (
                item.start.ordinal, item.end.ordinal,
                item.index if type(item.index) is int else 0)))


def _render(case: Dict[str, Any]) -> Any:
    items: List[Any] = _elements(case['args']['items'])
    return items, srtfile._fast._cuemark.render_text(items, decode(case['args']['eol']))


def test_most_cases_render_in_the_core() -> None:
    rendered = [case for case in WRITE_CASES if _render(case)[1] is not None]
    assert len(rendered) > 200


@pytest.mark.parametrize('case', WRITE_CASES, ids=[case['id'] for case in WRITE_CASES])
def test_render_text_equals_the_recorded_writes(case: Dict[str, Any]) -> None:
    items, rendered = _render(case)
    if rendered is None:
        assert not all(_plain(item) for item in items)
    else:
        assert rendered == ''.join(decode(write) for write in case['expect']['ok'])
