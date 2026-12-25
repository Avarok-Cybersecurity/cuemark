//! `str(SubRipItem)` (05-serialisation §1) and one cue of `write_into` (§2).

use crate::space::is_blank;
use crate::time::{push_padded, push_time};
use alloc::string::String;

/// The `index` attribute as `%s` prints it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum IndexOut<'a> {
    /// `None` prints `None`.
    None,
    /// An int prints in decimal.
    Int(i64),
    /// A str prints verbatim.
    Str(&'a str),
}

/// What `str(item)` reads from an exact `SubRipItem` with int ordinals and str fields.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ItemParts<'a> {
    /// The `index` attribute.
    pub index: IndexOut<'a>,
    /// `start.ordinal`.
    pub start: i64,
    /// `end.ordinal`.
    pub end: i64,
    /// The `position` attribute.
    pub position: &'a str,
    /// The `text` attribute.
    pub text: &'a str,
}

/// Appends `str(item)`: `'%s\n%s --> %s%s\n%s\n' % (index, start, end, position_part, text)`,
/// where `position_part` is `' ' + position` unless `position.strip()` is empty.
pub fn render_item(out: &mut String, item: &ItemParts<'_>) {
    emit(out, item, None);
}

/// Appends what `write_into` writes for one item: `r = str(item).replace('\n', eol)`, then
/// `eol` unless `r` already ends with `eol` twice.
///
/// 05-serialisation §2 states an unconditional trailing `eol`, but the recorded outputs show
/// none after an item whose text is empty or ends with `'\n'` (golden `file_from_string`,
/// `file_save`), and the chapter's own non-item example (`'x\n\n'`) agrees. Whether the test is
/// made on `r` or on `str(item)` is not distinguished by any recorded case; `r` is used.
pub fn write_item(out: &mut String, item: &ItemParts<'_>, eol: &str) {
    let start = out.len();
    if eol == "\n" {
        emit(out, item, None);
    } else {
        emit(out, item, Some(eol));
    }
    let written = &out[start..];
    let blank_line_ends_it = written
        .strip_suffix(eol)
        .is_some_and(|rest| rest.ends_with(eol));
    if !blank_line_ends_it {
        out.push_str(eol);
    }
}

fn emit(out: &mut String, item: &ItemParts<'_>, eol: Option<&str>) {
    let nl = eol.unwrap_or("\n");
    match item.index {
        IndexOut::None => out.push_str("None"),
        IndexOut::Int(v) => {
            if v < 0 {
                out.push('-');
            }
            push_padded(out, v.unsigned_abs(), 1);
        }
        IndexOut::Str(s) => push_replacing(out, s, eol),
    }
    out.push_str(nl);
    push_time(out, item.start);
    out.push_str(" --> ");
    push_time(out, item.end);
    if !is_blank(item.position) {
        out.push(' ');
        push_replacing(out, item.position, eol);
    }
    out.push_str(nl);
    push_replacing(out, item.text, eol);
    out.push_str(nl);
}

/// Appends `s`, with every `\n` replaced by `eol` when one is given.
fn push_replacing(out: &mut String, s: &str, eol: Option<&str>) {
    let Some(eol) = eol else {
        out.push_str(s);
        return;
    };
    let mut parts = s.split('\n');
    if let Some(first) = parts.next() {
        out.push_str(first);
    }
    for part in parts {
        out.push_str(eol);
        out.push_str(part);
    }
}
