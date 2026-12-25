//! `time` against 01-subriptime §3, §4, §5 and §7.
use cuemark_core::*;

fn hmsm(h: i64, m: i64, s: i64, ms: i64) -> TimeParse {
    TimeParse::Ordinal(h * 3_600_000 + m * 60_000 + s * 1000 + ms)
}

#[test]
fn from_string_observed() {
    let cases: &[(&str, TimeParse)] = &[
        ("01:02:03,004", hmsm(1, 2, 3, 4)),
        ("01:02:03.004", hmsm(1, 2, 3, 4)),
        ("01:02:03:004", hmsm(1, 2, 3, 4)),
        ("1,2,3,4", hmsm(1, 2, 3, 4)),
        ("1.2.3.4", hmsm(1, 2, 3, 4)),
        ("1:2:3,4", hmsm(1, 2, 3, 4)),
        ("1:2:3,4000", hmsm(1, 2, 7, 0)),
        ("00:00:00,1000", hmsm(0, 0, 1, 0)),
        ("00:00:60,000", hmsm(0, 1, 0, 0)),
        ("00:61:00,000", hmsm(1, 1, 0, 0)),
        ("01:02:03,0045", hmsm(1, 2, 3, 45)),
        ("01:02:03,4a", hmsm(1, 2, 3, 4)),
        ("01:02:03,004x", hmsm(1, 2, 3, 4)),
        ("a1:02:03,004", hmsm(0, 2, 3, 4)),
        ("0x1:02:03,004", hmsm(0, 2, 3, 4)),
        ("-01:02:03,004", TimeParse::Ordinal(-3_476_996)),
        ("01:-02:03,004", hmsm(0, 58, 3, 4)),
        ("01::03,004", hmsm(1, 0, 3, 4)),
        (":::", hmsm(0, 0, 0, 0)),
        ("01:02:03,", hmsm(1, 2, 3, 0)),
        (" 01:02:03,004", hmsm(1, 2, 3, 4)),
        ("01:02:03,004 ", hmsm(1, 2, 3, 4)),
        ("01:02:03,004\n", hmsm(1, 2, 3, 4)),
        ("  1:  2: 3,  4", hmsm(1, 2, 3, 4)),
        ("01 :02:03,004", hmsm(1, 2, 3, 4)),
        ("+1:02:03,004", hmsm(1, 2, 3, 4)),
        ("1_0:02:03,004", TimeParse::NeedsPython),
        (
            "\u{660}\u{661}:\u{660}\u{662}:\u{660}\u{663},\u{660}\u{660}\u{664}",
            TimeParse::NeedsPython,
        ),
        ("01:02:03", TimeParse::Invalid),
        ("01:02", TimeParse::Invalid),
        ("01", TimeParse::Invalid),
        ("", TimeParse::Invalid),
        ("01:02:03;004", TimeParse::Invalid),
        ("01-02-03,004", TimeParse::Invalid),
        ("1:2:3.4.5", TimeParse::Invalid),
        ("01:02:03,004,005", TimeParse::Invalid),
        ("00:00:02,000\tX1:1", TimeParse::Invalid),
        ("00:00:02,000\tX1", hmsm(0, 0, 2, 0)),
        ("100:00:00,000", hmsm(100, 0, 0, 0)),
        ("123:45:67,890", hmsm(123, 46, 7, 890)),
    ];
    for (s, want) in cases {
        assert_eq!(time_from_string(s), *want, "{s:?}");
    }
}

#[test]
fn from_string_overflow_needs_python() {
    assert_eq!(
        time_from_string("9999999999999999:0:0,0"),
        TimeParse::NeedsPython
    );
    assert_eq!(
        time_from_string("0:0:0,9223372036854775807"),
        TimeParse::Ordinal(i64::MAX)
    );
    assert_eq!(
        time_from_string("0:0:1,9223372036854775807"),
        TimeParse::NeedsPython
    );
}

fn s(ordinal: i64) -> String {
    let mut out = String::new();
    push_time(&mut out, ordinal);
    out
}

#[test]
fn str_rendering() {
    assert_eq!(s(0), "00:00:00,000");
    assert_eq!(s(3_723_004), "01:02:03,004");
    assert_eq!(s(-1), "00:00:00,000");
    assert_eq!(s(i64::MIN), "00:00:00,000");
    assert_eq!(s(360_000_000), "100:00:00,000");
    assert_eq!(s(3_600_000_000_000), "1000000:00:00,000");
    assert_eq!(s(i64::MAX), "2562047788015:12:55,807");
    let mut out = String::from("x");
    push_time(&mut out, 1);
    assert_eq!(out, "x00:00:00,001");
}

#[test]
fn floor_components() {
    assert_eq!(components(3_723_004), [1, 2, 3, 4]);
    assert_eq!(components(-1), [-1, 59, 59, 999]);
    assert_eq!(components(-1001), [-1, 59, 58, 999]);
    assert_eq!(components(-3_723_004), [-2, 57, 56, 996]);
    assert_eq!(components(i64::MIN)[0], i64::MIN.div_euclid(3_600_000));
}
