//! Replays the golden cases the core can run on its own (docs/spec/golden.jsonl).
//!
//! A case the core decides must match exactly; a case it hands to Python (`NeedsPython`) is
//! counted. `cargo test -p cuemark-core --test golden -- --nocapture` prints the tallies.
mod golden_support;

use cuemark_core::*;
use golden_support::*;
use serde_json::Value;

fn time_from_string_case(case: &Value, t: &mut Tally) -> Result<(), String> {
    let Some(s) = typed_str(&case["args"]["s"]) else {
        return t.skip();
    };
    match time_from_string(s) {
        TimeParse::NeedsPython => t.needs_python(),
        TimeParse::Invalid => t.check(expect_error(case, "InvalidTimeString")),
        TimeParse::Ordinal(v) => t.check(check_tinfo(&case["expect"]["ok"], v)),
    }
}

fn parse_int_case(case: &Value, t: &mut Tally) -> Result<(), String> {
    let Some(s) = typed_str(&case["args"]["s"]) else {
        return t.skip();
    };
    match parse_int(s) {
        IntResult::Int(v) => t.check(expect_eq(&case["expect"]["ok"], &int(v))),
        IntResult::NeedsPython => t.needs_python(),
        IntResult::NotInt => Err("parse_int returned NotInt".into()),
    }
}

fn split_case(case: &Value, t: &mut Tally) -> Result<(), String> {
    let Some(line) = typed_str(&case["args"]["line"]) else {
        return t.skip();
    };
    let got = match split_timestamps(line) {
        None => return t.check(expect_error(case, "InvalidItem")),
        Some(p) => [&line[p.start], &line[p.end], &line[p.position]],
    };
    let list =
        serde_json::json!({"t": "list", "v": got.iter().map(|s| strv(s)).collect::<Vec<_>>()});
    t.check(expect_eq(&case["expect"]["ok"], &list))
}

fn item_case(case: &Value, t: &mut Tally) -> Result<(), String> {
    let Some(src) = typed_str(&case["args"]["s"]) else {
        return t.skip();
    };
    match parse_cue(src) {
        Err(CueError::NeedsPython) => t.needs_python(),
        Err(CueError::InvalidItem) => t.check(expect_error(case, "InvalidItem")),
        Err(CueError::InvalidTimeString) => t.check(expect_error(case, "InvalidTimeString")),
        Ok(cue) => {
            let exp = case["expect"]
                .get("ok")
                .ok_or("expected an error, core parsed a cue")?;
            let decided = check_item(src, &cue, exp)?;
            if decided {
                t.matched()
            } else {
                t.partial()
            }
        }
    }
}

enum Policy {
    Pass,
    Log,
    Raise,
}

fn policy(kwargs: &Value) -> Result<Policy, ()> {
    let Some(map) = kwargs.as_object() else {
        return Ok(Policy::Pass);
    };
    if map.keys().any(|k| k != "error_handling") {
        return Err(());
    }
    let v = &map.get("error_handling").cloned().unwrap_or(Value::Null);
    let n = match v["t"].as_str() {
        Some("int") => v["v"].as_i64(),
        Some("bool") => v["v"].as_bool().map(i64::from),
        _ => None,
    };
    Ok(match n {
        Some(1) => Policy::Log,
        Some(2) => Policy::Raise,
        _ => Policy::Pass,
    })
}

fn file_case(case: &Value, t: &mut Tally) -> Result<(), String> {
    let Some(src) = typed_str(&case["args"]["s"]) else {
        return t.skip();
    };
    let Ok(policy) = policy(&case["args"]["kwargs"]) else {
        return t.skip();
    };
    let exp = &case["expect"]["ok"];
    let mut items = Vec::new();
    let mut writes = Vec::new();
    for block in blocks(src) {
        let source = &src[block.source.clone()];
        let kind = match parse_cue(source) {
            Ok(cue) if !fully_decided(&cue) => return t.needs_python(),
            Ok(cue) => {
                items.push((block.source.start, cue));
                continue;
            }
            Err(CueError::NeedsPython) => return t.needs_python(),
            Err(CueError::InvalidItem) => "InvalidItem",
            Err(CueError::InvalidTimeString) => "InvalidTimeString",
        };
        match policy {
            Policy::Pass => {}
            Policy::Raise => {
                let raised = serde_json::json!({"type": kind, "args": [int(block.line as i64), strv(source)]});
                expect_subset(&exp["raised"], &raised)?;
                return t.check(expect_eq(&exp["stderr_writes"], &Value::Array(writes)));
            }
            Policy::Log => writes.extend(log_writes(kind, block.line, source)),
        }
    }
    expect_eq(&exp["stderr_writes"], &Value::Array(writes))?;
    let file = &exp["file"];
    let want_items = file["items"].as_array().ok_or("no items in expectation")?;
    if want_items.len() != items.len() {
        return Err(format!(
            "{} items, expected {}",
            items.len(),
            want_items.len()
        ));
    }
    for ((offset, cue), want) in items.iter().zip(want_items) {
        check_item(&src[*offset..], cue, want)?;
    }
    let eol = guess_eol(src);
    expect_eq(&file["eol"], &Value::String(eol.into()))?;
    let mut out = String::new();
    for (offset, cue) in &items {
        write_item(&mut out, &parts(&src[*offset..], cue).0, eol);
    }
    t.check(expect_eq(&file["write_into"], &Value::String(out)))
}

#[test]
fn golden_cases_the_core_decides_match_exactly() {
    type Runner = fn(&Value, &mut Tally) -> Result<(), String>;
    let groups: [(&str, Runner); 5] = [
        ("time.from_string", time_from_string_case),
        ("time.parse_int", parse_int_case),
        ("item.split_timestamps", split_case),
        ("item.from_string", item_case),
        ("file.from_string", file_case),
    ];
    let cases = load_cases();
    let mut failures = Vec::new();
    for (op, run) in groups {
        let mut tally = Tally::default();
        for case in cases.iter().filter(|c| c["op"] == op) {
            if let Err(e) = run(case, &mut tally) {
                failures.push(format!("{}: {e}", case["id"]));
                tally.mismatched += 1;
            }
        }
        println!("{op:24} {tally}");
        assert!(tally.decided() > 0, "{op}: the core decided no case");
    }
    assert!(
        failures.is_empty(),
        "{} mismatches:\n{}",
        failures.len(),
        failures.join("\n")
    );
}
