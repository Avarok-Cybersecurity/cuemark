"""Exceptions raised by cuemark."""


class Error(Exception):
    """Base class of every exception cuemark raises on purpose."""


class InvalidItem(Error):
    """A block of lines could not be read as a subtitle cue."""


class InvalidIndex(InvalidItem):
    """A cue index could not be read (kept for API compatibility; never raised)."""


class InvalidTimeString(Error):
    """A timestamp string is not of the form HH:MM:SS,mmm."""
