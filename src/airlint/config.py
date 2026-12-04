"""Configuration: packaged YAML defaults merged with an optional user file."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from airlint.diagnostics import Severity

MODES = ("prose", "dialogue", "list")
STRESS_BACKENDS = ("auto", "ruaccent", "silero")
DURATION_BACKENDS = ("auto", "rules", "tts")


class ConfigError(Exception):
    """The configuration is invalid."""


@dataclass(frozen=True, slots=True)
class RuleConfig:
    enabled: bool
    severity: Severity | None  # None = the rule's default severity
    params: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Config:
    lang: str
    mode: str
    stress_backend: str
    engine: dict[str, Any]
    rules: dict[str, RuleConfig]
    raw: dict[str, Any]
    settings: dict[str, Any]

    def rule(self, rule_id: str) -> RuleConfig:
        return self.rules[rule_id]

    def with_overrides(self, overrides: dict[str, Any], *, known_rules: set[str]) -> Config:
        """A new validated config with ``overrides`` merged over this one."""
        return _configured(merge(self.settings, overrides), known_rules)


def load_defaults() -> dict[str, Any]:
    text = resources.files("airlint").joinpath("defaults.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deep-merge ``override`` into a copy of ``base``. Dicts merge, other values replace."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _read_user_file(path: str) -> dict[str, Any]:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"{path}: {exc.strerror}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    return data


def _check_keys(data: dict[str, Any], allowed: dict[str, Any], where: str) -> None:
    unknown = sorted(set(data) - set(allowed))
    if unknown:
        raise ConfigError(f"unknown key(s) in {where}: {', '.join(map(str, unknown))}")


def _configured(settings: dict[str, Any], known_rules: set[str]) -> Config:
    defaults = load_defaults()
    if settings.get("lang", defaults["lang"]) == "en":
        english = resources.files("airlint.lang.en").joinpath("defaults.yaml").read_text("utf-8")
        defaults = merge(defaults, yaml.safe_load(english))
    raw = merge(defaults, settings)
    if raw["lang"] == "en":
        from airlint.lang.en.pronunciation import ARPABET

        voice = (raw["tts"]["model"], raw["tts"]["speaker"])
        if raw["duration_backend"] in ("auto", "tts") and voice != (
            "kokoro-en-v1",
            "af_heart",
        ):
            raise ConfigError("English TTS requires kokoro-en-v1 and speaker af_heart")
        if raw["stress_backend"] != "auto":
            raise ConfigError("English uses CMUdict lexical stress; set stress_backend: auto")
        prons = raw.get("pronunciations")
        if not isinstance(prons, dict) or any(
            not isinstance(k, str)
            or not isinstance(v, str)
            or not v.split()
            or any(p not in ARPABET for p in v.split())
            or not any(p[-1].isdigit() for p in v.split())
            for k, v in prons.items()
        ):
            raise ConfigError(
                "pronunciations must map spellings to ARPAbet phones with stressed vowels"
            )

    if raw.get("mode") not in MODES:
        raise ConfigError(f"mode must be one of {', '.join(MODES)}, got {raw.get('mode')!r}")
    if not isinstance(raw.get("lang"), str):
        raise ConfigError("lang must be a string")
    if raw.get("duration_backend") not in DURATION_BACKENDS:
        raise ConfigError(
            f"duration_backend must be one of {', '.join(DURATION_BACKENDS)}, "
            f"got {raw.get('duration_backend')!r}"
        )
    if raw.get("parser") not in ("spacy", "stanza"):
        raise ConfigError("parser must be spacy or stanza")
    if raw["lang"] != "ru" and raw["parser"] == "stanza":
        raise ConfigError("the Stanza parser supports Russian only")
    if raw.get("stress_backend") not in STRESS_BACKENDS:
        raise ConfigError(
            f"stress_backend must be one of {', '.join(STRESS_BACKENDS)}, "
            f"got {raw.get('stress_backend')!r}"
        )
    rules_raw = raw.get("rules") or {}
    unknown = sorted(set(rules_raw) - known_rules)
    if unknown:
        raise ConfigError(f"unknown rule id(s) in config: {', '.join(unknown)}")
    rules: dict[str, RuleConfig] = {}
    for rule_id in known_rules:
        entry = rules_raw.get(rule_id) or {}
        if not isinstance(entry, dict):
            raise ConfigError(f"rules.{rule_id} must be a mapping")
        _check_keys(entry, {"enabled": 0, "severity": 0, "params": 0}, f"rules.{rule_id}")
        enabled = entry.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ConfigError(f"rules.{rule_id}.enabled must be true or false")
        severity = entry.get("severity")
        if severity is not None:
            try:
                severity = Severity(severity)
            except ValueError:
                choices = ", ".join(s.value for s in Severity)
                raise ConfigError(
                    f"rules.{rule_id}.severity must be one of {choices}, got {severity!r}"
                ) from None
        params = entry.get("params") or {}
        if not isinstance(params, dict):
            raise ConfigError(f"rules.{rule_id}.params must be a mapping")
        rules[rule_id] = RuleConfig(enabled=enabled, severity=severity, params=params)
    return Config(
        lang=raw["lang"],
        mode=raw["mode"],
        stress_backend=raw["stress_backend"],
        engine=raw.get("engine") or {},
        rules=rules,
        raw=raw,
        settings=settings,
    )


def load_config(
    path: str | None = None,
    *,
    known_rules: set[str],
    overrides: dict[str, Any] | None = None,
) -> Config:
    """Defaults < user file < ``overrides`` (CLI flags)."""
    settings = {}
    if path is not None:
        user = _read_user_file(path)
        _check_keys(user, load_defaults(), path)
        settings = user
    if overrides:
        settings = merge(settings, {k: v for k, v in overrides.items() if v is not None})
    return _configured(settings, known_rules)
