"""Run the enabled rules over one text."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from airlint import models
from airlint.config import Config, RuleConfig
from airlint.diagnostics import Diagnostic, LineIndex
from airlint.engine import BreathGroup, EngineConfig, Reading, simulate
from airlint.lang import LanguageBackend, get_backend
from airlint.lang.base import ParserUnavailable
from airlint.phonetics import PauseKind, Text
from airlint.rules import Rule, all_rules
from airlint.sources import PARAGRAPH_KINDS, SourceText


@dataclass(slots=True)
class Analysis:
    """A text read aloud: its phonetic structure and the simulated breathing."""

    text: Text
    reading: Reading
    syntax_backend: str | None = None
    duration_backend: str = "rules"

    @property
    def breath_groups(self) -> list[BreathGroup]:
        return self.reading.breath_groups

    @property
    def summary(self) -> dict[str, Any]:
        summary = {**self.reading.summary(), "duration_backend": self.duration_backend}
        if self.syntax_backend is not None:
            summary["syntax_backend"] = self.syntax_backend
        return summary


def structure_breaks(source: SourceText) -> list[tuple[int, PauseKind]]:
    """Markdown block ends as pauses (#16): paragraph-like blocks reset, items stop."""
    return [
        (b.offset, PauseKind.PARAGRAPH if b.kind in PARAGRAPH_KINDS else PauseKind.FULL_STOP)
        for b in source.boundaries
    ]


def _backend(config: Config) -> LanguageBackend:
    if config.lang == "en":
        overrides = tuple(sorted((k.lower(), v) for k, v in config.raw["pronunciations"].items()))
        return get_backend("en", pronunciations=overrides)
    if config.raw["parser"] == "stanza":
        return get_backend(config.lang, stress_backend=config.stress_backend, parser="stanza")
    return get_backend(config.lang, stress_backend=config.stress_backend)


def analyze(
    text: str,
    config: Config,
    backend: LanguageBackend | None = None,
    breaks: Sequence[tuple[int, PauseKind]] = (),
) -> Analysis:
    backend = backend or _backend(config)
    doc = backend.analyze(text, breaks)
    engine = EngineConfig.from_dict(config.engine)
    syntax_backend = "disabled" if config.lang == "en" else None
    syntax = config.raw.get("syntax") or {}
    if syntax.get("enabled") and config.lang == "ru":
        from airlint import syntax as syntax_pass

        try:
            backend.parse(doc)
        except ParserUnavailable as exc:
            _warn_once(f"syntax model unavailable, running with --no-syntax ({exc})")
        else:
            syntax_pass.apply(doc, engine, syntax)
    elif syntax.get("enabled") and config.lang == "en":
        from airlint.lang.en.rules import syntax_pauses

        syntax_backend = syntax_pauses(doc, syntax, engine)
    duration_backend = resolve_duration_backend(config)
    if duration_backend == "tts":
        if config.lang == "en":
            from airlint.lang.en.tts import annotate

            annotate(doc)
        else:
            from airlint.lang.ru import tts

            tts.annotate(doc, tts_predictor(config), config.raw["tts"])
    return Analysis(
        text=doc,
        reading=simulate(doc, engine),
        duration_backend=duration_backend,
        syntax_backend=syntax_backend,
    )


_warned: set[str] = set()


def _warn_once(message: str) -> None:
    """One stderr line per process (#74: offline parser fallback)."""
    key = message.split(" (")[0]
    if key not in _warned:
        _warned.add(key)
        print(f"airlint: warning: {message}", file=sys.stderr)


def resolve_duration_backend(
    config: Config,
    *,
    offer_download: Callable[[str], bool] | None = None,
    warn: Callable[[str], None] = _warn_once,
) -> str:
    """Choose the duration provider. Only the CLI supplies an interactive download callback."""
    requested = config.raw["duration_backend"]
    if requested != "auto":
        return requested

    from importlib.util import find_spec

    english = config.lang == "en"
    model = config.raw["tts"]["model"]
    assets = models.KOKORO_FILES if english else (model,)
    modules = ("onnx", "onnxruntime", "numpy") if english else ("torch",)
    extra = "english-neural" if english else "neural"
    setup = f"pip install 'airlint[{extra}]' and run: airlint models download {model}"

    def fallback(reason: str) -> str:
        warn(f"{model} unavailable ({reason}); using rules. To enable TTS: {setup}")
        return "rules"

    if not all(find_spec(module) is not None for module in modules):
        return fallback("optional runtime unavailable")
    if not all(models.model_path(name).is_file() for name in assets):
        if offer_download is None or not offer_download(model):
            return fallback("model files missing")
        try:
            models.download(model)
        except (OSError, models.ModelError) as exc:
            return fallback(str(exc))
    try:
        # A file can be present but unreadable, incomplete, or incompatible with this runtime.
        if english:
            from airlint.lang.en.tts import predictor

            predictor()
        else:
            tts_predictor(config)
    except Exception as exc:
        # Backends use different third-party exceptions when an asset cannot be opened.
        # Only startup is recoverable here; prediction failures are never silently retried.
        setup += " --force"
        return fallback(str(exc))
    return "tts"


_predictors: dict[tuple[str, str], Any] = {}


def tts_predictor(config: Config) -> Any:
    """The level-2 predictor for ``config``, loaded once per process (#10)."""
    params = config.raw["tts"]
    key = (str(models.model_path(params["model"])), params["speaker"])
    if key not in _predictors:
        path = models.require(params["model"])
        try:
            from airlint.lang.ru.tts import SileroPredictor
        except ImportError as exc:  # pragma: no cover - import is lazy inside the class
            raise models.ModelError("--backend tts needs: pip install 'airlint[neural]'") from exc
        try:
            _predictors[key] = SileroPredictor(str(path), params["speaker"])
        except ModuleNotFoundError as exc:
            raise models.ModelError(
                f"--backend tts needs torch: pip install 'airlint[neural]' ({exc.name} missing)"
            ) from exc
    return _predictors[key]


@dataclass(slots=True)
class LintContext:
    """What a rule sees: the text, its settings, the language backend and a shared summary."""

    source: SourceText
    config: Config
    backend: LanguageBackend
    index: LineIndex
    summary: dict[str, Any]
    rule: Rule | None = None
    rule_config: RuleConfig | None = None
    _analysis: Analysis | None = None

    @property
    def analysis(self) -> Analysis:
        """Phonetics + breathing of the text, computed once on first use."""
        if self._analysis is None:
            self._analysis = analyze(
                self.text, self.config, self.backend, structure_breaks(self.source)
            )
        return self._analysis

    @property
    def text(self) -> str:
        """Text to analyse: the original with code blocks and front matter blanked out."""
        return self.source.lint_text

    @property
    def params(self) -> dict[str, Any]:
        return self.rule_config.params if self.rule_config else {}

    def diagnostic(
        self, start: int, end: int, message: str, metrics: dict[str, Any] | None = None
    ) -> Diagnostic:
        """Build a diagnostic for the current rule; line/column are computed here."""
        if self.rule is None or self.rule_config is None:
            raise RuntimeError("LintContext.diagnostic() called outside a rule check")
        line, column = self.index.position(start)
        end_line, end_column = self.index.position(end)
        return Diagnostic(
            rule_id=self.rule.id,
            severity=self.rule_config.severity or self.rule.default_severity,
            message=message,
            path=self.source.path,
            start=start,
            end=end,
            line=line,
            column=column,
            end_line=end_line,
            end_column=end_column,
            metrics=metrics or {},
        )


@dataclass(slots=True)
class LintResult:
    path: str
    diagnostics: list[Diagnostic]
    summary: dict[str, Any] = field(default_factory=dict)
    analysis: Analysis | None = None
    source_text: str = ""


def lint(source: SourceText, config: Config) -> LintResult:
    ctx = LintContext(
        source=source,
        config=config,
        backend=_backend(config),
        index=LineIndex(source.text),
        summary={},
    )
    diagnostics: list[Diagnostic] = []
    checks = {}
    if config.lang == "en":
        from airlint.lang.en.rules import CHECKS

        checks = CHECKS
    for rule in all_rules():
        rule_config = config.rule(rule.id)
        if not rule_config.enabled or rule.check is None:
            continue
        ctx.rule, ctx.rule_config = rule, rule_config
        diagnostics.extend(checks.get(rule.id, rule.check)(ctx))
    diagnostics.sort(key=lambda d: (d.start, d.end, d.rule_id))
    summary = {**ctx.analysis.summary, **ctx.summary}
    if config.lang == "en":
        from airlint.lang.en.pronunciation import uncertainty

        summary["pronunciation_uncertainties"] = [
            uncertainty(t)
            for t in ctx.analysis.text.tokens
            if t.pronunciation_source in {"unknown", "estimated", "variants", "inflection"}
        ]
        if ctx.analysis.duration_backend == "tts":
            summary["model_quiet_intervals"] = [
                {"start": t.end, "end": end, "seconds": seconds}
                for t in ctx.analysis.text.tokens
                if t.following_model_quiet is not None
                for end, seconds in [t.following_model_quiet]
            ]
    return LintResult(
        path=source.path,
        diagnostics=diagnostics,
        summary=summary,
        analysis=ctx.analysis,
        source_text=source.text,
    )
