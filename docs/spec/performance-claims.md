# Performance claims and baseline timings

## 1. Upstream claims

None. The PyPI description (README), the GitHub repository description
("Python parser for SubRip (srt) files"), the commit messages between 1.1.1
and 1.1.2 and the 106 issue/PR titles of byroot/pysrt (listed 2026-12-25; the
repository has no GitHub releases) make no claim about speed, memory use or
complexity. pysrt is pure Python.

The only performance-related item is a user question, issue #79 "Faster
loading" (opened 2019-08-04, still open, no answer recorded): the reporter
loads 50-100 MB SRT files and asks how to speed up loading. That is a demand
signal (large files, load time), not an upstream claim.

There is therefore nothing upstream to match or beat; the numbers below are
the baseline measured in the lab.

## 2. Corpus (seeded, reproducible)

A synthetic SubRip file of **5,000 cues**, generated with CPython's
`random.Random(42)` (Mersenne Twister; the exact call order matters):

* Word list (98 words, in this order, joined here by single spaces):
  `the of and to in is you that it he was for on are as with his they at be
  this have from or one had by word but not what all were we when your can
  said there use an each which she do how their if will up other about out
  many then them these so some her would make like him into time has look two
  more write go see number no way could people my than first water been call
  who oil its now find long down day did get come made may part`
* A text line is built by starting from the empty string and, while its length
  is below 38, appending `r.choice(WORDS)` (preceded by one space unless the
  line is empty); the result is then cut to its first 42 characters.
* For cue `i` = 0..4999: `start = i*3000 + 500` ms; `end = start + 2000 +
  r.randint(0, 800)` ms (this `randint` call happens before the two text lines
  are drawn); the cue string is `"%d\n%s --> %s\n%s\n%s\n" % (i + 1, start,
  end, line1, line2)` with times formatted `HH:MM:SS,mmm`.
* The file is the 5,000 cue strings joined with `"\n"` (so cues are separated
  by one blank line and the file ends with a single `"\n"`), LF line endings,
  written as UTF-8 (pure ASCII in fact).
* Size 586,700 bytes; sha256
  `4685a4f6b962b74c74930b7aae9092bc1f1f7ee02572478ed97756cbc0293d43`.
  It begins `1\n00:00:00,500 --> 00:00:03,154\nas to come your all but they
  come are its\ncome more for way then in to for word not\n\n2\n...` and ends
  with cue `5000` at `04:09:57,500 --> 04:09:59,537`.
* Round trip: `write_into` of the parsed file produces the input plus one
  `"\n"` (sha256
  `bdb156d9c5b51b22051a42183c19964b21ad18037f02b35cb4958705bfc77d1f`).

A cuemark benchmark should regenerate this corpus (any language; or with a
short CPython script following the description) and check the sha256 before
timing.

## 3. Method

Each operation timed with `time.perf_counter()` around the operation only;
setup (parsing a fresh `SubRipFile` from the corpus string where the
operation mutates or needs one) is done before the timer starts. 5 runs per
operation, median reported, in milliseconds. One process per interpreter,
run sequentially, no parallelism.

| Name | Operation timed |
|------|-----------------|
| `from_string` | `pysrt.from_string(S)` |
| `open` | `pysrt.open(path)` (file in the OS page cache, encoding auto) |
| `save` | `f.save(path2)` (default encoding `utf-8`, eol `\n`) |
| `shift seconds=1` | `f.shift(seconds=1)` |
| `shift ratio` | `f.shift(ratio=25/23.976)` |
| `slice` | `f.slice(starts_after={'minutes': 30}, ends_before={'hours': 3})` |
| `iterate` | `for i in f: (i.text, i.start, i.end)` |
| `str(file)` | `str(f)` (list repr, not SRT text) |
| `write_into StringIO` | `f.write_into(io.StringIO())` |
| `clean_indexes` | `f.clean_indexes()` on the already ordered file |

## 4. Machine and load

Apple M3 Max, 16 CPU cores, 64 GiB RAM, macOS (Darwin 27.2), local SSD.
The machine was shared and heavily loaded: load averages 54.76 / 37.15 /
40.47 (1/5/15 min) at the start of the run and 54.06 (1 min) at the end;
uptime 31 days. Absolute numbers are therefore noisy (likely pessimistic);
compare cuemark against pysrt on the same machine in the same session rather
than against these figures.

## 5. Results (pysrt 1.1.2, milliseconds, median of 5)

| Operation | CPython 3.12.16 | CPython 3.14.11 | CPython 3.9.25 |
|-----------|----------------:|----------------:|---------------:|
| `from_string` | 18.98 | 18.21 | 24.17 |
| `open` | 29.61 | 32.85 | 41.98 |
| `save` | 13.70 | 10.69 | 16.44 |
| `shift seconds=1` | 5.46 | 5.25 | 7.00 |
| `shift ratio` | 6.39 | 5.61 | 7.91 |
| `slice` | 5.05 | 4.69 | 7.64 |
| `iterate` | 0.41 | 0.38 | 0.78 |
| `str(file)` | 0.66 | 0.72 | 0.74 |
| `write_into StringIO` | 9.79 | 8.62 | 12.46 |
| `clean_indexes` | 3.55 | 3.30 | 5.68 |

Per cue on 3.12: parsing ≈ 3.8 µs (`from_string`), opening ≈ 5.9 µs,
serialising ≈ 2.0 µs (`write_into`).

## 6. Notes for a faster implementation

* `open()` is slower than `from_string()` because decoding goes through a
  codecs `StreamReader` line by line; the observable contract (04-parsing §6)
  only requires the same lines, items, encoding attribute and error
  arguments.
* Identity semantics constrain caching: items and times are mutable, shared
  by reference between a file and its slices, and visible to user code; a
  Rust-backed representation must still hand out stable Python objects
  (`f[0] is f[0]`, `slice` results sharing items, in-place `shift`).
* Any speed-up must keep the Python numeric semantics (float ordinals, banker's
  rounding in `*`, floor-based components) — see `01-subriptime.md`.
