"""SubRipFile operations of golden-format.md section 4."""

import base64
import os
import sys
import tempfile
from typing import Any, Callable, Dict, List

from cuemark import SubRipFile, SubRipItem

from .values import (StderrRecorder, decode, decode_kwargs, encode, exception,
                     finfo, iinfo, literal, write_into_text)


def _recorded(action: Callable[[], Any]) -> Dict[str, Any]:
    recorder = StderrRecorder()
    saved = sys.stderr
    sys.stderr = recorder  # type: ignore[assignment]
    try:
        return {'value': action(), 'stderr_writes': recorder.writes}
    except Exception as error:  # recorded under ok.raised, as the format says
        return {'raised': exception(error), 'stderr_writes': recorder.writes}
    finally:
        sys.stderr = saved


def _attrs(subtitles: SubRipFile) -> Dict[str, Any]:
    return {'_eol': encode(subtitles._eol), 'path': encode(subtitles.path),
            'encoding': encode(subtitles.encoding)}


def _positions(original: SubRipFile, selected: SubRipFile) -> List[int]:
    return [next(i for i, item in enumerate(original) if item is chosen)
            for chosen in selected]


def _open(args: Dict[str, Any], save_kwargs: Dict[str, Any]) -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as directory:
        source = os.path.join(directory, 'input.srt')
        target = os.path.join(directory, 'saved.srt')
        with open(source, 'wb') as stream:
            stream.write(base64.b64decode(args['data_b64']))
        outcome = _recorded(lambda: SubRipFile.open(source, **decode_kwargs(args['kwargs'])))
        if 'raised' in outcome:
            return outcome
        subtitles = outcome.pop('value')
        outcome['file'] = finfo(subtitles, '<input path>')
        try:
            subtitles.save(target, **save_kwargs)
        except Exception as error:  # recorded, compared against the expectation
            outcome['save_error'] = exception(error)
        else:
            with open(target, 'rb') as stream:
                outcome['saved_b64'] = base64.b64encode(stream.read()).decode('ascii')
        return outcome


def _elements(specs: List[Dict[str, Any]]) -> List[Any]:
    elements: List[Any] = []
    for spec in specs:
        if 'value' in spec:
            elements.append(decode(spec['value']))
        elif 'not_item' in spec:
            elements.append(literal(spec['not_item']))
        else:
            elements.append(SubRipItem(decode(spec['index']), decode(spec['start']['ordinal']),
                                       decode(spec['end']['ordinal']), spec['text'],
                                       spec['position']))
    return elements


def _write_into_calls(args: Dict[str, Any]) -> List[Any]:
    recorder = StderrRecorder()
    SubRipFile(_elements(args['items'])).write_into(recorder, eol=decode(args['eol']))
    return recorder.writes


def _save_items(args: Dict[str, Any]) -> str:
    items = _elements(args['items'])
    with tempfile.TemporaryDirectory() as directory:
        target = os.path.join(directory, 'saved.srt')
        SubRipFile(items).save(target, **decode_kwargs(args['save_kwargs']))
        with open(target, 'rb') as stream:
            return base64.b64encode(stream.read()).decode('ascii')


def _list_behaviour() -> Dict[str, Any]:
    source = ('1\n00:00:01,000 --> 00:00:02,000\nHello\n\n'
              '2\n00:00:03,000 --> 00:00:04,000\nWorld\n')
    subtitles = SubRipFile.from_string(source)
    plain = list(subtitles)
    record: Dict[str, Any] = {
        'slice_type': type(subtitles[0:1]).__name__,
        'slice_attrs': _attrs(subtitles[0:1]),
        'slice_shares': subtitles[0:1][0] is subtitles[0],
        'add_type': type(subtitles + subtitles).__name__,
        'radd_type': type([1] + subtitles).__name__,
        'mul_len': len(subtitles * 2),
        'eq_list': subtitles == plain,
        'bool_empty': bool(SubRipFile()),
        'text': subtitles.text,
        'repr_empty': repr(SubRipFile()),
        'F_items_copied': SubRipFile(plain).data is plain,
        'F_str_items': encode(SubRipFile('ab').data),
    }
    try:
        hash(subtitles)
    except TypeError as error:
        record['hash_error'] = exception(error)
    return record


def _from_string_op(args: Dict[str, Any]) -> Dict[str, Any]:
    kwargs = decode_kwargs(args['kwargs'])
    outcome = _recorded(lambda: SubRipFile.from_string(decode(args['s']), **kwargs))
    if 'value' in outcome:
        subtitles = outcome.pop('value')
        outcome['file'] = finfo(subtitles, encode(subtitles.path))
    return outcome


def _stream_op(args: Dict[str, Any]) -> Dict[str, Any]:
    lines = decode(args['lines'])
    outcome = _recorded(lambda: [iinfo(item) for item in
                                 SubRipFile.stream(lines, error_handling=args['error_handling'])])
    if 'value' in outcome:
        outcome['items'] = outcome.pop('value')
    return outcome


def run(op: str, args: Dict[str, Any], expect: Any) -> Any:
    if op == 'file.from_string':
        return _from_string_op(args)
    if op == 'file.stream':
        return _stream_op(args)
    if op == 'file.eol_property':
        subtitles = SubRipFile(eol=decode(args['init']))
        observed = [encode(subtitles.eol)]
        for value in args['sets']:
            subtitles.eol = decode(value)
            observed.append(encode(subtitles.eol))
        return {'observed': observed, '_eol': encode(subtitles._eol)}
    if op == 'file.guess_eol_from_string':
        return SubRipFile.from_string(decode(args['s'])).eol
    if op == 'file.open':
        return _open(args, {})
    if op == 'file.open_then_save':
        return _open(args, decode_kwargs(args['save_kwargs']))
    if op == 'file.save_items':
        return _save_items(args)
    if op == 'file.write_into_calls':
        return _write_into_calls(args)
    if op == 'file.save_no_path':
        SubRipFile.from_string('1\n00:00:01,000 --> 00:00:02,000\nx\n').save()
        return None
    if op == 'file.list_behaviour':
        return _list_behaviour()
    subtitles = SubRipFile.from_string(args['s'])
    if op == 'file.slice':
        selected = subtitles.slice(**decode_kwargs(args['kwargs']))
        return {'selected_positions': _positions(subtitles, selected),
                'type': type(selected).__name__, 'attrs': _attrs(selected)}
    if op == 'file.at':
        selected = subtitles.at(*decode(args['args']), **decode_kwargs(args['kwargs']))
        return {'selected_positions': _positions(subtitles, selected)}
    if op == 'file.shift':
        returned = subtitles.shift(*decode(args['args']), **decode_kwargs(args['kwargs']))
        record = {'return': encode(returned), 'write_into': write_into_text(subtitles)}
        if 'return' not in (expect.get('ok') or {}):
            del record['return']
        return record
    if op == 'file.clean_indexes':
        order = expect['ok']['shuffled_positions']
        parsed = list(subtitles.data)
        subtitles.data[:] = [parsed[position] for position in order]
        before = [item.text for item in subtitles]
        returned = subtitles.clean_indexes()
        return {'order_before': before, 'shuffled_positions': order,
                'return': encode(returned), 'write_into': write_into_text(subtitles)}
    raise ValueError('unknown op %s' % op)
