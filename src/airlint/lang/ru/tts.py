"""Level-2 durations and pitch from Silero ``v5_cis_base`` (#10; stack decision in #2).

Only the model's ``dur_predictor`` and ``pitch_predictor`` run: no decoder, no vocoder, no
audio. The model reads lower-case letters plus a ``+`` before the stressed vowel, one symbol
per character, so we build the input ourselves from our tokens and **our** stress, and every
character maps back to a token or a pause.

Alignment policy (documented for #10):
- A token's predicted time is the sum of its characters (including its ``+``) plus the space
  after it. The engine spreads that time over the token's phonemes in proportion to their
  rule-based durations, so syllables and phonemes stay ours.
- A space the model stretches beyond ``pause_cue_seconds`` becomes an optional ``syntax``
  inhale candidate (an unpunctuated pause the model hears), instead of token time.
- Punctuation inside a sentence takes the predicted duration. Sentence-final punctuation and
  paragraph breaks keep the configured durations: the model trims the end of an utterance.
- ``time_scale`` multiplies every predicted duration. The air tank (D12) is calibrated on the
  rules tempo; the model's speaker reads about 16% slower (#10 comparison, 10 paragraphs:
  ratio 1.13–1.20, median 1.157), so the default 0.86 keeps its relative timing at our tempo.
- Characters the model does not know are left out of the input and counted in
  ``Prediction.dropped``; quotes and brackets are never sent.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Any, Protocol

from airlint.lang.ru.normalize import CYRILLIC_VOWELS
from airlint.phonetics import Item, Pause, PauseKind, Sentence, Text, Token
from airlint.syntax import Tree, joined_words

FRAME_SECONDS = 0.0125  # 600 samples at 48 kHz (#2)
# Our pause kinds as model symbols. Dashes and «!» are not in the model's training input.
PAUSE_SYMBOLS = {
    PauseKind.COMMA: ",",
    PauseKind.SEMICOLON: ";",
    PauseKind.COLON: ":",
    PauseKind.DASH: ",",
    PauseKind.ELLIPSIS: "…",
    PauseKind.FULL_STOP: ".",
    PauseKind.QUESTION: "?",
    PauseKind.EXCLAMATION: ".",
}
FINAL_KINDS = frozenset({PauseKind.FULL_STOP, PauseKind.QUESTION, PauseKind.EXCLAMATION})


class Predictor(Protocol):
    def known(self, ch: str) -> bool: ...

    def predict(self, text: str) -> tuple[list[float], list[float]]:
        """Seconds and pitch for every character of ``text``."""
        ...


class SileroPredictor:
    def __init__(self, path: str, speaker: str = "ru_dmitriy") -> None:
        import torch

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            model = torch.package.PackageImporter(path).load_pickle("tts_models", "model")
        pk = model.packages[-1]
        pk.unpack_q_model()
        pk.q_model_unpacked = True
        speaker_ids, model_id = pk.get_speakers(speaker)
        self._torch = torch
        self._net = pk.models[model_id]
        self._speaker = torch.tensor(speaker_ids, dtype=torch.long)
        self._ids: dict[str, int] = pk.symbol_to_id
        self._bos, self._eos = self._ids["|"], self._ids["~"]

    def known(self, ch: str) -> bool:
        return ch in self._ids

    def predict(self, text: str) -> tuple[list[float], list[float]]:
        torch = self._torch
        ids = [self._bos, *(self._ids[c] for c in text), self._eos]
        seq = torch.tensor([ids], dtype=torch.long)
        mask = seq == 0
        with torch.inference_mode():
            log_dur = self._net.dur_predictor(seq, self._speaker, mask, 1.0, None)
            frames = torch.clamp(torch.round(torch.exp(log_dur) - 1), min=0).reshape(-1)
            pitch = self._net.pitch_predictor(seq, self._speaker, mask, 1.0).reshape(-1)
        # Drop the bos/eos symbols; the model's own forward() caps the first one at 5 frames.
        seconds = [float(f) * FRAME_SECONDS for f in frames.tolist()[1:-1]]
        return seconds, [float(p) for p in pitch.tolist()[1:-1]]


@dataclass(slots=True)
class Prediction:
    sentences: int = 0
    dropped: int = 0  # characters the model does not know, left out of its input
    cues: int = 0  # long predicted silences turned into inhale candidates


def _token_chars(token: Token) -> str:
    return token.stressed_form.lower()


def _attached_nominal_spaces(sentence: Sentence) -> set[int]:
    """Left tokens of spaces inside a modifier or genitive-complement attachment."""
    tokens = sentence.tokens
    tree = Tree(tokens)
    protected = {id(tokens[i - 1]) for i in range(1, len(tokens)) if joined_words(tree, i)}
    for i, word in enumerate(tokens):
        head = word.head
        if head is None or tokens[head].pos not in {"NOUN", "PROPN"}:
            continue
        if word.dep != "amod" and not (word.dep == "nmod" and word.feats.get("Case") == "Gen"):
            continue
        left, right = sorted((i, head))
        # An intervening adjective (including coordinated adjectives) belongs with
        # the noun. Avoid extending the veto across an embedded clause.
        if all(t.pos in {"ADJ", "DET", "CCONJ", "NUM"} for t in tokens[left + 1 : right]):
            protected.update(id(t) for t in tokens[left:right])
    return protected


def annotate_sentence(
    sentence: Sentence, predictor: Predictor, params: dict[str, Any], stats: Prediction
) -> None:
    pieces: list[tuple[str, Item | None]] = []  # (characters, item); None = a space
    for item in sentence.items:
        if isinstance(item, Token):
            if pieces and pieces[-1][1] is not None:
                pieces.append((" ", None))
            pieces.append((_token_chars(item), item))
        elif item.kind in PAUSE_SYMBOLS:
            pieces.append((PAUSE_SYMBOLS[item.kind], item))
    chars: list[str] = []
    owner: list[int] = []  # index into pieces for every kept character
    for k, (text, _) in enumerate(pieces):
        for ch in text:
            if predictor.known(ch):
                chars.append(ch)
                owner.append(k)
            else:
                stats.dropped += 1
    if not chars:
        return
    seconds, pitch = predictor.predict("".join(chars))
    scale = float(params.get("time_scale", 1.0))
    seconds = [s * scale for s in seconds]
    stats.sentences += 1
    per_piece = [0.0] * len(pieces)
    pitch_piece: list[list[float]] = [[] for _ in pieces]
    for ch, k, s, p in zip(chars, owner, seconds, pitch, strict=True):
        per_piece[k] += s
        if ch in CYRILLIC_VOWELS:
            pitch_piece[k].append(p)

    cue = float(params["pause_cue_seconds"])
    protected = _attached_nominal_spaces(sentence)
    cue_after: dict[int, Pause] = {}  # id(token) -> inhale candidate right after it
    last_token: Token | None = None
    for k, (_, item) in enumerate(pieces):
        if item is None:  # the space between two tokens
            if last_token is None:
                continue
            following = pieces[k + 1][1]
            if (
                per_piece[k] > cue
                and isinstance(following, Token)
                and last_token.end <= following.start
                and id(last_token) not in protected
            ):
                cue_after[id(last_token)] = Pause(
                    PauseKind.SYNTAX,
                    last_token.end,
                    last_token.end,
                    optional=True,
                    tts_seconds=per_piece[k],
                )
                stats.cues += 1
            else:
                last_token.tts_seconds = (last_token.tts_seconds or 0.0) + per_piece[k]
        elif isinstance(item, Token):
            item.tts_seconds = (item.tts_seconds or 0.0) + per_piece[k]
            item.pitch = pitch_piece[k]
            last_token = item
        elif item.kind not in FINAL_KINDS:
            item.tts_seconds = per_piece[k]
    if cue_after:
        rebuilt: list[Item] = []
        for item in sentence.items:
            rebuilt.append(item)
            if isinstance(item, Token) and id(item) in cue_after:
                rebuilt.append(cue_after[id(item)])
        sentence.items[:] = rebuilt


def annotate(text: Text, predictor: Predictor, params: dict[str, Any]) -> Prediction:
    stats = Prediction()
    for sentence in text.sentences:
        annotate_sentence(sentence, predictor, params, stats)
    return stats
