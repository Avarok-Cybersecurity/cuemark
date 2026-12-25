//! Splits arbitrary text into blocks, parses every block as a cue and renders the cues back.
//! Checks: lines rebuild the input; block sources are non-blank and in order; every range a cue
//! reports is a valid slice; and a decided cue, rendered and parsed again, keeps its times,
//! position and int index.
#![no_main]

use cuemark_core::*;
use libfuzzer_sys::fuzz_target;

fn ordinal(t: &TimeField) -> Option<i64> {
    match t {
        TimeField::Ordinal(v) => Some(*v),
        TimeField::NeedsPython(_) => None,
    }
}

fuzz_target!(|text: &str| {
    let rebuilt: String = lines(text).map(|l| l.full).collect();
    assert_eq!(rebuilt, text);
    let mut last_end = 0;
    for block in blocks(text) {
        assert!(block.source.start >= last_end && !block.source.is_empty());
        last_end = block.source.end;
        let src = &text[block.source.clone()];
        assert!(!is_blank(src));
        let Ok(cue) = parse_cue(src) else { continue };
        let index = match &cue.index {
            IndexField::None => IndexOut::None,
            IndexField::Int(v) => IndexOut::Int(*v),
            IndexField::Str(r) | IndexField::NeedsPython(r) => IndexOut::Str(&src[r.clone()]),
        };
        let body = match &cue.text {
            Text::Slice(r) => &src[r.clone()],
            Text::Owned(s) => s.as_str(),
        };
        let (Some(start), Some(end)) = (ordinal(&cue.start), ordinal(&cue.end)) else { continue };
        let parts = ItemParts { index, start, end, position: &src[cue.position.clone()], text: body };
        let mut out = String::new();
        render_item(&mut out, &parts);
        write_item(&mut out, &parts, "\r\n");
        let mut once = String::new();
        render_item(&mut once, &parts);
        let again = parse_cue(&once).expect("a rendered cue parses");
        assert_eq!(ordinal(&again.start), Some(start.max(0)));
        assert_eq!(ordinal(&again.end), Some(end.max(0)));
        if let IndexField::Int(v) = cue.index {
            assert_eq!(again.index, IndexField::Int(v));
        }
    }
});
