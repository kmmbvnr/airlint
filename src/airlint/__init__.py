"""airlint: a prose linter that reads aloud.

Public API (agreed in #4; announce changes on #4 and #11)::

    import airlint
    diags = airlint.check_text("Текст.", lang="ru", mode="prose")  # -> list[Diagnostic]

    from airlint.rules import REGISTRY
    REGISTRY["AIR001"].implemented  # False while the rule is a reserved no-op
"""

from importlib.metadata import version

__version__ = version("airlint")

from airlint.config import Config, ConfigError, load_config
from airlint.diagnostics import Diagnostic, Severity
from airlint.lang import UnsupportedLanguageError
from airlint.linter import lint
from airlint.rules import REGISTRY
from airlint.sources import make_source


def check_text(
    text: str, lang: str = "ru", mode: str = "prose", config: Config | None = None
) -> list[Diagnostic]:
    """Lint a plain-text string and return its diagnostics, sorted by offset.

    ``lang`` and ``mode`` are applied over ``config`` (the packaged defaults when it is
    None). Raises :class:`UnsupportedLanguageError` for an unknown ``lang`` and
    :class:`ConfigError` for an unknown ``mode``.
    """
    overrides = {"lang": lang, "mode": mode}
    if config is None:
        config = load_config(known_rules=set(REGISTRY), overrides=overrides)
    else:
        config = config.with_overrides(overrides, known_rules=set(REGISTRY))
    return lint(make_source("<text>", text, "text"), config).diagnostics


__all__ = [
    "Config",
    "ConfigError",
    "Diagnostic",
    "Severity",
    "UnsupportedLanguageError",
    "__version__",
    "check_text",
    "load_config",
]
