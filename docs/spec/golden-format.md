# golden.jsonl: format and replay rules

`golden.jsonl` holds **4,397** black-box cases recorded from pysrt 1.1.2. Each
line is one JSON object (UTF-8, keys sorted). It was produced on CPython
3.12.16 (primary expectations) and re-recorded on 3.9.25, 3.10.22, 3.11.18,
3.13.18 and 3.14.11; where another version's expectation differs from 3.12 it
is stored under `variants` (45 cases). The last 373 lines (group
`file_write_into`, ids `file_write_into-04024` to `-04396`) were added on
2026-12-25 by an addendum; they were recorded on all six versions and are
identical everywhere, so they carry no `variants`. The generator lives in the spec lab and
is not part of the repository; this document is sufficient to replay the cases
without pysrt and from any language that can drive the drop-in (through Python
for the Python API, or as a subprocess for the CLI).

Recording machine: macOS (POSIX, so `os.linesep == '\n'`), chardet 7.8.0
(5.2.0 on 3.9). Cases that depend on `os.linesep` are marked below.

## 1. Case object

| Key | Meaning |
|-----|---------|
| `id` | unique string `<group>-<5-digit serial>` |
| `group` | coarse family (see §5), useful for reporting |
| `op` | the operation to perform (see §4) |
| `args` | operation inputs (op-specific; typed values as in §2 unless noted) |
| `expect` | `{"ok": <result>}` if the operation returned, or `{"error": <exception>}` if it raised |
| `env` | `{"primary_python": "3.12.16", "pysrt": "1.1.2", "chardet": "7.8.0"}` |
| `variants` | optional: `{"3.9": <expect>, "3.13": <expect>, ...}` — the expectation recorded on that CPython version when it differs from the primary one |

When replaying on CPython X.Y, use `variants["X.Y"]` if present, else
`expect`. Versions outside 3.9–3.14 should use `expect`.

## 2. Typed values

Python values that are not plain JSON are wrapped:

| Encoding | Python value |
|----------|--------------|
| `{"t": "none"}` | `None` |
| `{"t": "bool", "v": true}` | `bool` |
| `{"t": "int", "v": 5}` | `int` with magnitude < 2^53 |
| `{"t": "bigint", "v": "123..."}` | larger `int`, decimal string |
| `{"t": "float", "v": 1.5, "repr": "1.5"}` | `float`; `repr` is Python's `repr()` and is authoritative (NaN/inf have only `repr`: `"nan"`, `"inf"`, `"-inf"`) |
| `{"t": "str", "v": "..."}` | `str` (JSON string, any code point) |
| `{"t": "bytes", "b64": "..."}` | `bytes`, standard base64 |
| `{"t": "tuple", "v": [...]}` | `tuple` of typed values |
| `{"t": "list", "v": [...]}` | `list` of typed values |
| `{"t": "dict", "v": [[k, v], ...]}` | `dict`; keys and values typed; insertion order as listed |
| `{"t": "SubRipTime", "ordinal": <typed>}` | `SubRipTime(milliseconds=<ordinal>)` |
| `{"t": "datetime.time", "v": [h, m, s, us]}` | `datetime.time(h, m, s, us)` |

Float comparison: compare by `repr` string (exact), or bit-exact double.

### 2.1 Exception record

    {"type": "TypeError", "message": "<str(e)>", "args": [<typed>, ...]}

`type` is the class `__name__` (e.g. `InvalidItem`, `InvalidTimeString`,
`UnicodeDecodeError`, `TypeError`, `ValueError`, `AttributeError`,
`LookupError`, `FileNotFoundError`, `KeyError`). A replayer should check
`type` and `args` (or `message`) exactly; for `pysrt` exceptions `args` is `[]`
or `[line, source]`.

### 2.2 Time record (`tinfo`)

    {"ordinal": <typed>, "repr": "SubRipTime(1, 2, 3, 4)", "str": "01:02:03,004",
     "parts": [<typed hours>, <typed minutes>, <typed seconds>, <typed ms>]}

If computing `repr`/`str`/the parts raised, the key is replaced by
`repr_error` / `str_error` / `parts_error` holding an exception record (e.g.
for NaN ordinals). The ordinal's type matters (int vs float).

### 2.3 Item record (`iinfo`)

    {"index": <typed>, "start": <tinfo>, "end": <tinfo>,
     "position": "<str>", "text": "<str>", "str": "<str(item)>"}

`index` is the raw attribute value (`vars(item)['index']`): int, str, None or
float. Other index types appear as `{"t": "repr", "v": "<repr>"}`. If
`str(item)` raised, `str_error` holds the exception. A non-time `start`/`end`
would appear as `{"raw": "<repr>"}` (does not occur in this file).

### 2.4 File record (`finfo`)

    {"len": n, "eol": "<f.eol>", "_eol": "<f._eol or null>",
     "path": <typed or {"t":"pathlike","v":...} or "<input path>">,
     "encoding": <typed>, "items": [<iinfo>, ...],
     "text": "<f.text>", "write_into": "<output of f.write_into(io.StringIO())>"}

`text_error` / `write_into_error` replace `text` / `write_into` if those
raised. `eol` reflects `os.linesep` when `_eol` is falsy (recorded on POSIX:
`'\n'`).

### 2.5 stderr capture

Ops that parse files replace `sys.stderr` with a recorder object for the
duration of the call. Its `write(x)` appends `{"t": "str", "v": x}` or, for
bytes, `{"t": "bytes", "b64": ...}`; `flush()` does nothing. The list is
returned as `stderr_writes`. (This makes `ERROR_LOG` observable without
crashing: see 04-parsing §4.) Replayers must install an equivalent recorder
that accepts both str and bytes.

## 3. Short notations inside `args`

* `"a": [h, m, s, ms]` (plain JSON numbers) means `SubRipTime(h, m, s, ms)`.
* `"item": [index, start, end, text]` or `[index, start, end]` means
  `SubRipItem(index, start, end, text)` with int millisecond times.
* `"s": "..."` in file/editing ops is a plain JSON string (not typed) except
  where it is a typed value `{"t": ...}` (`file.from_string`, item ops); check
  for an object.
* `"kwargs": {name: <typed>}` and `"args": [<typed>]` are keyword/positional
  arguments.

## 4. Operations

For every op: perform the action; if it raises, compare against
`expect.error`; otherwise build the result as described and compare with
`expect.ok`.

### SubRipTime

| op | args | action | ok result |
|----|------|--------|-----------|
| `time.new` | `args`, `kwargs` | `SubRipTime(*args, **kwargs)` | tinfo |
| `time.from_string` | `s` | `SubRipTime.from_string(s)` | tinfo |
| `time.from_ordinal` | `v` | `SubRipTime.from_ordinal(v)` | tinfo |
| `time.coerce` | `v` | `SubRipTime.coerce(v)` | tinfo |
| `time.binop` | `a`, `op` in `+ - += -= * *=`, `b` | `x = SubRipTime(*a)`; evaluate `x op b` (augmented forms rebind the left name) | `{"result": tinfo(r), "same_object": r is original_x, "left_after": tinfo(original_x)}` |
| `time.rbinop` | `a`, `op` in `+ -`, `b` | `b op SubRipTime(*a)` | `{"result": tinfo or typed}` |
| `time.unary` | `a`, `op` | `op` is one of `/` (`t / 2`), `//` (`t // 2`), `neg`, `abs`, `int`, `float`, `bool`, `len`, `hash`, `getitem0` (`t[0]`), `iter` (`list(t)`), `rmul2` (`2 * t`) | typed value |
| `time.cmp` | `a`, `op` in `== != < <= > >=`, `b`, `reflected` | `t op b`, or `b op t` when `reflected` | JSON boolean |
| `time.setattr` | `a`, `attr`, `v` | `t = SubRipTime(*a); setattr(t, attr, v)` | tinfo of `t` |
| `time.shift` | `a`, `args`, `kwargs` | `t = SubRipTime(*a); r = t.shift(*args, **kwargs)` | `{"return": typed r, "after": tinfo(t)}` |
| `time.to_time` | `a` | `SubRipTime(*a).to_time()` | typed `datetime.time` |
| `time.from_time` | `v` | `SubRipTime.from_time(v)` | tinfo |
| `time.parse_int` | `s` | `SubRipTime.parse_int(s)` | typed int |

### SubRipItem

| op | args | action | ok result |
|----|------|--------|-----------|
| `item.from_string` | `s` | `SubRipItem.from_string(s)` | iinfo |
| `item.from_lines` | `lines` (list of typed str) | `SubRipItem.from_lines(list_of_str)` | iinfo |
| `item.split_timestamps` | `line` | `list(SubRipItem.split_timestamps(line))` | typed list |
| `item.new` | `args`, `kwargs` | `SubRipItem(*args, **kwargs)` | iinfo |
| `item.props` | `start`, `end` (int ms), `text` | `it = SubRipItem(1, start, end, text)`; read `text_without_tags`, `characters_per_second`, `duration` | dict with those keys (typed / typed float / tinfo); `<name>_error` if a read raised. Some cases (start 0, end 1000) contain only the first two keys |
| `item.shift` | `item`, `args`, `kwargs` | `it = SubRipItem(*item); r = it.shift(*args, **kwargs)` | `{"return": typed, "after": iinfo}` |
| `item.shift_shared_time` | — | `t = SubRipTime(0, 0, 1); it = SubRipItem(1, t, t); it.shift(seconds=1)` | iinfo |
| `item.cmp` | `a` (item notation), `op`, `b` (`{"item": [...]}` or a typed value) | `SubRipItem(*a) op b` | boolean |
| `item.hash` | `a` | `hash(SubRipItem(*a))` | (always error) |
| `item.sorted` | `items` | `[i.index for i in sorted(items)]` | list of ints |

### SubRipFile

| op | args | action | ok result |
|----|------|--------|-----------|
| `file.from_string` | `s` (typed), `kwargs` (typed; an `items` kwarg is `{"t":"list","v":[{"item": [...]}]}`) | with stderr recorder: `SubRipFile.from_string(s, **kwargs)` | `{"file": finfo, "stderr_writes": [...]}` or, if it raised, `{"raised": exc, "stderr_writes": [...]}` (note: still under `ok`) |
| `file.stream` | `lines` (list of typed str, or one typed str), `error_handling` (int) | with recorder: `[iinfo(i) for i in SubRipFile.stream(lines, error_handling=eh)]` | `{"items": [...], "stderr_writes": [...]}` or `{"raised": exc, "stderr_writes": [...]}` |
| `file.eol_property` | `init`, `sets` | `f = SubRipFile(eol=init)`; record `f.eol`; for each value `f.eol = v` then record `f.eol` | `{"observed": [typed...], "_eol": typed}` (depends on `os.linesep`) |
| `file.guess_eol_from_string` | `s` | `SubRipFile.from_string(s).eol` | str (depends on `os.linesep`) |
| `file.open` | `data_b64`, `name` (label only), `kwargs` | write the bytes to a temporary file `P`; with recorder: `f = SubRipFile.open(P, **kwargs)`; then `f.save(Q)` to a fresh path `Q` with no arguments | `{"file": finfo (path replaced by the literal "<input path>"), "saved_b64": base64 of Q, "stderr_writes": [...]}`; `save_error` instead of `saved_b64` if saving raised; `{"raised": exc, "stderr_writes": [...]}` if `open` raised |
| `file.open_then_save` | as `file.open` plus `save_kwargs` | same, but `f.save(Q, **save_kwargs)` | same shape |
| `file.save_items` | `items` (list of iinfo or `{"not_item": repr}`), `items_desc`, `save_kwargs` | rebuild the items (`SubRipItem(index, start_ordinal_ms, end_ordinal_ms, text, position)`; the two non-items are the int `5` and the str `'x'`), `SubRipFile(items).save(Q, **save_kwargs)` | base64 of the written bytes (the default eol is `os.linesep`) |
| `file.save_no_path` | — | `SubRipFile.from_string('1\n00:00:01,000 --> 00:00:02,000\nx\n').save()` | (error) |
| `file.slice` | `s`, `kwargs` | `f = SubRipFile.from_string(s); g = f.slice(**kwargs)` | `{"selected_positions": [indexes into f of the objects in g, by identity], "type": "SubRipFile", "attrs": {"_eol", "path", "encoding"}}` |
| `file.at` | `s`, `args`, `kwargs` | `g = f.at(*args, **kwargs)` | `{"selected_positions": [...]}` |
| `file.shift` | `s`, `args`, `kwargs` | `f = SubRipFile.from_string(s); r = f.shift(*args, **kwargs)`; `write_into(io.StringIO())` | `{"return": typed, "write_into": str}` (some cases omit `return`) |
| `file.clean_indexes` | `s`, `shuffle_seed` | `f = SubRipFile.from_string(s)`; reorder `f.data` so that it holds the parsed items in the order given by `expect.ok.shuffled_positions` (0-based parse positions; this is the order CPython's `random.Random(shuffle_seed).shuffle` produced, so no RNG is needed); then `r = f.clean_indexes()`; `write_into` | `{"order_before": [texts after shuffling], "shuffled_positions": [...], "return": typed, "write_into": str}` |
| `file.list_behaviour` | — | `S2 = '1\n00:00:01,000 --> 00:00:02,000\nHello\n\n2\n00:00:03,000 --> 00:00:04,000\nWorld\n'`, `f = from_string(S2)` | keys: `slice_type` (`type(f[0:1]).__name__`), `slice_attrs` (`_eol`, `path`, `encoding` of `f[0:1]`), `slice_shares` (`f[0:1][0] is f[0]`), `add_type` (`f + f`), `radd_type` (`[1] + f`), `mul_len` (`len(f * 2)`), `eq_list` (`f == list(f)`), `bool_empty` (`bool(SubRipFile())`), `text`, `repr_empty` (`repr(SubRipFile())`), `F_items_copied` (`SubRipFile(l).data is l`), `F_str_items` (`SubRipFile('ab').data`), `hash_error` |

### Write calls (addendum 2026-12-25)

| op | args | action | ok result |
|----|------|--------|-----------|
| `file.write_into_calls` | `items` (list; each element is an item record as in `file.save_items`, or `{"not_item": "<repr>", "value": <typed>}` for a non-item element, e.g. the int `5`, `None`, a float or a str), `eol` (typed str, or `none`) | rebuild the elements (items as `SubRipItem(index, start_ordinal_ms, end_ordinal_ms, text, position)`, non-items as the decoded `value`); `f = SubRipFile(elements)` (no eol, so its eol property is `os.linesep`); call `f.write_into(W, eol=eol)` where `W` is an object whose `write(x)` appends `x` to a list | the list of every `write()` argument in call order, each as `{"t": "str", "v": ...}` (a non-str argument would appear as `{"t": "other", "repr": ...}`; none occurs) |

Cases with `eol` `none` or `''` fall back to `os.linesep` (recorded on POSIX:
`'\n'`). The rule these cases pin down is in `05-serialisation.md` §2.

### CLI

| op | args | action | ok result |
|----|------|--------|-----------|
| `cli` | `argv` (list of str), `files_in_b64` (`{name: base64}`) | create an empty temporary directory, write the input files, run the console script `srt` with `argv` in that directory (cwd), with environment `PYTHON_COLORS=0`, `PYTHONDONTWRITEBYTECODE=1`, `FORCE_COLOR` removed, stdin not connected | `{"exit": returncode, "stdout_b64": base64 of stdout bytes, "stderr": <see below>, "files_out_b64": {name: base64} for every file in the directory afterwards (sorted)}` |

`stderr` is either the decoded stderr text (UTF-8, errors replaced) or, when
it contains a Python traceback, the object
`{"before_traceback": "<text before the traceback header>", "traceback_last_line": "<last line, e.g. AttributeError: 'LookupError' object has no attribute 'message'>"}`.
A drop-in is expected to match `before_traceback`, the exit code (1 for an
uncaught exception) and `traceback_last_line`; the intermediate frames are not
recorded (and must not be compared).

The program name in usage lines is `srt` (argparse derives it from
`argv[0]`). The help output contains ANSI underline escapes (`ESC[4m...ESC[0m`)
— see `07-cli.md`. Input files are read by the CLI with chardet detection, so
the results of CLI cases on non-UTF-8 inputs depend on the chardet version
(the 3.9 variants were recorded with chardet 5.2.0).

## 5. Groups and counts

| group | ops | cases |
|-------|-----|-------|
| `time_ctor` | `time.new` | 238 |
| `time_from_string` | `time.from_string` | 472 |
| `time_from_ordinal` | `time.from_ordinal` | 12 |
| `time_coerce` | `time.coerce` | 35 |
| `time_binop` | `time.binop` (+, -, +=, -=) | 408 |
| `time_mul` | `time.binop` (*, *=) | 352 |
| `time_rbinop` | `time.rbinop` | 180 |
| `time_misc` | `time.unary` | 17 |
| `time_cmp` | `time.cmp` | 198 |
| `time_setattr` | `time.setattr` | 50 |
| `time_shift` | `time.shift` | 32 |
| `time_to_time` | `time.to_time` | 5 |
| `time_from_time` | `time.from_time` | 4 |
| `time_parse_int` | `time.parse_int` | 14 |
| `item_from_string` | `item.from_string` | 257 |
| `item_from_lines` | `item.from_lines` | 17 |
| `item_split_timestamps` | `item.split_timestamps` | 24 |
| `item_ctor` | `item.new` | 40 |
| `item_props` | `item.props` | 182 |
| `item_shift` | `item.shift`, `item.shift_shared_time` | 10 |
| `item_cmp` | `item.cmp`, `item.hash`, `item.sorted` | 24 |
| `file_from_string` | `file.from_string` (crafted inputs, kwargs) | 152 |
| `file_realistic` | `file.from_string` (generated well-formed files) | 150 |
| `file_fuzz` | `file.from_string` (generated files with injected defects, all three error modes) | 350 |
| `file_chaos` | `file.from_string` (random character soup) | 120 |
| `file_stream` | `file.stream` | 22 |
| `file_eol` | `file.eol_property`, `file.guess_eol_from_string` | 19 |
| `file_open` | `file.open` (23 byte blobs × 11 kwarg sets) | 253 |
| `file_save` | `file.open_then_save`, `file.save_items`, `file.save_no_path` | 66 |
| `file_slice` | `file.slice` | 89 |
| `file_at` | `file.at` | 49 |
| `file_shift` | `file.shift` | 54 |
| `file_clean_indexes` | `file.clean_indexes` | 25 |
| `file_list` | `file.list_behaviour` | 1 |
| `file_write_into` | `file.write_into_calls` (addendum) | 373 |
| `cli` | `cli` | 103 |
| **total** | | **4,397** |

813 cases expect an exception (`expect.error`); many more record a caught
parse exception inside `ok` (`raised`).

## 6. Version variants present

| Group | Versions with variants | Cause |
|-------|------------------------|-------|
| `time_ctor`, `time_coerce`, `time_shift`, `item_ctor`, `item_shift`, `file_shift`, `file_slice` | 3.9 | CPython 3.9 omits the class qualname in "got an unexpected keyword argument" / "takes from 1 to 5 positional arguments" messages |
| `time_from_ordinal`, `time_misc` | 3.9 | `int()` message says "a number" instead of "a real number" |
| `time_to_time` | 3.9, 3.14 | datetime messages: 3.9 "integer argument expected, got float"; 3.14 appends ", not 25" to the hour range error |
| `file_open` | 3.13, 3.14 | the utf-16 "no BOM" failure became `UnicodeDecodeError` (args codec, bytes, 0, 2, reason) instead of `UnicodeError` |
| `cli` | 3.9, 3.10, 3.11, 3.13, 3.14 | argparse output: quoting in "invalid choice" lists (quoted before 3.12), "optional arguments:" heading on 3.9, metavar layout for `-e` in help on 3.13+, `ZeroDivisionError` message "division by zero" on 3.14, chardet 5.2 detection on 3.9 |

A drop-in that delegates argument parsing to the running interpreter's
`argparse` and lets CPython raise its own TypeErrors reproduces all variants
automatically.

## 7. Validation of this document

A replayer written in the lab from this document alone (no access to the
generator) reproduced 4,024 / 4,024 expectations (the original set; after
the addendum, 4,397 / 4,397 on 3.9 and 3.12) against pysrt 1.1.2 on
CPython 3.9, 3.12, 3.13 and 3.14, CLI cases included.

## 8. Replay checklist

1. Group-level pass rates are a better progress signal than the total.
2. Install the stderr recorder for file parsing ops; restore it afterwards.
3. Use a fresh temporary directory per `file.open*` and `cli` case.
4. Compare floats by `repr`.
5. On Windows, cases whose result depends on `os.linesep` (`file.eol_property`,
   `file.guess_eol_from_string` with no detectable EOL, `file.save_items`,
   `finfo.eol` with `_eol` null) will differ; skip or adapt them.
