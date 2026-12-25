# SubRipFile

Module `pysrt.srtfile`; subclass of `collections.UserList` (full MRO in
`00-overview.md`); metaclass `abc.ABCMeta` (inherited).

Docstring paraphrase: a SubRip file descriptor; `SubRipFile(items, eol, path,
encoding)`; items is a list of `SubRipItem` (default empty); eol is the line
terminator (defaults to the one detected in an opened file, otherwise
`os.linesep`); path is where `save()` writes by default; encoding is used by
`save()` (default utf-8).

## 1. Class attributes

| Name | Value |
|------|-------|
| `ERROR_PASS` | `0` |
| `ERROR_LOG` | `1` |
| `ERROR_RAISE` | `2` |
| `DEFAULT_ENCODING` | `'utf_8'` |

## 2. Constructor

`SubRipFile(items=None, eol=None, path=None, encoding='utf-8')` — exact
signature `(self, items=None, eol=None, path=None, encoding='utf-8')`.

* `UserList.__init__(items)` semantics: `None` → empty; any iterable is copied
  into a new list (`F(l).data is l` is False; `F('ab').data == ['a', 'b']`;
  `F((1, 2)).data == [1, 2]`); a non-iterable raises
  `TypeError: 'int' object is not iterable`. Elements are **not** type
  checked: any objects can be stored (`F([1, 2])` repr `[1, 2]`).
* Instance attributes (all plain, writable), `vars()` order:
  `data` (the list), `_eol` (the `eol` argument as given, may be `None`),
  `path` (as given), `encoding` (as given, may be `None`).

## 3. The `eol` property

* **getter**: `self._eol or os.linesep` — any falsy `_eol` (`None`, `''`)
  reads as `os.linesep` (`'\n'` on POSIX, `'\r\n'` on Windows).
* **setter**: assigns only when the current `_eol` is falsy; otherwise the
  assignment is silently ignored. Examples: `F(eol='\r')` then `f.eol = '\r\n'`
  → still `'\r'`; `F()` then `f.eol = 'X'` → `'X'`; then `f.eol = 'Y'` → still
  `'X'`; `f.eol = None` on a fresh file keeps `_eol` None. Writing `_eol`
  directly bypasses the rule. There is no deleter.

`read()` uses the setter to record the detected EOL, which is why an explicitly
given `eol` (constructor or `from_string(..., eol=...)`) wins over detection,
and why reading a second source into the same object never changes the EOL.

## 4. List behaviour (inherited from `UserList`; must match)

* `len(f)`, iteration, `reversed`, `in`, `index`, `count`, `f[i]` (returns the
  stored item object itself; `f[0] is f[0]`), negative indices,
  `IndexError: list index out of range`,
  `TypeError: list indices must be integers or slices, not str`.
* Slicing `f[a:b]` returns a **new `SubRipFile`** built with
  `self.__class__(self.data[a:b])`: the items are shared (`f[0:1][0] is f[0]`)
  but the new object has default attributes (`_eol=None`, `path=None`,
  `encoding='utf-8'`) — unlike `slice()` (06-editing) which copies them.
* `f + other`, `other + f` (other a list or UserList), `f * n` return new
  `SubRipFile` objects with default attributes; `f += iterable` extends in place
  and returns `f`.
* `append`, `extend`, `insert`, `pop`, `remove`, `clear`, `reverse`,
  `sort(key=..., reverse=...)`, `__setitem__` (index and slice), `__delitem__`
  (index and slice) behave as on a list and accept non-item objects.
  `sort()` with no key orders items by `(start, end)` (stable).
* `copy()` returns `self.__class__(self)`: a new `SubRipFile` with default
  attributes sharing the items. `copy.copy(f)` gives a new object whose `data`
  is a new list but whose items are shared and whose attributes (`_eol`,
  `path`, `encoding`) are copied; `copy.deepcopy(f)` copies items and times.
* `==`/`!=`/`<`… compare `self.data` with the other operand's data (or the
  list itself): `f == list(f)` True; `F() == []` True; `F() == F()` True.
* `bool(F())` False; `bool(f)` True when non-empty.
* `repr(f)` and `str(f)` are `repr(self.data)` — a list of default object
  reprs such as `'[<pysrt.srtitem.SubRipItem object at 0x10a...>]'`; `repr(F())`
  is `'[]'`. (Not stable across runs; never compare literally.)
* Unhashable.

## 5. `text` property (read-only)

`'\n'.join(item.text for item in self)` — always LF, regardless of `eol`
(CRLF files give `'A\nB\nC'` since item texts are already LF-joined). Empty file
→ `''`. Non-item elements raise `AttributeError: 'int' object has no attribute
'text'`.

## 6. Class methods for reading

### `SubRipFile.open(path='', encoding=None, error_handling=ERROR_PASS)`

Docstring paraphrase: if no encoding is given it may be detected from a byte
order mark, otherwise utf-8 is used.

1. Determine the encoding (see 04-parsing §6): `encoding` if truthy, else
   BOM detection, defaulting to `'utf_8'`.
2. Create `cls(path=path, encoding=<that encoding string>)`.
3. Open the file with `codecs.open(path, 'r', encoding=<encoding>)`; if the
   encoding string is exactly one of `'utf_32_le'`, `'utf_32_be'`,
   `'utf_16_le'`, `'utf_16_be'`, `'utf_8'` (the keys of `CODECS_BOMS`, i.e.
   always when detected, and when the caller passes exactly that spelling),
   read one character; if it is `'\ufeff'` keep the position after it,
   otherwise rewind to the start. Other spellings (`'utf-8'`, `'UTF-8'`) do not
   skip a BOM: the BOM character ends up in the first line (index
   `'\ufeff1'`, a str).
4. `read(file, error_handling=error_handling)` (EOL detection + parsing).
5. Close the file and return the object.

* `path` is stored verbatim (str, bytes and `pathlib.Path` all work and are
  stored as given). Missing file → `FileNotFoundError: [Errno 2] No such file
  or directory: '...'`; a directory → `IsADirectoryError`; `open()` with no
  argument → `FileNotFoundError` for `''`. A file object instead of a path →
  `TypeError: expected str, bytes or os.PathLike object, not TextIOWrapper`.
* Unknown encoding → `LookupError: unknown encoding: bogus`.
* Decoding errors propagate as `UnicodeDecodeError` from Python's
  `codecs.StreamReader` line iteration (strict errors). Their message and
  `args` (the byte chunk, start, end) are exactly what iterating
  `codecs.open(path, 'r', encoding=enc)` produces (verified byte for byte for
  several files), e.g. `'utf-8' codec can't decode byte 0xe9 in position 0:
  invalid continuation byte` where position is relative to the internal read
  chunk. For the BOM-named codecs the one-character probe of step 3 happens
  first, so e.g. a UTF-16-LE file opened with `encoding='utf_8'` fails on that
  probe with `args == ('utf-8', b'\xff', 0, 1, 'invalid start byte')`. A
  faithful port should perform the I/O through `codecs.open` in the Python
  layer (or emulate `StreamReader` chunking) if byte-exact error arguments
  matter.
* `encoding='utf-16'` on a file without BOM: CPython 3.12 raises
  `UnicodeError: UTF-16 stream does not start with BOM` (args a single
  message); 3.13+ raise `UnicodeDecodeError: 'utf-16' codec can't decode bytes
  in position 0-1: Stream does not start with BOM`. Recorded in golden
  variants.
* No chardet: `open()` never guesses beyond the BOM. Latin-1/CP1252 files
  without an explicit encoding raise `UnicodeDecodeError`. A BOM-less UTF-16
  file is decoded as UTF-8 and fails.
* After open, `f.encoding` is the string actually used: the detected codec name
  (`'utf_8'`, `'utf_16_le'`, …, underscore spelling) or the caller's string
  verbatim (`'UTF-8'`, `'latin-1'`). `f.path` is the given path. `f.eol` is the
  detected EOL.

### `SubRipFile.from_string(source, **kwargs)`

Docstring paraphrase: source is a unicode string (or a str in the default
encoding). Behaviour:

1. Pop `error_handling` from kwargs (default `ERROR_PASS`).
2. `new = cls(**kwargs)` — so `eol`, `path`, `encoding`, `items` are accepted
   (`items` are kept, parsed items are appended after them); unknown keywords
   raise the constructor's TypeError.
3. `new.read(source.splitlines(True), error_handling=error_handling)` —
   `str.splitlines(keepends=True)` (all Unicode boundaries).
4. Return `new`.

A non-str source: bytes → `TypeError: endswith first arg must be bytes or a
tuple of bytes, not str` (raised by EOL detection); a list → `AttributeError:
'list' object has no attribute 'splitlines'`. `error_handling` values other
than 0/1/2 behave like `ERROR_PASS` (errors are silently skipped).

A UTF-8 BOM character inside the string is *not* removed (`'\ufeff1\n…'` →
index `'\ufeff1'`).

### `SubRipFile.stream(source_file, error_handling=ERROR_PASS)` (generator)

Docstring paraphrase: yields `SubRipItem` objects as soon as they are parsed
without storing them, a kind of SAX parser; `source_file` is any iterable of
unicode strings (e.g. a file from `codecs.open()`, or a list of lines).

Returns a generator; parsing is lazy (an item is yielded when the blank line
that terminates its block is read, or at end of input). Lines are consumed only
as needed. The algorithm (block splitting, line numbering, error handling) is
in `04-parsing.md`. A `str` passed directly is iterated character by
character (so nothing parses; with `ERROR_PASS` the result is empty).
`stream()` does no EOL detection and consumes nothing in advance.

### `read(source_file, error_handling=ERROR_PASS)` (instance method)

Docstring paraphrase: parses subtitles from `source_file` and appends them to
the instance.

1. EOL detection: `self.eol = self._guess_eol(source_file)` (setter rule:
   only if `_eol` is still falsy). `_guess_eol` obtains the first line via
   `_get_first_line`, which takes `next(iter(source_file))` and, if the object
   has a `seek` method, calls `seek(0)` afterwards. **For a one-shot iterator
   or generator the first line is therefore consumed and never parsed** (e.g.
   `read(iter(['1\r\n', '00:00:01,000 --> 00:00:02,000\r\n', 'A\r\n']))` yields
   one item with index `None`). Lists and seekable files are unaffected.
2. `self.extend(self.stream(source_file, error_handling=error_handling))`.
3. Return `self`.

### Private helpers (present in `dir()`; keep them, upstream code in the wild
calls some of them)

* `_guess_eol(string_iterable)` (classmethod): first line as above; returns
  `'\r\n'` if it ends with `'\r\n'`, else `'\n'` if it ends with `'\n'`, else
  `'\r'` if it ends with `'\r'`, else `os.linesep`. An empty iterable gives
  `os.linesep`. Passing a plain str looks only at its first character.
* `_get_first_line(string_iterable)` (classmethod): returns the first element
  (or `''` if empty), rewinding with `seek(0)` when possible.
* `_detect_encoding(path)` (classmethod): reads the first `BIGGER_BOM` (4)
  bytes and returns the codec name of the first entry of `BOMS` whose BOM is a
  prefix (UTF-32 LE is tested before UTF-16 LE), else `DEFAULT_ENCODING`
  (`'utf_8'`).
* `_open_unicode_file(path, claimed_encoding=None)` (classmethod): returns a
  tuple `(codecs StreamReaderWriter, encoding_string)` after the BOM probe of
  `open()` step 3. The caller must close the stream.
* `_handle_error(error, error_handling, index)` (classmethod): applies the
  error policy (04-parsing §4).
* `_get_eol(self)` / `_set_eol(self, eol)`: the property functions.

## 7. Writing

`save(path=None, encoding=None, eol=None)` and `write_into(output_file,
eol=None)` are specified byte-exactly in `05-serialisation.md`. Neither
mutates the object (`path`, `encoding`, `eol` attributes are unchanged after a
`save` with other values).

## 8. Editing

`shift`, `slice`, `at`, `clean_indexes`: see `06-editing.md`.

## 9. Module-level aliases

`pysrt.open`, `pysrt.from_string`, `pysrt.stream` are these bound class
methods.
