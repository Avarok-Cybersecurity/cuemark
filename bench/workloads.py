"""The benchmark workloads. Each takes the module under test (`cuemark` or `pysrt`, which share
one interface) and returns (prepare, run, digest): `prepare()` builds the inputs outside the timed
region, `run(inputs)` is the timed operation, and `digest(inputs, result)` turns its effect into a
value both libraries must agree on (bench/run.py checks it before timing anything)."""

import hashlib
import io
import os
import tempfile
from typing import Any, Callable, Dict, Tuple

import corpus

CUES = 5_000
LARGE = 50_000
RATIO = 25 / 23.976

Prepared = Callable[[], Any]
Timed = Callable[[Any], Any]
Digest = Callable[[Any, Any], str]
Workload = Callable[[Any], Tuple[Prepared, Timed, Digest]]

_TEXT: Dict[int, str] = {}
_DIR = tempfile.mkdtemp(prefix="cuemark-bench-")


def text(cues: int) -> str:
    if cues not in _TEXT:
        _TEXT[cues] = corpus.checked(cues)
    return _TEXT[cues]


def srt_path(cues: int) -> str:
    path = os.path.join(_DIR, f"corpus-{cues}.srt")
    if not os.path.exists(path):
        with open(path, "wb") as sink:
            sink.write(text(cues).encode("utf-8"))
    return path


def serialised(f: Any) -> str:
    out = io.StringIO()
    f.write_into(out)
    return hashlib.sha256(out.getvalue().encode("utf-8")).hexdigest()


def file_digest(_inputs: Any, f: Any) -> str:
    return f"{len(f)} {f.eol!r} {f.encoding!r} {serialised(f)}"


def opened(cues: int) -> Workload:
    def workload(S: Any) -> Tuple[Prepared, Timed, Digest]:
        return (lambda: srt_path(cues)), (lambda path: S.open(path)), file_digest
    return workload


def from_string(S: Any) -> Tuple[Prepared, Timed, Digest]:
    return (lambda: text(CUES)), (lambda s: S.from_string(s)), file_digest


def save(S: Any) -> Tuple[Prepared, Timed, Digest]:
    target = os.path.join(_DIR, f"saved-{S.__name__}.srt")

    def run(f: Any) -> str:
        f.save(target)
        return target

    def digest(_f: Any, path: str) -> str:
        with open(path, "rb") as source:
            return hashlib.sha256(source.read()).hexdigest()
    return (lambda: S.from_string(text(CUES))), run, digest


def write_into(S: Any) -> Tuple[Prepared, Timed, Digest]:
    def run(f: Any) -> io.StringIO:
        out = io.StringIO()
        f.write_into(out)
        return out
    digest: Digest = lambda _f, out: hashlib.sha256(out.getvalue().encode("utf-8")).hexdigest()
    return (lambda: S.from_string(text(CUES))), run, digest


def shifted(**kwargs: Any) -> Workload:
    def workload(S: Any) -> Tuple[Prepared, Timed, Digest]:
        return (lambda: S.from_string(text(CUES))), (lambda f: f.shift(**kwargs)), (lambda f, _r: serialised(f))
    return workload


def sliced(S: Any) -> Tuple[Prepared, Timed, Digest]:
    run = lambda f: f.slice(starts_after={"minutes": 30}, ends_before={"hours": 3})
    return (lambda: S.from_string(text(CUES))), run, (lambda _f, g: repr([i.index for i in g]))


def iterate(S: Any) -> Tuple[Prepared, Timed, Digest]:
    def run(f: Any) -> int:
        n = 0
        for item in f:
            n += len(item.text) + item.start.ordinal + item.end.ordinal
        return n
    return (lambda: S.from_string(text(CUES))), run, (lambda _f, n: str(n))


def clean_indexes(S: Any) -> Tuple[Prepared, Timed, Digest]:
    return (lambda: S.from_string(text(CUES))), (lambda f: f.clean_indexes()), (lambda f, _r: serialised(f))


WORKLOADS: Dict[str, Workload] = {
    "open": opened(CUES),
    "open-50k": opened(LARGE),
    "from-string": from_string,
    "save": save,
    "write-into": write_into,
    "shift": shifted(seconds=1),
    "rate": shifted(ratio=RATIO),
    "slice": sliced,
    "clean-indexes": clean_indexes,
    "iterate": iterate,
}
NAMES = tuple(WORKLOADS)
