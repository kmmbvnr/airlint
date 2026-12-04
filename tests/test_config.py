import pytest

from airlint.config import ConfigError, load_config, load_defaults, merge
from airlint.diagnostics import Severity
from airlint.rules import REGISTRY

RULES = set(REGISTRY)


def write(tmp_path, text):
    p = tmp_path / "airlint.yaml"
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_defaults_cover_every_registered_rule():
    assert set(load_defaults()["rules"]) == RULES


def test_defaults_load():
    cfg = load_config(known_rules=RULES)
    assert cfg.lang == "en" and cfg.mode == "prose"
    assert cfg.raw["tts"]["model"] == "kokoro-en-v1"
    assert cfg.rule("AIR001").enabled
    assert cfg.rule("AIR001").params["max_breath_seconds"] == 8.0  # = the tank (D12)
    assert cfg.engine["tank_seconds"] == 8.0  # decision D12


def test_merge_is_deep_and_does_not_mutate():
    base = {"a": {"b": 1, "c": 2}, "d": [1]}
    out = merge(base, {"a": {"b": 9}, "d": [2]})
    assert out == {"a": {"b": 9, "c": 2}, "d": [2]}
    assert base == {"a": {"b": 1, "c": 2}, "d": [1]}


def test_user_file_overrides_only_given_keys(tmp_path):
    path = write(
        tmp_path,
        "rules:\n  AIR001:\n    severity: error\n    params: {max_breath_seconds: 7.5}\n"
        "  RHY004: {enabled: false}\n",
    )
    cfg = load_config(path, known_rules=RULES)
    assert cfg.rule("AIR001").severity is Severity.ERROR
    assert cfg.rule("AIR001").params["max_breath_seconds"] == 7.5
    assert not cfg.rule("RHY004").enabled
    assert cfg.rule("RHY001").params["telegraph_run"] == 4  # D6


def test_cli_overrides_win_over_file(tmp_path):
    path = write(tmp_path, "mode: list\n")
    assert load_config(path, known_rules=RULES).mode == "list"
    cfg = load_config(path, known_rules=RULES, overrides={"mode": "dialogue", "lang": None})
    assert cfg.mode == "dialogue" and cfg.lang == "en"


def test_empty_file_is_fine(tmp_path):
    assert load_config(write(tmp_path, ""), known_rules=RULES).mode == "prose"


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("rules:\n  XYZ999: {enabled: false}\n", "unknown rule id"),
        ("rulez: {}\n", "unknown key"),
        ("rules:\n  AIR001: {severity: fatal}\n", "severity must be one of"),
        ("rules:\n  AIR001: {enabled: maybe}\n", "enabled must be true or false"),
        ("rules:\n  AIR001: {threshold: 1}\n", "unknown key"),
        ("mode: poetry\n", "mode must be one of"),
        ("- a\n- b\n", "top level must be a mapping"),
        ("rules: [\n", "invalid YAML"),
    ],
)
def test_invalid_config(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load_config(write(tmp_path, text), known_rules=RULES)


def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError):
        load_config(str(tmp_path / "none.yaml"), known_rules=RULES)
