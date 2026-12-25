"""Rich comparisons derived from a single ``_cmpkey()``."""

from typing import Any, Callable

_Op = Callable[[Any, Any], Any]


class ComparableMixin(object):
    """Defines the six comparisons in terms of ``self._compare(other, op)``.

    The default ``_compare`` compares ``self._cmpkey()`` with
    ``other._cmpkey()`` and answers ``NotImplemented`` when either key is
    missing or the keys cannot be compared.
    """

    __hash__ = None  # type: ignore[assignment]

    def _compare(self, other: Any, method: _Op) -> Any:
        try:
            return method(self._cmpkey(), other._cmpkey())  # type: ignore[attr-defined]
        except (AttributeError, TypeError):
            return NotImplemented

    def __eq__(self, other: object) -> Any:
        return self._compare(other, lambda key, other_key: key == other_key)

    def __ne__(self, other: object) -> Any:
        return self._compare(other, lambda key, other_key: key != other_key)

    def __lt__(self, other: Any) -> Any:
        return self._compare(other, lambda key, other_key: key < other_key)

    def __le__(self, other: Any) -> Any:
        return self._compare(other, lambda key, other_key: key <= other_key)

    def __gt__(self, other: Any) -> Any:
        return self._compare(other, lambda key, other_key: key > other_key)

    def __ge__(self, other: Any) -> Any:
        return self._compare(other, lambda key, other_key: key >= other_key)
