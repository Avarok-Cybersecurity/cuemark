//! `cue` against 02-subripitem §5 and 04-parsing §3.
use cuemark_core::*;

fn ts(line: &str) -> Result<[&str; 3], ()> {
    split_timestamps(line)
        .map(|t| [&line[t.start], &line[t.end], &line[t.position]])
        .ok_or(())
}

#[test]
fn split_timestamps_observed() {
    let ok: &[(&str, [&str; 3])] = &[
        (
            "00:00:01,000 --> 00:00:02,000",
            ["00:00:01,000", "00:00:02,000", ""],
        ),
        (
            "00:00:01,000 --> 00:00:02,000 X1:1 Y1:2",
            ["00:00:01,000", "00:00:02,000", "X1:1 Y1:2"],
        ),
        ("a-->b c d", ["a", "b", "c d"]),
        ("-->", ["", "", ""]),
        ("  a  -->  b  ", ["a", "b", ""]),
        ("a --> b  c  d  ", ["a", "b", "c  d"]),
        ("a --> b \u{a0}c", ["a", "b", "c"]),
        ("--> b x", ["", "b", "x"]),
        ("a --> b\tc", ["a", "b\tc", ""]),
        ("a ---> b", ["a -", "b", ""]),
    ];
    for (line, want) in ok {
        assert_eq!(ts(line), Ok(*want), "{line:?}");
    }
    for line in ["foo", "a --> b --> c", "", "->", "-->-->"] {
        assert_eq!(ts(line), Err(()), "{line:?}");
    }
}

/// The decided view of a cue: (index, start, end, position, text).
#[derive(Debug, PartialEq)]
enum I {
    N,
    Int(i64),
    S(String),
    Py(String),
}

fn cue(src: &str) -> Result<(I, i64, i64, String, String), CueError> {
    let c = parse_cue(src)?;
    let index = match c.index {
        IndexField::None => I::N,
        IndexField::Int(v) => I::Int(v),
        IndexField::Str(r) => I::S(src[r].into()),
        IndexField::NeedsPython(r) => I::Py(src[r].into()),
    };
    let t = |f: TimeField| match f {
        TimeField::Ordinal(v) => v,
        TimeField::NeedsPython(_) => i64::MIN,
    };
    let text = match c.text {
        Text::Slice(r) => src[r].into(),
        Text::Owned(s) => s,
    };
    Ok((index, t(c.start), t(c.end), src[c.position].into(), text))
}

fn ok(
    index: I,
    start: i64,
    end: i64,
    pos: &str,
    text: &str,
) -> Result<(I, i64, i64, String, String), CueError> {
    Ok((index, start, end, pos.into(), text.into()))
}

#[test]
fn from_string_observed() {
    use CueError::*;
    let t = "00:00:01,000 --> 00:00:02,000";
    assert_eq!(
        cue(&format!("1\n{t}\nHello\n")),
        ok(I::Int(1), 1000, 2000, "", "Hello")
    );
    assert_eq!(
        cue(&format!("1\r\n{t}\r\nA  \r\n  B\r\n")),
        ok(I::Int(1), 1000, 2000, "", "A\n  B")
    );
    assert_eq!(
        cue(&format!("1\n{t}\na\n\n\n")),
        ok(I::Int(1), 1000, 2000, "", "a\n\n")
    );
    assert_eq!(cue(&format!("{t}\nA\n")), ok(I::N, 1000, 2000, "", "A"));
    assert_eq!(cue(&format!("{t}\n")), Err(InvalidItem));
    assert_eq!(cue(&format!("1\n{t}")), ok(I::Int(1), 1000, 2000, "", ""));
    assert_eq!(
        cue(&format!("  7  \n{t}\nA")),
        ok(I::Int(7), 1000, 2000, "", "A")
    );
    assert_eq!(
        cue(&format!(" abc\n{t}\nA")),
        ok(I::S(" abc".into()), 1000, 2000, "", "A")
    );
    assert_eq!(
        cue(&format!("\n{t}\nA")),
        ok(I::S("".into()), 1000, 2000, "", "A")
    );
    assert_eq!(
        cue(&format!("1.5\n{t}\nA")),
        ok(I::S("1.5".into()), 1000, 2000, "", "A")
    );
    assert_eq!(
        cue(&format!("\u{feff}1\n{t}\nA")),
        ok(I::S("\u{feff}1".into()), 1000, 2000, "", "A")
    );
    assert_eq!(
        cue(&format!("\u{663}\n{t}\nA")),
        ok(I::Py("\u{663}".into()), 1000, 2000, "", "A")
    );
    assert_eq!(cue("\n\n"), Err(InvalidItem));
    assert_eq!(cue("1\n"), Err(InvalidItem));
    assert_eq!(cue(""), Err(InvalidItem));
    assert_eq!(
        cue("\n1\n00:00:01,000 --> 00:00:02,000\n"),
        Err(InvalidItem)
    );
    assert_eq!(cue("1\n00:00:01 --> 00:00:02\nA\n"), Err(InvalidTimeString));
    assert_eq!(
        cue("1\n00:00:01,000 -> 00:00:02,000\nA\n"),
        Err(InvalidItem)
    );
    assert_eq!(cue("1\na --> b --> c\nA\n"), Err(InvalidItem));
    assert_eq!(
        cue("1\n00:00:01,000 --> \nHello"),
        ok(I::Int(1), 1000, 0, "", "Hello")
    );
    assert_eq!(
        cue("1\n00:00:01,000-->00:00:02,000pos\nHello"),
        ok(I::Int(1), 1000, 2000, "", "Hello")
    );
    assert_eq!(
        cue("1\n00:00:01,000 --> 00:00:02,000\tX1:1\nA\n"),
        Err(InvalidTimeString)
    );
    assert_eq!(
        cue("-->\n00:00:01,000 --> 00:00:02,000\nx"),
        ok(I::N, 0, 0, "", "00:00:01,000 --> 00:00:02,000\nx")
    );
    assert_eq!(
        cue("1\n00:00:01.000 --> 00:00:02.000 align:start position:10%\nA\n"),
        ok(I::Int(1), 1000, 2000, "align:start position:10%", "A")
    );
    assert_eq!(
        cue("1\n0:0:1,5 --> 0:0:2,50\nA\x0cB\u{2028}C\rD"),
        ok(I::Int(1), 1005, 2050, "", "A\nB\nC\nD")
    );
}

#[test]
fn error_order_follows_python() {
    use CueError::*;
    // start raises first, whatever end is.
    assert_eq!(cue("1\nbad --> 1_0:0:0,0\nA"), Err(InvalidTimeString));
    // start needs Python and end is invalid: Python would evaluate start first.
    assert_eq!(cue("1\n1_0:0:0,0 --> bad\nA"), Err(NeedsPython));
    // start needs Python, end decided: the fields carry it.
    let c = parse_cue("1\n1_0:0:0,0 --> 0:0:1,0\nA").unwrap();
    assert_eq!(c.start, TimeField::NeedsPython(2..11));
    assert_eq!(c.end, TimeField::Ordinal(1000));
}

#[test]
fn text_slice_when_verbatim() {
    let src = "1\n00:00:01,000 --> 00:00:02,000\nab\ncd  \n";
    assert_eq!(parse_cue(src).unwrap().text, Text::Slice(32..37));
    let crlf = "1\r\n00:00:01,000 --> 00:00:02,000\r\nab\r\ncd\r\n";
    assert_eq!(parse_cue(crlf).unwrap().text, Text::Owned("ab\ncd".into()));
}
