# pysrt's own test suite

The spec authors listed, hashed and **ran** these tests but did not read their
contents (clean-room rule). The implementation team may run them against the
drop-in in the same way. They are GPL-3.0 licensed: do not copy them into the
cuemark repository; fetch them at test time (commands below) into a directory
outside the source tree or into an ignored cache.

## 1. Location and provenance

* Repository: https://github.com/byroot/pysrt (licence GPL-3.0, default
  branch `master`).
* Release tag `v1.1.2` → commit `31024a22c642baa7c636602004c279c1aca27ca8`
  ("Release 1.1.2", 2020-01-20T15:06:56Z). This is the code that matches the
  PyPI 1.1.2 release.
* Latest `master` at the time of writing: commit
  `93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f` (2022-01-15). Its only test
  change relevant here replaces the deprecated alias `assertEquals` with
  `assertEqual` (upstream PR #90, for Python 3.11+/3.12 compatibility). The
  library code on master is not what PyPI ships, but no behaviour difference
  is exercised by the tests.
* The PyPI sdist `pysrt-1.1.2.tar.gz` also contains `tests/` (plus stale
  `.pyc` files); its `.py` and fixture files are byte-identical to the tag's
  (sha256 below).
* Archives used in the lab:
  * `https://github.com/byroot/pysrt/archive/refs/tags/v1.1.2.tar.gz` —
    sha256 `a744657ba3f236dd69ae61267f48ac06deca46e762f0ab2dee4182a6c5fd058e`
  * `https://github.com/byroot/pysrt/archive/93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f.tar.gz` —
    sha256 `56441c357b09e2a4ae35e4089bf193bcfdf31ce1d5f745f4b055f77d3713cbfd`
    (GitHub regenerates archives; the hashes may change, the commit ids do
    not).

## 2. Files

| File | sha256 (tag v1.1.2) | sha256 (master 93f52f6) |
|------|--------------------|-------------------------|
| `tests/__init__.py` (empty) | `e3b0c442...b855` | same |
| `tests/test_srtfile.py` | `de28c19e1706ddfffdf9de4f827f859317969fa05abfa595be2f2b93e843a53b` | `63b09fa764e700110e85e5c5f83672bc30f52f8e1915deb81560533ca3c4e16d` |
| `tests/test_srtitem.py` | `7668f60ae22faa8d9d79cb1a63a335491ff81d1cbae98d0c5019d63e79885cc2` | `4bc48c12cdcb0696b2c93dc4bd19cd04fc1171e954e670ff4b93f345d3779fd0` |
| `tests/test_srttime.py` | `a0213aca9db1a2026d56e3d3ffa848b83569a0338f12e2f961b73104067735c6` | same |

Fixtures in `tests/static/` (identical on the tag, on master and in the
sdist):

| Fixture | Bytes | sha256 |
|---------|-------|--------|
| `bom-utf-16-be.srt` | 1714 | `eb0b76b661de51e3c8f387f67b9829b7c4642467dcbaabc56443ba93d300a181` |
| `bom-utf-16-le.srt` | 1714 | `b2b06ff95e9ceaca9ed099b3cf63785c0750235d5de58f64c7d1ef105750977e` |
| `bom-utf-32-be.srt` | 3428 | `ee23d4cd850068ccfd96274882f5634061794cf2d2419b45f0240a843b030bce` |
| `bom-utf-32-le.srt` | 3428 | `83c27db381b6a4d7556f772f8d888ee97aa8207ca086914db6c01f4c452feb37` |
| `bom-utf-8.srt` | 859 | `4a5850a424c075e25e86fbee489561d5869efdb42297ed08ae074238f312e818` |
| `capability_tester.srt` | 5605 | `1f3b306a522433cffe504e176fb9a955020bcd3e342dc8aec75ff96fe17c5732` |
| `cStringIO.py` | 19 | `46024e77b9c7338e6647940bc7eb58e670126c5ecada929bd5c5487b05e13b8a` |
| `empty.srt` | 680 | `d0ac71e4aad3ce060b2e736084067dccd82a32f0e76358383c04b31e4d2ce164` |
| `invalid.srt` | 50 | `d16be777fc0bdfb94301eb2f32c45a670375387b7537dd47d0501b124ff51fb9` |
| `no-indexes.srt` | 844 | `0de01282ae7455fe0dd096947062a7c96f37572cbc8bf3af7172baf9b4c3f3dc` |
| `utf-8.srt` | 92640 | `1550faa884e8f1204efe679c8b5a1a6fe2f60eec278cb4f22e3ec44f4ccde896` |
| `windows-1252.srt` | 97640 | `cbbb77ccf62a4e95bb4991af647b9a7eecf59e030478b02c6cec25570910e886` |

(Fixture contents were not opened by the spec authors either; the names
suggest BOM variants, a file without indexes, a file with blank lines, an
invalid file and a CP1252 file.)

Declared test tooling upstream: `test-requirements.txt` lists `chardet`,
`nose`, `coverage`; `tox.ini` targets py27/py34/py35 with `nosetests`;
`.travis.yml` tests 2.7/3.4/3.5. The tests are plain `unittest.TestCase`
classes and run under pytest or `python -m unittest` without nose.

## 3. Collected tests (75)

`tests/test_srtfile.py` (26): `TestOpen::{test_error_handling, test_utf8,
test_windows1252}`, `TestFromString::{test_utf8, test_windows1252}`,
`TestSerialization::{test_compare_from_string_and_from_path,
test_eol_conversion, test_save}`, `TestSlice::{test_at, test_slice}`,
`TestShifting::test_shift`, `TestText::{test_multiple_item,
test_single_item}`, `TestDuckTyping::test_act_as_list`,
`TestEOLProperty::{test_default_value, test_set_eol}`,
`TestCleanIndexes::test_clean_indexes`, `TestBOM::{test_utf16be, test_utf16le,
test_utf32be, test_utf32le, test_utf8}`, `TestIntegration::{test_blank_lines,
test_empty_file, test_length, test_missing_indexes}`.

`tests/test_srtitem.py` (28): `TestAttributes::{test_has_content,
test_has_end, test_has_id, test_has_start}`, `TestDuration::test_duration`,
`TestCPS::{test_characters_per_second, test_tags, test_text_change,
test_zero_duration}`, `TestTagRemoval::{test_all_tags, test_bold_tag,
test_color_tag, test_italics_tag, test_underline_tag}`,
`TestShifting::{test_shift_by_ratio, test_shift_down, test_shift_up}`,
`TestOperators::test_cmp`, `TestSerialAndParsing::{test_coordinates,
test_dots, test_from_string, test_idempotence, test_junk_after_timestamp,
test_no_index, test_paring_error, test_serialization, test_string_index,
test_vtt_positioning}`.

`tests/test_srttime.py` (21): `TestSimpleTime::{test_default_value,
test_descriptor_from_class, test_hours, test_micro_seconds, test_minutes,
test_seconds, test_shifting}`, `TestTimeParsing::{test_invalid_time_string,
test_negative_serialization, test_parsing, test_serialization}`,
`TestCoercing::{test_from_dict, test_from_ordinal, test_from_time,
test_from_tuple}`, `TestOperators::{test_add, test_iadd, test_imul, test_isub,
test_mul, test_sub}`.

## 4. Names the tests use

Determined by attribute tracing on the `pysrt` module objects while the suite
ran:

| Name | |
|------|-|
| `pysrt.open` | heavily used |
| `pysrt.from_string`, `pysrt.stream` | |
| `pysrt.SubRipFile`, `pysrt.SubRipItem`, `pysrt.SubRipTime` | |
| `pysrt.Error`, `pysrt.InvalidItem`, `pysrt.InvalidTimeString` | |
| `pysrt.compat.str`, `pysrt.compat.basestring`, `pysrt.compat.open` | the drop-in must provide `pysrt.compat` with these |

The tests locate fixtures relative to their own file, so they can be run from
the checkout root or from inside `tests/`. They import `pysrt` from
`sys.path`: make sure the directory you run them from does not contain an
upstream `pysrt/` package that would shadow the drop-in (extract only
`tests/`).

## 5. How to fetch and run

```sh
# fetch only the tests (no library source) at the release tag
mkdir -p /tmp/pysrt-tests && cd /tmp/pysrt-tests
curl -sSL https://github.com/byroot/pysrt/archive/refs/tags/v1.1.2.tar.gz -o v1.1.2.tar.gz
tar xzf v1.1.2.tar.gz pysrt-1.1.2/tests
cd pysrt-1.1.2

# run against whatever `import pysrt` resolves to in the active environment
PYTHONDONTWRITEBYTECODE=1 python -m pytest --tb=no -rfE --assert=plain -q \
    -p no:cacheprovider -p no:warnings tests
# or, without pytest
python -m unittest discover -s tests -t .
```

For the master commit replace the URL with
`https://github.com/byroot/pysrt/archive/93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f.tar.gz`
and the directory with `pysrt-93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f`.
Running with `--tb=no`/`--tb=line` and `--assert=plain` keeps test source out
of the output (needed only for clean-room hygiene on the spec side; the
implementers may of course run normally).

`chardet` is not needed by the tests themselves.

## 6. Results against pysrt 1.1.2 (lab, 2026-12-25)

| Python | tests @ v1.1.2 | tests @ master 93f52f6 |
|--------|----------------|------------------------|
| 3.9.25 | 75 passed | 75 passed |
| 3.10.22 | 75 passed | 75 passed |
| 3.11.18 | 75 passed | 75 passed |
| 3.12.16 | 68 passed, 7 failed | 75 passed |
| 3.13.18 | 68 passed, 7 failed | 75 passed |
| 3.14.11 | 68 passed, 7 failed | 75 passed |

The 7 failures on 3.12+ are all
`AttributeError: '<TestCase>' object has no attribute 'assertEquals'. Did you
mean: 'assertEqual'?` — the alias was removed from `unittest` in Python 3.12;
they are test-suite defects, not library behaviour:
`test_srtfile.py::TestSlice::test_at`, `TestText::test_multiple_item`,
`TestText::test_single_item`, `TestIntegration::test_missing_indexes`,
`test_srtitem.py::TestSerialAndParsing::test_junk_after_timestamp`,
`::test_no_index`, `::test_string_index`.

**Target for cuemark:** 75/75 with the master tests on every supported
Python; on 3.9–3.11 also 75/75 with the tag's tests. Use the master tests on
3.12+.

On 3.14 pysrt itself emits `DeprecationWarning('codecs.open() is deprecated.
Use open() instead.')` once per `SubRipFile.open` call and once per `save`
call (confirmed with `warnings.catch_warnings`; none on 3.12); the suite still
passes. Whether the drop-in reproduces this warning is a product decision; no
test depends on it. A drop-in should
not need `codecs.open` but must reproduce its observable behaviour
(`04-parsing.md` §6, `05-serialisation.md` §3).
