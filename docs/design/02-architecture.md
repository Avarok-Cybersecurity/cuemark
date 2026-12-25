# 02 Architecture

```
python/cuemark/            the public Python package: pysrt's modules, classes and CLI
  ├─ srttime.py, srtitem.py, srtfile.py, srtexc.py, comparablemixin.py, compat.py, version.py, commands.py
  └─ cuemark._cuemark      PyO3 extension (crates/cuemark-py), abi3, CPython >= 3.9
       └─ cuemark-core     pure Rust, no_std + alloc: no I/O, no mutable global state, no unsafe
```

## Where the behaviour lives

`SubRipTime`, `SubRipItem`, `SubRipFile` and `ComparableMixin` are ordinary Python classes with
the module paths, method resolution order, instance `__dict__` layout, descriptors and Python
number semantics that `docs/spec/` describes. Keeping the objects as Python objects is a
deliberate choice: users mutate them (`item.start.seconds += 1`, `item.text = ...`), share them
between files and slices, subclass them, and store floats or `Decimal`s in an ordinal; every one
of those behaviours stays exact because nothing about the objects changes.

What moves to Rust is the work between the objects: turning text into cues and cues back into
text. pysrt spends its time there in interpreted code, a few microseconds per cue.

## The fast paths, and when they apply

| Entry point | Fast path | Falls back to the pure-Python path when |
|---|---|---|
| `SubRipFile.from_string`, `read` of a str's lines, `open` | the whole text is split into lines and blocks and parsed in one Rust call; items and times are created directly with their final `__dict__` | a subclass overrides `read` or `stream`; a field needs Python's `int()` beyond plain ASCII digits (Unicode digits, underscores, more than 18 digits); decoding the file in one step fails (the codecs reader is then used so the error and its arguments are identical) |
| `SubRipFile.write_into`, `save` | each cue is rendered in Rust | an element is not exactly a `SubRipItem` holding exactly-`SubRipTime` times with int ordinals and str text and position; that element is rendered with `str()` like pysrt |
| `save` | the rendered text is encoded once and written with one call | the codec is not a plain stateless or BOM-once codec, or encoding raises (the cue-by-cue writer then reproduces the partial file and the error position) |
| `SubRipFile.shift` | ordinals of exact items are updated in Rust | any argument or ordinal is not an int (or a float ratio), or an element is not an exact item |

The fallbacks are the specified behaviour, written once in Python; the fast paths produce the
same objects, bytes and errors for the inputs they accept, which `tests/test_golden.py`,
`tests/test_differential.py` and pysrt's own suite check.

## cuemark-core

- `lines`: Python's `str.splitlines(True)` boundaries over UTF-8 text.
- `space`: Python's `str.isspace()` table (it includes U+001C to U+001F, which Rust's
  `char::is_whitespace` does not) and `strip`/`rstrip` with it.
- `blocks`: blank-line block splitting with pysrt's line numbering (the last non-blank line of a
  block).
- `cue`: one block to a cue (index field, start and end time fields, position, text) or an error
  kind (`InvalidItem`, `InvalidTimeString`) or "needs Python" for fields the core cannot decide
  exactly.
- `time`: the four-field timestamp grammar and `parse_int`, with checked i64 arithmetic.
- `render`: one cue to text, with the timestamp format and the end-of-line replacement.

The core never allocates per character beyond the output, borrows the input text for every
field it can, and reports positions so the binding can slice the original Python string.

## cuemark-py

A thin binding: it receives the classes from the Python package once, calls the core, and builds
items and times with `object.__new__` plus a pre-sized `__dict__` (no `__init__` call per object,
no intermediate tuples). It releases nothing it does not own and holds no global state besides
the registered classes.
