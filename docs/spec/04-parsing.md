# Parsing

This chapter describes how text becomes `SubRipItem` objects:
`SubRipFile.stream` (the core), `read`, `from_string` and `open` (wrappers),
error handling, encodings, BOMs and end-of-line detection. The per-cue grammar
(`SubRipItem.from_lines`, `split_timestamps`, `SubRipTime.from_string`) is
specified in `01-subriptime.md` and `02-subripitem.md`; this chapter puts them
together. `04-parsing-examples.md` lists many input/output pairs and
`golden.jsonl` (groups `file_from_string`, `file_realistic`, `file_fuzz`,
`file_chaos`, `file_stream`, `file_open`, `file_eol`) holds about 1,500 more.

## 1. Lines

Every source is reduced to a sequence of **lines with their terminators**:

| Entry point | How lines are produced |
|-------------|------------------------|
| `from_string(s)` | `s.splitlines(True)` |
| `open(path)` | iteration over a `codecs.open(path, 'r', enc)` reader; on all tested inputs this equals `decoded_text.splitlines(True)` (Python's codecs `StreamReader.readline` splits on the same Unicode boundaries) |
| `stream(x)` / `read(x)` | `iter(x)`: whatever the iterable yields, taken as-is (a list of strings without terminators works) |

`str.splitlines` boundaries: `\n`, `\r\n`, `\r`, `\x0b`, `\x0c`, `\x1c`, `\x1d`,
`\x1e`, `\x85`, `\u2028`, `\u2029`. So a form feed or U+2028 inside cue text
starts a new line, and a lone `\r` is a line break (classic Mac files parse).

## 2. Block splitting (`stream`)

State: a list `block` of pending lines (initially empty) and a 1-based line
counter.

For each line (counter incremented first, so the first line is line 1):

* If `line.strip() == ''` (empty or only Unicode whitespace: space, tab,
  `\xa0`, `\u3000`, `\x0c`, ...), the line is a **separator**: if `block` is
  non-empty, the block is parsed (below) and then cleared; if `block` is empty
  nothing happens. Runs of blank lines are therefore harmless.
* Otherwise the line (unchanged, terminator included) is appended to `block`.

At end of input, a non-empty `block` is parsed the same way.

Parsing a block: `source = ''.join(block)` (the original lines concatenated,
terminators included; for a list of unterminated strings this simply
concatenates them, e.g. `['x', 'y']` → `'xy'`), then
`SubRipItem.from_string(source)`. If that succeeds the item is yielded. If it
raises `InvalidItem` or `InvalidTimeString` (including subclasses), the error
policy (§4) is applied with a line number defined below.

Exact rule for the reported line number (verified): it is the 1-based number
of the last non-blank line of the block. Examples:

| Lines | Reported |
|-------|----------|
| `['junk\n']` | 1 |
| `['\n', '\n', 'junk\n', 'more\n', '\n', 'x\n']` (ERROR_RAISE) | 4 for the first block |
| `['1\n', ts, 'A\n', '\n', '\n', '\n', 'bad\n', '\n']` | 7 |
| `['1\n', 'zz --> 00:00:02,000\n', 'A\n']` | 3 (`InvalidTimeString`) |
| `['1\n', ts, 'A\n', ' \n', '2\n']` | 5 for the trailing `'2\n'` block |

Any other exception (TypeError, ValueError from a >4300-digit field, ...)
propagates out of the generator immediately regardless of the policy.

Consequences of the block rule:

* A blank line inside cue text splits the cue: the first part becomes an item
  with the text before the blank line; the remainder is parsed as a separate
  block and usually fails (silently skipped under `ERROR_PASS`) unless it
  happens to look like a cue.
* A cue that is not separated from the previous one by a blank line is absorbed
  into the previous cue's text (index line and timestamp line included),
  because a block is only cut on blank lines.
* Lines that are whitespace-only (e.g. a single space or a no-break space)
  separate cues just like empty lines.
* A file whose blocks all fail produces an empty `SubRipFile` (under
  `ERROR_PASS`). An empty or whitespace-only input produces no items.
* Inside a block, lines are right-stripped by `from_lines`, so trailing spaces
  and `\r` are removed from text lines, but leading whitespace is kept.

## 3. Cue grammar (summary, as implemented by `SubRipItem.from_lines`)

Within a block (after `splitlines()` and right-stripping each line):

    block      := [index_line] timestamp_line text_line*
    index_line := any line that does not contain "-->"
    timestamp_line := start "-->" end_and_position     (exactly one "-->")
    end_and_position := end [" " position]             (first U+0020 after stripping)

* At least two lines are required (else `InvalidItem`).
* If the first line contains `-->` there is no index line (`index` becomes
  `None`).
* The index line is taken as the index after right-stripping; the constructor
  then tries `int()` (leading/trailing whitespace is accepted by `int()`;
  anything non-numeric stays a str: `'a'`, `'1a'`, `'\ufeff1'`, `'1.0'`).
* `start` and `end` pass through `SubRipTime.from_string` (any of `: . ,` as
  separators, exactly four fields, lenient digits; empty → 0).
* Text lines are joined with `'\n'`.
* Anything else that looks like a cue but has more than one `-->` on the
  timestamp line, no `-->` at all on the second line, or fewer than four time
  fields raises (`InvalidItem` / `InvalidTimeString`).

Notable accepted inputs: missing index (`00:00:01,000 --> 00:00:02,000\nA`),
non-numeric index, period as millisecond separator (WebVTT-like), one-digit
fields (`0:0:1,5` → 1.005 s), negative fields, out-of-range fields (they are
summed, not rejected), coordinates or WebVTT settings after the end time
(stored verbatim in `position`), junk after the end time without a space
(`00:00:02,000abc` → the milliseconds field `'000abc'` is read by its leading digits, 0), the end time missing
entirely (`00:00:01,000 -->` → end 0).

Notable rejected inputs: timestamps without milliseconds (`00:00:01 -->
00:00:02`), `->` arrows, two arrows on one line, an index line followed by
text with no timestamp line.

## 4. Error handling policies

`error_handling` is accepted by `stream`, `read`, `from_string` (keyword) and
`open`. Constants: `ERROR_PASS = 0`, `ERROR_LOG = 1`, `ERROR_RAISE = 2`. Any
other value (3, -1, 'x', None) behaves like `ERROR_PASS`.

On a block error (`InvalidItem` or `InvalidTimeString`), with `line` and
`source` as in §2:

* **ERROR_PASS**: the block is skipped; parsing continues.
* **ERROR_RAISE**: a new exception of the **same class** as the caught one is
  raised with `args == (line, source)` (int, str). `str(e)` is therefore the
  tuple formatting, e.g. `"(4, 'junk\\nmore\\n')"`. Example:
  `InvalidItem(2, 'x\ny\n')`. The generator is finished afterwards; items
  already yielded remain with the caller (for `read`/`from_string`/`open` the
  exception propagates and the partially filled object is lost).
* **ERROR_LOG**: three calls are made on the object currently bound to
  `sys.stderr` (looked up at the time of the error), then parsing continues:
  1. `write('PySRT-%s(line %s): \n' % (exception_class_name, line))` — note
     the space before the newline;
  2. `write(source.encode('ascii', 'replace'))` — a **bytes** object, non-ASCII
     characters replaced by `?` (one `?` per code point);
  3. `write('\n')`.

  With CPython's normal text-mode `sys.stderr` the second call raises
  `TypeError: write() argument must be str, not bytes`, which propagates out
  of the parser (so in practice ERROR_LOG crashes after printing the header
  line; this is what the `srt` CLI does on invalid input). With an
  `io.StringIO` as stderr: `TypeError: string argument expected, got 'bytes'`.
  With a writer that accepts bytes, logging succeeds and parsing continues.
  Example with a recording writer, input `['jünk\n', 'x\n', '\n', '1\n', ts,
  'A\n']`: writes `['PySRT-InvalidItem(line 2): \n', b'j?nk\nx\n', '\n']` and
  one item is produced. The golden file records these writes
  (`stderr_writes`).

Line numbers in ERROR_RAISE/ERROR_LOG for `from_string`/`open` count the
lines produced by §1 (so `\r`, `\x0c`, `\u2028` etc. each count as a line
break).

## 5. End-of-line detection (`read`)

`read()` (and therefore `from_string` and `open`) assigns
`self.eol = _guess_eol(source)` before parsing; the property setter only
stores it if no EOL has been set yet (`_eol` falsy). Detection looks only at
the **first line** of the source:

| First line ends with | Detected |
|----------------------|----------|
| `'\r\n'` | `'\r\n'` |
| `'\n'` (not preceded by `\r`) | `'\n'` |
| `'\r'` | `'\r'` |
| anything else (no terminator, other boundary such as `\x0c` or `\u2028`, or empty source) | `os.linesep` |

Mixed files keep the first line's convention (`'1\n...\r\n...'` → `'\n'`). An
empty string or file gives `os.linesep`. The detected value is used later by
`write_into`/`save`; it does not affect parsing (item text always uses `\n`).

For a one-shot iterator passed to `read()`, the first line is consumed by the
detection and not parsed (03-subripfile §6). `from_string` and `open` are not
affected (list / seekable file).

`from_string(s, eol='X')` keeps `'X'` (explicit value wins).

## 6. Encodings, BOMs and `open()`

Encoding resolution in `open(path, encoding=None, error_handling=0)`:

1. If `encoding` is truthy it is used verbatim (any codec name Python knows;
   unknown names raise `LookupError: unknown encoding: <name>` after the
   file has been opened, so a missing file reports `FileNotFoundError` instead).
2. Otherwise the first 4 bytes are read and compared against `BOMS` in order:
   `FF FE 00 00` → `'utf_32_le'`, `00 00 FE FF` → `'utf_32_be'`, `FF FE` →
   `'utf_16_le'`, `FE FF` → `'utf_16_be'`, `EF BB BF` → `'utf_8'`; no match →
   `'utf_8'`. There is **no** heuristic detection (no chardet) in the library.
3. The file is opened with `codecs.open(path, 'r', encoding)`. If the encoding
   string is exactly a key of `CODECS_BOMS` (`'utf_32_le'`, `'utf_32_be'`,
   `'utf_16_le'`, `'utf_16_be'`, `'utf_8'`), one character is read: if it is
   U+FEFF it is dropped, otherwise the reader is rewound to the start.
   Any other spelling (`'utf-8'`, `'UTF8'`, `'utf-16-le'`) does not drop the BOM
   character, which then becomes part of the first line (`'\ufeff1'` index).
   Codecs that consume a BOM themselves (`'utf-8-sig'`, `'utf-16'`,
   `'utf-32'`) handle it normally.
4. `f.encoding` is set to the string from step 1 or 2.

Observed matrix (file content `1⏎00:00:01,000 --> 00:00:02,000⏎Hé⏎` with CRLF,
encoded in various ways):

| File | `encoding=` | Result |
|------|-------------|--------|
| UTF-8 + BOM | None | encoding `'utf_8'`, index 1, text `'Hé'` |
| UTF-8 + BOM | `'utf-8'` | encoding `'utf-8'`, index `'\ufeff1'` |
| UTF-8 + BOM | `'utf_8'` | index 1 |
| UTF-8 + BOM | `'utf-8-sig'` | index 1 |
| UTF-8 + BOM | `'cp1252'` | index `'ï»¿1'`, text `'HÃ©'` |
| UTF-16-LE/BE + BOM, UTF-32-LE/BE + BOM | None | encoding `'utf_16_le'` etc., index 1 |
| UTF-16-LE + BOM | `'utf-8'` | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte` |
| UTF-16-LE + BOM | `'utf-16'` | parses |
| UTF-32-BE + BOM | `'utf-8'` | `UnicodeDecodeError ... byte 0xfe in position 2: invalid start byte` |
| UTF-8, no BOM | `'utf-16'` | 3.9-3.12: `UnicodeError: UTF-16 stream does not start with BOM`; 3.13+: `UnicodeDecodeError: 'utf-16' codec can't decode bytes in position 0-1: Stream does not start with BOM` |
| CP1252 (`é` = 0xE9) | None | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9 in position 0: invalid continuation byte` |
| CP1252 | `'cp1252'` | parses, text `'Hé'` |
| empty file | any | 0 items, eol `os.linesep` |

Positions in `UnicodeDecodeError` are relative to the chunk the
`StreamReader` was decoding, not to the file (e.g. "position 0" for an error
far into the file). The golden file records the exact `args`.

`from_string` performs no decoding and no BOM handling: pass a `str`; a
leading U+FEFF stays in the first line.

## 7. `stream()` laziness

`stream()` returns a generator immediately; nothing is read until the first
`next()`. Each item is produced when its terminating separator line (or end of
input) is reached; errors are raised (ERROR_RAISE) or logged (ERROR_LOG) at
that same moment. A drop-in may parse eagerly internally only if the
observable sequence of yields, exceptions and stderr writes is identical,
including for infinite or interactive iterables (so a truly lazy
implementation is recommended).
