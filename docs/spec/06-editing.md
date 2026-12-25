# Editing operations

Examples use `f = SubRipFile([I(1, 1000, 3000), I(2, 2000, 4000), I(3, 5000,
6000)], eol='\r', path='p', encoding='e')`, where `I(index, start_ms, end_ms)`
is `SubRipItem(index, start, end)` with integer millisecond times.

## 1. `SubRipFile.shift(*args, **kwargs)` → None

Docstring paraphrase: `shift(hours, minutes, seconds, milliseconds, ratio)`;
adds the given amounts to every item's start and end; `ratio` multiplies
first (for frame-rate conversion).

Calls `item.shift(*args, **kwargs)` for every element in order (each of which
calls `start.shift` then `end.shift`, see `01-subriptime.md` §8). The kwargs
dict is passed freshly to each call, so `ratio` applies to every item. In place,
returns `None`.

* `f.shift(seconds=1)` → starts 2000, 3000, 6000.
* `f.shift(ratio=2)` → every ordinal doubled with banker's rounding.
* `f.shift(seconds=1, ratio=2)` → `ordinal * 2 + 1000`.
* `f.shift(milliseconds=-5000)` → negative ordinals are kept (printed as
  `00:00:00,000`); nothing is removed or clamped.
* `f.shift(1)` → +1 hour (positional order hours, minutes, seconds, ms).
* Time objects shared between items, or between start and end of one item, are
  shifted once per reference (e.g. twice when `start is end`).
* A non-item element raises `AttributeError: 'str' object has no attribute
  'shift'` after the preceding items were already shifted.

## 2. `SubRipFile.slice(starts_before=None, starts_after=None, ends_before=None, ends_after=None)`

Docstring paraphrase: returns a new `SubRipFile` with the items matching all
given conditions; each argument is a `SubRipTime` or anything coercible.

Behaviour:

1. Start with all elements, in order.
2. For each argument, in the order `starts_before`, `starts_after`,
   `ends_before`, `ends_after`: **if the raw argument is truthy**, coerce it with
   `SubRipTime.coerce` and keep only elements with, respectively,
   `item.start < t`, `item.start > t`, `item.end < t`, `item.end > t` (strict).
   Falsy arguments (`None`, `0`, `''`, `{}`, `()`, `[]`, `False`) are ignored
   entirely — so `slice(starts_after=0)` keeps everything, including items with
   negative starts. A `SubRipTime` is always truthy, so
   `slice(starts_before=SubRipTime(0))` does filter (and keeps nothing with a
   non-negative start).
3. Return `SubRipFile(kept_items, eol=self._eol, path=self.path,
   encoding=self.encoding)`: the new object gets the stored `_eol` (possibly
   `None`, not the `os.linesep` fallback), `path` and `encoding`.

Observations (`f` above):

| Call | Indexes kept |
|------|--------------|
| `slice(starts_before=2000)` | `[1]` |
| `slice(starts_after=1000)` | `[2, 3]` |
| `slice(ends_before=4000)` | `[1]` |
| `slice(ends_after=3000)` | `[2, 3]` |
| `slice(starts_after=0)` | `[1, 2, 3]` (0 ignored) |
| `slice(starts_before={'seconds': 2})` | `[1]` |
| `slice()` | `[1, 2, 3]` |

* The result is a new object (`g is f` False, `g.data is f.data` False) whose
  elements are the **same item objects** (`g[0] is f[0]`). Shifting the slice
  shifts the original's items.
* `_eol`, `path` and `encoding` are copied (`'\r'`, `'p'`, `'e'`).
* Coercion errors propagate (`slice(starts_before='junk')` →
  `InvalidTimeString()`), even when no item would be compared. Each coercion is
  done once per argument (not once per item).
* Comparison with non-item elements raises the item/time comparison TypeError.

## 3. `SubRipFile.at(timestamp=None, **kwargs)`

Docstring paraphrase: returns the items displayed at the given moment;
accepts a time object/coercible value or keyword time components.

`time = timestamp or kwargs`, then
`return self.slice(starts_before=time, ends_after=time)`. So an item is
selected when `start < time < end` (strict on both sides: an item is **not**
visible at its exact start or end ms).

| Call | Indexes kept |
|------|--------------|
| `at(2500)` | `[1, 2]` |
| `at(seconds=2.5)` | `[1, 2]` (the dict `{'seconds': 2.5}` is coerced) |
| `at((0, 0, 2, 500))` | `[1, 2]` |
| `at(3000)` | `[2]` (item 1 ends exactly at 3000) |
| `at()` | `[1, 2, 3]` (empty dict is falsy → no filtering) |
| `at(0)` | `[1, 2, 3]` (0 is falsy → kwargs `{}` → no filtering) |
| `at(2500, seconds=1)` | `[1, 2]` (a truthy timestamp wins; kwargs ignored) |
| `at(None, seconds=1)` | uses `{'seconds': 1}` |

## 4. `SubRipFile.clean_indexes()` → None

Docstring paraphrase: sorts the items and renumbers them from 1; useful after
merging or splitting files.

1. `self.sort()` (UserList sort: `list.sort` on the data, using item `<`, i.e.
   by `(start, end)`, stable for equal keys).
2. Set `item.index = position` for positions `1..n` (ints), assigning the
   attribute directly.

Example: `[I(5,3000,4000), I(9,1000,2000), I(7,1000,1500), I(8,1000,1500,'b')]`
→ `[(1, 1000, 1500, ''), (2, 1000, 1500, 'b'), (3, 1000, 2000, ''), (4, 3000,
4000, '')]`. A non-item element makes the sort raise `TypeError: '<' not
supported between instances of 'str' and 'SubRipItem'` (wording depends on the
comparison order Python's sort uses) and no index is changed. The golden
group `file_clean_indexes` shuffles parsed files deterministically
(`random.Random(len(source)).shuffle(f.data)` — CPython's Mersenne Twister and
`shuffle` algorithm; the replay format stores the shuffled order explicitly so
no RNG is needed) and records the result.

## 5. `SubRipFile.text` (read-only)

`'\n'.join(item.text for item in self)`. See `03-subripfile.md` §5.

## 6. Item-level helpers

* `SubRipItem.duration` → `end - start` (new `SubRipTime`, may be negative).
* `SubRipItem.text_without_tags` → text with `<...>` runs removed (regex
  `<[^>]*>`), braces untouched.
* `SubRipItem.characters_per_second` → `len(text_without_tags.replace('\n',
  '')) / (duration.ordinal / 1000.0)`, `0.0` for a zero duration; negative for
  negative durations; exact float expression matters (see
  `02-subripitem.md` §4).
* `SubRipItem.shift(...)` → as `SubRipTime.shift` on start, then end.

## 7. Sorting

`f.sort()` without arguments sorts by `(start, end)`; `sorted(f)` returns a
plain `list`. `f.sort(key=lambda i: i.index)` etc. work as on lists. Items
compare equal when start and end are equal, regardless of text.
