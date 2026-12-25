# cuemark behavioural specification: overview

This specification describes the observable behaviour of the Python package
**pysrt 1.1.2** (PyPI, released 2020-01-20) so that an independent
implementation (`cuemark`, MIT OR Apache-2.0, Rust core via PyO3) can be a
drop-in replacement for `import pysrt`. Everything here was obtained from
published metadata, docstrings, `dir()`/`inspect.signature` output and
black-box experiments; see `SOURCES.md` for the clean-room record.

Primary interpreter for all recorded values: CPython 3.12.16 (macOS arm64).
Experiments were repeated on CPython 3.9.25, 3.10.22, 3.11.18, 3.13.18 and
3.14.11. Where the result differs between versions the difference always comes
from CPython itself (wording of a built-in error message, argparse output) and
is recorded explicitly, both in the prose and in `golden.jsonl` (`variants`).

Chapters:

| File | Content |
|------|---------|
| `00-overview.md` | this file: modules, public names, exceptions, versions |
| `01-subriptime.md` | `SubRipTime`, `TimeItemDescriptor`, `ComparableMixin` |
| `02-subripitem.md` | `SubRipItem` |
| `03-subripfile.md` | `SubRipFile` (construction, list behaviour, attributes, `open`, `read`, `stream`, `save`) |
| `04-parsing.md` | the grammar, block splitting, error handling, encodings, BOMs, EOL detection |
| `04-parsing-examples.md` | generated table: input, parsed items, re-serialised output |
| `05-serialisation.md` | `__str__` of items, `write_into`, `save`, byte-exact rules |
| `06-editing.md` | `shift`, `slice`, `at`, `clean_indexes`, `text`, `duration`, `characters_per_second`, `text_without_tags` |
| `07-cli.md` | the `srt` console script |
| `cli-captures.json` | exact help/usage/error output of `srt` on each CPython version |
| `golden-format.md` / `golden.jsonl` | 4,024 replayable black-box cases |
| `test-suite.md` | pysrt's own test suite: location, commit, how to run, results |
| `performance-claims.md` | upstream claims (none) and lab timings |
| `SOURCES.md` | sources and the read / not-read protocol |

## Distribution facts

* Distribution name `pysrt`, version `1.1.2`, sdist only (`pysrt-1.1.2.tar.gz`,
  sha256 `b4f844ba33e4e7743e9db746492f3a193dc0bc112b153914698e7c1cdeb9b0b9`).
* Declared licence `GPLv3`; classifiers mention Python 2.7, 3, 3.4, 3.5.
* Install requirement: `chardet` (unversioned). The library proper never uses
  chardet; only `pysrt.commands` (the CLI) imports it, at module import time.
  Without chardet installed `import pysrt` works and `import pysrt.commands`
  raises `ModuleNotFoundError: No module named 'chardet'`.
* Console entry point: `srt = pysrt.commands:main`.
* Top-level package: `pysrt`.

## Version attributes (a known upstream inconsistency)

The 1.1.2 release still reports the version of an earlier release:

| Name | Value |
|------|-------|
| `pysrt.VERSION` | `(1, 0, 1)` (tuple of int) |
| `pysrt.VERSION_STRING` | `'1.0.1'` |
| `pysrt.version.VERSION` / `pysrt.version.VERSION_STRING` | same objects |
| `pysrt.commands.VERSION_STRING` | `'1.0.1'` |
| `pysrt.__version__` | does not exist (`AttributeError`) |

`srt --version` prints `srt 1.0.1`. A drop-in must reproduce `(1, 0, 1)` /
`'1.0.1'`; the distribution metadata version is nevertheless `1.1.2`.

## Importable modules and what each exposes

All of these import successfully (`pkgutil.iter_modules(pysrt.__path__)` lists
exactly: `commands, comparablemixin, compat, srtexc, srtfile, srtitem, srttime,
version`). Names below are the non-dunder names from `dir(module)`; names that
are merely re-imported stdlib objects are marked "(stdlib)". A drop-in should
provide every listed pysrt-defined name; providing the stdlib re-exports is
harmless and recommended for `pysrt.compat` (the upstream tests use it).

### `pysrt` (package)

`dir(pysrt)` (non-dunder): `ERROR_LOG, ERROR_PASS, ERROR_RAISE, Error,
InvalidItem, InvalidTimeString, SubRipFile, SubRipItem, SubRipTime, VERSION,
VERSION_STRING, comparablemixin, compat, from_string, open, srtexc, srtfile,
srtitem, srttime, stream, version`.

* `pysrt.open`, `pysrt.from_string`, `pysrt.stream` are the **bound class
  methods** `SubRipFile.open`, `SubRipFile.from_string`, `SubRipFile.stream`
  (`pysrt.open == pysrt.SubRipFile.open` is True and
  `pysrt.open.__self__ is pysrt.SubRipFile`). `type(pysrt.open)` is `method`.
* `pysrt.ERROR_PASS = 0`, `pysrt.ERROR_LOG = 1`, `pysrt.ERROR_RAISE = 2` (ints;
  same values as the `SubRipFile` class attributes).
* `pysrt.Error`, `pysrt.InvalidItem`, `pysrt.InvalidTimeString` are the classes
  from `pysrt.srtexc`.
* `pysrt.__doc__` is `None`.
* `pysrt.__all__` exists and is exactly
  `['SubRipFile', 'SubRipItem', 'SubRipFile', 'SUPPORT_UTF_32_LE',
  'SUPPORT_UTF_32_BE', 'InvalidItem', 'InvalidTimeString']` (note the duplicate
  and the two names that do not exist). Consequently
  `from pysrt import *` raises
  `AttributeError: module 'pysrt' has no attribute 'SUPPORT_UTF_32_LE'`.
  Reproduce the list verbatim.

### `pysrt.srtexc`

`Error, InvalidIndex, InvalidItem, InvalidTimeString` (see "Exceptions").

### `pysrt.srttime`

`SubRipTime`, `TimeItemDescriptor`, plus re-exports `ComparableMixin` (from
`pysrt.comparablemixin`), `InvalidTimeString` (from `pysrt.srtexc`),
`basestring` (the tuple `(str, bytes)`), `re` (stdlib), `str` (builtin `str`),
`time` (`datetime.time`).

### `pysrt.srtitem`

`SubRipItem`, plus re-exports `ComparableMixin`, `InvalidIndex`, `InvalidItem`,
`SubRipTime`, `is_py2` (`False`), `re` (stdlib), `str` (builtin `str`).

### `pysrt.srtfile`

`SubRipFile`, plus module constants and re-exports:

| Name | Value |
|------|-------|
| `BOMS` | `((b'\xff\xfe\x00\x00', 'utf_32_le'), (b'\x00\x00\xfe\xff', 'utf_32_be'), (b'\xff\xfe', 'utf_16_le'), (b'\xfe\xff', 'utf_16_be'), (b'\xef\xbb\xbf', 'utf_8'))` (tuple of 2-tuples, in this order) |
| `CODECS_BOMS` | `{'utf_32_le': '\ufeff', 'utf_32_be': '\ufeff', 'utf_16_le': '\ufeff', 'utf_16_be': '\ufeff', 'utf_8': '\ufeff'}` |
| `BIGGER_BOM` | `4` |
| `Error`, `SubRipItem` | re-exported classes |
| `UserList` | `collections.UserList` (stdlib) |
| `chain` | `itertools.chain` (stdlib) |
| `codecs`, `os`, `sys` | stdlib modules |
| `copy` | `copy.copy` function (stdlib) |
| `str` | builtin `str` |

### `pysrt.comparablemixin`

`ComparableMixin` (see `01-subriptime.md`).

### `pysrt.compat`

| Name | Value on CPython 3 |
|------|--------------------|
| `str` | builtin `str` |
| `basestring` | `(str, bytes)` |
| `open` | builtin `open` (`io.open`) |
| `io_open` | builtin `open` |
| `is_py2` | `False` |
| `is_py3` | `True` |
| `_ver` | `sys.version_info` |
| `sys` | stdlib module |

The upstream test suite reads `pysrt.compat.str`, `pysrt.compat.basestring`
and `pysrt.compat.open` (observed by attribute tracing, see `test-suite.md`).

### `pysrt.version`

`VERSION = (1, 0, 1)`, `VERSION_STRING = '1.0.1'`.

### `pysrt.commands`

`SubRipShifter`, `TimeAwareArgumentParser`, `main`, `underline`, plus
re-exports `SubRipFile`, `SubRipTime`, `VERSION_STRING`, `detect`
(`chardet.detect`), `dedent` (`textwrap.dedent`), `print_function`
(`__future__` feature object) and stdlib modules `argparse, codecs, os, re,
shutil, sys`. See `07-cli.md`.

## Classes and their MRO (CPython 3.12)

| Class | `__module__` | MRO | metaclass |
|-------|--------------|-----|-----------|
| `SubRipTime` | `pysrt.srttime` | `SubRipTime, ComparableMixin, object` | `type` |
| `SubRipItem` | `pysrt.srtitem` | `SubRipItem, ComparableMixin, object` | `type` |
| `SubRipFile` | `pysrt.srtfile` | `SubRipFile, collections.UserList, collections.abc.MutableSequence, collections.abc.Sequence, collections.abc.Reversible, collections.abc.Collection, collections.abc.Sized, collections.abc.Iterable, collections.abc.Container, object` | `abc.ABCMeta` |
| `ComparableMixin` | `pysrt.comparablemixin` | `ComparableMixin, object` | `type` |
| `TimeItemDescriptor` | `pysrt.srttime` | `TimeItemDescriptor, object` | `type` |
| `TimeAwareArgumentParser` | `pysrt.commands` | `TimeAwareArgumentParser, argparse.ArgumentParser, argparse._AttributeHolder, argparse._ActionsContainer, object` | `type` |
| `SubRipShifter` | `pysrt.commands` | `SubRipShifter, object` | `type` |

`SubRipFile` must subclass `collections.UserList` (the MRO, `isinstance(f,
UserList)`, the inherited list API and the `.data` attribute are observable).
None of the classes define `__slots__` of their own; instances have a
`__dict__`. `SubRipTime`, `SubRipItem` and `SubRipFile` are unhashable
(`__hash__ is None`; `hash(x)` raises
`TypeError: unhashable type: 'SubRipTime'` etc.).

## Exceptions

| Class | Bases | MRO | Docstring (paraphrase) |
|-------|-------|-----|------------------------|
| `pysrt.srtexc.Error` | `Exception` | `Error, Exception, BaseException, object` | base exception of the package |
| `pysrt.srtexc.InvalidItem` | `Error` | `InvalidItem, Error, Exception, BaseException, object` | the parser could not parse a subtitle item |
| `pysrt.srtexc.InvalidIndex` | `InvalidItem` | `InvalidIndex, InvalidItem, Error, Exception, BaseException, object` | the parser could not parse an index (never observed being raised) |
| `pysrt.srtexc.InvalidTimeString` | `Error` | `InvalidTimeString, Error, Exception, BaseException, object` | a badly formatted time string |

All four are plain classes with no extra attributes or methods; constructed
without arguments `str(e) == ''` and `e.args == ()`. `InvalidIndex` is
importable from `pysrt.srtexc` and `pysrt.srtitem` but is not in the top-level
`pysrt` namespace.

When raised by the library:

* `SubRipTime.from_string` (and everything that goes through it) raises
  `InvalidTimeString()` with **no arguments** (`args == ()`, message `''`).
* `SubRipItem.from_lines`/`from_string`/`split_timestamps` raise
  `InvalidItem()` with **no arguments**.
* File-level parsing in `ERROR_RAISE` mode re-raises the same exception class
  with `args == (line_number, block_source)`; see `04-parsing.md`.

Other exceptions (TypeError, ValueError, UnicodeDecodeError, LookupError, ...)
escape unchanged from the Python operations involved; their messages are
CPython's own and are recorded where relevant.

## Python 2 remnants worth knowing

`SubRipItem.__str__` exists but there is no `__unicode__`; `pysrt.compat` keeps
2/3 shims. Nothing else Python-2 specific is observable on CPython 3.
