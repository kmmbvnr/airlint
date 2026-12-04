"""airlint: a prose linter that reads aloud.

Public API (agreed in #4; announce changes on #4 and #11)::

    import airlint
    diags = airlint.check_text("Текст.", lang="ru", mode="prose")  # -> list[Diagnostic]
    reading = airlint.analyze_text("The gate is open.")  # .breath_groups, .summary

    from airlint.rules import REGISTRY
    REGISTRY["AIR001"].implemented  # False while the rule is a reserved no-op
"""

from importlib.metadata import version

__version__ = version("airlint")

from airlint.config import Config, ConfigError, load_config
from airlint.diagnostics import Diagnostic, Severity
from airlint.lang import UnsupportedLanguageError
from airlint.linter import Analysis, analyze, lint
from airlint.rules import REGISTRY
from airlint.sources import make_source, mask_identifiers


def _config(lang: str | None, mode: str | None, config: Config | None) -> Config:
    overrides = {
        key: value for key, value in {"lang": lang, "mode": mode}.items() if value is not None
    }
    if config is None:
        return load_config(known_rules=set(REGISTRY), overrides=overrides)
    return config.with_overrides(overrides, known_rules=set(REGISTRY))


def check_text(
    text: str, lang: str | None = None, mode: str | None = None, config: Config | None = None
) -> list[Diagnostic]:
    """Lint a plain-text string and return its diagnostics, sorted by offset.

    ``lang`` and ``mode`` are applied over ``config`` (the packaged defaults when it is
    None). Raises :class:`UnsupportedLanguageError` for an unknown ``lang`` and
    :class:`ConfigError` for an unknown ``mode``.
    """
    return lint(make_source("<text>", text, "text"), _config(lang, mode, config)).diagnostics


def analyze_text(
    text: str, lang: str | None = None, mode: str | None = None, config: Config | None = None
) -> Analysis:
    """Read a plain-text string aloud: ``.breath_groups`` and ``.summary`` (#6).

    Each breath group has ``start``/``end`` offsets into ``text`` (``end`` is just after the
    pause where the reader inhales), ``duration`` (s), ``air_used`` (share of the tank),
    ``reset`` (the pause kind) and ``ends_in_inhale``.
    """
    analysis = analyze(mask_identifiers(text), _config(lang, mode, config))
    analysis.text.text = text  # The public API exposes the original for slicing token spans.
    return analysis


__all__ = [
    "Analysis",
    "Config",
    "ConfigError",
    "Diagnostic",
    "Severity",
    "UnsupportedLanguageError",
    "__version__",
    "analyze_text",
    "check_text",
    "load_config",
]
