"""Focused tests for the behaviours of pysrt 1.1.2 that are easiest to get wrong."""

import io
import os
import warnings
from typing import Any, List

import pytest

import cuemark
from cuemark import SubRipFile, SubRipItem, SubRipTime
from cuemark.srtexc import InvalidItem

CUE = '1\n00:00:01,000 --> 00:00:02,000\nHello\n'


class Recorder(object):
    def __init__(self) -> None:
        self.writes: List[Any] = []

    def write(self, data: Any) -> None:
        self.writes.append(data)

    def flush(self) -> None:
        return None


def test_versions_and_all() -> None:
    assert cuemark.VERSION == (1, 0, 1) and cuemark.VERSION_STRING == '1.0.1'
    assert cuemark.__version__ == '0.1.0'
    assert cuemark.__doc__ is None
    assert cuemark.__all__ == ['SubRipFile', 'SubRipItem', 'SubRipFile', 'SUPPORT_UTF_32_LE',
                               'SUPPORT_UTF_32_BE', 'InvalidItem', 'InvalidTimeString']
    with pytest.raises(AttributeError, match='SUPPORT_UTF_32_LE'):
        exec('from cuemark import *', {})


def test_open_is_a_bound_classmethod() -> None:
    assert cuemark.open.__self__ is SubRipFile
    assert cuemark.from_string == SubRipFile.from_string


def test_item_keeps_time_identity_and_shifts_shared_time_twice() -> None:
    shared = SubRipTime(0, 0, 1)
    item = SubRipItem(1, shared, shared)
    assert item.start is shared and item.end is shared
    item.shift(seconds=1)
    assert shared.ordinal == 3000


def test_in_place_operators_return_the_same_object() -> None:
    time = SubRipTime(0, 0, 1)
    original = time
    time += 500
    assert time is original and time.ordinal == 1500
    assert (time + 1) is not original


def test_slice_shares_items_and_copies_attributes() -> None:
    subtitles = SubRipFile.from_string(CUE, eol='\r', path='p', encoding='e')
    sliced = subtitles.slice()
    assert sliced is not subtitles and sliced[0] is subtitles[0]
    assert (sliced._eol, sliced.path, sliced.encoding) == ('\r', 'p', 'e')
    assert subtitles[0:1]._eol is None


def test_eol_setter_only_fills_an_empty_eol() -> None:
    subtitles = SubRipFile()
    assert subtitles.eol == os.linesep
    subtitles.eol = None
    assert subtitles._eol is None
    subtitles.eol = 'X'
    subtitles.eol = 'Y'
    assert subtitles.eol == 'X'
    explicit = SubRipFile.from_string('1\r\n00:00:01,000 --> 00:00:02,000\r\nA\r\n', eol='\n')
    assert explicit.eol == '\n'


def test_read_consumes_the_first_line_of_a_one_shot_iterator() -> None:
    lines = ['1\r\n', '00:00:01,000 --> 00:00:02,000\r\n', 'A\r\n']
    from_iterator = SubRipFile().read(iter(lines))
    assert from_iterator.eol == '\r\n'
    assert [item.index for item in from_iterator] == [None]
    assert [item.index for item in SubRipFile().read(lines)] == [1]


def test_error_log_writes_header_bytes_and_newline_to_stderr(
        monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = Recorder()
    monkeypatch.setattr('sys.stderr', recorder)
    lines = ['j\u00fcnk\n', 'x\n', '\n', '1\n', '00:00:01,000 --> 00:00:02,000\n', 'A\n']
    items = list(SubRipFile.stream(lines, error_handling=SubRipFile.ERROR_LOG))
    assert len(items) == 1
    assert recorder.writes == ['PySRT-InvalidItem(line 2): \n', b'j?nk\nx\n', '\n']


def test_error_log_with_a_text_stderr_raises_type_error(
        monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr('sys.stderr', io.StringIO())
    with pytest.raises(TypeError):
        SubRipFile.from_string('junk\n', error_handling=SubRipFile.ERROR_LOG)


def test_error_raise_reports_line_and_source() -> None:
    with pytest.raises(InvalidItem) as caught:
        SubRipFile.from_string('\n\njunk\nmore\n\nx\n', error_handling=SubRipFile.ERROR_RAISE)
    assert caught.value.args == (4, 'junk\nmore\n')


def test_write_into_skips_the_separator_after_a_blank_line() -> None:
    recorder = Recorder()
    SubRipFile([5, 'x\n\n', 'y\n'], eol='\n').write_into(recorder)
    assert recorder.writes == ['5', '\n', 'x\n\n', 'y\n', '\n']


def test_utf8_bom_dropped_only_for_underscore_codec_names(tmp_path: Any) -> None:
    path = tmp_path / 'bom.srt'
    path.write_bytes(b'\xef\xbb\xbf' + CUE.encode('utf-8'))
    assert SubRipFile.open(str(path))[0].index == 1
    assert SubRipFile.open(str(path), encoding='utf_8')[0].index == 1
    assert SubRipFile.open(str(path), encoding='utf-8')[0].index == '\ufeff1'


def test_save_truncates_before_an_unknown_encoding_fails(tmp_path: Any) -> None:
    path = tmp_path / 'keep.srt'
    path.write_bytes(b'keep')
    with pytest.raises(LookupError, match='unknown encoding: bogus'):
        SubRipFile.from_string(CUE).save(str(path), encoding='bogus')
    assert path.read_bytes() == b''


def test_missing_file_reports_not_found_before_unknown_encoding(tmp_path: Any) -> None:
    with pytest.raises(FileNotFoundError):
        SubRipFile.open(str(tmp_path / 'missing.srt'), encoding='bogus')


def test_open_and_save_emit_no_deprecation_warning(tmp_path: Any) -> None:
    path = tmp_path / 'a.srt'
    path.write_text(CUE, encoding='utf-8')
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        SubRipFile.open(str(path)).save(str(tmp_path / 'b.srt'))


def test_descriptor_on_the_class_raises_bare_attribute_error() -> None:
    with pytest.raises(AttributeError) as caught:
        SubRipTime.hours
    assert caught.value.args == ()
