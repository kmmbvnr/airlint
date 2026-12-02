"""Russian dependency parsing with spaCy ``ru_core_news_sm`` (#8, stack choice in #2).

Our own tokens go in as a pre-tokenized ``Doc``, so every annotation maps back to a
:class:`~airlint.phonetics.Token` and its offsets. Expanded tokens (numbers, Latin) are fed as
their spoken words.
"""

from __future__ import annotations

import warnings
from typing import Any

from airlint.phonetics import Text, Token

MODEL = "ru_core_news_sm"


class SpacyParser:
    def __init__(self, model: str = MODEL) -> None:
        import spacy

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # The lemmatizer needs pymorphy3 and is not used.
            self._nlp = spacy.load(model, exclude=["lemmatizer", "senter"])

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
