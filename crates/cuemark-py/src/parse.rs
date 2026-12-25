//! `parse_text`: every block of a text, in order, as an item or a marker for the Python layer.

use crate::build::{Builder, ItemFields};
use crate::classes;
use cuemark_core::{blocks, parse_cue, CueError, TimeField};
use pyo3::prelude::*;
use pyo3::types::{PyList, PyString, PyTuple};

/// `parse_text(text) -> (results, markers) | None`.
///
/// `results` has one element per block of `text` (04-parsing §2), in order: a finished
/// `SubRipItem`, or a tuple `(kind, line, source)` where `kind` is `InvalidItem` or
/// `InvalidTimeString` (the block raised that) or `None` (only Python can parse the block),
/// `line` the block's reported line number and `source` its text. `markers` counts the
/// tuples. `None` is returned when `text` cannot be encoded as UTF-8 (lone surrogates).
#[pyfunction]
pub fn parse_text<'py>(
    py: Python<'py>,
    text: &Bound<'py, PyString>,
) -> PyResult<Option<(Bound<'py, PyList>, usize)>> {
    let Ok(src) = text.to_cow() else {
        return Ok(None);
    };
    let classes = classes::get(py)?;
    let builder = Builder::new(py, classes)?;
    let results = PyList::empty(py);
    let mut markers = 0;
    let none = py.None().into_bound(py);
    for block in blocks(&src) {
        let source = &src[block.source.clone()];
        let kind = match parse_cue(source) {
            Ok(cue) => match (&cue.start, &cue.end) {
                (TimeField::Ordinal(start), TimeField::Ordinal(end)) => {
                    let fields = ItemFields {
                        index: &cue.index,
                        start: *start,
                        end: *end,
                        position: &source[cue.position.clone()],
                        text: &cue.text,
                    };
                    results.append(builder.item(&fields, source)?)?;
                    continue;
                }
                _ => none.clone(),
            },
            Err(CueError::InvalidItem) => classes.invalid_item.bind(py).clone().into_any(),
            Err(CueError::InvalidTimeString) => {
                classes.invalid_time_string.bind(py).clone().into_any()
            }
            Err(CueError::NeedsPython) => none.clone(),
        };
        let marker = PyTuple::new(
            py,
            [
                kind,
                block.line.into_pyobject(py)?.into_any(),
                PyString::new(py, source).into_any(),
            ],
        )?;
        results.append(marker)?;
        markers += 1;
    }
    Ok(Some((results, markers)))
}
