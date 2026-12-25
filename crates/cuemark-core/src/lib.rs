//! cuemark-core: the pure part of cuemark, a drop-in replacement for pysrt 1.1.2.
//!
//! Every function here is total (never panics) and decides only what it can decide exactly
//! like CPython would. Where the answer depends on Python itself (Unicode digits in `int()`,
//! underscores, integers beyond `i64`) the result says `NeedsPython` and the caller runs the
//! Python operation instead.
//!
//! Positions are byte ranges into the `&str` the function was given.
#![no_std]
#![forbid(unsafe_code)]
#![deny(missing_docs)]
extern crate alloc;

pub mod blocks;
pub mod cue;
pub mod int;
pub mod lines;
pub mod render;
pub mod space;
pub mod time;

pub use blocks::{blocks, Block, Blocks};
pub use cue::{
    parse_cue, split_timestamps, Cue, CueError, IndexField, Text, TimeField, Timestamps,
};
pub use int::{parse_int, py_int, IntResult};
pub use lines::{lines, Line, Lines};
pub use render::{render_item, write_item, IndexOut, ItemParts};
pub use space::{is_blank, is_space, lstrip, rstrip, strip};
pub use time::{components, push_time, time_from_string, TimeParse};
