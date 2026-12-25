# SubRipTime, TimeItemDescriptor, ComparableMixin

All values recorded on CPython 3.12.16 unless stated. "ordinal" means the total
number of milliseconds, the single piece of state a `SubRipTime` holds.

## 1. State

A `SubRipTime` instance has exactly one instance attribute:

* `ordinal`: a plain, writable instance attribute (appears in `vars(t)` as
  `{'ordinal': ...}`). It is **not** normalised or type-checked: it keeps
  whatever numeric type the arithmetic produced (int normally; float when a
  float went in, e.g. `SubRipTime(1.5).ordinal == 5400000.0`; `Decimal` or
  `Fraction` when those went in). Assigning `t.ordinal = '5'` succeeds; the
  failure only appears later (e.g. `repr(t)` then raises
  `TypeError: unsupported operand type(s) for //: 'str' and 'int'`).
* Arbitrary new attributes may be set (`t.foo = 5` works; there are no slots).

The ordinal may be negative; negative values are kept as they are (no clamping
in the state), but `str()` renders any negative ordinal as `00:00:00,000`.

## 2. Class constants

| Name | Value |
|------|-------|
| `HOURS_RATIO` | `3600000` |
| `MINUTES_RATIO` | `60000` |
| `SECONDS_RATIO` | `1000` |
| `TIME_PATTERN` | `'%02d:%02d:%02d,%03d'` |
| `TIME_REPR` | `'SubRipTime(%d, %d, %d, %d)'` |
| `RE_TIME_SEP` | compiled regex, `.pattern == '\\:|\\.|\\,'`, flags `re.UNICODE` (32) |
| `RE_INTEGER` | compiled regex, `.pattern == '^(\\d+)'`, flags `re.UNICODE` (32) |
| `hours`, `minutes`, `seconds`, `milliseconds` | `TimeItemDescriptor` instances (section 4) |

## 3. Constructor

`SubRipTime(hours=0, minutes=0, seconds=0, milliseconds=0)` — signature exactly
`(self, hours=0, minutes=0, seconds=0, milliseconds=0)`; all four may be given
positionally or by keyword. Docstring paraphrase: all arguments optional,
default 0.

The ordinal is computed with ordinary Python arithmetic, in this order:

    ordinal = hours * 3600000 + minutes * 60000 + seconds * 1000 + milliseconds

No validation, no range check, no int conversion. Consequences (all observed):

| Call | Result |
|------|--------|
| `SubRipTime()` | `SubRipTime(0, 0, 0, 0)` |
| `SubRipTime(1, 2, 3, 4)` | ordinal 3723004 |
| `SubRipTime(0, 0, 0, 1500)` | `SubRipTime(0, 0, 1, 500)` |
| `SubRipTime(0, 0, 90)` | `SubRipTime(0, 1, 30, 0)` |
| `SubRipTime(0, 90)` | `SubRipTime(1, 30, 0, 0)` |
| `SubRipTime(100)` | `SubRipTime(100, 0, 0, 0)`, str `100:00:00,000` |
| `SubRipTime(1, -30)` | `SubRipTime(0, 30, 0, 0)` |
| `SubRipTime(0, 0, 0, -1)` | ordinal -1, repr `SubRipTime(-1, 59, 59, 999)`, str `00:00:00,000` |
| `SubRipTime(1.5)` | ordinal `5400000.0` (float), repr `SubRipTime(1, 30, 0, 0)` |
| `SubRipTime(0, 0, 0, 1.7)` | ordinal `1.7`, repr `SubRipTime(0, 0, 0, 1)`, str `00:00:00,001` |
| `SubRipTime(True)` | ordinal 3600000 (bool is int) |
| `SubRipTime(None)` | `TypeError: unsupported operand type(s) for *: 'NoneType' and 'int'` |
| `SubRipTime('1')` | `TypeError: can only concatenate str (not "int") to str` (the str is first repeated 3,600,000 times by `*`, then `+` fails) |
| `SubRipTime(0, '1')` / `(0, 0, '1')` / `(0, 0, 0, '1')` | `TypeError: unsupported operand type(s) for +: 'int' and 'str'` |
| `SubRipTime(1, 2, 3, 4, 5)` | `TypeError: SubRipTime.__init__() takes from 1 to 5 positional arguments but 6 were given` (3.9: message starts `__init__()`) |
| `SubRipTime(foo=1)` | `TypeError: SubRipTime.__init__() got an unexpected keyword argument 'foo'` (3.9: `__init__() got ...`) |

Implementation note for the Rust port: the exact TypeErrors above arise
naturally if the Python-facing constructor really evaluates
`hours*3600000 + minutes*60000 + seconds*1000 + milliseconds` with Python
semantics on the given objects, left to right. A pure-integer fast path is fine
as long as non-int inputs fall back to Python arithmetic.

## 4. Component properties (`TimeItemDescriptor`)

`hours`, `minutes`, `seconds`, `milliseconds` are data descriptors of class
`pysrt.srttime.TimeItemDescriptor`.

`TimeItemDescriptor(ratio, super_ratio=0)` (signature
`(self, ratio, super_ratio=0)`); instance attributes `ratio` and
`super_ratio`. The four descriptors on `SubRipTime`:

| Descriptor | `ratio` | `super_ratio` |
|------------|---------|---------------|
| `hours` | 3600000 | 0 |
| `minutes` | 60000 | 3600000 |
| `seconds` | 1000 | 60000 |
| `milliseconds` | 1 | 1000 |

The descriptor works on any object with an `ordinal` attribute (it is generic;
it only reads/writes `instance.ordinal`).

* **get**: if `super_ratio` is 0 the value is `ordinal // ratio`; otherwise
  `(ordinal % super_ratio) // ratio`. Python floor semantics: for a negative
  ordinal, `hours` is negative and the other components are non-negative
  (`SubRipTime(0,0,0,-1)` → `(-1, 59, 59, 999)`; `-1001` → `(-1, 59, 58, 999)`;
  `-3723004` → `(-2, 57, 56, 996)`). With a float ordinal every component is a
  float (`SubRipTime(1.5)` → `(1.0, 30.0, 0.0, 0.0)`).
* **get on the class** (`SubRipTime.hours`): raises `AttributeError` with **no
  arguments** (`str(e) == ''`, `e.args == ()`). So `hasattr(SubRipTime,
  'hours')` is False even though the name is in `dir(SubRipTime)`. The upstream
  test `test_descriptor_from_class` exercises this.
* **set**: `ordinal += (value - current_component_value) * ratio`, with Python
  arithmetic. No normalisation, no type check:
  * on `SubRipTime(1,2,3,4)`: `minutes = 60` → `SubRipTime(2, 0, 3, 4)`;
    `seconds = 1000` → `SubRipTime(1, 18, 40, 4)`; `milliseconds = -1` →
    `SubRipTime(1, 2, 2, 999)`; `hours = 1.5` → ordinal `5523004.0`;
    `seconds = 1.5` → ordinal `3721504.0`, repr `SubRipTime(1, 2, 1, 504)`.
  * `t.hours = '7'` → `TypeError: unsupported operand type(s) for -: 'str' and 'int'`.
* **delete** (`del t.hours`): raises `AttributeError('__delete__')` (message
  `'__delete__'`), i.e. the descriptor defines no deleter.

## 5. String forms

* `repr(t)` = `TIME_REPR % (hours, minutes, seconds, milliseconds)` →
  `'SubRipTime(1, 2, 3, 4)'`. Components come from the descriptors, `%d`
  truncates floats toward zero. Negative ordinals show a negative hour:
  `'SubRipTime(-1, 59, 59, 999)'`. `repr(SubRipTime(-0.5))` is
  `'SubRipTime(-1, 30, 0, 0)'`.
* `str(t)`: if `ordinal < 0`, the result is `'00:00:00,000'`; otherwise
  `TIME_PATTERN % (hours, minutes, seconds, milliseconds)`, i.e. hours at least
  two digits (more if needed: `'100:00:00,000'`, `'1000000:00:00,000'`,
  `str(SubRipTime(0,0,0,10**20)) == '27777777777777:46:40,000'`), minutes and
  seconds two digits, milliseconds three digits, comma separator. Float
  components are truncated by `%d` (`SubRipTime(0,0,0,999.9)` →
  `'00:00:00,999'`; `SubRipTime(0,0,59.9999)` → `'00:00:59,999'`).
* `format(t)`, `f'{t}'`, `'%s' % t` all equal `str(t)` (no `__format__`
  override).
* NaN/inf ordinals: `repr` and `str` raise
  `ValueError: cannot convert float NaN to integer` (for inf too, because
  `inf % x` is NaN).
* `bool(t)` is always True (no `__bool__`/`__len__`), even for a zero time.
  This matters for `SubRipFile.slice` (see `06-editing.md`).

## 6. Iteration

`iter(t)` yields the four components `(hours, minutes, seconds, milliseconds)`
as computed by the descriptors: `tuple(SubRipTime(1,2,3,4)) == (1, 2, 3, 4)`;
`list(SubRipTime(0,0,0,-1)) == [-1, 59, 59, 999]`. There is no `__len__` and
no `__getitem__` (`len(t)` → `TypeError: object of type 'SubRipTime' has no
len()`; `t[0]` → `TypeError: 'SubRipTime' object is not subscriptable`).
Because a `SubRipTime` is iterable, `SubRipTime(*t)` round-trips it.

## 7. Class methods

### `SubRipTime.from_ordinal(ordinal)`

Returns `cls(milliseconds=int(ordinal))`. `int()` semantics: floats truncate
toward zero (`from_ordinal(1.5).ordinal == 1`, `from_ordinal(-1.5)` → -1),
numeric strings are accepted (`from_ordinal('5')` → 5 ms; `' 7'` works,
`'1.5'` raises `ValueError: invalid literal for int() with base 10: '1.5'`),
`None` → `TypeError: int() argument must be a string, a bytes-like object or a
real number, not 'NoneType'` (3.9: `... or a number, not 'NoneType'`). Always
returns an instance of `cls` (subclasses preserved).

### `SubRipTime.parse_int(digits)`

Helper used by `from_string`. Returns `int(digits)` if that succeeds; if `int()`
raises `ValueError`, returns `int(m.group(1))` where `m` is a match of
`RE_INTEGER` (`^(\d+)`, Unicode digits) at the start of the string, or `0` if
there is no match. Observed: `'12'`→12, `'12a'`→12, `'a12'`→0, `''`→0,
`' 12'`→12 (int() tolerates surrounding whitespace), `'-3'`→-3, `'+3'`→3,
`'1_000'`→1000, `'0x10'`→0, `'3.5'`→3, Arabic-Indic `'٣'`→3, `'٣a'`→3. A string
of more than 4300 digits makes both `int()` calls raise
`ValueError: Exceeds the limit (4300 digits) for integer string conversion...`
and that ValueError propagates.

### `SubRipTime.from_string(source)`

Docstring paraphrase: parses `HH:MM:SS,mmm` and raises `InvalidTimeString`.
Behaviour:

1. Split `source` with `RE_TIME_SEP`, i.e. at every `:`, `.` or `,`.
2. If the number of pieces is not exactly 4, raise `InvalidTimeString()` (no
   arguments).
3. Return `cls(*(parse_int(p) for p in pieces))` — hours, minutes, seconds,
   milliseconds in that order, then the usual ordinal arithmetic.

So separators are interchangeable, fields may have any width, and garbage after
digits is ignored. Observed:

| Input | Result |
|-------|--------|
| `'01:02:03,004'`, `'01:02:03.004'`, `'01:02:03:004'`, `'1,2,3,4'`, `'1.2.3.4'` | `SubRipTime(1, 2, 3, 4)` |
| `'1:2:3,4'` | `(1, 2, 3, 4)` (4 ms, not 400) |
| `'1:2:3,4000'` | `(1, 2, 7, 0)` |
| `'00:00:00,1000'` | `(0, 0, 1, 0)` |
| `'00:00:60,000'` | `(0, 1, 0, 0)`; `'00:61:00,000'` → `(1, 1, 0, 0)` |
| `'01:02:03,0045'` | `(1, 2, 3, 45)` |
| `'01:02:03,4a'`, `'01:02:03,004x'` | ms 4 |
| `'a1:02:03,004'`, `'0x1:02:03,004'` | hours 0 |
| `'-01:02:03,004'` | `SubRipTime(-1, 2, 3, 4)` (ordinal -3476996) |
| `'01:-02:03,004'` | `(0, 58, 3, 4)` |
| `'01::03,004'` | `(1, 0, 3, 4)`; `':::'` → zero; `'01:02:03,'` → `(1, 2, 3, 0)` |
| `' 01:02:03,004'`, `'01:02:03,004 '`, `'01:02:03,004\n'`, `'  1:  2: 3,  4'`, `'01 :02:03,004'` | `(1, 2, 3, 4)` |
| `'+1:02:03,004'` | hours 1; `'1_0:02:03,004'` → hours 10 |
| Arabic-Indic digits `'٠١:٠٢:٠٣,٠٠٤'` | `(1, 2, 3, 4)` |
| `'01:02:03'`, `'01:02'`, `'01'`, `''`, `'01:02:03;004'`, `'01-02-03,004'`, `'1:2:3.4.5'`, `'01:02:03,004,005'` | `InvalidTimeString` (args `()`) |
| `b'01:02:03,004'` | `TypeError: cannot use a string pattern on a bytes-like object` |

### `SubRipTime.from_time(source)`

`source` must be a `datetime.time`-like object with `hour`, `minute`,
`second`, `microsecond`. Result: `cls(hour, minute, second, microsecond //
1000)` (floor; `time(1,2,3,4999)` → 4 ms). A non-time argument fails with the
attribute error of the first attribute read:
`AttributeError: 'str' object has no attribute 'hour'`.

### `SubRipTime.coerce(other)`

Docstring lists: str/unicode, int/long, datetime.time, any iterable, dict.
Dispatch order (observed):

1. `other` is an instance of `SubRipTime` (or subclass): return **the same
   object** (`coerce(t) is t`).
2. `other` is a `str` or `bytes` (`isinstance(other, (str, bytes))`, subclasses
   included): `cls.from_string(other)`. Bytes therefore raise
   `TypeError: cannot use a string pattern on a bytes-like object`.
3. `other` is an `int` (including `bool` and int subclasses):
   `cls.from_ordinal(other)` (`coerce(True)` → 1 ms).
4. `other` is a `datetime.time`: `cls.from_time(other)`.
5. Otherwise try `cls(**other)`; if that raises `TypeError` (for any reason —
   not a mapping, non-string keys, unexpected keyword, or a TypeError raised by
   the arithmetic inside the constructor) fall back to `cls(*other)` and let
   whatever that raises propagate.

Consequences (all observed):

| Input | Result |
|-------|--------|
| `{'hours': 1}`, `UserDict(hours=1)`, `OrderedDict`, `defaultdict` | `SubRipTime(1, 0, 0, 0)` |
| `{'hours': 1.5}` | ordinal 5400000.0 |
| `{}` | zero time (`cls(**{})`) |
| `{1: 1}` | `**` fails (keywords must be strings) → `cls(*{1:1})` = `cls(1)` → 1 hour |
| `{'foo': 1}`, `{'hours': 1, 'foo': 2}`, `{'ratio': 2}`, `{'hours': 'x'}`, `{'hours': None}` | fallback `cls('foo', ...)` → `TypeError: can only concatenate str (not "int") to str` |
| `{'a':1,'b':2,'c':3,'d':4,'e':5}` | `TypeError: SubRipTime.__init__() takes from 1 to 5 positional arguments but 6 were given` |
| `(1, 2, 3, 4)`, `[1, 2, 3, 4]`, any iterator/generator | positional construction; `(1, 2, 3)` → `(1, 2, 3, 0)`; `()` → zero |
| `(1, 2, 3, 4, 5)` | the 6-positional TypeError above |
| `1.5`, `None`, `object()`, `timedelta`, `datetime.datetime` | `TypeError: pysrt.srttime.SubRipTime() argument after * must be an iterable, not float` (resp. `NoneType`, `object`, `datetime.timedelta`, `datetime.datetime`) |
| `'garbage'`, `'1'`, `'12'` | `InvalidTimeString` |
| `datetime.time(1, 2, 3, 4000)` | `SubRipTime(1, 2, 3, 4)` |

Note on the "argument after *" message: CPython builds it from the callee's
`__module__` and `__qualname__`, so for a drop-in the text would read
`cuemark...` unless the class reports `__module__ == 'pysrt.srttime'`. The
recommended approach is to give the drop-in classes the upstream
`__module__` values (`pysrt.srttime`, `pysrt.srtitem`, `pysrt.srtfile`) when
they are exposed through the `pysrt` shim, or at least to keep the message
shape. `golden.jsonl` records the upstream text.

`coerce` always produces instances of `cls` (subclass-preserving).

## 8. Instance methods

### `to_time()`

Returns `datetime.time(hours, minutes, seconds, milliseconds * 1000)` using the
descriptor components. Errors are datetime's own: hours ≥ 24 or negative
ordinal → `ValueError: hour must be in 0..23` (3.14 appends `, not 25`);
float components → `TypeError: 'float' object cannot be interpreted as an
integer` (3.9: `integer argument expected, got float`).

### `shift(*args, **kwargs)` (in place, returns None)

Docstring paraphrase: `shift(hours, minutes, seconds, milliseconds)`, all
optional, default 0. Behaviour:

1. If the keyword `ratio` is present (even if its value is `None`), remove it
   from kwargs and do `self *= ratio` first.
2. Then do `self += SubRipTime(*args, **kwargs)` with the remaining arguments
   (so unknown keywords raise the constructor's TypeError, after the ratio has
   already been applied).

Order matters: `SubRipTime(1,2,3,4).shift(seconds=1, ratio=2)` →
`SubRipTime(2, 4, 7, 8)` (ordinal 3723004*2 + 1000). `shift(ratio=None)` →
`TypeError: unsupported operand type(s) for *: 'int' and 'NoneType'`.
`shift(seconds=-10000)` on 1:02:03.004 gives a negative ordinal (repr
`SubRipTime(-2, 15, 23, 4)`, str `00:00:00,000`): no clamping.

## 9. Arithmetic

`other` is always passed through `coerce` first (same errors as above), except
for multiplication.

| Expression | Result |
|------------|--------|
| `a + b` | new `type(a)` instance, `from_ordinal(a.ordinal + coerce(b).ordinal)` (so the sum is truncated to int by `int()`) |
| `a - b` | new instance, `from_ordinal(a.ordinal - coerce(b).ordinal)` |
| `a * r` | new instance, `from_ordinal(round(a.ordinal * r))` |
| `a += b` | **in place**: `a.ordinal += coerce(b).ordinal`; returns `a` itself (`x is y` holds) |
| `a -= b` | in place, `a.ordinal -= coerce(b).ordinal`, returns `a` |
| `a *= r` | in place, `a.ordinal = int(round(a.ordinal * r))`, returns `a` |

Notes:

* `+`/`-` results are always new objects (`(a + b) is a` is False) with an int
  ordinal (`SubRipTime(0,0,0,1.5) + 0` has ordinal 1). In-place forms keep the
  raw sum (a float stays a float): after `t += 1000` on a float ordinal it is
  still float.
* `round()` is Python's round-half-to-even on the float product: 5 ms × 0.5 =
  2.5 → 2; 3 × 0.5 = 1.5 → 2; 7 × 0.5 → 4; 1 × 2.5 → 2; 3 × 2.5 → 8;
  2 × 1.25 = 2.5 → 2. `(1:02:03,004) * 1.5` → ordinal 5584506;
  `* (25/23.9)` → 3894356. Multiplying by an int keeps exact integers.
* Multiplication does not coerce: `a * '2'` → `TypeError: type str doesn't
  define __round__ method` (the int ordinal times a str is a repeated string);
  `a * SubRipTime(...)` → `TypeError: unsupported operand type(s) for *: 'int'
  and 'SubRipTime'`; `a *= None` → `TypeError: unsupported operand type(s) for
  *: 'int' and 'NoneType'`.
* There are **no reflected operators**: `1000 + a`, `(0,0,1,0) + a`, `2 * a`,
  `'x' + a` all fail with CPython's standard messages
  (`unsupported operand type(s) for +: 'int' and 'SubRipTime'`,
  `can only concatenate tuple (not "SubRipTime") to tuple`,
  `can only concatenate str (not "SubRipTime") to str`, `can't concat
  SubRipTime to bytes`, `can't multiply sequence by non-int of type
  'SubRipTime'` for `'2' * a`).
* Not supported: `/`, `//`, unary `-`, `abs()`, `int()`, `float()` (standard
  TypeErrors: `unsupported operand type(s) for /: 'SubRipTime' and 'int'`,
  `bad operand type for unary -: 'SubRipTime'`, `bad operand type for abs():
  'SubRipTime'`, `int() argument must be a string, a bytes-like object or a
  real number, not 'SubRipTime'`, `float() argument must be a string or a real
  number, not 'SubRipTime'`).
* `a + True` adds 1 ms; `a + 1.5` raises the "argument after *" TypeError
  (floats are not coercible).
* Results use `type(a)` / `cls`, so subclasses are preserved.

## 10. Comparison (`SubRipTime._compare`, overriding the mixin)

`a OP b` for OP in `== != < <= > >=`: `b` is coerced with `coerce` and the two
ordinals are compared with OP. Coercion errors **propagate** — they are not
turned into `NotImplemented`:

* For `a = SubRipTime(1,2,3,4)`: `a == '01:02:03,004'`, `a == 3723004`,
  `a == (1,2,3,4)`, `a == [1,2,3,4]`,
  `a == {'hours':1,'minutes':2,'seconds':3,'milliseconds':4}` and
  `a == datetime.time(1,2,3,4000)` are all True.
* `a == 3723004.0` raises `TypeError: pysrt.srttime.SubRipTime() argument
  after * must be an iterable, not float` (floats are not coercible).
* `a == 'garbage'` raises `InvalidTimeString`; `a == None`, `a == 1.5`,
  `a == object()` raise `TypeError: pysrt.srttime.SubRipTime() argument after
  * must be an iterable, not NoneType` (resp. float, object). The same for
  `!=` and ordering operators.
* Reflected forms work through Python's reflection: `3723004 == a` is True,
  `(1,2,3,4) < a` is False (evaluated as `a > (1,2,3,4)`), `'01:02:03,004' ==
  a` is True.
* `SubRipTime(1.0, 2, 3, 4) == SubRipTime(1, 2, 3, 4)` is True;
  `SubRipTime(0,0,0,-1) == SubRipTime(-1, 59, 59, 999)` is True.
* `SubRipTime == SubRipItem` raises the "argument after *" TypeError with
  `not SubRipItem` (an item is not iterable).
* `sorted()`, `min()`, `max()` work on lists of times. `x in [3723004]` uses
  `==` and is True for 1:02:03.004.
* `_cmpkey()` returns `self.ordinal`.

Unhashable (`__hash__ = None`).

## 11. `ComparableMixin` (`pysrt.comparablemixin`)

A tiny mixin defining `__eq__, __ne__, __lt__, __le__, __gt__, __ge__` in terms
of `self._compare(other, method)` where `method` is the corresponding binary
comparison on keys, and `__hash__ = None`.

The mixin's own `_compare(other, method)` (used by `SubRipItem`): compute
`method(self._cmpkey(), other._cmpkey())`; if that raises `AttributeError` or
`TypeError`, return `NotImplemented` (so Python falls back to the reflected
operation and finally to identity for `==`/`!=` or a TypeError for ordering).
`SubRipTime` overrides `_compare` as described in section 10.

`ComparableMixin.__ne__` is its own method using key inequality; when keys are
not comparable it returns `NotImplemented` like the others, and Python's
default then applies: `SubRipItem(1,1000,2000).__ne__(5)` and `.__eq__(5)` both
return `NotImplemented`, so `item != 1000` is True and `item == 1000` False.
