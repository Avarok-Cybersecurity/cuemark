"""The benchmark corpus: a seeded synthetic SubRip file, as described in
docs/spec/performance-claims.md section 2. `build(5000)` must hash to CORPUS_5000_SHA256."""

import hashlib
import random

WORDS = (
    "the of and to in is you that it he was for on are as with his they at be this have from or one "
    "had by word but not what all were we when your can said there use an each which she do how their "
    "if will up other about out many then them these so some her would make like him into time has "
    "look two more write go see number no way could people my than first water been call who oil its "
    "now find long down day did get come made may part"
).split()
CORPUS_5000_SHA256 = "4685a4f6b962b74c74930b7aae9092bc1f1f7ee02572478ed97756cbc0293d43"


def _stamp(ms: int) -> str:
    return "%02d:%02d:%02d,%03d" % (ms // 3_600_000, ms // 60_000 % 60, ms // 1000 % 60, ms % 1000)


def _line(r: random.Random) -> str:
    line = ""
    while len(line) < 38:
        word = r.choice(WORDS)
        line = word if line == "" else line + " " + word
    return line[:42]


def build(cues: int) -> str:
    """Returns the corpus text: `cues` cues, LF line ends, one blank line between cues."""
    r = random.Random(42)
    parts = []
    for i in range(cues):
        start = i * 3000 + 500
        end = start + 2000 + r.randint(0, 800)
        parts.append("%d\n%s --> %s\n%s\n%s\n" % (i + 1, _stamp(start), _stamp(end), _line(r), _line(r)))
    return "\n".join(parts)


def checked(cues: int) -> str:
    text = build(cues)
    if cues == 5000:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if digest != CORPUS_5000_SHA256:
            raise SystemExit(f"corpus hash {digest} does not match {CORPUS_5000_SHA256}")
    return text
