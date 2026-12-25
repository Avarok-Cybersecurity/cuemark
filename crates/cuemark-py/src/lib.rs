//! cuemark._cuemark: the PyO3 binding of cuemark-core (docs/design/02-architecture.md).
//!
//! The Python package registers its classes once ([`classes::register`]); the functions here
//! then parse, render and shift with the core and build the package's own Python objects.
#![forbid(unsafe_code)]

mod build;
mod classes;
mod parse;
mod render;
mod shift;

use pyo3::prelude::*;

#[pymodule]
fn _cuemark(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(classes::register, m)?)?;
    m.add_function(wrap_pyfunction!(parse::parse_text, m)?)?;
    m.add_function(wrap_pyfunction!(render::render_text, m)?)?;
    m.add_function(wrap_pyfunction!(render::write_items, m)?)?;
    m.add_function(wrap_pyfunction!(shift::shift_items, m)?)?;
    Ok(())
}
