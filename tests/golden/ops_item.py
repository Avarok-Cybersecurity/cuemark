"""SubRipItem operations of golden-format.md section 4."""

from typing import Any, Dict

from cuemark import SubRipItem, SubRipTime

from .ops_time import COMPARISONS
from .values import decode, decode_kwargs, encode, exception, iinfo, tinfo


def _props(args: Dict[str, Any], expect: Any) -> Dict[str, Any]:
    item = SubRipItem(1, args['start'], args['end'], decode(args['text']))
    readers = (('text_without_tags', lambda: encode(item.text_without_tags)),
               ('characters_per_second', lambda: encode(item.characters_per_second)),
               ('duration', lambda: tinfo(item.duration)))
    wanted = set(key[:-len('_error')] if key.endswith('_error') else key
                 for key in (expect.get('ok') or {}))
    record: Dict[str, Any] = {}
    for name, read in readers:
        if name not in wanted:
            continue
        try:
            record[name] = read()
        except Exception as error:  # recorded, compared against the expectation
            record[name + '_error'] = exception(error)
    return record


def run(op: str, args: Dict[str, Any], expect: Any) -> Any:
    if op == 'item.from_string':
        return iinfo(SubRipItem.from_string(decode(args['s'])))
    if op == 'item.from_lines':
        return iinfo(SubRipItem.from_lines(decode(args['lines'])))
    if op == 'item.split_timestamps':
        return encode(list(SubRipItem.split_timestamps(decode(args['line']))))
    if op == 'item.new':
        return iinfo(SubRipItem(*decode(args['args']), **decode_kwargs(args['kwargs'])))
    if op == 'item.props':
        return _props(args, expect)
    if op == 'item.shift':
        item = SubRipItem(*args['item'])
        returned = item.shift(*decode(args['args']), **decode_kwargs(args['kwargs']))
        return {'return': encode(returned), 'after': iinfo(item)}
    if op == 'item.shift_shared_time':
        shared = SubRipTime(0, 0, 1)
        item = SubRipItem(1, shared, shared)
        item.shift(seconds=1)
        return iinfo(item)
    if op == 'item.cmp':
        return COMPARISONS[args['op']](SubRipItem(*args['a']), decode(args['b']))
    if op == 'item.hash':
        return hash(SubRipItem(*args['a']))
    if op == 'item.sorted':
        return [item.index for item in sorted(SubRipItem(*spec) for spec in args['items'])]
    raise ValueError('unknown op %s' % op)
