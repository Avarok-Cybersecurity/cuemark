//! Items and times built in their final state: `object.__new__(cls)` and the attributes set in
//! the order the constructors set them (time: ordinal; item: index, start, end, position,
//! text), so `vars()` and the instance layout match objects made by `__init__`.

use crate::classes::Classes;
use cuemark_core::{IndexField, Text};
use pyo3::exceptions::PyValueError;
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::{PyInt, PyString, PyTuple, PyType};

/// Builds the objects of one parse; holds the borrowed classes.
pub struct Builder<'py> {
    py: Python<'py>,
    object_new: Bound<'py, PyAny>,
    /// `(SubRipTime,)` and `(SubRipItem,)`, built once: the arguments of every `__new__` call.
    time_args: Bound<'py, PyTuple>,
    item_args: Bound<'py, PyTuple>,
    int: Bound<'py, PyType>,
}

/// The fields of one cue whose times are known ints.
pub struct ItemFields<'s> {
    pub index: &'s IndexField,
    pub start: i64,
    pub end: i64,
    pub position: &'s str,
    pub text: &'s Text,
}

impl<'py> Builder<'py> {
    pub fn new(py: Python<'py>, classes: &Classes) -> PyResult<Self> {
        Ok(Builder {
            py,
            object_new: classes.object_new.bind(py).clone(),
            time_args: PyTuple::new(py, [classes.time.bind(py)])?,
            item_args: PyTuple::new(py, [classes.item.bind(py)])?,
            int: py.get_type::<PyInt>(),
        })
    }

    /// A `SubRipTime` whose `ordinal` is `ordinal`.
    pub fn time(&self, ordinal: i64) -> PyResult<Bound<'py, PyAny>> {
        let time = self.object_new.call1(&self.time_args)?;
        time.setattr(intern!(self.py, "ordinal"), ordinal)?;
        Ok(time)
    }

    /// The `index` attribute: `int(line)`, or the line when that raises `ValueError`.
    fn index(&self, field: &IndexField, block: &str) -> PyResult<Bound<'py, PyAny>> {
        Ok(match field {
            IndexField::None => self.py.None().into_bound(self.py),
            IndexField::Int(v) => v.into_pyobject(self.py)?.into_any(),
            IndexField::Str(r) => PyString::new(self.py, &block[r.clone()]).into_any(),
            IndexField::NeedsPython(r) => {
                let line = PyString::new(self.py, &block[r.clone()]);
                match self.int.call1((&line,)) {
                    Ok(v) => v,
                    Err(e) if e.is_instance_of::<PyValueError>(self.py) => line.into_any(),
                    Err(e) => return Err(e),
                }
            }
        })
    }

    /// A `SubRipItem` with the given fields; `block` is the text the ranges point into.
    pub fn item(&self, f: &ItemFields<'_>, block: &str) -> PyResult<Bound<'py, PyAny>> {
        let py = self.py;
        let index = self.index(f.index, block)?;
        let item = self.object_new.call1(&self.item_args)?;
        item.setattr(intern!(py, "index"), index)?;
        item.setattr(intern!(py, "start"), self.time(f.start)?)?;
        item.setattr(intern!(py, "end"), self.time(f.end)?)?;
        item.setattr(intern!(py, "position"), PyString::new(py, f.position))?;
        let text = match f.text {
            Text::Slice(r) => PyString::new(py, &block[r.clone()]),
            Text::Owned(s) => PyString::new(py, s),
        };
        item.setattr(intern!(py, "text"), text)?;
        Ok(item)
    }
}
