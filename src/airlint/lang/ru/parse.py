"""Russian dependency parsing with spaCy ``ru_core_news_sm`` (#8, stack choice in #2).

Our own tokens go in as a pre-tokenized ``Doc``, so every annotation maps back to a
:class:`~airlint.phonetics.Token` and its offsets. Expanded tokens (numbers, Latin) are fed as
their spoken words.
"""

from __future__ import annotations

import os
import sys
import warnings
from typing import Any

from airlint.phonetics import Text, Token

MODEL = "ru_core_news_sm"
MODEL_ID = "spacy-ru-core-news-sm"  # the same model in airlint's cache (airlint.models)


def locate_model() -> str:
    """Where to load the parser from (#74).

    1. The installed package ``ru_core_news_sm`` (``uv sync`` in a checkout).
    2. The copy in airlint's cache (``airlint models download spacy-ru-core-news-sm``).
    3. A download into the cache on first use (15 MB), unless ``AIRLINT_OFFLINE`` is set.
    Raises ParserUnavailable when none works.
    """
    import importlib.util

    from airlint import models
    from airlint.lang.base import ParserUnavailable

    if importlib.util.find_spec(MODEL) is not None:
        return MODEL
    path = models.model_path(MODEL_ID)
    if path.exists():
        return str(path)
    if os.environ.get("AIRLINT_OFFLINE"):
        raise ParserUnavailable(f"{MODEL} not installed and AIRLINT_OFFLINE is set")
    print(
        f"airlint: downloading the syntax model {MODEL} "
        f"({models.MODELS[MODEL_ID].size_mb} MB) into {models.cache_dir()} ...",
        file=sys.stderr,
    )
    try:
        return str(models.download(MODEL_ID))
    except models.ModelError as exc:
        raise ParserUnavailable(str(exc)) from exc


class SpacyParser:
    def __init__(self, model: str | None = None) -> None:
        import spacy

        from airlint.lang.base import ParserUnavailable

        model = model or locate_model()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                # The lemmatizer needs pymorphy3 and is not used.
                self._nlp = spacy.load(model, exclude=["lemmatizer", "senter"])
        except OSError as exc:  # a broken cache directory, a missing package
            raise ParserUnavailable(f"cannot load {model}: {exc}") from exc

    def parse_tokens(self, tokens: list[Token]) -> None:
        if not tokens:
            return
        from spacy.tokens import Doc

        words = [t.norm if t.expanded else t.text for t in tokens]
        doc: Any = Doc(self._nlp.vocab, words=words)
        for _, proc in self._nlp.pipeline:
            doc = proc(doc)
        for token, sp in zip(tokens, doc, strict=True):
            token.pos = sp.pos_
            token.dep = sp.dep_.lower()
            token.head = None if sp.head.i == sp.i else sp.head.i
            token.feats = sp.morph.to_dict()


def parse(text: Text, parser: SpacyParser) -> Text:
    for sentence in text.sentences:
        parser.parse_tokens(sentence.tokens)
    return text
