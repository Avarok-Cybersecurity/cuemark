//! The Python classes the binding builds and recognises, registered once by the package.

use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;
use pyo3::sync::PyOnceLock;
use pyo3::types::PyType;

/// What `cuemark.srtfile` registers: the item and time classes, the two parse errors, and
/// the class-level format patterns `str()` reads (an instance attribute of the same name
/// shadows them, which the renderer detects by identity).
pub struct Classes {
    pub time: Py<PyType>,
    pub item: Py<PyType>,
    pub invalid_item: Py<PyType>,
    pub invalid_time_string: Py<PyType>,
    pub object_new: Py<PyAny>,
    pub time_pattern: Py<PyAny>,
    pub item_pattern: Py<PyAny>,
}

static CLASSES: PyOnceLock<Classes> = PyOnceLock::new();

/// `register(SubRipTime, SubRipItem, InvalidItem, InvalidTimeString)`. Registering the same
/// classes again is a no-op; other classes are refused.
#[pyfunction]
pub fn register(
    py: Python<'_>,
    time: Bound<'_, PyType>,
    item: Bound<'_, PyType>,
    invalid_item: Bound<'_, PyType>,
    invalid_time_string: Bound<'_, PyType>,
) -> PyResult<()> {
    if let Some(known) = CLASSES.get(py) {
        let same = known.time.bind(py).is(&time)
            && known.item.bind(py).is(&item)
            && known.invalid_item.bind(py).is(&invalid_item)
            && known.invalid_time_string.bind(py).is(&invalid_time_string);
        return if same {
            Ok(())
        } else {
            Err(PyRuntimeError::new_err(
                "cuemark._cuemark is already registered with other classes",
            ))
        };
    }
    let object_new = py
        .get_type::<pyo3::types::PyAny>()
        .getattr(pyo3::intern!(py, "__new__"))?;
    let classes = Classes {
        time_pattern: time.getattr("TIME_PATTERN")?.unbind(),
        item_pattern: item.getattr("ITEM_PATTERN")?.unbind(),
        time: time.unbind(),
        item: item.unbind(),
        invalid_item: invalid_item.unbind(),
        invalid_time_string: invalid_time_string.unbind(),
        object_new: object_new.unbind(),
    };
    CLASSES
        .set(py, classes)
        .map_err(|_| PyRuntimeError::new_err("cuemark._cuemark registered concurrently"))
}

/// The registered classes, or a RuntimeError before `register`.
pub fn get(py: Python<'_>) -> PyResult<&Classes> {
    CLASSES
        .get(py)
        .ok_or_else(|| PyRuntimeError::new_err("cuemark._cuemark: register() was not called"))
}
