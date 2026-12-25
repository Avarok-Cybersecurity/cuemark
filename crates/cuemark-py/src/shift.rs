//! `SubRipFile.shift` for lists of exact items with int ordinals (06-editing).

use crate::classes;
use pyo3::intern;
use pyo3::prelude::*;
use pyo3::types::{PyFloat, PyInt, PyList};
use std::collections::HashMap;

/// The `ratio` keyword: `time *= ratio` runs `ordinal = int(round(ordinal * ratio))` first.
#[derive(Clone, Copy)]
enum Ratio {
    None,
    Int(i64),
    Float(f64),
}

impl Ratio {
    /// `int(round(ordinal * ratio))` for an int ordinal, or `None` when Python would leave
    /// `i64` or raise (an infinite or NaN product).
    fn apply(self, ordinal: i64) -> Option<i64> {
        match self {
            Ratio::None => Some(ordinal),
            Ratio::Int(r) => ordinal.checked_mul(r),
            Ratio::Float(r) => {
                // int * float converts the int to the nearest double (ties to even), as
                // Python does; round() of a float is round-half-even to an int.
                let product = (ordinal as f64) * r;
                if !product.is_finite() {
                    return None;
                }
                let rounded = product.round_ties_even();
                // 2**63 is exactly representable; anything at or beyond it leaves i64.
                const LIMIT: f64 = 9_223_372_036_854_775_808.0;
                (-LIMIT..LIMIT).contains(&rounded).then_some(rounded as i64)
            }
        }
    }

    fn from_py(ratio: Option<&Bound<'_, PyAny>>) -> Option<Ratio> {
        let Some(ratio) = ratio else {
            return Some(Ratio::None);
        };
        if ratio.is_exact_instance_of::<PyFloat>() {
            return ratio.extract::<f64>().ok().map(Ratio::Float);
        }
        if ratio.is_exact_instance_of::<PyInt>() {
            return ratio.extract::<i64>().ok().map(Ratio::Int);
        }
        None
    }
}

/// One time object, the number of times it is shifted, and its ordinal.
struct Slot<'py> {
    time: Bound<'py, PyAny>,
    count: usize,
    ordinal: i64,
}

/// The ordinal of an exact `SubRipTime` whose ordinal is an int that fits `i64`.
fn ordinal_of(time: &Bound<'_, PyAny>, time_cls: &Bound<'_, PyAny>) -> Option<i64> {
    if !time.get_type().is(time_cls) {
        return None;
    }
    let ordinal = time.getattr(intern!(time.py(), "ordinal")).ok()?;
    if !ordinal.is_exact_instance_of::<PyInt>() {
        return None;
    }
    ordinal.extract::<i64>().ok()
}

/// `shift_items(items, delta, ratio) -> bool`: `item.shift(milliseconds=delta, ratio=ratio)`
/// for every element (each time: ratio first, then `+= delta`; a time shared by several
/// places moves once per place), when every element is an exact `SubRipItem` holding exact
/// `SubRipTime` objects with int ordinals and no result leaves `i64`. Otherwise returns False
/// without having changed anything. `ratio` is `None` when the keyword was not given.
#[pyfunction]
#[pyo3(signature = (items, delta, ratio))]
pub fn shift_items(
    py: Python<'_>,
    items: &Bound<'_, PyList>,
    delta: i64,
    ratio: Option<&Bound<'_, PyAny>>,
) -> PyResult<bool> {
    let c = classes::get(py)?;
    let Some(ratio) = Ratio::from_py(ratio) else {
        return Ok(false);
    };
    let (item_cls, time_cls) = (c.item.bind(py).as_any(), c.time.bind(py).as_any());
    let mut slots: Vec<Slot<'_>> = Vec::with_capacity(items.len() * 2);
    let mut seen: HashMap<usize, usize> = HashMap::with_capacity(items.len() * 2);
    for item in items.iter() {
        if !item.get_type().is(item_cls) {
            return Ok(false);
        }
        for name in [intern!(py, "start"), intern!(py, "end")] {
            let Ok(time) = item.getattr(name) else {
                return Ok(false);
            };
            let key = time.as_ptr() as usize;
            if let Some(&at) = seen.get(&key) {
                slots[at].count += 1;
                continue;
            }
            let Some(ordinal) = ordinal_of(&time, time_cls) else {
                return Ok(false);
            };
            seen.insert(key, slots.len());
            slots.push(Slot {
                time,
                count: 1,
                ordinal,
            });
        }
    }
    let mut results = Vec::with_capacity(slots.len());
    for slot in &slots {
        let mut v = slot.ordinal;
        for _ in 0..slot.count {
            match ratio.apply(v).and_then(|x| x.checked_add(delta)) {
                Some(x) => v = x,
                None => return Ok(false),
            }
        }
        results.push(v);
    }
    for (slot, v) in slots.iter().zip(results) {
        slot.time.setattr(intern!(py, "ordinal"), v)?;
    }
    Ok(true)
}

#[cfg(test)]
mod tests {
    use super::Ratio;

    #[test]
    fn float_ratio_rounds_half_to_even_like_python_round() {
        assert_eq!(Ratio::Float(0.5).apply(1), Some(0));
        assert_eq!(Ratio::Float(0.5).apply(3), Some(2));
        assert_eq!(Ratio::Float(0.5).apply(5), Some(2));
        assert_eq!(Ratio::Float(0.5).apply(-3), Some(-2));
        assert_eq!(Ratio::Float(1.5).apply(1), Some(2));
        assert_eq!(Ratio::Float(25.0 / 23.976).apply(1000), Some(1043));
    }

    #[test]
    fn int_ratio_is_exact_and_checked() {
        assert_eq!(Ratio::Int(3).apply(-7), Some(-21));
        assert_eq!(Ratio::Int(2).apply(i64::MAX), None);
        assert_eq!(Ratio::None.apply(i64::MIN), Some(i64::MIN));
    }

    #[test]
    fn products_python_cannot_return_as_i64_are_refused() {
        assert_eq!(Ratio::Float(f64::NAN).apply(1), None);
        assert_eq!(Ratio::Float(1e300).apply(1_000), None);
        assert_eq!(Ratio::Float(1.0).apply(i64::MAX), None);
        assert_eq!(Ratio::Float(1.0).apply(i64::MIN), Some(i64::MIN));
        assert_eq!(Ratio::Float(0.0).apply(5), Some(0));
    }
}
