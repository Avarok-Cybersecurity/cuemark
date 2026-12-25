//! `lines`, `space` and `int` against the spec's tables and CPython's documented behaviour.
use cuemark_core::*;

fn split(s: &str) -> Vec<(&str, &str)> {
    lines(s).map(|l| (l.full, l.content)).collect()
}

#[test]
fn splitlines_every_boundary() {
    for b in [
        "\n", "\r\n", "\r", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\u{85}", "\u{2028}",
        "\u{2029}",
    ] {
        let s = format!("a{b}b");
        assert_eq!(
            split(&s),
            vec![(&s[..1 + b.len()], "a"), ("b", "b")],
            "{b:?}"
        );
    }
}

#[test]
fn splitlines_non_boundaries() {
    for c in [
        "\x1f", "\t", " ", "\u{a0}", "\u{2027}", "\u{202a}", "\u{c2}", "\u{e2}",
    ] {
        let s = format!("a{c}b");
        assert_eq!(split(&s), vec![(s.as_str(), s.as_str())], "{c:?}");
    }
}

#[test]
fn splitlines_shape() {
    assert!(split("").is_empty());
    assert_eq!(split("\n"), vec![("\n", "")]);
    assert_eq!(split("a\n"), vec![("a\n", "a")]);
    assert_eq!(split("a\r\r\n"), vec![("a\r", "a"), ("\r\n", "")]);
    assert_eq!(split("\n\r"), vec![("\n", ""), ("\r", "")]);
    let l: Vec<_> = lines("x\r\nyz").collect();
    assert_eq!((l[1].start, l[1].end(), l[1].content_end()), (3, 5, 5));
    assert_eq!((l[0].start, l[0].end(), l[0].content_end()), (0, 3, 1));
}

/// CPython 3.9 to 3.14 agree on this table (`chr(c).isspace()` over all code points).
const PY_SPACE: [u32; 29] = [
    0x9, 0xa, 0xb, 0xc, 0xd, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680, 0x2000, 0x2001,
    0x2002, 0x2003, 0x2004, 0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f,
    0x205f, 0x3000,
];

#[test]
fn isspace_table_is_exact() {
    for c in (0..=0x10FFFFu32).filter_map(char::from_u32) {
        assert_eq!(
            is_space(c),
            PY_SPACE.contains(&(c as u32)),
            "U+{:04X}",
            c as u32
        );
    }
}

#[test]
fn strips() {
    assert_eq!(strip(" \x1c\u{3000}a b\u{a0}\x1f\n"), "a b");
    assert_eq!(lstrip(" \ta "), "a ");
    assert_eq!(rstrip(" a \r\n"), " a");
    assert_eq!(rstrip("a\u{180e}"), "a\u{180e}");
    assert_eq!(strip("\u{feff}1"), "\u{feff}1");
    assert!(is_blank(" \t\u{a0}\u{3000}\x0c\n"));
    assert!(is_blank(""));
    assert!(!is_blank(" x "));
}

#[test]
fn py_int_decisions() {
    use IntResult::*;
    let cases: &[(&str, IntResult)] = &[
        ("12", Int(12)),
        (" 7", Int(7)),
        ("  7  ", Int(7)),
        ("\t+5\x0b", Int(5)),
        ("-3", Int(-3)),
        ("+3", Int(3)),
        ("01", Int(1)),
        ("-0", Int(0)),
        ("9223372036854775807", Int(i64::MAX)),
        ("-9223372036854775808", Int(i64::MIN)),
        ("9223372036854775808", NeedsPython),
        ("abc", NotInt),
        ("1.5", NotInt),
        ("1.0", NotInt),
        ("", NotInt),
        (" ", NotInt),
        ("+", NotInt),
        ("- 1", NotInt),
        ("1 1", NotInt),
        ("+-1", NotInt),
        ("0x10", NotInt),
        ("\x1c1", NotInt),
        ("1\x1f", NotInt),
        ("\u{feff}1", NotInt),
        ("a\u{663}", NotInt),
        ("1_000", NeedsPython),
        ("\u{663}", NeedsPython),
        ("\u{a0}1", NeedsPython),
    ];
    for (s, want) in cases {
        assert_eq!(py_int(s), *want, "{s:?}");
    }
    assert_eq!(py_int(&"0".repeat(640)), Int(0));
    assert_eq!(py_int(&"0".repeat(641)), NeedsPython);
}

/// 01-subriptime §7, `parse_int`: every observed row.
#[test]
fn parse_int_observed() {
    use IntResult::*;
    let cases: &[(&str, IntResult)] = &[
        ("12", Int(12)),
        ("12a", Int(12)),
        ("a12", Int(0)),
        ("", Int(0)),
        (" 12", Int(12)),
        ("-3", Int(-3)),
        ("+3", Int(3)),
        ("1_000", NeedsPython),
        ("0x10", Int(0)),
        ("3.5", Int(3)),
        ("\u{663}", NeedsPython),
        ("\u{663}a", NeedsPython),
        ("000\tX1", Int(0)),
        ("12\u{feff}", Int(12)),
        ("12\u{e9}x", NeedsPython),
        ("-3a", Int(0)),
    ];
    for (s, want) in cases {
        assert_eq!(parse_int(s), *want, "{s:?}");
    }
    assert_eq!(parse_int(&"7".repeat(4301)), NeedsPython);
    assert_eq!(parse_int(&format!("{}x", "7".repeat(30))), NeedsPython);
}
