# 03 Speed

## Where pysrt spends its time

pysrt is pure Python. Black-box timings (docs/spec/performance-claims.md, 5,000 cues, 587 kB)
put parsing at about 3.8 µs per cue from a string and 5.9 µs per cue from a file, and writing at
about 2 µs per cue. For each cue the interpreter splits and strips lines, runs regular
expressions over the timestamp line, converts each field with `int()`, and builds one item and
two time objects through their constructors, coercion and arithmetic; opening a file adds a
codecs stream reader that decodes and splits it line by line. Writing formats each time with `%`
and each item with a pattern, then replaces line ends and encodes cue by cue.

## What cuemark does instead

- **One crossing per file.** `from_string` and `open` hand the whole text to Rust once. The core
  splits lines and blocks, parses timestamps and indexes as integers, and borrows the input for
  every verbatim field, without per-line Python strings or regular expressions.
- **Objects built in their final state.** Items and times are still the Python objects pysrt
  users know, but the binding creates them with `object.__new__` and fills their `__dict__`
  directly: no constructor, coercion or arithmetic runs per object.
- **One decode and one encode.** `open` reads the file's bytes and decodes them in one step (the
  codecs reader is kept for the inputs where only it gives the specified error); `save` renders
  every cue into one string in Rust, encodes it once and writes it with one call.
- **Exact fallbacks.** Anything the fast paths do not cover exactly (subclasses that override
  parsing, Unicode digits, non-int ordinals, objects that are not items) goes through the
  pure-Python path that implements the specification, so speed never changes a result.

## The prediction

Building three Python objects per cue costs a few hundred nanoseconds from Rust, and the
parse itself less than that, so the prediction made before measuring was 5-8x for `open` and
`from_string` and a larger factor for `save`, on one thread. The measured results are in the
README's benchmark table and in [05 Benchmarks](05-bench.md).

## What is not faster

Work that happens on the Python objects after parsing stays in Python and runs at the same
speed as pysrt: reading attributes, time arithmetic and comparisons, `slice`, `at` and sorting.
Those rows are in the benchmark table too.
