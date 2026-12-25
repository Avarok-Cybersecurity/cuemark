//! One block of text to one cue: `SubRipItem.from_string` / `from_lines` / `split_timestamps`.
//!
//! All ranges are byte ranges into the `&str` passed to [`parse_cue`] or [`split_timestamps`].

use crate::int::{py_int, IntResult};
use crate::lines::lines;
use crate::space::{lstrip, rstrip, strip};
use crate::time::{time_from_string, TimeParse};
use alloc::string::String;
use core::ops::Range;

const ARROW: &str = "-->";

/// The `index` attribute the item ends up with.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum IndexField {
    /// The first line contained `-->`: `index` is `None`.
    None,
    /// `int(line)` succeeded with this value.
    Int(i64),
    /// `int(line)` raises `ValueError`, so `index` is this (right-stripped) str.
    Str(Range<usize>),
    /// Python decides: `int(s)` on this str, keeping the str if it raises `ValueError`.
    NeedsPython(Range<usize>),
}

/// A `start` or `end` attribute: always a `SubRipTime` of the item's class family.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TimeField {
    /// `SubRipTime` with this int ordinal (an empty field is `coerce(0)`, ordinal 0).
    Ordinal(i64),
    /// Python decides: `SubRipTime.coerce(s)` on this non-empty, stripped str.
    NeedsPython(Range<usize>),
}

/// The `text` attribute: `'\n'.join` of the right-stripped lines after the timestamp line.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Text {
    /// The text is exactly this slice of the source (single line, or lines joined by a plain
    /// `\n` with nothing stripped before it). Possibly empty.
    Slice(Range<usize>),
    /// The text differs from every slice of the source (other terminators, stripped spaces).
    Owned(String),
}

/// A parsed cue. `position` is always a verbatim slice.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Cue {
    /// The `index` attribute.
    pub index: IndexField,
    /// The `start` attribute.
    pub start: TimeField,
    /// The `end` attribute.
    pub end: TimeField,
    /// The `position` attribute (a str).
    pub position: Range<usize>,
    /// The `text` attribute (a str).
    pub text: Text,
}

/// Why a block did not give a [`Cue`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CueError {
    /// `InvalidItem()` is raised.
    InvalidItem,
    /// `InvalidTimeString()` is raised.
    InvalidTimeString,
    /// Only Python can tell what is raised: run `SubRipItem.from_string` on the whole block.
    NeedsPython,
}

/// The three stripped parts `split_timestamps` yields: start, end, position.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Timestamps {
    /// The start time text.
    pub start: Range<usize>,
    /// The end time text.
    pub end: Range<usize>,
    /// The position text.
    pub position: Range<usize>,
}

/// Range of `strip(s)` where `s` starts at byte `base`.
fn strip_range(s: &str, base: usize) -> Range<usize> {
    let lead = s.len() - lstrip(s).len();
    let start = base + lead;
    start..start + strip(s).len()
}

/// `SubRipItem.split_timestamps(line)`: exactly one `-->` (else `InvalidItem`, reported as
/// `None`), the right part stripped and cut at its first U+0020 into end and position.
pub fn split_timestamps(line: &str) -> Option<Timestamps> {
    let at = line.find(ARROW)?;
    let after = at + ARROW.len();
    let rest = &line[after..];
    if rest.contains(ARROW) {
        return None;
    }
    let tail = strip_range(rest, after);
    let tail_str = &line[tail.clone()];
    let (end, position) = match tail_str.find(' ') {
        Some(sp) => (
            strip_range(&tail_str[..sp], tail.start),
            strip_range(&tail_str[sp + 1..], tail.start + sp + 1),
        ),
        None => (tail.clone(), tail.end..tail.end),
    };
    Some(Timestamps {
        start: strip_range(&line[..at], 0),
        end,
        position,
    })
}

fn time_field(src: &str, r: Range<usize>) -> Result<TimeField, CueError> {
    if r.is_empty() {
        return Ok(TimeField::Ordinal(0));
    }
    match time_from_string(&src[r.clone()]) {
        TimeParse::Ordinal(v) => Ok(TimeField::Ordinal(v)),
        TimeParse::Invalid => Err(CueError::InvalidTimeString),
        TimeParse::NeedsPython => Ok(TimeField::NeedsPython(r)),
    }
}

/// `SubRipItem.from_string(src)` for a `str` `src`.
///
/// Error order is Python's: fewer than two lines or a bad timestamp line (`InvalidItem`), then
/// the start time, then the end time (`InvalidTimeString`). When the start needs Python and
/// the end is invalid the whole block is `NeedsPython`, because Python's start may raise first.
pub fn parse_cue(src: &str) -> Result<Cue, CueError> {
    let mut it = lines(src);
    let first = it.next().ok_or(CueError::InvalidItem)?;
    let second = it.next().ok_or(CueError::InvalidItem)?;
    let first_text = rstrip(first.content);
    let (index, ts_line, text_from) = if first_text.contains(ARROW) {
        (IndexField::None, first, first.end())
    } else {
        let r = first.start..first.start + first_text.len();
        let index = match py_int(first_text) {
            IntResult::Int(v) => IndexField::Int(v),
            IntResult::NotInt => IndexField::Str(r),
            IntResult::NeedsPython => IndexField::NeedsPython(r),
        };
        (index, second, second.end())
    };
    let ts_text = rstrip(ts_line.content);
    let t = split_timestamps(ts_text).ok_or(CueError::InvalidItem)?;
    let base = ts_line.start;
    let shift = |r: Range<usize>| r.start + base..r.end + base;
    let start = time_field(src, shift(t.start))?;
    let end = match time_field(src, shift(t.end)) {
        Err(CueError::InvalidTimeString) if matches!(start, TimeField::NeedsPython(_)) => {
            return Err(CueError::NeedsPython)
        }
        other => other?,
    };
    Ok(Cue {
        index,
        start,
        end,
        position: shift(t.position),
        text: text(src, text_from),
    })
}

/// `'\n'.join(line.rstrip() for line in src[from_..].splitlines())`.
fn text(src: &str, from_: usize) -> Text {
    let mut verbatim = true;
    let mut end = from_;
    let mut it = lines(&src[from_..]).peekable();
    while let Some(line) = it.next() {
        let kept = rstrip(line.content).len();
        end = from_ + line.start + kept;
        if it.peek().is_some() && (kept != line.content.len() || line.terminator() != "\n") {
            verbatim = false;
            break;
        }
    }
    if verbatim {
        return Text::Slice(from_..end);
    }
    let mut out = String::with_capacity(src.len() - from_);
    for (i, line) in lines(&src[from_..]).enumerate() {
        if i > 0 {
            out.push('\n');
        }
        out.push_str(rstrip(line.content));
    }
    Text::Owned(out)
}
