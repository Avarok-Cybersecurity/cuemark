# Compatibility with pysrt 1.1.2

cuemark reproduces the public interface of the Python package
[pysrt 1.1.2](https://pypi.org/project/pysrt/1.1.2/) (GPL-3.0). Every public name of `pysrt` and
its modules has a row here. "Same" means the same name, signature, defaults, return value,
object identity, output bytes, exceptions and messages, checked by the tests named below.

Migration is one import:

```diff
- import pysrt
+ import cuemark as pysrt
```

Code that imports the submodules maps one to one: `cuemark.srttime`, `cuemark.srtitem`,
`cuemark.srtfile`, `cuemark.srtexc`, `cuemark.comparablemixin`, `cuemark.compat`,
`cuemark.version` and `cuemark.commands`.

Evidence: pysrt's own test suite (75 tests, at the commit that made it run on Python 3.12)
runs unmodified against cuemark in CI on CPython 3.9 to 3.14 (`upstream-suite.yml`);
`tests/test_golden.py` replays the 4,397 recorded behaviours of `docs/spec/golden.jsonl`,
including 103 command-line cases, on the exact CPython releases they were recorded with;
`tests/test_differential.py` compares cuemark with pysrt 1.1.2 on seeded random documents.

## `pysrt` (package)

| Name | Status | Notes |
|---|---|---|
| `open`, `from_string`, `stream` | same | bound class methods of `SubRipFile`, as in pysrt |
| `SubRipFile`, `SubRipItem`, `SubRipTime` | same | |
| `Error`, `InvalidItem`, `InvalidTimeString` | same | `InvalidIndex` stays in `srtexc` and `srtitem` only |
| `ERROR_PASS`, `ERROR_LOG`, `ERROR_RAISE` | same | 0, 1, 2 |
| `VERSION`, `VERSION_STRING` | same | `(1, 0, 1)` and `'1.0.1'`, the values pysrt 1.1.2 reports |
| `__all__` | same | verbatim, including the names that do not exist, so `from cuemark import *` fails as `from pysrt import *` does |
| `__version__` | differs | absent in pysrt; cuemark's own version, `"0.1.0"` |

## `SubRipTime` (`srttime`)

| Item | Status | Notes |
|---|---|---|
| constructor `(hours=0, minutes=0, seconds=0, milliseconds=0)` | same | ordinal computed with Python arithmetic, any numeric type kept |
| `ordinal` attribute, `hours`/`minutes`/`seconds`/`milliseconds` descriptors (`TimeItemDescriptor`) | same | floor semantics, setter arithmetic, `AttributeError()` on class access, no deleter |
| `HOURS_RATIO`, `MINUTES_RATIO`, `SECONDS_RATIO`, `TIME_PATTERN`, `TIME_REPR`, `RE_TIME_SEP`, `RE_INTEGER` | same | |
| `repr`, `str`, iteration | same | negative ordinals print as `00:00:00,000` |
| `from_ordinal`, `from_string`, `from_time`, `parse_int`, `coerce` | same | coercion order and fallbacks as recorded |
| `+`, `-`, `*`, `+=`, `-=`, `*=` | same | `*` rounds half to even; no reflected operators |
| comparisons, `_compare`, `_cmpkey`, unhashable | same | coercion errors propagate |
| `to_time`, `shift(*args, ratio=...)` | same | ratio first, then the offset |

## `SubRipItem` (`srtitem`)

| Item | Status | Notes |
|---|---|---|
| constructor `(index=0, start=None, end=None, text='', position='')` | same | `int(index)` attempt, `coerce(x or 0)`, times kept by reference |
| `ITEM_PATTERN`, `TIMESTAMP_SEPARATOR` | same | |
| `str(item)` | same | position emitted unstripped when non-blank |
| `duration`, `text_without_tags`, `characters_per_second` | same | |
| `shift`, `from_string`, `from_lines`, `split_timestamps` | same | `split_timestamps` returns a generator |
| comparison by `(start, end)`, unhashable | same | |
| default `repr` | differs | `<cuemark.srtitem.SubRipItem object at ...>` |

## `SubRipFile` (`srtfile`)

| Item | Status | Notes |
|---|---|---|
| subclass of `collections.UserList`, constructor `(items=None, eol=None, path=None, encoding='utf-8')` | same | |
| `ERROR_*`, `DEFAULT_ENCODING`; module constants `BOMS`, `CODECS_BOMS`, `BIGGER_BOM` | same | |
| `eol` property (set-once rule), `text` | same | |
| `open(path='', encoding=None, error_handling=ERROR_PASS)` | same | BOM rules for the underscore codec names, encoding attribute, decode errors with the codecs reader's arguments |
| `from_string(source, **kwargs)`, `stream(source_file, error_handling)`, `read` | same | lazy `stream`; line numbers, `ERROR_RAISE` arguments, `ERROR_LOG` writes; a one-shot iterator's first line consumed by `read` |
| `write_into(output_file, eol=None)`, `save(path=None, encoding=None, eol=None)` | same | the same `write()` calls, the end-of-line rule, no BOM written, truncation before a `LookupError` |
| `shift`, `slice`, `at`, `clean_indexes` | same | shared objects shifted once per reference; strict bounds; falsy bounds ignored |
| `_guess_eol`, `_get_first_line`, `_detect_encoding`, `_open_unicode_file`, `_handle_error`, `_get_eol`, `_set_eol` | same | |
| list behaviour (slicing, `+`, `*`, `copy`, comparison, `repr`) | same | |

## `srtexc`, `comparablemixin`, `compat`, `version`

| Item | Status | Notes |
|---|---|---|
| `Error`, `InvalidItem`, `InvalidIndex`, `InvalidTimeString` | same | raised with no arguments, or `(line, source)` under `ERROR_RAISE` |
| `ComparableMixin` | same | |
| `compat.str`, `basestring`, `open`, `io_open`, `is_py2`, `is_py3` | same | |
| `version.VERSION`, `version.VERSION_STRING` | same | |

## `commands` (the command line)

| Item | Status | Notes |
|---|---|---|
| `shift`, `rate`, `split`, `break`, `-i`, `-e`, `-v`, help and error output | same | built with the running interpreter's `argparse`, so wording follows the CPython version exactly as pysrt's does; the `-i` defect (the file is left empty) is reproduced |
| `SubRipShifter`, `TimeAwareArgumentParser`, `main`, `underline` | same | |
| console script | differs | installed as `cuemark` (with `pip install "cuemark[cli]"`), not `srt`, so it never replaces another package's `srt` command; usage lines name the program it was started as |
| chardet | same | imported when `cuemark.commands` loads, as pysrt does; an optional extra rather than a hard dependency |

## Differences a caller can notice

1. **Module paths.** Classes report `cuemark.srttime`, `cuemark.srtitem` and `cuemark.srtfile`,
   which also shows in the CPython messages built from a class's path, for example
   `cuemark.srttime.SubRipTime() argument after * must be an iterable, not float`.
2. **No `DeprecationWarning` on CPython 3.14.** pysrt calls `codecs.open`, which warns on 3.14;
   cuemark performs the same steps with non-deprecated calls, so error types, arguments and
   bytes on disk are unchanged.
3. **Files are closed when parsing or encoding fails** (pysrt leaves that to the garbage
   collector); only the absence of a `ResourceWarning` shows it.
4. **The extension is required.** The parsing and writing fast paths live in
   `cuemark._cuemark`; there is no pure-Python mode to switch to. They step aside, and the
   pure-Python code that implements the specification runs instead, whenever a subclass
   overrides the parsing hooks, a class attribute of `SubRipItem` or `SubRipTime` has been
   replaced at run time, or an element is not exactly an item with int times.
5. **Extra private names.** `cuemark._cuemark` (the extension) and `cuemark._streamio` exist;
   `dir(cuemark)` is pysrt's list plus `__version__`.
