# The `srt` command-line tool

Entry point: console script `srt` → `pysrt.commands:main`. `python -m
pysrt.commands ARGS` also works and behaves the same, except that argparse's
program name is then `commands.py` (e.g. `python -m pysrt.commands -v` prints
`commands.py 1.0.1`). `python -m pysrt` is not available (no `__main__`
module: `No module named pysrt.__main__; 'pysrt' is a package and cannot be
directly executed`). The module imports `chardet` at import time; without chardet, `srt` fails with
`ModuleNotFoundError: No module named 'chardet'` (exit 1).

All outputs below are CPython 3.12.16 with stdout/stderr not connected to a
terminal and `COLUMNS` unset (argparse then formats for 80 columns). The exact
bytes for every version are in `cli-captures.json` (per version) and in the
`cli` group of `golden.jsonl` (base64). `<ESC>` stands for the single byte
0x1B: pysrt underlines two metavars with the ANSI sequence `ESC [ 4 m` ...
`ESC [ 0 m` (the `underline()` helper in `pysrt.commands` returns
`'\x1b[4m' + text + '\x1b[0m'`), unconditionally, even when not writing to a
terminal. Note that argparse counts the escape bytes when deciding where to
wrap the usage line, which is why the usage wraps although its visible width is
only 73 characters.

## 1. Parser structure

* Top-level parser: class `TimeAwareArgumentParser` (subclass of
  `argparse.ArgumentParser`), `prog` = basename of `sys.argv[0]` (argparse
  default), `formatter_class=argparse.RawTextHelpFormatter`, description
  `'Srt subtitle editor\n\nIt can either shift, split or change the frame
  rate.\n'` (rendered after `dedent`), no epilog.
* Options (group "options"; "optional arguments" on 3.9):
  * `-h, --help`
  * `-i, --in-place` (store_true, dest `in_place`), help `Edit file in-place,
    saving a backup as file.bak (do not works for the split command)`
  * `-e, --output-encoding` (dest `output_encoding`, metavar
    `<ESC>[4mencoding<ESC>[0m`, type = the `parse_encoding` method), help
    `Change file encoding. Useful for players accepting only latin1
    subtitles.\nList of supported encodings:
    http://docs.python.org/library/codecs.html#standard-encodings`
  * `-v, --version` (argparse `version` action, version string
    `'%(prog)s 1.0.1'`)
* Sub-commands (group title "commands", subparsers dest suppressed, not
  `required`): `shift`, `rate`, `split`, `break`, each storing its handler in
  the namespace.
* A final positional `file` on the top-level parser (after the sub-command).
  Because argparse assigns the last positional argument to `file`, the
  sub-command only sees the arguments between its name and the last argument.
* Sub-command arguments:
  * `shift`: positional `time_offset`, metavar `<ESC>[4moffset<ESC>[0m`, type
    `parse_time`, help `A timestamp in the form: [-][Hh][Mm]S[s][MSms]`.
  * `rate`: positionals `initial` and `final`, type `float`, help (both) `A
    frame rate in fps (commonly 23.9 or 25)`.
  * `split`: positional `limits`, `nargs='+'`, type `parse_time`, help `Each
    parts duration in the form: [Hh][Mm]S[s][MSms]`.
  * `break`: positional `length`, type `int`, help `Maximum number of
    characters per line`.
  * sub-command help strings: `Shift subtitles by specified time offset`,
    `Convert subtitles from a frame rate to another`, `Split a file in
    multiple parts`, `Break long lines`.

### 1.1 `TimeAwareArgumentParser`

Signature of its `parse_args`: `(self, args=None, namespace=None)`. Before
delegating to argparse it inserts `'--'` in front of every argument that
matches the regular expression `^\-?(\d+[hms]{0,2}){1,4}$` (an optionally
negative time made of 1 to 4 groups of digits each followed by up to two of the
letters h, m, s), so that negative offsets such as `-3`, `-1s500ms`, `-1h` are
taken as positionals rather than options. (Observed through
`parse_args(['-1s'])` → namespace with the value `'-1s'`; the argument list
passed on contains `'--', '-1s'`.) Arguments that do not match — `-1.5s`,
`-00:00:01,000`, `-1s2s3s4s5s` (5 groups), `-1hms` — are left alone; up to
CPython 3.13 argparse then treats them as unknown options and the command fails
with `srt shift: error: the following arguments are required:
<ESC>[4moffset<ESC>[0m` (exit 2). On CPython 3.14 argparse accepts them as
positionals and the shift proceeds (golden variants `cli-03948`, `cli-03950`).

Positive arguments that match get a `--` too (harmless). A side effect: a
literal `--` already present is preceded by another `--`.

### 1.2 `parse_time(string)` (method of `SubRipShifter`)

Finds all non-overlapping matches of `(\d+)([hms]{0,2})` (ASCII digits and
Unicode digits via `\d`) in the argument; for each match adds
`int(digits) * UNIT_RATIOS[unit]` where `UNIT_RATIOS = {'ms': 1, '': 1000,
's': 1000, 'm': 60000, 'h': 3600000}`; negates the sum if the argument starts
with `-`; returns `SubRipTime.from_ordinal(total)`. Everything that is not part
of a match is ignored. A unit string not in the table raises `KeyError`
(uncaught, exit 1, last traceback line `KeyError: 'hm'` for `1hms`).

| Argument | Offset |
|----------|--------|
| `2s500ms` | 2.5 s |
| `1m12s` | 72 s |
| `500ms` | 0.5 s |
| `-1s500ms` | -1.5 s |
| `3` / `-3` | +3 s / -3 s (a bare number is seconds) |
| `1h2m3s4ms` | 1:02:03.004 |
| `2s1s` | 3 s (sums) |
| `10s5` | 15 s |
| `1x` | 1 s |
| `1.5s` | 6 s (`1` → 1 s, `5s` → 5 s) |
| `00:00:01,000` | 1 s (four bare numbers, each read as seconds: 0 + 0 + 1 + 0) |
| `bad` | 0 |
| `1hms` | KeyError exit 1 |

### 1.3 `parse_encoding(encoding_name)`

Calls `codecs.lookup(encoding_name)` and returns the name unchanged on success.
On failure it tries to turn the `LookupError` into an argparse error using an
attribute the exception does not have, so an unknown encoding makes the program
crash with exit code 1 and last traceback line
`AttributeError: 'LookupError' object has no attribute 'message'` (instead of a
usage error). This happens during argument parsing, before the input file is
examined. Observed both through the CLI and by calling
`SubRipShifter().parse_encoding('bogus')` directly.

## 2. Help and usage texts (CPython 3.12.16)

`srt -h` (exit 0, stdout):

```
usage: srt [-h] [-i] [-e <ESC>[4mencoding<ESC>[0m] [-v]
           {shift,rate,split,break} ... file

Srt subtitle editor

It can either shift, split or change the frame rate.

positional arguments:
  file

options:
  -h, --help            show this help message and exit
  -i, --in-place        Edit file in-place, saving a backup as file.bak (do not works for the split command)
  -e <ESC>[4mencoding<ESC>[0m, --output-encoding <ESC>[4mencoding<ESC>[0m
                        Change file encoding. Useful for players accepting only latin1 subtitles.
                        List of supported encodings: http://docs.python.org/library/codecs.html#standard-encodings
  -v, --version         show program's version number and exit

commands:
  {shift,rate,split,break}
    shift               Shift subtitles by specified time offset
    rate                Convert subtitles from a frame rate to another
    split               Split a file in multiple parts
    break               Break long lines
```

`srt shift -h`:

```
usage: srt shift [-h] <ESC>[4moffset<ESC>[0m

positional arguments:
  <ESC>[4moffset<ESC>[0m  A timestamp in the form: [-][Hh][Mm]S[s][MSms]

options:
  -h, --help      show this help message and exit

Examples:
    1 minute and 12 seconds foreward (in place):
        $ srt -i shift 1m12s movie.srt

    half a second foreward:
        $ srt shift 500ms movie.srt > othername.srt

    1 second and half backward:
        $ srt -i shift -1s500ms movie.srt

    3 seconds backward:
        $ srt -i shift -3 movie.srt
```

`srt rate -h`:

```
usage: srt rate [-h] initial final

positional arguments:
  initial     A frame rate in fps (commonly 23.9 or 25)
  final       A frame rate in fps (commonly 23.9 or 25)

options:
  -h, --help  show this help message and exit

Examples:
    Convert 23.9fps subtitles to 25fps:
        $ srt -i rate 23.9 25 movie.srt
```

`srt split -h`:

```
usage: srt split [-h] limits [limits ...]

positional arguments:
  limits      Each parts duration in the form: [Hh][Mm]S[s][MSms]

options:
  -h, --help  show this help message and exit

Examples:
    For a movie in 2 parts with the first part 48 minutes and 18 seconds long:
        $ srt split 48m18s movie.srt
        => creates movie.1.srt and movie.2.srt

    For a movie in 3 parts of 20 minutes each:
        $ srt split 20m 20m movie.srt
        => creates movie.1.srt, movie.2.srt and movie.3.srt
```

`srt break -h`:

```
usage: srt break [-h] length

positional arguments:
  length      Maximum number of characters per line

options:
  -h, --help  show this help message and exit

Break lines longer than defined length
```

Every help text ends with a single `\n` after its last line (argparse adds the
trailing newline; the epilogs' own trailing newline is absorbed). The epilog
lines are indented exactly as shown (4 and 8 spaces).

`srt --version` and `srt -v`: stdout `srt 1.0.1\n`, exit 0. `-v` wins over
everything after it (`srt -v shift 1s movie.srt` prints the version and exits
0 without touching the file).

### 2.1 Error outputs (stderr, exit 2)

| argv | stderr |
|------|--------|
| (none) | `usage: srt [-h] [-i] [-e <ESC>[4mencoding<ESC>[0m] [-v]\n           {shift,rate,split,break} ... file\nsrt: error: the following arguments are required: file\n` |
| `bogus` | top usage + `srt: error: argument {shift,rate,split,break}: invalid choice: 'bogus' (choose from shift, rate, split, break)` (3.12.16; 3.9-3.11 and 3.13-3.14 quote the choices: `(choose from 'shift', 'rate', 'split', 'break')`) |
| `movie.srt` (no command) | top usage + `srt: error: argument {shift,rate,split,break}: invalid choice: 'movie.srt' (choose from shift, rate, split, break)` |
| `shift` | `usage: srt shift [-h] <ESC>[4moffset<ESC>[0m\nsrt shift: error: the following arguments are required: <ESC>[4moffset<ESC>[0m\n` |
| `shift 1s` | same as `shift` (the `1s` was taken as `file`) |
| `rate` | `usage: srt rate [-h] initial final\nsrt rate: error: the following arguments are required: initial, final\n` |
| `rate a b x.srt` | `usage: srt rate [-h] initial final\nsrt rate: error: argument initial: invalid float value: 'a'\n` |
| `split` | `usage: srt split [-h] limits [limits ...]\nsrt split: error: the following arguments are required: limits\n` |
| `break` | `usage: srt break [-h] length\nsrt break: error: the following arguments are required: length\n` |
| `break abc movie.srt` | `usage: srt break [-h] length\nsrt break: error: argument length: invalid int value: 'abc'\n` |
| `-e` | top usage + `srt: error: argument -e/--output-encoding: expected one argument` |
| `shift -i 2s movie.srt` | top usage + `srt: error: unrecognized arguments: -i` (global options must precede the command) |
| `shift 1s a.srt extra` | top usage + `srt: error: unrecognized arguments: a.srt` (`extra` became `file`) |

### 2.2 Version differences in help text

* 3.9: the heading `options:` reads `optional arguments:` (top level and all
  sub-commands).
* 3.13 and 3.14: the `-e` line of the top-level help shows the metavar once:
  `  -e, --output-encoding <ESC>[4mencoding<ESC>[0m`.
* "invalid choice" quoting as in the table above.
* 3.14 `rate 0 25`: last traceback line `ZeroDivisionError: division by zero`
  (other versions: `float division by zero`).

A drop-in that builds the same parser with the running interpreter's
`argparse` reproduces these automatically; hard-coding the 3.12 text would
not.

## 3. Execution flow (observable)

After parsing:

1. If `file` does not name an existing regular file (`os.path.isfile` false:
   missing, a directory, `-`), print `No such file <file>` followed by a
   newline on **stdout** and exit **0**. This check happens before the offset
   is applied, so `srt shift bad x.srt` with no `x.srt` prints `No such file
   x.srt`.
2. Input decoding: the whole file is read as bytes and passed to
   `chardet.detect`; the detected `encoding` string is used to open it with
   `SubRipFile.open(path, encoding=<detected>, error_handling=ERROR_LOG)`.
   Consequences:
   * the input encoding depends on the installed chardet version. chardet 7.x
     decoded every tested UTF-8, UTF-8-with-BOM (`UTF-8-SIG`), UTF-16-with-BOM
     and CP1252 file correctly; chardet 5.2 (used on 3.9) misdetects some short
     UTF-8 texts as a single-byte encoding, producing mojibake in the output
     (golden variants `cli-04004`, `cli-04021`).
   * an empty file: chardet 7.x → no output, exit 0; chardet 5.2 returns
     `None` and the program crashes with exit 1, last line
     `AttributeError: 'NoneType' object has no attribute 'lower'`.
   * invalid blocks: `ERROR_LOG` writes `PySRT-InvalidItem(line N): \n` to
     stderr and then crashes when writing the bytes payload (exit 1, last line
     `TypeError: write() argument must be str, not bytes`; the header line
     appears before the traceback, i.e. in `before_traceback` in the golden
     file). Any input with at least one unparsable block therefore fails.
3. Output encoding = `-e` value if given, else the input encoding as detected.
4. Output destination:
   * without `-i`: `shift`, `rate` and `break` write to **stdout** as text (the
     interpreter's stdout encoding — UTF-8 in all recordings; `-e` does not
     affect stdout). `split` writes files (below).
   * with `-i`: the input file is first copied to `<file>.bak` (an existing
     `.bak` is overwritten; the copy is a new file, the original keeps its
     inode); for `shift`, `rate` and `break` the original path is then opened
     for writing and **ends up empty (0 bytes)** while nothing is printed:
     the transformed subtitles never reach the file. This is an upstream defect
     present on every tested CPython version; a drop-in that aims at strict
     compatibility must reproduce it, while a drop-in that fixes it should
     document the deviation. For `split` with `-i` the original file is left
     untouched, the `.bak` copy is made, and the parts are named from the
     `.bak` path (`movie.srt.1.bak`, `movie.srt.2.bak`).
5. Exit code 0 on success. Uncaught exceptions give exit 1 with a Python
   traceback on stderr; only its last line is specified.

## 4. Commands

The EOL used for writing is the EOL detected from the input's first line.

### 4.1 `shift OFFSET FILE`

Applies `SubRipFile.shift(milliseconds=offset)` semantics (the parsed
`SubRipTime` is added to every start and end; negative results print as
`00:00:00,000`) and writes the whole file with `write_into` (so each cue is
followed by a blank line and the output ends with two EOLs). Indexes and text
are unchanged.

### 4.2 `rate INITIAL FINAL FILE`

`ratio = final / initial` (Python float division; `initial` 0 →
`ZeroDivisionError`, exit 1), then `shift(ratio=ratio)` on the file (banker's
rounding of `ordinal * ratio` per time), then `write_into`. `final` 0 makes
every time 0. Example: `rate 23.9 25` turns `00:00:01,000 --> 00:00:02,500`
into `00:00:01,046 --> 00:00:02,615`, and `00:50:00,000` into `00:52:18,075`.
Negative values are accepted as positionals if they match §1.1 (`rate -3 25`).

### 4.3 `split LIMIT [LIMIT ...] FILE`

Despite the help text ("each part's duration"), the limits are **absolute**
cut points measured from the start of the movie, used in the order given (not
sorted). With limits `L1..Ln`, `n+1` parts are produced; using `L0 = 0` and
`L(n+1) = none`:

    part k (1-based) = items with start < Lk (if Lk truthy) and end > L(k-1) (if L(k-1) truthy),
                       chosen with SubRipFile.slice(starts_before=Lk, ends_after=L(k-1))

then the part is shifted by `-L(k-1)` and renumbered (`clean_indexes`), and
saved to `<root>.<k><ext>` where `root, ext = os.path.splitext(file)` (`movie.srt`
→ `movie.1.srt`; `a.b.srt` → `a.b.1.srt`; `movie` → `movie.1`), with the
output encoding and the input EOL. Nothing is printed.

Important details, all observed:

* A limit whose value is zero ms acts as "no bound" on both sides (as if
  absent), while any non-zero limit, negative ones included, is a bound.
  Observed: `split 0 movie.srt` writes two parts that are both the whole input
  re-serialised; `split 0 30m` gives part 1 = everything, part 2 = cues
  starting before 30:00, part 3 = cues ending after 30:00 shifted by -30:00;
  `split -3s movie.srt` gives an empty part 1 and a part 2 holding every cue
  shifted by +3 s.
* Slices share item objects with the file, and the shift and renumbering are
  applied in place, part after part. An item belonging to several parts is
  therefore shifted cumulatively, and later slices see the already shifted
  times. Example: items A 1.0–2.5 s and B 1.5–5.0 s, `split 1s 2s`: part 1
  empty; part 2 = A, B shifted by -1 s (A 0.0–1.5, B 0.5–4.0); part 3 selects
  items whose *current* end is after 2 s (only B, now 0.5–4.0) and shifts it by
  -2 s (written `00:00:00,000 --> 00:00:02,000`, index 1).
* Empty parts are written as empty (0-byte) files.
* `split 30m movie.srt` on a 50-minute file: part 1 holds the cues starting
  before 30:00 unshifted; part 2 holds cues ending after 30:00, shifted by
  -30:00 (a cue at 50:00 becomes 20:00).
* `split 10m 20m`: part 1 = cues starting before 10:00; part 2 = cues starting
  before 20:00 and ending after 10:00, shifted -10:00; part 3 = cues ending
  after 20:00, shifted -20:00.
* Encoding: `-e` if given, else the detected input encoding (so a UTF-8-SIG
  input gets a BOM in every part, a latin-1 input stays latin-1).

### 4.4 `break LENGTH FILE`

For each item, the text is replaced by `'\n'.join(re.findall(r'(.{0,N})(?:\s+|$)', text))`
with `N = LENGTH` — i.e. repeatedly the longest run of up to `N` non-newline
characters that is followed by whitespace or the end of the string, with
Python `re` semantics (searching forward when no match is possible at the
current position). Then the file is written with the `write_into` rule (`05-serialisation.md`
§2). Because the new text always ends in `'\n'` (the trailing empty match of
`findall`), each chunk ends with two EOLs and no separate EOL is written; the
blank line between cues is that trailing newline plus the item terminator.
Verified against all 33 successful `break` cases of the
golden file.

Consequences: words longer than `N` lose leading characters (`supercalifragilistic`
with N=10 becomes `ragilistic`; `<i>Hello</i>` with N=10 becomes `>Hello</i>`);
runs of whitespace between words collapse into line breaks or are kept inside
a line (`a  b   c    d` → `a  b   c  \nd`); `break 0` turns each text into
empty lines only (one per findall match); markup is not respected. A negative
`LENGTH` (`-3`, accepted thanks to §1.1) makes the pattern `(.{0,-3})...`, in
which Python's `re` reads `{0,-3}` as literal characters; nothing matches but
the final empty match, so every text becomes empty (exit 0).

## 5. Examples (3.12, input `movie.srt` with LF endings, 4 cues)

| Command | Exit | Result |
|---------|------|--------|
| `srt shift 2s500ms movie.srt` | 0 | stdout: all times +2.5 s, file unchanged |
| `srt shift -3 movie.srt` | 0 | stdout: times -3 s, negatives shown as `00:00:00,000` |
| `srt -i shift 2s movie.srt` | 0 | stdout empty; `movie.srt` 0 bytes; `movie.srt.bak` = original |
| `srt -e latin1 shift 1s movie.srt` (UTF-8 input) | 0 | stdout still UTF-8 |
| `srt rate 23.9 25 movie.srt` | 0 | stdout scaled by 25/23.9 |
| `srt split 30m movie.srt` | 0 | `movie.1.srt`, `movie.2.srt` written |
| `srt break 10 movie.srt` | 0 | stdout with re-wrapped text |
| `srt shift 1s missing.srt` | 0 | stdout `No such file missing.srt` |
| `srt shift 1s garbage.srt` | 1 | stderr `PySRT-InvalidItem(line 1): ` then traceback ending in `TypeError: write() argument must be str, not bytes` |
| `srt -e bogus shift 1s movie.srt` | 1 | traceback ending in `AttributeError: 'LookupError' object has no attribute 'message'` |
| `srt shift 1hms movie.srt` | 1 | traceback ending in `KeyError: 'hm'` |
| `srt rate 0 25 movie.srt` | 1 | traceback ending in `ZeroDivisionError: float division by zero` |

## 6. `SubRipShifter` and `main` (module API)

`pysrt.commands.SubRipShifter` is the CLI object (constructor takes no
arguments). Non-dunder names from `dir()`:

* constants: `BACKUP_EXTENSION = '.bak'`, `RE_TIME_STRING` (compiled
  `(\d+)([hms]{0,2})`, the `parse_time` pattern), `UNIT_RATIOS` (§1.2),
  `DESCRIPTION`, `ENCODING_HELP`, `FRAME_RATE_HELP`, `LENGTH_HELP`,
  `LIMITS_HELP`, `TIMESTAMP_HELP`, `SHIFT_EPILOG`, `RATE_EPILOG`,
  `SPLIT_EPILOG`, `BREAK_EPILOG` (the strings rendered in §2; the epilogs and
  description start or end with `\n` and are passed through `dedent`);
* methods: `build_parser(self)`, `run(self, args)`, `parse_time(self,
  time_string)`, `parse_encoding(self, encoding_name)`,
  `normalize_encoding(self, encoding)`, `shift(self)`, `rate(self)`,
  `split(self)`, `break_lines(self)`, `create_backup(self)`;
* properties: `input_file`, `output_file`, `output_encoding`.

`TimeAwareArgumentParser` has the class attribute `RE_TIME_REPRESENTATION`
(compiled `^\-?(\d+[hms]{0,2}){1,4}$`, §1.1) and overrides only `parse_args`.

`main()` (no parameters) runs `SubRipShifter().run(sys.argv[1:])`. Only the
behaviour of the console script is specified; the internals are listed so that
code importing them keeps working.

`pysrt.commands.underline(string)` → `'\x1b[4m%s\x1b[0m' % string`.
