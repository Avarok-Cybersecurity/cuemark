"""SubRipTime operations of golden-format.md section 4."""

import operator
from typing import Any, Callable, Dict

from cuemark import SubRipTime

from .values import decode, decode_kwargs, encode, tinfo

COMPARISONS: Dict[str, Callable[[Any, Any], Any]] = {
    '==': operator.eq, '!=': operator.ne, '<': operator.lt,
    '<=': operator.le, '>': operator.gt, '>=': operator.ge,
}


def _binop(time: Any, op: str, other: Any) -> Any:
    if op == '+':
        return time + other
    if op == '-':
        return time - other
    if op == '*':
        return time * other
    if op == '+=':
        time += other
    elif op == '-=':
        time -= other
    elif op == '*=':
        time *= other
    else:
        raise ValueError(op)
    return time


def _unary(time: Any, op: str) -> Any:
    actions: Dict[str, Callable[[], Any]] = {
        '/': lambda: time / 2, '//': lambda: time // 2, 'neg': lambda: -time,
        'abs': lambda: abs(time), 'int': lambda: int(time),
        'float': lambda: float(time), 'bool': lambda: bool(time),
        'len': lambda: len(time), 'hash': lambda: hash(time),
        'getitem0': lambda: time[0], 'iter': lambda: list(time),
        'rmul2': lambda: 2 * time,
    }
    return actions[op]()


def _typed_or_time(value: Any) -> Any:
    return tinfo(value) if isinstance(value, SubRipTime) else encode(value)


def run(op: str, args: Dict[str, Any], expect: Any) -> Any:
    if op == 'time.new':
        return tinfo(SubRipTime(*decode(args['args']), **decode_kwargs(args['kwargs'])))
    if op == 'time.from_string':
        return tinfo(SubRipTime.from_string(decode(args['s'])))
    if op == 'time.from_ordinal':
        return tinfo(SubRipTime.from_ordinal(decode(args['v'])))
    if op == 'time.coerce':
        return tinfo(SubRipTime.coerce(decode(args['v'])))
    if op == 'time.from_time':
        return tinfo(SubRipTime.from_time(decode(args['v'])))
    if op == 'time.parse_int':
        return encode(SubRipTime.parse_int(decode(args['s'])))
    time = SubRipTime(*args['a'])
    if op == 'time.binop':
        result = _binop(time, args['op'], decode(args['b']))
        return {'result': tinfo(result), 'same_object': result is time,
                'left_after': tinfo(time)}
    if op == 'time.rbinop':
        other = decode(args['b'])
        result = other + time if args['op'] == '+' else other - time
        return {'result': _typed_or_time(result)}
    if op == 'time.unary':
        return _typed_or_time(_unary(time, args['op']))
    if op == 'time.cmp':
        compare = COMPARISONS[args['op']]
        other = decode(args['b'])
        return compare(other, time) if args['reflected'] else compare(time, other)
    if op == 'time.setattr':
        setattr(time, args['attr'], decode(args['v']))
        return tinfo(time)
    if op == 'time.shift':
        returned = time.shift(*decode(args['args']), **decode_kwargs(args['kwargs']))
        return {'return': encode(returned), 'after': tinfo(time)}
    if op == 'time.to_time':
        return encode(time.to_time())
    raise ValueError('unknown op %s' % op)
