"""Parser model packaging and the offline fallback (#74)."""

import dataclasses
import hashlib
import importlib.util
import io
import zipfile

import pytest

import airlint
from airlint import linter, models
from airlint.config import load_config
from airlint.lang import get_backend
from airlint.lang.base import ParserUnavailable
from airlint.lang.ru import parse
from airlint.rules import REGISTRY

LONG_SUBJECT = (
    "Решение о строительстве нового моста через реку в центре города "
    "было принято ещё в прошлый вторник."
)


@pytest.fixture
def no_parser(monkeypatch, tmp_path):
    """No installed ru_core_news_sm, an empty cache, and no network."""
    find_spec = importlib.util.find_spec

    def hide(name, *args):
        return None if name == parse.MODEL else find_spec(name, *args)

    monkeypatch.setattr(importlib.util, "find_spec", hide)
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    monkeypatch.setenv("AIRLINT_OFFLINE", "1")
    monkeypatch.setattr(linter, "_warned", set())
    config = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"})
    backend = get_backend(config.lang, stress_backend=config.stress_backend)
    monkeypatch.setattr(backend, "_parser", None)  # forget a parser loaded by earlier tests
    return backend


def test_locate_prefers_installed_package():
    pytest.importorskip("ru_core_news_sm")
    assert parse.locate_model() == parse.MODEL


def test_missing_model_falls_back_to_no_syntax_with_one_warning(no_parser, capsys):
    with_fallback = [d.rule_id for d in airlint.check_text(LONG_SUBJECT, lang="ru")]
    again = [d.rule_id for d in airlint.check_text(LONG_SUBJECT, lang="ru")]
    err = capsys.readouterr().err
    assert err.count("syntax model unavailable, running with --no-syntax") == 1
    no_syntax = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"syntax": {"enabled": False}}, known_rules=set(REGISTRY)
    )
    expected = [d.rule_id for d in airlint.check_text(LONG_SUBJECT, config=no_syntax)]
    assert with_fallback == again == expected


def test_missing_model_raises_parser_unavailable(no_parser):
    with pytest.raises(ParserUnavailable, match="AIRLINT_OFFLINE"):
        parse.locate_model()


def test_failed_download_is_parser_unavailable(no_parser, monkeypatch):
    monkeypatch.delenv("AIRLINT_OFFLINE")

    def fail(*args, **kwargs):
        raise OSError("network is unreachable")

    monkeypatch.setattr(models.urllib.request, "urlopen", fail)
    with pytest.raises(ParserUnavailable, match="network is unreachable"):
        parse.locate_model()


@pytest.mark.parametrize("name", ["spacy-ru-core-news-sm", "spacy-en-core-web-sm"])
def test_download_unpacks_only_the_model_directory(monkeypatch, tmp_path, name):
    prefix = models.MODELS[name].unpack
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(prefix + "config.cfg", "[nlp]\n")
        z.writestr(prefix + "parser/model", b"\0\1")
        z.writestr(prefix.split("/")[0] + "/__init__.py", "")
    data = buf.getvalue()
    info = dataclasses.replace(models.MODELS[name], sha256=hashlib.sha256(data).hexdigest())
    monkeypatch.setitem(models.MODELS, info.name, info)
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(data))
    path = models.download(info.name)
    assert path == tmp_path / info.filename
    files = sorted(p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file())
    assert files == ["config.cfg", "parser/model"]
    assert [p.name for p in tmp_path.iterdir()] == [info.filename]  # no .part left


@pytest.mark.parametrize("text", ["", "   ", "..."])
def test_wordless_input_skips_word_models(text, monkeypatch):
    from airlint import analyze_text
    from airlint.lang.ru import parse, stress

    def unexpected(*args):
        pytest.fail("Word models initialized on an input with no tokens")

    monkeypatch.setattr(stress, "load_stress_backend", unexpected)
    monkeypatch.setattr(parse, "SpacyParser", unexpected)
    assert not list(analyze_text(text, lang="ru").text.tokens)
