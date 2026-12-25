//! Python's `int(s)` (base 10) and `SubRipTime.parse_int(s)`, where decidable without Python.
//!
//! `int()` accepts, around an optional sign and a run of digits, the padding `\t \n \v \f \r`
//! and space only (verified on CPython 3.9 to 3.14: U+001C to U+001F are `isspace()` but are
//! rejected by `int()`). Non-ASCII digits and whitespace, and underscores between digits, are
//! also accepted by Python; this module does not model them and answers `NeedsPython`.

/// The outcome of an `int()` decision.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum IntResult {
    /// Python returns this value.
    Int(i64),
    /// Python certainly raises `ValueError`.
    NotInt,
    /// Only Python can tell: call `int()` (or `parse_int`) on the same string.
    NeedsPython,
}

/// The fewest digits `sys.set_int_max_str_digits` accepts as a limit. Up to this many digits
/// `int()` never raises for the limit, whatever the running interpreter's setting.
pub const MAX_SAFE_DIGITS: usize = 640;

fn is_int_padding(b: u8) -> bool {
    matches!(b, b'\t'..=b'\r' | b' ')
}

/// `int(s)` for a `str` `s`.
///
/// `NotInt` is returned whenever the string holds a character `int()` rejects in every
/// position (any ASCII character other than digits, padding, `+`, `-`, `_`, or U+FEFF), even
/// if other characters are non-ASCII. Otherwise a `_` or any non-ASCII character gives
/// `NeedsPython`, and so do values beyond `i64` and more than [`MAX_SAFE_DIGITS`] digits.
pub fn py_int(s: &str) -> IntResult {
    let mut unsure = false;
    for c in s.chars() {
        if c.is_ascii() {
            let b = c as u8;
            if b == b'_' {
                unsure = true;
            } else if !(b.is_ascii_digit() || is_int_padding(b) || b == b'+' || b == b'-') {
                return IntResult::NotInt;
            }
        } else if c == '\u{feff}' {
            return IntResult::NotInt;
        } else {
            unsure = true;
        }
    }
    if unsure {
        return IntResult::NeedsPython;
    }
    ascii_int(s.as_bytes())
}

fn ascii_int(b: &[u8]) -> IntResult {
    let lead = b.iter().take_while(|&&x| is_int_padding(x)).count();
    let trail = b[lead..]
        .iter()
        .rev()
        .take_while(|&&x| is_int_padding(x))
        .count();
    let body = &b[lead..b.len() - trail];
    let (negative, digits) = match body.first() {
        Some(b'-') => (true, &body[1..]),
        Some(b'+') => (false, &body[1..]),
        _ => (false, body),
    };
    if digits.is_empty() || !digits.iter().all(u8::is_ascii_digit) {
        return IntResult::NotInt;
    }
    decimal(digits, negative)
}

/// The value of a non-empty run of ASCII digits.
fn decimal(digits: &[u8], negative: bool) -> IntResult {
    if digits.len() > MAX_SAFE_DIGITS {
        return IntResult::NeedsPython;
    }
    // Accumulate negatively so that i64::MIN is representable.
    let mut v: i64 = 0;
    for &d in digits {
        match v
            .checked_mul(10)
            .and_then(|x| x.checked_sub(i64::from(d - b'0')))
        {
            Some(x) => v = x,
            None => return IntResult::NeedsPython,
        }
    }
    if negative {
        IntResult::Int(v)
    } else {
        v.checked_neg()
            .map_or(IntResult::NeedsPython, IntResult::Int)
    }
}

/// `SubRipTime.parse_int(s)`: `int(s)`, or else the leading `\d+` of `s`, or else 0.
///
/// Never returns `NotInt`.
pub fn parse_int(s: &str) -> IntResult {
    match py_int(s) {
        IntResult::NotInt => leading_digits(s),
        decided => decided,
    }
}

/// `int(re.match(r'^(\d+)', s).group(1))` or 0, with Unicode `\d`.
fn leading_digits(s: &str) -> IntResult {
    let b = s.as_bytes();
    let n = b.iter().take_while(|x| x.is_ascii_digit()).count();
    let rest = &s[n..];
    if rest.as_bytes().first().is_some_and(|&x| x >= 0x80) && !rest.starts_with('\u{feff}') {
        // The next character might be a Unicode decimal digit that extends the run.
        return IntResult::NeedsPython;
    }
    if n == 0 {
        IntResult::Int(0)
    } else {
        decimal(&b[..n], false)
    }
}
