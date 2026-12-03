"""Language backends, looked up by language code."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from airlint.lang.base import LanguageBackend
from airlint.lang.en import EnglishBackend
from airlint.lang.ru import RussianBackend

_BACKENDS: dict[str, Callable[..., LanguageBackend]] = {"ru": RussianBackend, "en": EnglishBackend}
_cache: dict[tuple[str, tuple[tuple[str, Any], ...]], LanguageBackend] = {}


class UnsupportedLanguageError(Exception):
    pass


def available_languages() -> list[str]:
    return sorted(_BACKENDS)


def get_backend(code: str, **options: Any) -> LanguageBackend:
    """Return the shared backend for ``code`` and ``options``; models load once per process."""
    if code not in _BACKENDS:
        raise UnsupportedLanguageError(
            f"unsupported language {code!r} (available: {', '.join(available_languages())})"
        )
    key = (code, tuple(sorted(options.items())))
    if key not in _cache:
        _cache[key] = _BACKENDS[code](**options)
    return _cache[key]


__all__ = ["LanguageBackend", "UnsupportedLanguageError", "available_languages", "get_backend"]
