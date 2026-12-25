//! `SubRipTime.from_string` for int ordinals, and `str()` / components of an int ordinal.

use crate::int::{parse_int, IntResult};
use alloc::string::String;

const HOUR: i64 = 3_600_000;
const MINUTE: i64 = 60_000;
const SECOND: i64 = 1000;

/// The outcome of `SubRipTime.from_string(s)`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum TimeParse {
    /// The time's `ordinal` is this int.
    Ordinal(i64),
    /// `InvalidTimeString()` is raised (no arguments).
    Invalid,
    /// Only Python can tell (a field needs Python's `int()`, or the ordinal leaves `i64`).
    NeedsPython,
}

/// `SubRipTime.from_string(s)`: split at every `:`, `.` and `,`; exactly four pieces, each
/// through `parse_int`; `ordinal = h*3600000 + m*60000 + s*1000 + ms`.
pub fn time_from_string(s: &str) -> TimeParse {
    let mut pieces = [""; 4];
    let mut n = 0;
    for piece in s.split([':', '.', ',']) {
        if n == pieces.len() {
            return TimeParse::Invalid;
        }
        pieces[n] = piece;
        n += 1;
    }
    if n != pieces.len() {
        return TimeParse::Invalid;
    }
    let mut v = [0i64; 4];
    for (slot, piece) in v.iter_mut().zip(pieces) {
        match parse_int(piece) {
            IntResult::Int(x) => *slot = x,
            _ => return TimeParse::NeedsPython,
        }
    }
    ordinal(v).map_or(TimeParse::NeedsPython, TimeParse::Ordinal)
}

fn ordinal([h, m, s, ms]: [i64; 4]) -> Option<i64> {
    h.checked_mul(HOUR)?
        .checked_add(m.checked_mul(MINUTE)?)?
        .checked_add(s.checked_mul(SECOND)?)?
        .checked_add(ms)
}

/// `(hours, minutes, seconds, milliseconds)` as the descriptors compute them, with Python's
/// floor division and modulo: for a negative ordinal the hours are negative and the rest
/// non-negative.
pub fn components(ordinal: i64) -> [i64; 4] {
    [
        ordinal.div_euclid(HOUR),
        ordinal.rem_euclid(HOUR) / MINUTE,
        ordinal.rem_euclid(MINUTE) / SECOND,
        ordinal.rem_euclid(SECOND),
    ]
}

/// Appends `str(SubRipTime)` of an int ordinal: `HH:MM:SS,mmm`, hours widening past two
/// digits, and `00:00:00,000` for any negative ordinal.
pub fn push_time(out: &mut String, ordinal: i64) {
    if ordinal < 0 {
        out.push_str("00:00:00,000");
        return;
    }
    let [h, m, s, ms] = components(ordinal);
    push_padded(out, h.unsigned_abs(), 2);
    out.push(':');
    push_padded(out, m.unsigned_abs(), 2);
    out.push(':');
    push_padded(out, s.unsigned_abs(), 2);
    out.push(',');
    push_padded(out, ms.unsigned_abs(), 3);
}

/// Appends `v` in decimal, left-padded with zeros to at least `width` digits.
pub(crate) fn push_padded(out: &mut String, mut v: u64, width: usize) {
    let mut buf = [b'0'; 20];
    let mut i = buf.len();
    loop {
        i -= 1;
        buf[i] = b'0' + (v % 10) as u8;
        v /= 10;
        if v == 0 {
            break;
        }
    }
    for _ in (buf.len() - i)..width {
        out.push('0');
    }
    for &d in &buf[i..] {
        out.push(char::from(d));
    }
}
