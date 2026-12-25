# 01 Interface

cuemark matches the public interface of pysrt 1.1.2, as observed from the outside and written
down in [`docs/spec/`](../spec/): the package namespace (`open`, `from_string`, `stream`, the
`ERROR_*` constants and the exceptions), the modules `srttime`, `srtitem`, `srtfile`, `srtexc`,
`comparablemixin`, `compat`, `version` and `commands`, the classes `SubRipTime`, `SubRipItem`
and `SubRipFile` with every method, property, class constant and operator, and the `srt`
command line.

Matching means the same names, signatures and defaults; the same objects in the same places
(items are shared between a file and its slices, times between items and the caller); the same
numeric behaviour of time arithmetic (an ordinal keeps the type that went in, `*` rounds half to
even, components use floor division); the same parse results, error policies and line numbers;
the same bytes written by `write_into` and `save`; and the same exception types and messages.

Migration is one import:

```diff
- import pysrt
+ import cuemark as pysrt
```

The differences a caller can notice are listed in [COMPAT.md](../COMPAT.md): classes report the
module `cuemark.srttime` (and so on) instead of `pysrt.srttime`, which also shows in the few
CPython messages built from a class's module path, and the command is installed as `cuemark`
(the optional `cli` extra) rather than `srt`, so it cannot replace another package's `srt`
script.
