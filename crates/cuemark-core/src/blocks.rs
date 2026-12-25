//! `SubRipFile.stream`'s block splitting over a whole text (04-parsing §2).
//!
//! The text is split like `splitlines(True)`; a line whose `strip()` is empty separates
//! blocks; a block's source is its lines concatenated with their terminators, which is always
//! one contiguous range of the text.

use crate::lines::{lines, Lines};
use crate::space::is_blank;
use core::ops::Range;

/// One block: its source and the 1-based number of its last line (the line number pysrt
/// reports for an error in the block).
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Block {
    /// Byte range of the block's source in the text.
    pub source: Range<usize>,
    /// 1-based line number of the block's last line.
    pub line: usize,
}

/// Iterator over the blocks of a text; see [`blocks`].
#[derive(Clone, Debug)]
pub struct Blocks<'a> {
    lines: Lines<'a>,
    line_no: usize,
}

/// Splits `src` into blocks in the order `stream` parses them.
pub fn blocks(src: &str) -> Blocks<'_> {
    Blocks {
        lines: lines(src),
        line_no: 0,
    }
}

impl Iterator for Blocks<'_> {
    type Item = Block;

    fn next(&mut self) -> Option<Block> {
        let mut pending: Option<Range<usize>> = None;
        for line in self.lines.by_ref() {
            self.line_no += 1;
            if is_blank(line.full) {
                if let Some(source) = pending {
                    return Some(Block {
                        source,
                        line: self.line_no - 1,
                    });
                }
            } else {
                match pending.as_mut() {
                    Some(r) => r.end = line.end(),
                    None => pending = Some(line.start..line.end()),
                }
            }
        }
        pending.map(|source| Block {
            source,
            line: self.line_no,
        })
    }
}

impl core::iter::FusedIterator for Blocks<'_> {}
