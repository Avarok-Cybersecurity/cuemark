//! Python's `str.isspace()` and the argument-less `strip`, `lstrip`, `rstrip`.
//!
//! A character is whitespace when its bidirectional class is WS, B or S or its general
//! category is Zs. That set is stable across CPython 3.9 to 3.14 and, unlike Rust's
//! `char::is_whitespace`, includes U+001C to U+001F and excludes nothing else Python counts.

/// `c.isspace()` for a single character, exactly as CPython.
pub fn is_space(c: char) -> bool {
    matches!(
        c,
        '\t'..='\r'
            | '\x1c'..='\x20'
            | '\u{85}'
            | '\u{a0}'
            | '\u{1680}'
            | '\u{2000}'..='\u{200a}'
            | '\u{2028}'
            | '\u{2029}'
            | '\u{202f}'
            | '\u{205f}'
            | '\u{3000}'
    )
}

/// `s.strip()`.
pub fn strip(s: &str) -> &str {
    s.trim_matches(is_space)
}

/// `s.lstrip()`.
pub fn lstrip(s: &str) -> &str {
    s.trim_start_matches(is_space)
}

/// `s.rstrip()`.
pub fn rstrip(s: &str) -> &str {
    s.trim_end_matches(is_space)
}

/// `s.strip() == ''`: empty or whitespace only.
pub fn is_blank(s: &str) -> bool {
    s.chars().all(is_space)
}
