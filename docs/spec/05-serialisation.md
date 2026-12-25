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

Algorithm (byte-exact, including the number and arguments of the `write`
calls, which a test with a recording writer can observe):

1. `output_eol = eol or self.eol` (so `''`/`None` fall back to the property,
   which itself falls back to `os.linesep`).
2. For each element `item` of the file, in order:
   1. `chunk = str(item).replace('\n', output_eol)`;
      `output_file.write(chunk)`.
   2. If `chunk` does **not** end with `output_eol` repeated twice
      (`output_eol + output_eol`), additionally `output_file.write(output_eol)`.
      Otherwise nothing more is written for this element.
3. Return `None`. Nothing is written for an empty file. Nothing is flushed or
   closed.

The test in step 2.2 is made on the string after replacement, and it is the
same for every element: the last element is treated exactly like the others.
(Corrected 2026-12-25; the first version of this section said the separate
EOL was always written. See the addendum in `SOURCES.md`.)

Which hypotheses this rules out (all verified with a recording writer over
238 combinations of 12 texts, 10 non-item values and 7 EOL strings, one- and
two-element files, no mismatch):

* It is not "skip when `str(item)` ends with `'\n\n'`": text `'aX'` with eol
  `'X'` gives `str(item)` ending `'aX\n'`, yet only one write
  `'1X00:00:00,000 --> 00:00:00,001XaXX'` happens, because the replaced chunk
  ends with `'XX'`.
* It is not position-dependent: first, middle and last elements follow the
  same rule.
* Multi-character EOLs are compared as whole strings: with eol `'\n\n'` and
  text `'a'` the chunk ends with one `'\n\n'` only, so `'\n\n'` is written
  separately; with text `'a\n'` the chunk ends with `'\n\n\n\n'` and nothing
  more is written.

Examples (item `SubRipItem(1, 0, 1, text)`; list = the exact `write`
arguments):

| text | eol | writes |
|------|-----|--------|
| `'a'` | `'\n'` | `'1\n00:00:00,000 --> 00:00:00,001\na\n'`, `'\n'` |
| `''` | `'\n'` | `'1\n00:00:00,000 --> 00:00:00,001\n\n'` (one call) |
| `'a\n'` | `'\n'` | `'1\n...\na\n\n'` (one call) |
| `'a\n\n'` | `'\n'` | `'1\n...\na\n\n\n'` (one call) |
| `'a\r\n'` | `'\r\n'` | `'1\r\n...\r\na\r\r\n\r\n'` (one call: ends with `'\r\n\r\n'`) |
| `'a\r'` | `'\n'` | `'1\n...\na\r\n'`, `'\n'` |
| `'a\n '` | `'\n'` | `'1\n...\na\n \n'`, `'\n'` |
| `'a\n'` | `'X'` | `'1X00:00:00,000 --> 00:00:00,001XaXX'` (one call) |
| `''` | `'XY'` | `'1XY00:00:00,000 --> 00:00:00,001XYXY'` (one call) |
| `'a'` | `'\n\n'` | `'1\n\n...\n\na\n\n'`, `'\n\n'` |

Non-item elements are converted with `str()` and follow the same rule:

| element | eol `'\n'` | eol `'\r\n'` | eol `'X'` |
|---------|-------------|----------------|-----------|
| `'x\n\n'` | `'x\n\n'` | `'x\r\n\r\n'` | `'xXX'` |
| `'x\n'` | `'x\n'`, `'\n'` | `'x\r\n'`, `'\r\n'` | `'xX'`, `'X'` |
| `'x'` | `'x'`, `'\n'` | `'x'`, `'\r\n'` | `'x'`, `'X'` |
| `''` | `''`, `'\n'` | `''`, `'\r\n'` | `''`, `'X'` |
| `5` | `'5'`, `'\n'` | `'5'`, `'\r\n'` | `'5'`, `'X'` |

(An empty string element still produces a `write('')` call.)

Consequences:

* A cue whose text does not end in a newline is followed by exactly one blank
  line, including the last cue: a file written with LF ends in
  `"...text\n\n"`. Reading a canonical file whose last cue ends in a single
  newline and writing it back therefore adds exactly one extra EOL at the end
  (`write_into(parse(x)) == x + eol` for canonical input ending with one EOL).
* A cue with empty text is written as index line, timing line and one empty
  line, with no further EOL: `'1\n00:00:01,000 --> 00:00:02,000\n\n'`, then
  directly the next cue's index. That empty line is also the blank separator,
  so re-reading gives back a cue with empty text followed by the next cue
  (verified: 2 items, first text `''`).
* A cue whose text ends in exactly one newline gets exactly one blank line
  (the newline in the text plus the item terminator), indistinguishable from a
  normal cue; text ending in two or more newlines gets that many plus one.
* Only `'\n'` is replaced. A `'\r'` inside text is left alone (see the table);
  text `'a\r\nb'` with eol `'\r\n'` becomes `'a\r\r\nb'`. Since parsing
  normalises text line breaks to `'\n'`, this only matters for text set by the
  caller.
* The eol is used literally, so any string works, and it takes part in the
  step 2.2 test as a literal string.
* An element whose `__str__` fails propagates the error after the earlier
  elements were written.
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
