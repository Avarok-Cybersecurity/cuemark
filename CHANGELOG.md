# Changelog

All notable changes to cuemark are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-25

### Added

- The pysrt 1.1.2 interface: `SubRipTime`, `SubRipItem` and `SubRipFile` with every method,
  property, constant and operator; `open`, `from_string` and `stream` with the three error
  policies, BOM detection and end-of-line detection; `write_into` and `save`; `shift`, `slice`,
  `at` and `clean_indexes`; the modules `srttime`, `srtitem`, `srtfile`, `srtexc`,
  `comparablemixin`, `compat`, `version` and `commands`.
- The `srt` command line (`shift`, `rate`, `split`, `break`), installed as `cuemark` with the
  optional `cli` extra.
- A no_std Rust core that splits lines and blocks, parses cues and timestamps and renders them,
  and a PyO3 binding that builds the Python objects directly; exact pure-Python fallbacks for
  every input the fast paths do not cover.
- Proof: pysrt's own test suite (75 tests) run in CI, 4,397 recorded behaviours, differential
  tests against pysrt, property tests and a fuzz target.
- Benchmarks against pysrt 1.1.2 on GitHub-hosted runners.

[Unreleased]: https://github.com/Avarok-Cybersecurity/cuemark/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Avarok-Cybersecurity/cuemark/releases/tag/v0.1.0
