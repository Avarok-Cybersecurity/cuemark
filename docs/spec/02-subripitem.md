# SubRipItem

Module `pysrt.srtitem`; MRO `SubRipItem, ComparableMixin, object`.
Docstring paraphrase: `SubRipItem(index, start, end, text, position)`; index is
the position in the file (0 by default); start/end are `SubRipTime` or
anything coercible; text is the cue text; position is the raw "display
coordinates" string (SRT `X1:… Y2:…` or WebVTT-style settings).

## 1. Class constants

| Name | Value |
|------|-------|
| `ITEM_PATTERN` | `'%s\n%s --> %s%s\n%s\n'` |
| `TIMESTAMP_SEPARATOR` | `'-->'` |

## 2. Constructor

`SubRipItem(index=0, start=None, end=None, text='', position='')` — exact
signature `(self, index=0, start=None, end=None, text='', position='')`.

Instance attributes, set in this order and visible in `vars(item)` as
`{'index', 'start', 'end', 'position', 'text'}`:

* `index`: `int(index)` if that call succeeds; if it raises `ValueError` or
  `TypeError` the original object is kept unchanged. Observed: `1.5`→1,
  `2.9`→2, `-1.5`→-1, `True`→1, `'01'`→1, `' 7'`→7, `b'3'`→3; `'abc'`, `'1.5'`,
  `None`, `[1]` kept as given. A digit string longer than 4300 characters is
  kept as a str (the ValueError from the int-size limit is caught).
* `start`: `SubRipTime.coerce(start or 0)`. Any falsy value (`None`, `''`,
  `0`, `False`, `[]`, `{}`, `()`) yields a new zero time; a `SubRipTime`
  argument is stored **as the same object** (no copy). `'0'` is truthy and
  raises `InvalidTimeString`; `1.5` raises the "argument after *" TypeError.
* `end`: same rule as `start`.
* `position`: `str(position)` (so `None` becomes `'None'`, `5` becomes `'5'`,
  `False` becomes `'False'`).
* `text`: `str(text)` (`None` → `'None'`, `b'hi'` → `"b'hi'"`).

Only the constructor converts. Later assignment stores the raw object:
`item.start = 5` stores the int 5 (no coercion), `item.index = 1.5` stores
1.5, `item.position = None` stores None (and then `str(item)` raises
`AttributeError: 'NoneType' object has no attribute 'strip'`), `item.text = 5`
stores 5 (`str(item)` then prints `5`).

Unknown keyword: `TypeError: SubRipItem.__init__() got an unexpected keyword
argument 'foo'` (3.9: `__init__() got ...`).

## 3. `__str__` (serialisation of one cue)

`str(item)` is

    ITEM_PATTERN % (index, start, end, position_part, text)

with `%s` formatting of each object, where `position_part` is `' ' + position`
if `position.strip()` is non-empty, else `''`. Hence:

* `str(SubRipItem())` == `'0\n00:00:00,000 --> 00:00:00,000\n\n'`.
* `SubRipItem(1, T(0,0,1), T(0,0,2), 'Hello', 'X1:1')` →
  `'1\n00:00:01,000 --> 00:00:02,000 X1:1\nHello\n'`.
* Position is not stripped when emitted: `' X1:1'` gives two spaces before
  `X1:1`; `'  X1:1  '` keeps the trailing spaces; `'\n'` is whitespace-only and
  emits nothing.
* `index=None` prints `None`; a string index prints verbatim.
* Times print with `str(SubRipTime)` (negative → `00:00:00,000`).
* Text is emitted verbatim, including embedded `\r\n`, blank lines and a
  trailing newline (`text='a\n'` → `'...\na\n\n'`).
* There is no `__repr__`: `repr(item)` is the default
  `<pysrt.srtitem.SubRipItem object at 0x...>`. A drop-in should keep the
  default object repr (with the module path `pysrt.srtitem` if feasible); never
  rely on it in tests.

## 4. Properties (read-only; no setters)

* `duration`: `self.end - self.start`, a new `SubRipTime` (may be negative:
  start 3 s, end 1 s → `SubRipTime(-1, 59, 58, 0)`).
* `text_without_tags`: `self.text` with every substring matching "`<`, then
  any run (possibly empty) of characters other than `>` (newlines included),
  then `>`" removed, scanning left to right without overlap (the regex
  `<[^>]*>` replaced by `''`). Curly-brace ASS tags are **not** removed.
  Observed: `'<i>Hello</i>'`→`'Hello'`; `'a < b > c'`→`'a  c'`; `'a<b'`
  unchanged; `'<<i>>x'`→`'>x'`; `'<i\n>x</i>'`→`'x'`; `'<>x'`→`'x'`;
  `'{\\an8}Top'` unchanged; `'<font color="#ff0000">red</font>'`→`'red'`.
  Works on `str(text)` semantics because text is a str after construction.
* `characters_per_second`: let `n = len(text_without_tags.replace('\n', ''))`
  (only LF is removed; `\r` counts; tags removed; spaces count) and `ms =
  duration.ordinal`. If `ms` is 0 (falsy) the result is `0.0`; otherwise
  `n / (ms / 1000.0)` as a Python float (exactly this expression; e.g. 1 char
  over 11 ms is `90.90909090909092`, which differs from `1*1000.0/11`).
  Negative durations give negative values (`'Hello'`, 3 s → 1 s: `-2.5`).
  Examples: `'Hello world'` over 2 s → `5.5`; `'<i>Hello</i>'` over 1 s →
  `5.0`; `'ab\ncd'` → `4.0`; `'ab\r\ncd'` → `5.0`; `''` → `0.0`.

## 5. Methods

### `shift(*args, **kwargs)` → None, in place

Docstring paraphrase: `shift(hours, minutes, seconds, milliseconds, ratio)`;
adds the values to start and end. Implementation-visible behaviour: calls
`self.start.shift(*args, **kwargs)` then `self.end.shift(*args, **kwargs)`
(see `SubRipTime.shift`: ratio first, then offset). The time objects are
mutated in place (identity preserved). If `start` and `end` are the **same**
object, it is shifted twice (`SubRipItem(1, t, t).shift(seconds=1)` with `t` at
1 s leaves both at 3 s). Negative results are not clamped (they only print as
`00:00:00,000`). Errors from `SubRipTime.shift` propagate; if the error occurs
during the start shift the end is untouched.

### `SubRipItem.from_string(source)` (classmethod)

`cls.from_lines(source.splitlines())` — `str.splitlines()` without keepends,
so every Unicode line boundary (`\n`, `\r\n`, `\r`, `\x0b`, `\x0c`, `\x1c`,
`\x1d`, `\x1e`, `\x85`, `\u2028`, `\u2029`) splits. With bytes the
`splitlines` works but the later `'-->' in line` test raises
`TypeError: a bytes-like object is required, not 'str'`.

### `SubRipItem.from_lines(lines)` (classmethod)

`lines` must support `len()` and indexing (a list or tuple; an iterator raises
`TypeError: object of type 'list_iterator' has no len()`).

1. If `len(lines) < 2`: raise `InvalidItem()`.
2. Right-strip every line (`str.rstrip()`, all Unicode whitespace, including
   `\r`, `\n`, `\xa0`, `\x0c`).
3. If the first (stripped) line does **not** contain `'-->'`, it is the index
   line: `index = first_line` and the remaining lines are used; otherwise
   `index = None` and all lines are used.
4. The first remaining line is the timestamp line; split it with
   `split_timestamps` (below) into `start, end, position`; its
   `InvalidItem()` propagates (e.g. `['', '']` → index `''`, timestamp line
   `''` → `InvalidItem()`).
5. The text is `'\n'.join(rest)` of the lines after the timestamp line (already
   right-stripped). Empty lines inside are kept; trailing empty lines are kept
   as trailing `\n` characters (`['1', ts, 'a', '', '']` → text `'a\n\n'`).
6. Return `cls(index, start, end, text, position)` — so the index string goes
   through the constructor's `int()` attempt (`' 1'` → 1, `' abc'` stays
   `' abc'`, `''` stays `''`, `'\ufeff1'` stays `'\ufeff1'`, `'1.5'` stays),
   and `start`/`end` strings go through `coerce(x or 0)` (empty → 0, otherwise
   `SubRipTime.from_string`, whose `InvalidTimeString` propagates unchanged).

### `SubRipItem.split_timestamps(line)` (classmethod)

Returns a **generator** (not a list) of three stripped strings
`(start, end, position)`:

1. `parts = line.split('-->')`; if `len(parts) != 2` raise `InvalidItem()`
   (raised eagerly, at call time, before the generator is created).
2. `start = parts[0]`; the second part is stripped (`str.strip()`), then split
   once at the first ASCII space `' '` into `end` and `position` (position `''`
   if there is no space).
3. The generator yields `start.strip()`, `end.strip()`, `position.strip()`.

Only U+0020 separates end from position: a tab or U+3000 after the end time
stays inside `end` (`'a --> b\tc'` → `['a', 'b\tc', '']`; the later
`SubRipTime.from_string('00:00:02,000\tX1')` still parses because
`parse_int('000\tX1')` falls back to the leading digits). Observed:

| line | list(result) |
|------|--------------|
| `'00:00:01,000 --> 00:00:02,000'` | `['00:00:01,000', '00:00:02,000', '']` |
| `'00:00:01,000 --> 00:00:02,000 X1:1 Y1:2'` | `[..., ..., 'X1:1 Y1:2']` |
| `'a-->b c d'` | `['a', 'b', 'c d']` |
| `'-->'` | `['', '', '']` |
| `'  a  -->  b  '` | `['a', 'b', '']` |
| `'a --> b  c  d  '` | `['a', 'b', 'c  d']` |
| `'a --> b \u00a0c'` | `['a', 'b', 'c']` |
| `'--> b x'` | `['', 'b', 'x']` |
| `'foo'`, `'a --> b --> c'`, `''`, `'->'` | `InvalidItem` |

### Parsing consequences worth testing

* Arrow variants: `-->` with any surrounding whitespace or none is accepted;
  `->` is rejected (`InvalidItem`); `--->` contains `-->` once, leaving a
  leading `-` on the start part (`'a ---> b'` → start `'a -'`, parsed by
  `SubRipTime.from_string`).
* Timestamps without milliseconds (`00:00:01 --> 00:00:02`) raise
  `InvalidTimeString` (only 3 fields).
* `'1\n00:00:01,000 --> \nHello'` → end time 0 (empty end → `coerce(0)`).
* `'1\n00:00:01,000-->00:00:02,000pos\nHello'` → end parsed from
  `'00:00:02,000pos'` (ms 0), position `''`.
* `'-->\n00:00:01,000 --> 00:00:02,000\nx'` → the first line contains `-->`,
  so there is no index; start=end=0 and the text is the rest including the
  real timestamp line.
* `'\n1\n...'` (leading empty line) → index `''`, timestamp line `'1'` →
  `InvalidItem`.

## 6. Comparison and hashing

Uses `ComparableMixin` with `_cmpkey() == (self.start, self.end)` (a tuple of
the two `SubRipTime` objects). Tuple comparison therefore compares starts, then
ends, using `SubRipTime` comparison. Index, text and position are ignored:
`SubRipItem(1,1000,2000) == SubRipItem(9,1000,2000,'other')` is True.

* Against something without `_cmpkey` (int, None, tuple, list): the mixin
  returns `NotImplemented`; `==` falls back to identity (False), `!=` True,
  ordering raises the standard `TypeError: '<' not supported between instances
  of 'SubRipItem' and 'list'`.
* Against a `SubRipTime`: keys are a tuple vs an int → `==` is False; ordering
  goes through `SubRipTime`'s reflected comparison, which tries to coerce the
  item and raises `TypeError: pysrt.srttime.SubRipTime() argument after * must
  be an iterable, not SubRipItem`.
* `sorted()` sorts by `(start, end)` and is stable.
* Unhashable.

## 7. Equality of time objects inside items

Because `start`/`end` passed as `SubRipTime` are stored by reference, two items
(or an item and outside code) can share a time object; every in-place time
operation (`shift`, `+=`, descriptor assignment) is visible through all
holders. `SubRipFile.slice()` results share items (and hence times) with the
original file.
