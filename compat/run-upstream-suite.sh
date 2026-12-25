#!/usr/bin/env bash
# Run pysrt's own test suite (GPL-3.0) against cuemark.
#
# Only the tests/ directory of the pinned master commit is downloaded, into a scratch directory,
# run there through the test-only `pysrt` shim in compat/shim (which maps pysrt and its modules to
# cuemark's), and deleted. The suite is never committed to this repository and nobody working on
# cuemark reads it: only pass/fail and assertion messages are looked at (--tb=line). pysrt's
# library source is never extracted.
#
# Usage: compat/run-upstream-suite.sh [PYTEST ARGS]   (uses `python` on PATH)
#        PYTHON=/path/to/python compat/run-upstream-suite.sh
# The interpreter needs pytest and cuemark (installed, or PYTHONPATH=python), and not pysrt.
# Expected: 75 passed, on every CPython 3.9-3.14.
set -euo pipefail

PY="${PYTHON:-python}"
PY="$("$PY" -c 'import sys; print(sys.executable)')"
COMMIT="93f52f6d4f70f4e18dc71deeaae0ec1e9100a50f"
ARCHIVE="https://github.com/byroot/pysrt/archive/${COMMIT}.tar.gz"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if "$PY" -c 'import importlib.metadata as m, sys; m.distribution("pysrt"); sys.exit(0)' 2>/dev/null; then
  echo "the real pysrt is installed for $PY; use an environment without it" >&2
  exit 1
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

curl -fsSL "$ARCHIVE" -o "$work/upstream.tar.gz"
gzip -dc "$work/upstream.tar.gz" > "$work/upstream.tar"
actual="$(git get-tar-commit-id < "$work/upstream.tar")"
if [ "$actual" != "$COMMIT" ]; then
  echo "archive is commit $actual, expected $COMMIT" >&2
  exit 1
fi
mkdir "$work/upstream"
tar -xf "$work/upstream.tar" -C "$work/upstream" --strip-components=1 "pysrt-${COMMIT}/tests"
rm "$work/upstream.tar.gz" "$work/upstream.tar"
if [ -e "$work/upstream/pysrt" ]; then
  echo "the extraction contains a pysrt package; refusing to run" >&2
  exit 1
fi

export PYTHONPATH="$here/shim${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
resolved="$(cd "$work/upstream" && "$PY" -c 'import pysrt, pysrt.srttime, cuemark; print(pysrt is cuemark and pysrt.srttime is cuemark.srttime)')"
if [ "$resolved" != "True" ]; then
  echo "pysrt does not resolve to the cuemark shim" >&2
  exit 1
fi

cd "$work/upstream"
"$PY" -m pytest -ra --tb=line -p no:cacheprovider tests "$@"
