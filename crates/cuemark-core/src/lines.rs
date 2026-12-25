//! Python's `str.splitlines(keepends=True)` over UTF-8 text.
//!
//! Boundaries: `\n`, `\r\n`, `\r`, `\x0b`, `\x0c`, `\x1c`, `\x1d`, `\x1e`, `\x85`, `\u2028`,
//! `\u2029`. An empty string has no lines, and a final terminator does not start an empty line.

/// One line of a text, with and without its terminator.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Line<'a> {
    /// Byte offset of the line in the text that was split.
    pub start: usize,
    /// The line without its terminator.
    pub content: &'a str,
    /// The line with its terminator (equal to `content` for an unterminated last line).
    pub full: &'a str,
}

impl<'a> Line<'a> {
    /// Byte offset just past the terminator.
    pub fn end(&self) -> usize {
        self.start + self.full.len()
    }

    /// Byte offset just past the content (where the terminator starts).
    pub fn content_end(&self) -> usize {
        self.start + self.content.len()
    }

    /// The terminator alone (empty for an unterminated last line).
    pub fn terminator(&self) -> &'a str {
        &self.full[self.content.len()..]
    }
}

/// Iterator over the lines of a text; see [`lines`].
#[derive(Clone, Debug)]
pub struct Lines<'a> {
    src: &'a str,
    pos: usize,
}

/// Splits `src` like Python's `src.splitlines(True)`.
pub fn lines(src: &str) -> Lines<'_> {
    Lines { src, pos: 0 }
}

/// Bytes that start a boundary or may start one (`0xC2` for U+0085, `0xE2` for U+2028/9).
const fn candidates() -> [bool; 256] {
    let mut t = [false; 256];
    let list = [0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0xc2, 0xe2];
    let mut i = 0;
    while i < list.len() {
        t[list[i]] = true;
        i += 1;
    }
    t
}

static CANDIDATE: [bool; 256] = candidates();

/// Length of the terminator starting at `i`, or 0 if none starts there.
fn terminator_len(b: &[u8], i: usize) -> usize {
    let at = |k: usize| b.get(i + k).copied();
    match b[i] {
        0x0d if at(1) == Some(0x0a) => 2,
        0xc2 if at(1) == Some(0x85) => 2,
        0xe2 if at(1) == Some(0x80) && matches!(at(2), Some(0xa8) | Some(0xa9)) => 3,
        0xc2 | 0xe2 => 0,
        _ => 1,
    }
}

impl<'a> Iterator for Lines<'a> {
    type Item = Line<'a>;

    fn next(&mut self) -> Option<Line<'a>> {
        let b = self.src.as_bytes();
        let start = self.pos;
        if start >= b.len() {
            return None;
        }
        let mut i = start;
        while i < b.len() {
            if CANDIDATE[b[i] as usize] {
                let n = terminator_len(b, i);
                if n > 0 {
                    self.pos = i + n;
                    return Some(Line {
                        start,
                        content: &self.src[start..i],
                        full: &self.src[start..i + n],
                    });
                }
            }
            i += 1;
        }
        self.pos = b.len();
        let rest = &self.src[start..];
        Some(Line {
            start,
            content: rest,
            full: rest,
        })
    }
}

impl core::iter::FusedIterator for Lines<'_> {}
