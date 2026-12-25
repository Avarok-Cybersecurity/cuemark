//! Properties of the core over generated inputs.
use cuemark_core::*;
use proptest::prelude::*;

/// Text dense in the characters the parser treats specially.
const SOUP: &str = "[0-9:.,> \\-\n\r\t\\x{0b}\\x{0c}\\x{1c}-\\x{1f}\\x{85}\\x{a0}\\x{2028}\\x{2029}\\x{3000}\\x{feff}\\x{663}_+aXé]{0,120}";

fn any_text() -> impl Strategy<Value = String> {
    prop_oneof![any::<String>(), SOUP]
}

fn text_of<'a>(src: &'a str, t: &'a Text) -> &'a str {
    match t {
        Text::Slice(r) => &src[r.clone()],
        Text::Owned(s) => s,
    }
}

fn ordinal(t: &TimeField) -> i64 {
    match t {
        TimeField::Ordinal(v) => *v,
        TimeField::NeedsPython(_) => 0,
    }
}

proptest! {
    #![proptest_config(ProptestConfig::with_cases(2000))]

    #[test]
    fn nothing_panics(s in any_text(), eol in prop_oneof![Just("\n"), Just("\r\n"), Just("X"), Just("")]) {
        let _ = (strip(&s), lstrip(&s), rstrip(&s), is_blank(&s));
        let _ = (py_int(&s), parse_int(&s), time_from_string(&s), split_timestamps(&s));
        let mut out = String::new();
        for b in blocks(&s) {
            let src = &s[b.source];
            if let Ok(c) = parse_cue(src) {
                let index = match &c.index {
                    IndexField::None => IndexOut::None,
                    IndexField::Int(v) => IndexOut::Int(*v),
                    IndexField::Str(r) | IndexField::NeedsPython(r) => IndexOut::Str(&src[r.clone()]),
                };
                let parts = ItemParts {
                    index,
                    start: ordinal(&c.start),
                    end: ordinal(&c.end),
                    position: &src[c.position.clone()],
                    text: text_of(src, &c.text),
                };
                render_item(&mut out, &parts);
                write_item(&mut out, &parts, eol);
            }
        }
        let _ = parse_cue(&s);
        for o in [i64::MIN, -1, 0, i64::MAX, s.len() as i64] {
            push_time(&mut out, o);
            let _ = components(o);
        }
    }

    #[test]
    fn lines_concatenate_to_the_input(s in any_text()) {
        let mut joined = String::new();
        let mut at = 0;
        for l in lines(&s) {
            prop_assert_eq!(l.start, at);
            prop_assert!(!l.full.is_empty());
            prop_assert_eq!(format!("{}{}", l.content, l.terminator()), l.full);
            prop_assert_eq!(lines(l.content).count(), usize::from(!l.content.is_empty()));
            joined.push_str(l.full);
            at = l.end();
        }
        prop_assert_eq!(joined, s);
    }

    #[test]
    fn blocks_cover_exactly_the_non_blank_lines(s in any_text()) {
        let all: Vec<Line> = lines(&s).collect();
        let mut expected = Vec::new();
        let mut run: Option<(usize, usize, usize)> = None;
        for (i, l) in all.iter().enumerate() {
            if is_blank(l.full) {
                expected.extend(run.take());
            } else {
                run = Some(match run {
                    Some((st, _, _)) => (st, l.end(), i + 1),
                    None => (l.start, l.end(), i + 1),
                });
            }
        }
        expected.extend(run);
        let got: Vec<(usize, usize, usize)> =
            blocks(&s).map(|b| (b.source.start, b.source.end, b.line)).collect();
        prop_assert_eq!(got, expected);
    }

    #[test]
    fn decided_ascii_ints_agree_with_rust(s in "[ \t\n\\x{0b}\\x{0c}\r]{0,3}[+-]?[0-9]{1,19}[ \t]{0,3}") {
        match py_int(&s) {
            IntResult::Int(v) => prop_assert_eq!(Ok(v), s.trim().parse::<i64>()),
            IntResult::NeedsPython => prop_assert!(s.trim().parse::<i64>().is_err()),
            IntResult::NotInt => prop_assert!(false, "NotInt for {:?}", s),
        }
    }

    #[test]
    fn time_text_round_trips(o in 0i64..=i64::MAX) {
        let mut text = String::new();
        push_time(&mut text, o);
        prop_assert_eq!(time_from_string(&text), TimeParse::Ordinal(o));
    }

    #[test]
    fn canonical_cue_round_trips(
        index in any::<i64>(),
        start in 0i64..400_000_000_000,
        end in 0i64..400_000_000_000,
        position in "([A-Za-z0-9:%]{1,8}( {1,2}[A-Za-z0-9:%]{1,8}){0,3})?",
        text in prop::collection::vec("[ ]{0,2}[A-Za-z0-9<>/{}\\\\é.!?]{1,20}", 0..4),
        eol in prop_oneof![Just("\n"), Just("\r\n"), Just("\r")],
    ) {
        let text = text.join("\n");
        let parts = ItemParts { index: IndexOut::Int(index), start, end, position: &position, text: &text };
        let mut out = String::new();
        write_item(&mut out, &parts, eol);
        let bl: Vec<Block> = blocks(&out).collect();
        prop_assert_eq!(bl.len(), 1);
        let text_lines = if text.is_empty() { 0 } else { text.split('\n').count() };
        prop_assert_eq!(bl[0].line, 2 + text_lines);
        let out = &out[bl[0].source.clone()];
        let c = parse_cue(out).expect("a canonical cue parses");
        prop_assert_eq!(&c.index, &IndexField::Int(index));
        prop_assert_eq!(&c.start, &TimeField::Ordinal(start));
        prop_assert_eq!(&c.end, &TimeField::Ordinal(end));
        prop_assert_eq!(&out[c.position.clone()], position.as_str());
        prop_assert_eq!(text_of(out, &c.text), text.as_str());
        let mut again = String::new();
        write_item(&mut again, &parts, eol);
        prop_assert!(again.starts_with(out));
    }
}
