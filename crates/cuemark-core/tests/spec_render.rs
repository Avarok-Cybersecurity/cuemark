//! `blocks` and `render` against 04-parsing §2 and 05-serialisation §1 and §2.
use cuemark_core::*;

fn blk(s: &str) -> Vec<(&str, usize)> {
    blocks(s).map(|b| (&s[b.source], b.line)).collect()
}

#[test]
fn block_splitting_and_line_numbers() {
    assert_eq!(blk("junk\n"), vec![("junk\n", 1)]);
    assert_eq!(
        blk("\n\njunk\nmore\n\nx\n"),
        vec![("junk\nmore\n", 4), ("x\n", 6)]
    );
    let t = "00:00:01,000 --> 00:00:02,000\n";
    assert_eq!(blk(&format!("1\n{t}A\n\n\n\nbad\n\n"))[1], ("bad\n", 7));
    assert_eq!(blk(&format!("1\n{t}A\n \n2\n"))[1], ("2\n", 5));
    assert_eq!(
        blk("a\n\u{a0}\n\u{3000}\x0cb\u{2028}c"),
        vec![("a\n", 1), ("b\u{2028}c", 5)]
    );
    assert!(blk("").is_empty());
    assert!(blk(" \n\t\n").is_empty());
}

fn render(
    index: IndexOut,
    start: i64,
    end: i64,
    position: &str,
    text: &str,
    eol: Option<&str>,
) -> String {
    let parts = ItemParts {
        index,
        start,
        end,
        position,
        text,
    };
    let mut out = String::new();
    match eol {
        None => render_item(&mut out, &parts),
        Some(e) => write_item(&mut out, &parts, e),
    }
    out
}

#[test]
fn render_observed() {
    use IndexOut::{Int, Str};
    assert_eq!(
        render(Int(0), 0, 0, "", "", None),
        "0\n00:00:00,000 --> 00:00:00,000\n\n"
    );
    assert_eq!(
        render(Int(1), 1000, 2000, "X1:1", "Hello", None),
        "1\n00:00:01,000 --> 00:00:02,000 X1:1\nHello\n"
    );
    assert_eq!(
        render(Int(1), 1000, 2000, " X1:1", "", None),
        "1\n00:00:01,000 --> 00:00:02,000  X1:1\n\n"
    );
    assert_eq!(
        render(Int(1), 1000, 2000, "\n", "a\n", None),
        "1\n00:00:01,000 --> 00:00:02,000\na\n\n"
    );
    assert_eq!(
        render(IndexOut::None, -5, 2000, "", "x", None),
        "None\n00:00:00,000 --> 00:00:02,000\nx\n"
    );
    assert_eq!(
        render(Str("\u{feff}1"), 0, 1, "", "a", Some("X")),
        "\u{feff}1X00:00:00,000 --> 00:00:00,001XaXX"
    );
    assert_eq!(
        render(Int(1), 1000, 2000, "", "a\r\nb", Some("\r\n")),
        "1\r\n00:00:01,000 --> 00:00:02,000\r\na\r\r\nb\r\n\r\n"
    );
    assert_eq!(
        render(Int(1), 0, 1, "", "a\r", Some("\n")),
        "1\n00:00:00,000 --> 00:00:00,001\na\r\n\n"
    );
    assert_eq!(
        render(Str("a\nb"), 0, 0, "p\nq", "", Some("")),
        "ab00:00:00,000 --> 00:00:00,000 pq"
    );
    // No second EOL when the item already ends in a blank line (golden file_from_string-02619,
    // file_save "empty text" and "text trailing nl").
    assert_eq!(
        render(Int(1), 0, 1000, "", "", Some("\n")),
        "1\n00:00:00,000 --> 00:00:01,000\n\n"
    );
    assert_eq!(
        render(Int(1), 0, 1000, "", "a\n", Some("\r\n")),
        "1\r\n00:00:00,000 --> 00:00:01,000\r\na\r\n\r\n"
    );
    assert_eq!(
        render(Int(1), 0, 1000, "", "a\n\nb", Some("\n")),
        "1\n00:00:00,000 --> 00:00:01,000\na\n\nb\n\n"
    );
}
