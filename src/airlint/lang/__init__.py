"""Language backends, looked up by language code."""

from __future__ import annotations

from collections.abc import Callable

from airlint.lang.base import LanguageBackend
from airlint.lang.ru import RussianBackend

_BACKENDS: dict[str, Callable[[], LanguageBackend]] = {"ru": RussianBackend}
_cache: dict[str, LanguageBackend] = {}


class UnsupportedLanguageError(Exception):
    pass


def available_languages() -> list[str]:
    return sorted(_BACKENDS)


def get_backend(code: str) -> LanguageBackend:
    """Return the shared backend for ``code``; models load once per process."""
    if code not in _BACKENDS:
        raise UnsupportedLanguageError(
            f"unsupported language {code!r} (available: {', '.join(available_languages())})"
        )
    if code not in _cache:
        _cache[code] = _BACKENDS[code]()
    return _cache[code]


__all__ = ["LanguageBackend", "UnsupportedLanguageError", "available_languages", "get_backend"]
