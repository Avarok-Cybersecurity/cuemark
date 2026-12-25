# cuemark design

cuemark reads, edits and writes SubRip (.srt) subtitle files with the interface and the
behaviour of the Python package pysrt 1.1.2, with the parsing and writing done in Rust. These
notes describe how it is built and how its claims are proven. The chapters:

| Chapter | What it covers |
|---|---|
| [01 Interface](design/01-interface.md) | the exact interface matched, where it is specified, what differs |
| [02 Architecture](design/02-architecture.md) | the Python objects, the Rust core, the binding, and when each fast path applies |
| [03 Speed](design/03-speed.md) | why it is faster: the mechanism and where the time went before |
| [04 Proof](design/04-proof.md) | the upstream suite, recorded behaviours, differential and property tests, fuzzing, negative controls |
| [05 Benchmarks](design/05-bench.md) | workloads, method, machine and the raw data |

The behaviour being matched is written down in [`docs/spec/`](spec/), a black-box specification
produced before any implementation existed (see [NOTICE](../NOTICE)). Item-by-item compatibility
is in [COMPAT.md](COMPAT.md).

## Rules the code follows

- The core (`crates/cuemark-core`) performs no I/O, holds no mutable global state and has no
  implicit defaults; files are opened, decoded and written by the Python layer.
- `#![forbid(unsafe_code)]` in both crates; every tracked source file is at most 250 lines
  (`scripts/guards.sh`, run in CI).
- One source for each fact: the benchmark charts and tables are generated from the committed
  JSON Lines, and every number on the site is computed from the same files.
- Every check was shown to fail once against deliberately broken code before it was trusted.
