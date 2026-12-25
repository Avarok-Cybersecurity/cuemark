//! `write_into` and `save` rendering (05-serialisation §1-§2) for exact items.

use crate::classes::{self, Classes};
use cuemark_core::{render_item, write_item, IndexOut, ItemParts};
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::{PyInt, PyList, PyString};
use std::borrow::Cow;

/// The owned views of one exact item that [`ItemParts`] borrows.
struct Fields<'a> {
    index: Option<Cow<'a, str>>,
    index_int: Option<i64>,
    start: i64,
    end: i64,
    position: Cow<'a, str>,
    text: Cow<'a, str>,
}

impl Fields<'_> {
    fn parts(&self) -> ItemParts<'_> {
        let index = match (&self.index, self.index_int) {
            (Some(s), _) => IndexOut::Str(s),
            (None, Some(v)) => IndexOut::Int(v),
            (None, None) => IndexOut::None,
        };
        ItemParts {
            index,
            start: self.start,
            end: self.end,
            position: &self.position,
            text: &self.text,
        }
    }
}

/// An exact str's UTF-8 text, or `None` for anything else (subclasses, lone surrogates).
fn exact_str<'a>(value: &'a Bound<'_, PyAny>) -> Option<Cow<'a, str>> {
    let s = value.cast_exact::<PyString>().ok()?;
    s.to_cow().ok()
}

/// An exact int that fits `i64`.
fn exact_i64(value: &Bound<'_, PyAny>) -> Option<i64> {
    if !value.is_exact_instance_of::<PyInt>() {
        return None;
    }
    value.extract::<i64>().ok()
}

/// The ordinal of an exact `SubRipTime` with an int ordinal and the class's format pattern.
fn time_ordinal(c: &Classes, time: &Bound<'_, PyAny>) -> PyResult<Option<i64>> {
    let py = time.py();
    if !time.get_type().is(c.time.bind(py)) {
        return Ok(None);
    }
    if !time
        .getattr(intern!(py, "TIME_PATTERN"))?
        .is(c.time_pattern.bind(py))
    {
        return Ok(None);
    }
    Ok(exact_i64(&time.getattr(intern!(py, "ordinal"))?))
}

/// Reads an element `str()` would format through the core, or `None` if it is not an exact
/// `SubRipItem` with exact `SubRipTime` times, int ordinals and exact str fields.
fn with_fields<R>(
    c: &Classes,
    item: &Bound<'_, PyAny>,
    f: impl FnOnce(&Fields<'_>) -> R,
) -> PyResult<Option<R>> {
    let py = item.py();
    if !item.get_type().is(c.item.bind(py))
        || !item
            .getattr(intern!(py, "ITEM_PATTERN"))?
            .is(c.item_pattern.bind(py))
    {
        return Ok(None);
    }
    let index = item.getattr(intern!(py, "index"))?;
    let (start, end) = (
        item.getattr(intern!(py, "start"))?,
        item.getattr(intern!(py, "end"))?,
    );
    let (position, text) = (
        item.getattr(intern!(py, "position"))?,
        item.getattr(intern!(py, "text"))?,
    );
    let (index_str, index_int) = if index.is_none() {
        (None, None)
    } else if let Some(v) = exact_i64(&index) {
        (None, Some(v))
    } else {
        match exact_str(&index) {
            Some(s) => (Some(s), None),
            None => return Ok(None),
        }
    };
    let (Some(start), Some(end)) = (time_ordinal(c, &start)?, time_ordinal(c, &end)?) else {
        return Ok(None);
    };
    let (Some(position), Some(text)) = (exact_str(&position), exact_str(&text)) else {
        return Ok(None);
    };
    let fields = Fields {
        index: index_str,
        index_int,
        start,
        end,
        position,
        text,
    };
    Ok(Some(f(&fields)))
}

/// `render_text(items, eol) -> str | None`: everything `write_into` would write for the list
/// `items`, joined, when every element is an exact item; otherwise `None`.
#[pyfunction]
pub fn render_text(
    py: Python<'_>,
    items: &Bound<'_, PyList>,
    eol: &Bound<'_, PyString>,
) -> PyResult<Option<String>> {
    let c = classes::get(py)?;
    let Ok(eol) = eol.to_cow() else {
        return Ok(None);
    };
    let mut out = String::new();
    for item in items.iter() {
        let done = with_fields(c, &item, |f| write_item(&mut out, &f.parts(), &eol))?;
        if done.is_none() {
            return Ok(None);
        }
    }
    Ok(Some(out))
}

/// `write_items(output_file, items, eol)`: `write_into`'s loop with the same `write` calls.
/// `items` is iterated live and each element is rendered just before its write, so writers
/// and `__str__` methods with side effects see what they would see in the pure seam. Exact
/// items go through the core; other elements through `str(element).replace('\n', eol)` and
/// Python's `endswith`, as the seam does.
#[pyfunction]
pub fn write_items(
    py: Python<'_>,
    output_file: &Bound<'_, PyAny>,
    items: &Bound<'_, PyAny>,
    eol: &Bound<'_, PyString>,
) -> PyResult<()> {
    let c = classes::get(py)?;
    let write = intern!(py, "write");
    let blank_line = eol.call_method1(intern!(py, "__mul__"), (2,))?;
    let eol_text = eol.to_cow().ok();
    let blank_text = eol_text.as_ref().map(|e| e.repeat(2));
    let str_type = py.get_type::<PyString>();
    let mut chunk = String::new();
    for item in items.try_iter()? {
        let item = item?;
        if let (Some(e), Some(blank)) = (&eol_text, &blank_text) {
            let rendered = with_fields(c, &item, |f| {
                chunk.clear();
                render_item(&mut chunk, &f.parts());
                if e != "\n" {
                    chunk = chunk.replace('\n', e);
                }
            })?;
            if rendered.is_some() {
                output_file.call_method1(write, (PyString::new(py, &chunk),))?;
                if !chunk.ends_with(blank.as_str()) {
                    output_file.call_method1(write, (eol,))?;
                }
                continue;
            }
        }
        let rendered = str_type
            .call1((&item,))?
            .call_method1(intern!(py, "replace"), ("\n", eol))?;
        output_file.call_method1(write, (&rendered,))?;
        let ends = rendered.call_method1(intern!(py, "endswith"), (&blank_line,))?;
        if !ends.is_truthy()? {
            output_file.call_method1(write, (eol,))?;
        }
    }
    Ok(())
}
