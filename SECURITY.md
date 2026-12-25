# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| default branch (`main`) | yes |
| latest 0.x minor | yes |
| anything else | no |

Security fixes ship in a patch release of the latest minor version.

## Reporting a vulnerability

Please report privately, not in a public issue: open a private security advisory at
<https://github.com/Avarok-Cybersecurity/cuemark/security/advisories/new>.

Include the cuemark version or commit, the Rust version, and a minimal program that shows
the problem. Expect an acknowledgement within a few days. Fixes are developed privately and
disclosed with the patched release, crediting the reporter unless you prefer otherwise.

## Threat model

cuemark parses SubRip (.srt) text and bytes supplied by the caller, edits the cues in memory and
writes them back. Its Rust core performs no I/O and forbids `unsafe` code; files are read and
written by the thin Python layer, and the Python extension is a thin PyO3 layer.

**In scope:**

- memory unsafety of any kind, including in a dependency we rely on;
- a crash, abort or Python exception other than those pysrt 1.1.2 raises for the same
  input (docs/spec/);
- unbounded memory growth, a hang, or super-linear time in the input size while parsing,
  shifting, slicing or saving;
- the `srt` command writing anywhere other than the output it was given.

**Out of scope:**

- Exceptions raised by, or side effects of, objects the caller passes in (custom streams,
  subclasses overriding comparison or arithmetic).
- Behaviour that matches pysrt 1.1.2 and is documented in `docs/COMPAT.md`.
