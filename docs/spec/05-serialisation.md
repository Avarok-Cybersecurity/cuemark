# Serialisation

## 1. One item: `str(SubRipItem)`

    "%s\n%s --> %s%s\n%s\n" % (index, start, end, position_part, text)

* `index`, `start`, `end`, `text` formatted with `%s` (`str()`), so `None`
  index prints `None`, a str index prints verbatim, times print as
  `HH:MM:SS,mmm` (hours widen beyond two digits, negative ordinals print as
  `00:00:00,000`, float components are truncated).
* `position_part` = `' ' + position` when `position.strip()` is non-empty,
  else `''`. The position is emitted unstripped.
* The separator is always ASCII `' --> '` and the item always ends with exactly
  one `'\n'` after the text, even when the text is empty
  (`'1\n00:00:01,000 --> 00:00:02,000\n\n'`) or itself ends with newlines.
* Line separators inside `str(item)` are always `'\n'` (EOL conversion happens
  only in `write_into`).

See `02-subripitem.md` §3 for more.

## 2. `SubRipFile.write_into(output_file, eol=None)`

Docstring paraphrase: serialise the file into any object with a `write`
method; `eol` changes the line terminator.

Algorithm (byte-exact, including the number of `write` calls, which a test
with a recording writer can observe):

1. `output_eol = eol or self.eol` (so `''`/`None` fall back to the property,
   which itself falls back to `os.linesep`).
2. For each element `item` of the file, in order:
   1. `output_file.write(str(item).replace('\n', output_eol))`
   2. `output_file.write(output_eol)`
3. Return `None`. Nothing is written for an empty file. Nothing is flushed or
   closed.

Consequences:

* Each cue is followed by one blank line, including the last one: a file
  written with LF ends in `"...text\n\n"`. Reading a canonical file whose last
  cue ends in a single newline and writing it back therefore adds exactly one
  extra EOL at the end (`write_into(parse(x)) == x + eol` for canonical input
  ending with one EOL).
* Only `'\n'` is replaced. A `'\r'` inside text is left alone: text `'a\r'`
  with eol `'\n'` writes `'...a\r\n'` followed by `'\n'`; text `'a\r\nb'` with
  eol `'\r\n'` becomes `'a\r\r\nb'`. Since parsing normalises text line breaks
  to `'\n'`, this only matters for text set by the caller.
* The eol is used literally, so any string works (`eol='X'` gives
  `'1X00:00:00,000 --> 00:00:00,001XaXX'`).
* Elements that are not `SubRipItem` are written via `str()`: a file holding
  `[5, 'x\n\n', 'y\n']` writes `'5'`, `'\n'`, `'x\n\n'`, `'y\n'`, `'\n'` (with
  eol `'\n'`). An element whose `__str__` fails propagates the error after the
  earlier elements were written.
* `write_into` does not change `self.eol`.

## 3. `SubRipFile.save(path=None, encoding=None, eol=None)`

Docstring paraphrase: write the file to `path` (defaults to `self.path`)
using `encoding` (defaults to `self.encoding`); `eol` changes the line
terminator.

1. `path = path or self.path`; `encoding = encoding or self.encoding`.
2. Open with `codecs.open(path, 'w+', encoding=encoding)`, write with
   `write_into(file, eol=eol)`, close.

Observable consequences:

* Attributes are not changed: after `f.save('other.srt', encoding='latin-1',
  eol='\r')`, `f.path`, `f.encoding` and `f._eol` are what they were.
* No path anywhere → `TypeError: expected str, bytes or os.PathLike object,
  not NoneType` (raised by the open call). Paths may be str, bytes or
  `os.PathLike`.
* The file is created or truncated before anything is written. An empty
  `SubRipFile` produces a 0-byte file.
* pysrt never writes a BOM itself. A BOM appears only if the codec writes one:
  `'utf-16'` (`FF FE` on little-endian machines), `'utf-32'`, `'utf-8-sig'`.
  `'utf_16_le'`, `'utf_8'` etc. write none. So a file opened with BOM detection
  (encoding becomes e.g. `'utf_8'` or `'utf_16_le'`) and saved again **loses
  its BOM**.
* With an explicit codec, `codecs.open` uses binary mode underneath: the eol
  string is written as-is (no platform newline translation).
* If the resolved encoding is falsy (the attribute set to `None` and no
  argument), `codecs.open` falls back to the built-in text-mode `open(path,
  'w+')`: the platform default encoding and universal-newline translation of
  `'\n'` to `os.linesep` apply (identical bytes on POSIX; on Windows every
  `'\n'` becomes `'\r\n'`, so a CRLF eol would be written as `\r\r\n`).
* Encoding errors are the codec's (`UnicodeEncodeError: 'ascii' codec can't
  encode character '\xe9' in position 35: ordinal not in range(128)` — the
  position is within the string passed to that `write`, i.e. within one cue).
  What was written before the failing cue stays in the file.
* Unknown encoding → `LookupError: unknown encoding: <name>`, raised **after**
  the file has been opened, so an existing file at `path` is truncated to 0
  bytes (verified: a file containing `keep` is empty afterwards) and a missing
  one is created empty.

Examples (item `1`, 1 s → 2 s, text `'Hé\nx'`, file eol `'\r\n'`):

| `encoding` | bytes written |
|------------|---------------|
| None (attribute `'utf-8'`) / `'utf-8'` | `1\r\n00:00:01,000 --> 00:00:02,000\r\nH\xc3\xa9\r\nx\r\n\r\n` |
| `'utf-8-sig'` | `\xef\xbb\xbf` + the above |
| `'latin-1'` | `...H\xe9\r\nx\r\n\r\n` |
| `'utf-16'` | `\xff\xfe` + UTF-16-LE of the text |
| `'ascii'` | `UnicodeEncodeError` (file left empty) |

## 4. `str(SubRipFile)` / `repr(SubRipFile)`

Both are `repr(self.data)` — a Python list repr of the elements (default object
reprs for items). They are **not** SRT text. Use `write_into(io.StringIO())`
for the SRT text.

## 5. Round-trip properties (verified)

* For canonical input (numeric indexes, valid timestamps, no position, text
  without blank lines, one blank line between cues, the file ending with a
  single EOL): `write_into` output == input + one EOL. For the 5,000-cue
  benchmark corpus (`performance-claims.md`) this holds byte for byte.
* EOL style is preserved via detection of the first line; mixed-EOL files are
  normalised to the first line's EOL.
* Indexes are rewritten as parsed: `'007'` becomes `7`; a non-numeric index
  is kept verbatim; a missing index (`None`) is written as the literal text
  `None`, which on re-reading is a non-numeric str index `'None'`.
* Timestamps are normalised to `HH:MM:SS,mmm` (periods become commas, short
  fields are padded, overflowing fields are carried: `00:00:75,1500` →
  `00:01:16,500`).
* Positions are kept after normalisation by `split_timestamps` (inner runs of
  spaces kept, outer whitespace stripped, one space inserted after the end
  time).
* Trailing whitespace on text lines is lost (lines are right-stripped on
  parse); leading whitespace is kept.
* Blocks that failed to parse (ERROR_PASS) disappear from the output.
* A UTF-8 BOM in a `from_string` source survives as part of the first index
  (`'\ufeff1'` is written back verbatim).
