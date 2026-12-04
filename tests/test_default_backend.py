"""Automatic duration selection and CLI setup (#230)."""

import importlib.util
import io
import json
import sys

import pytest

import airlint
from airlint import cli, linter, models
from airlint.lang.en import tts
from airlint.rules import REGISTRY


@pytest.fixture
def cache(monkeypatch, tmp_path):
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    monkeypatch.delenv("AIRLINT_OFFLINE", raising=False)
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(linter, "_warned", set())
    real_find = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util,
        "find_spec",
        lambda name: (
            object() if name in {"torch", "onnx", "onnxruntime", "numpy"} else real_find(name)
        ),
    )
    return tmp_path


class Voice:
    def predict(self, symbols):
        return [(0.05, [125.0, 130.0] * 2, [5.0] * 4) for _ in symbols]


@pytest.mark.parametrize("answer", ["yes\n", "n\n", "\n", ""])
def test_terminal_offer_once(answer, cache, monkeypatch, capsys):
    path = cache / "test.txt"
    path.write_text("A test.")
    stream = io.StringIO(answer)
    monkeypatch.setattr(stream, "isatty", lambda: True)
    monkeypatch.setattr(sys, "stdin", stream)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    calls = []

    def download(model):
        calls.append(model)
        for asset in models.KOKORO_FILES:
            models.model_path(asset).touch()

    monkeypatch.setattr(models, "download", download)
    monkeypatch.setattr(tts, "_predictor", lambda *_: Voice())
    assert cli.main(["check", "--lang", "en", "--format", "json", str(path), str(path)]) == 0
    out, err = capsys.readouterr()
    assert err.count("Download kokoro-en-v1") == 1
    accepted = answer == "yes\n"
    assert calls == ([models.KOKORO] if accepted else [])
    assert [r["summary"]["duration_backend"] for r in json.loads(out)["texts"]] == [
        "tts" if accepted else "rules"
    ] * 2
    assert ("using rules" in err) != accepted


@pytest.mark.parametrize("environment", ["CI", "AIRLINT_OFFLINE", "pipe", "stdin"])
def test_no_prompt_for_automation(environment, cache, monkeypatch, capsys):
    path = cache / "test.txt"
    path.write_text("Paper.")
    stream = io.TextIOWrapper(io.BytesIO(b"Paper."))
    monkeypatch.setattr(stream, "isatty", lambda: environment != "pipe")
    monkeypatch.setattr(sys, "stdin", stream)
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    if environment in {"CI", "AIRLINT_OFFLINE"}:
        monkeypatch.setenv(environment, "1")
    target = "-" if environment == "stdin" else str(path)
    assert cli.main(["check", "--lang", "en", "--format", "json", target]) == 0
    out, err = capsys.readouterr()
    summary = json.loads(out)["texts"][0]["summary"]
    assert summary["duration_backend"] == "rules" and summary["speech_seconds"] > 0
    assert "[y/N]" not in err and "airlint models download kokoro-en-v1" in err


@pytest.mark.parametrize(
    "lang,model,extra",
    [("en", models.KOKORO, "english-neural"), ("ru", "silero-v5-cis-base", "neural")],
)
def test_runtime_missing_never_offers_download(lang, model, extra, cache, monkeypatch):
    cfg = airlint.load_config(known_rules=set(REGISTRY), overrides={"lang": lang})
    monkeypatch.setattr(importlib.util, "find_spec", lambda _: None)
    warnings = []
    selected = linter.resolve_duration_backend(
        cfg, offer_download=lambda _: pytest.fail("unexpected prompt"), warn=warnings.append
    )
    assert selected == "rules"
    assert f"airlint[{extra}]" in warnings[0] and f"models download {model}" in warnings[0]


def test_failed_download_and_partial_cache(cache, monkeypatch):
    models.model_path(models.KOKORO).touch()
    cfg = airlint.load_config(known_rules=set(REGISTRY), overrides={"lang": "en"})

    def fail(name):
        assert name == models.KOKORO
        raise models.ModelError("checksum mismatch")

    monkeypatch.setattr(models, "download", fail)
    warnings = []
    assert (
        linter.resolve_duration_backend(cfg, offer_download=lambda _: True, warn=warnings.append)
        == "rules"
    )
    assert "checksum mismatch" in warnings[0]


def test_api_cache_only_and_cli_precedence(cache, monkeypatch, capsys):
    monkeypatch.setattr(models, "download", lambda _: pytest.fail("unexpected download"))
    assert airlint.analyze_text("Paper.", lang="en").summary["duration_backend"] == "rules"
    assert airlint.check_text("Paper.", lang="en") == []
    path = cache / "draft.txt"
    path.write_text("Paper.")
    config = cache / "config.yaml"
    config.write_text("lang: en\nduration_backend: tts\n")
    assert cli.main(["check", "--config", str(config), str(path)]) == 2
    capsys.readouterr()
    assert (
        cli.main(["check", "--config", str(config), "--backend", "rules", "--explain", str(path)])
        == 0
    )
    out, err = capsys.readouterr()
    assert "duration backend: rules" in out and not err


def test_unreadable_cached_model_falls_back(cache, monkeypatch):
    for asset in models.KOKORO_FILES:
        models.model_path(asset).touch()

    def broken(*_):
        raise ValueError("invalid model file")

    monkeypatch.setattr(tts, "_predictor", broken)
    assert airlint.analyze_text("Paper.", lang="en").duration_backend == "rules"
