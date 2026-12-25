# Sources and clean-room protocol

Spec written 2026-12-25 by the spec team ("dirty side") for the cuemark
clean-room reimplementation of pysrt 1.1.2. All experiments ran in a separate
lab directory outside this repository; nothing from the lab was copied here
except the files of `docs/spec/` (prose written by the spec team, the
generated `golden.jsonl`, the generated `04-parsing-examples.md` and the
captured CLI outputs in `cli-captures.json`, all of which are observed
behaviour, not code).

## 1. Sources

| # | Source | URL / identifier | Version / date | Integrity |
|---|--------|------------------|----------------|-----------|
| 1 | PyPI JSON metadata | https://pypi.org/pypi/pysrt/1.1.2/json | fetched 2026-12-25 | sha256 of the saved JSON `f482af69ea1f7bcf06f0a1dfdb01147aa3d9d63006c39f8de6826157907785d1` |
| 2 | PyPI sdist | https://files.pythonhosted.org/packages/31/1a/0d858da1c6622dcf16011235a2639b0a01a49cecf812f8ab03308ab4de37/pysrt-1.1.2.tar.gz | 1.1.2, uploaded 2020-01-20T15:22:28Z, 104,371 bytes | sha256 `b4f844ba33e4e7743e9db746492f3a193dc0bc112b153914698e7c1cdeb9b0b9` (matches PyPI's digest) |
| 3 | sdist file listing, `PKG-INFO`, `README.rst`, `pysrt.egg-info/{entry_points.txt, requires.txt, top_level.txt}` | inside #2 | — | read |
| 4 | GitHub repository metadata | https://github.com/byroot/pysrt (`gh api repos/byroot/pysrt`) | licence GPL-3.0, default branch master, last push 2023-05-09, description "Python parser for SubRip (srt) files", no GitHub releases | — |
| 5 | Git tag `v1.1.2` | commit `31024a22c642baa7c636602004c279c1aca27ca8`, message "Release 1.1.2", 2020-01-20T15:06:56Z | — | — |
| 6 | Commit list v1.1.1..v1.1.2 and master head (messages only) | `gh api repos/byroot/pysrt/compare/...`, `/commits` | master head `93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f` (2022-01-15) | — |
| 7 | Repository tree at v1.1.2 (file **names** only) | `gh api repos/byroot/pysrt/git/trees/v1.1.2?recursive=1` | — | — |
| 8 | `LICENCE.txt` at v1.1.2 | https://raw.githubusercontent.com/byroot/pysrt/v1.1.2/LICENCE.txt | GNU GPL v3 text | sha256 `316ffc3b65b765da1598c52b5e3bddff931284eff221a8837de41fcffa9a6d27` (the sdist contains no licence file) |
| 9 | `test-requirements.txt`, `tox.ini`, `.travis.yml` at v1.1.2 (tooling configuration, not implementation) | raw.githubusercontent.com, same tag | — | sha256 `4df0671cc56d335ab05b7326fa051a75b9d6380f8a83a4565d488fabb4d84065`, `650ce2e67ffd29e3b445586b9c28efc3085feb0df38dccd5e94cc9a5a401b6ee`, `e63db2204866b02bacb3b3606fad8039f9ab03dd1efdd6cc2700fb127f5bcb1a` |
| 10 | Test-suite archives (only `tests/` extracted; test files run, listed and hashed, never opened) | https://github.com/byroot/pysrt/archive/refs/tags/v1.1.2.tar.gz ; https://github.com/byroot/pysrt/archive/93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f.tar.gz | 2026-12-25 | sha256 `a744657ba3f236dd69ae61267f48ac06deca46e762f0ab2dee4182a6c5fd058e` ; `56441c357b09e2a4ae35e4089bf193bcfdf31ce1d5f745f4b055f77d3713cbfd` |
| 11 | GitHub issue and PR titles (106), and the body of issue #79 "Faster loading" | `gh api repos/byroot/pysrt/issues?state=all` | fetched 2026-12-25 | — |
| 12 | Installed package pysrt 1.1.2 from PyPI (built from #2 by the installer) | `uv pip install pysrt==1.1.2` in venvs for CPython 3.9.25, 3.10.22, 3.11.18, 3.12.16 (primary), 3.13.18, 3.14.11 | — | — |
| 13 | Interactive introspection of #12: `dir()`, `help()` / `__doc__`, `inspect.signature`, `vars()`, `type()`/`__mro__`, `pkgutil.iter_modules`, class attribute values | lab | — | — |
| 14 | Black-box behaviour of #12 (probes, the golden generator, the CLI) | lab | — | — |
| 15 | chardet (dependency, used by the CLI) | PyPI | 7.8.0 on 3.10–3.14, 5.2.0 on 3.9 | — |
| 16 | Python standard library documentation (codecs, `str.splitlines`, `str.strip`, `re`, `argparse`, `collections.UserList`, `datetime`, `round`) | https://docs.python.org/3/ | 3.12 docs | — |
| 17 | Neutral knowledge of the SubRip format (index line, `HH:MM:SS,mmm --> HH:MM:SS,mmm` line, text lines, blank separator) | general | — | — |

## 2. Read / not read

### Read

* PyPI metadata (#1), the sdist listing and the metadata files of #3, the
  README (paraphrased only where needed; nothing copied beyond API names).
* GitHub metadata, tag/commit identifiers and messages, the tree's file names,
  the licence text, the three tooling configuration files, issue/PR titles,
  one issue body (#4–#9, #11).
* `help()`, docstrings, `dir()`, `inspect.signature()` and attribute values of
  the installed package (#13). Docstrings are paraphrased in the spec;
  parameter names, defaults, constant values, exception types and exact error
  messages are recorded verbatim because they are interface.
* argparse help/usage texts printed by `srt` (they are the program's
  user-facing interface and are reproduced exactly in `07-cli.md` and
  `cli-captures.json`, as the task requires).
* Black-box results of every probe (#14).

### Not read

* No implementation source of pysrt: none of `pysrt/*.py`, `setup.py`,
  `setup.cfg`, `MANIFEST.in`, `SOURCES.txt` contents in the sdist, the wheel,
  site-packages or GitHub; `examples/mvyskoc_merge.py` was not opened.
* No `inspect.getsource`, `__code__`, `co_*`, `dis`, bytecode or `.pyc`
  inspection; no `python -m pydoc` on source; the `.pyc` files shipped in the
  sdist's `tests/` were not opened.
* The contents of pysrt's test files and fixtures were not opened. They were
  listed, hashed programmatically (sha256 computed by a script without
  displaying content) and executed with `pytest --tb=no -rfE --assert=plain -q
  -p no:cacheprovider -p no:warnings` (and `python -m unittest` with output
  limited to the summary); test **names** come from `pytest --collect-only -q`,
  and the names the tests use from `pysrt` were obtained by tracing attribute
  access on the module objects at run time (a lab plugin that only recorded
  attribute names).
* Every probe wrapped calls in `try/except` and printed only
  `type(e).__name__`, `str(e)` and `e.args`; CLI captures store at most the
  last line of any traceback.

## 3. Protocol incidents (disclosed)

### Incident 1: traceback source lines from `pysrt/commands.py`

During the first CLI capture, `srt -e bogus shift 1s x.srt` crashed and the
raw stderr (a full Python traceback) was displayed to the spec author before
the capture code was changed to redact tracebacks. The traceback showed five
source lines of `pysrt/commands.py` (site-packages), at lines 37, 135, 155, 157
and 222. In substance they showed: the top-level `main` calling the shifter's
`run` with the command-line arguments; `run` storing the result of parsing the
arguments; the custom parser's `parse_args` delegating to its superclass; the
encoding check calling `codecs.lookup` on the encoding name; and, in the error
path, an `argparse.ArgumentTypeError` being raised from an attribute of the
caught exception that does not exist. The final line was `AttributeError:
'LookupError' object has no attribute 'message'`.

Handling: the lab capture files were immediately redacted to the last
traceback line and all later captures redact automatically. Nothing from those
lines was used beyond what black-box probing confirms independently: the exit
code 1 and the final `AttributeError` line of `srt -e bogus ...`, and calling
`SubRipShifter().parse_encoding('bogus')` directly raises the same
`AttributeError` while `parse_encoding('latin1')` returns `'latin1'`. These
observations, not the leaked lines, are what `07-cli.md` §1.3 describes. No
code was copied.

### Incident 2: warning-summary headers during the first upstream test run

The first run of the upstream tests used pytest's default warnings summary,
which printed warning header lines (file:line and message only, no source
text): `pysrt/srtfile.py:228` and `:293` with `DeprecationWarning:
codecs.open() is deprecated` (on 3.14), and line numbers in the test files for
`assertEquals` and `codecs.open` deprecation warnings. The full output file of
that run was deleted unviewed and the run repeated with `-p no:warnings`.

Handling: the only fact used is that pysrt calls a deprecated `codecs.open`
from `open()` and `save()` on 3.14, which was independently confirmed
black-box with `warnings.catch_warnings` (two `DeprecationWarning('codecs.open()
is deprecated. Use open() instead.')` for one `open` + one `save`; none on
3.12). The line numbers carry no behavioural information and were not used.

No other source text was displayed at any time.

## 4. Lab artefacts that informed the spec (not in the repository)

Probe scripts, the golden generator and merger, the independent replayer used
to validate `golden-format.md` (4,024/4,024 on 3.9, 3.12, 3.13, 3.14), the
benchmark script, raw CLI captures and upstream test logs all remain in the
lab directory. They are not needed to use this specification.

## 5. Addendum 2026-12-25

At the implementation team's request (relayed by another agent in this
session), the `write_into` rule was re-examined black-box. They pointed out
that 173 golden cases (empty text, or text ending in a newline) show no
separate EOL written after an item, contradicting the first version of
`05-serialisation.md` §2. The first version was indeed wrong: the
per-element extra EOL is written only when the replaced string does not
already end with two EOLs.

Method: a recording writer that logs every `write()` argument, over 238
combinations of texts, non-item elements (str, int) and EOL strings
(including `'X'`, `'XY'`, `'\n\n'`), first/middle/last positions; no
source was read, probes printed only results and `type/str/args` of
exceptions. Same clean-room rules as before; no new protocol incident.

Changed: `05-serialisation.md` §2 (algorithm, examples, consequences),
`07-cli.md` §4.4 (the `break` note now refers to the same rule),
`golden.jsonl` (+373 cases, group `file_write_into`, op
`file.write_into_calls`; total 4,397, recorded identically on CPython 3.9–3.14),
`golden-format.md` (op description, counts).

