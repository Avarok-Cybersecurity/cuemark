//! Typed-value helpers and expectations for the golden replay (golden-format.md §2).
use cuemark_core::*;
use serde_json::{json, Value};
use std::fmt;

#[derive(Default)]
pub struct Tally {
    pub cases: usize,
    pub matched: usize,
    pub partial: usize,
    pub needs_python: usize,
    pub skipped: usize,
    pub mismatched: usize,
}

impl Tally {
    pub fn decided(&self) -> usize {
        self.matched + self.partial
    }
    pub fn skip(&mut self) -> Result<(), String> {
        self.cases += 1;
        self.skipped += 1;
        Ok(())
    }
    pub fn needs_python(&mut self) -> Result<(), String> {
        self.cases += 1;
        self.needs_python += 1;
        Ok(())
    }
    pub fn matched(&mut self) -> Result<(), String> {
        self.cases += 1;
        self.matched += 1;
        Ok(())
    }
    pub fn partial(&mut self) -> Result<(), String> {
        self.cases += 1;
        self.partial += 1;
        Ok(())
    }
    pub fn check(&mut self, r: Result<(), String>) -> Result<(), String> {
        r?;
        self.matched()
    }
}

impl fmt::Display for Tally {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "cases {:4}  decided+matched {:4}  partly-Python (decided fields matched) {:3}  NeedsPython {:3}  not core-runnable {:3}  mismatched {}",
            self.cases + self.mismatched, self.matched, self.partial, self.needs_python, self.skipped, self.mismatched
        )
    }
}

pub fn load_cases() -> Vec<Value> {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/../../docs/spec/golden.jsonl");
    let text = std::fs::read_to_string(path).expect("golden.jsonl is readable");
    let cases: Vec<Value> = text
        .lines()
        .map(|l| serde_json::from_str(l).expect("valid JSON"))
        .collect();
    assert_eq!(cases.len(), 4397);
    cases
}

pub fn typed_str(v: &Value) -> Option<&str> {
    (v["t"] == "str").then(|| v["v"].as_str()).flatten()
}

pub fn int(v: i64) -> Value {
    json!({"t": "int", "v": v})
}

pub fn strv(s: &str) -> Value {
    json!({"t": "str", "v": s})
}

pub fn expect_eq(want: &Value, got: &Value) -> Result<(), String> {
    if want == got {
        Ok(())
    } else {
        Err(format!("expected {want}, got {got}"))
    }
}

/// Every key of `got` equals the same key of `want` (extra keys such as `message` ignored).
pub fn expect_subset(want: &Value, got: &Value) -> Result<(), String> {
    for (k, v) in got.as_object().expect("object") {
        expect_eq(&want[k], v)?;
    }
    Ok(())
}

pub fn expect_error(case: &Value, kind: &str) -> Result<(), String> {
    let got = json!({"type": kind, "args": []});
    let want = case["expect"]
        .get("error")
        .ok_or_else(|| format!("expected success, core says {kind}"))?;
    expect_subset(want, &got)
}

pub fn check_tinfo(want: &Value, ordinal: i64) -> Result<(), String> {
    let [h, m, s, ms] = components(ordinal);
    let mut text = String::new();
    push_time(&mut text, ordinal);
    let got = json!({
        "ordinal": int(ordinal),
        "repr": format!("SubRipTime({h}, {m}, {s}, {ms})"),
        "str": text,
        "parts": [int(h), int(m), int(s), int(ms)],
    });
    expect_eq(want, &got)
}

pub fn fully_decided(cue: &Cue) -> bool {
    !matches!(cue.index, IndexField::NeedsPython(_))
        && !matches!(cue.start, TimeField::NeedsPython(_))
        && !matches!(cue.end, TimeField::NeedsPython(_))
}

fn ordinal(f: &TimeField) -> Option<i64> {
    match f {
        TimeField::Ordinal(v) => Some(*v),
        TimeField::NeedsPython(_) => None,
    }
}

/// The item's parts for rendering, and whether every field was decided.
pub fn parts<'a>(src: &'a str, cue: &'a Cue) -> (ItemParts<'a>, bool) {
    let index = match &cue.index {
        IndexField::None => IndexOut::None,
        IndexField::Int(v) => IndexOut::Int(*v),
        IndexField::Str(r) | IndexField::NeedsPython(r) => IndexOut::Str(&src[r.clone()]),
    };
    let text = match &cue.text {
        Text::Slice(r) => &src[r.clone()],
        Text::Owned(s) => s.as_str(),
    };
    let p = ItemParts {
        index,
        start: ordinal(&cue.start).unwrap_or(0),
        end: ordinal(&cue.end).unwrap_or(0),
        position: &src[cue.position.clone()],
        text,
    };
    (p, fully_decided(cue))
}

/// Checks the decided fields of `cue` against an iinfo; returns whether all were decided.
pub fn check_item(src: &str, cue: &Cue, want: &Value) -> Result<bool, String> {
    let (p, decided) = parts(src, cue);
    let index = match p.index {
        IndexOut::None => json!({"t": "none"}),
        IndexOut::Int(v) => int(v),
        IndexOut::Str(s) => strv(s),
    };
    if !matches!(cue.index, IndexField::NeedsPython(_)) {
        expect_eq(&want["index"], &index)?;
    }
    for (key, f) in [("start", &cue.start), ("end", &cue.end)] {
        if let Some(v) = ordinal(f) {
            check_tinfo(&want[key], v)?;
        }
    }
    expect_eq(&want["position"], &Value::String(p.position.into()))?;
    expect_eq(&want["text"], &Value::String(p.text.into()))?;
    if decided {
        let mut out = String::new();
        render_item(&mut out, &p);
        expect_eq(&want["str"], &Value::String(out))?;
    }
    Ok(decided)
}

/// `_guess_eol` on POSIX (04-parsing §5).
pub fn guess_eol(src: &str) -> &'static str {
    match lines(src).next().map(|l| l.terminator()) {
        Some("\r\n") => "\r\n",
        Some("\r") => "\r",
        _ => "\n",
    }
}

/// The three ERROR_LOG writes (04-parsing §4).
pub fn log_writes(kind: &str, line: usize, source: &str) -> [Value; 3] {
    let bytes: Vec<u8> = source
        .chars()
        .map(|c| if c.is_ascii() { c as u8 } else { b'?' })
        .collect();
    [
        strv(&format!("PySRT-{kind}(line {line}): \n")),
        json!({"t": "bytes", "b64": base64(&bytes)}),
        strv("\n"),
    ]
}

fn base64(data: &[u8]) -> String {
    const A: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::new();
    for chunk in data.chunks(3) {
        let n = chunk
            .iter()
            .enumerate()
            .fold(0u32, |acc, (i, &b)| acc | u32::from(b) << (16 - 8 * i));
        for i in 0..4 {
            if i <= chunk.len() {
                out.push(A[(n >> (18 - 6 * i) & 63) as usize] as char);
            } else {
                out.push('=');
            }
        }
    }
    out
}
