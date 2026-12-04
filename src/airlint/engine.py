"""Level 1 reading simulator: the "leaky air tank" (#6).

The engine reads a phonetic :class:`~airlint.phonetics.Text` aloud in model time:

- every phoneme lasts ``base duration of its class`` × stressed-vowel factor × geminate
  factor × phrase-final lengthening (the last word before a pause, from its stressed
  syllable on);
- every phoneme costs air: ``duration × airflow coefficient of its class / tank_seconds``,
  so ``air = 1.0`` lasts ``tank_seconds`` of neutral speech;
- every pause lasts its configured time and adds its ``refill`` share back to the tank
  (capped at 1.0). Commas refill nothing; full stops and paragraph breaks refill fully;
- when the tank runs dry inside a group, the reader gasps on the spot: the overflow is
  recorded and the tank is refilled there, so the next group does not start drained.

A **breath group** is the speech between two refills (an inhale). All numbers come from the
``engine`` section of the configuration; nothing is hard-coded here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from airlint.phonetics import Pause, PauseKind, Phoneme, Text, Token


@dataclass(frozen=True, slots=True)
class EngineConfig:
    tank_seconds: float
    durations: dict[str, float]  # base duration (s) by PhonemeClass value
    airflow: dict[str, float]  # air cost multiplier by PhonemeClass value
    stressed_vowel_factor: float
    long_consonant_factor: float
    final_lengthening: float
    pauses: dict[str, dict[str, float]]  # PauseKind value -> {duration, refill}
    optional_inhale_below_air: float = 1.0  # an optional comma inhale (#8) only below this air
    optional_syntax_below_air: float = 1.0  # an unpunctuated inhale (#8) only below this air

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> EngineConfig:
        return cls(
            tank_seconds=float(raw["tank_seconds"]),
            durations={k: float(v) for k, v in raw["durations"].items()},
            airflow={k: float(v) for k, v in raw["airflow"].items()},
            stressed_vowel_factor=float(raw["stressed_vowel_factor"]),
            long_consonant_factor=float(raw["long_consonant_factor"]),
            final_lengthening=float(raw["final_lengthening"]),
            optional_inhale_below_air=float(raw["optional_inhale_below_air"]),
            optional_syntax_below_air=float(raw["optional_syntax_below_air"]),
            pauses={
                k: {"duration": float(v["duration"]), "refill": float(v["refill"])}
                for k, v in raw["pauses"].items()
            },
        )

    def pause(self, kind: PauseKind) -> tuple[float, float]:
        p = self.pauses[kind.value]
        return p["duration"], p["refill"]


@dataclass(slots=True)
class BreathGroup:
    """Speech between two inhales."""

    start: int  # offset of the first spoken token
    end: int  # offset after the pause that ends the group (or after the last token)
    duration: float = 0.0  # seconds of speech, including micro-pauses inside the group
    air_used: float = 0.0  # share of the tank spent; > 1.0 means the reader runs out
    air_at_start: float = 1.0
    min_air: float = 1.0  # lowest air level reached; < 0 means overflow
    reset: str | None = None  # PauseKind value that ends the group; None = end of text
    ends_in_inhale: bool = False
    overflow_at: int | None = None  # offset where air first drops below 0
    overflow_token: tuple[int, int] | None = None  # span of the token where it happens
    gasps: int = 0  # emergency breaths taken inside the group (air hit 0 and was refilled)
    after_pause: str | None = None  # kind of the partial-refill pause that opened the group
    after_pause_at: int | None = None  # its offset
    full_breath_start: int = 0  # where speech resumed after the last full breath
    seconds_since_full_breath: float = 0.0  # at the overflow point, else at the group end
    text: str = ""
    air_at_end: float = 0.0  # before the closing inhale

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["duration"] = round(self.duration, 3)
        data["air_used"] = round(self.air_used, 3)
        data["air_at_end"] = round(self.air_at_end, 3)
        data["air_at_start"] = round(self.air_at_start, 3)
        data["min_air"] = round(self.min_air, 3)
        return data


@dataclass(frozen=True, slots=True)
class Segment:
    """One token (speech) or pause on the reading timeline (#7)."""

    time: float  # start time in seconds from the beginning of the text
    duration: float
    pause: str | None  # PauseKind value for a pause, None for a spoken token
    start: int  # text offsets
    end: int
    sentence: int  # index of the sentence in Text.sentences

    @property
    def end_time(self) -> float:
        return self.time + self.duration


@dataclass(slots=True)
class Reading:
    breath_groups: list[BreathGroup] = field(default_factory=list)
    speech_seconds: float = 0.0
    pause_seconds: float = 0.0
    timeline: list[Segment] = field(default_factory=list)

    @property
    def duty_cycle(self) -> float:
        """Share of time spent in pauses."""
        total = self.speech_seconds + self.pause_seconds
        return self.pause_seconds / total if total else 0.0

    def summary(self) -> dict[str, Any]:
        return {
            "breath_groups": [g.to_dict() for g in self.breath_groups],
            "speech_seconds": round(self.speech_seconds, 3),
            "pause_seconds": round(self.pause_seconds, 3),
            "duty_cycle": round(self.duty_cycle, 3),
        }


def _final_lengthened(tokens_before_pause: Token) -> set[int]:
    """ids of phonemes from the stressed syllable of the word before a pause to its end."""
    syllables = tokens_before_pause.syllables
    stressed = next((i for i, s in enumerate(syllables) if s.stressed), None)
    first = stressed if stressed is not None else max(len(syllables) - 1, 0)
    return {id(p) for s in syllables[first:] for p in s.phonemes}


def phoneme_duration(p: Phoneme, cfg: EngineConfig, final: bool) -> float:
    d = cfg.durations[p.cls.value]
    if p.is_vowel and p.stressed:
        d *= cfg.stressed_vowel_factor
    if p.symbol.endswith("ː"):
        d *= cfg.long_consonant_factor
    if final:
        d *= cfg.final_lengthening
    return d


def _items(text: Text) -> list[tuple[Token | Pause, int]]:
    return [(item, i) for i, sentence in enumerate(text.sentences) for item in sentence.items]


def simulate(text: Text, cfg: EngineConfig) -> Reading:
    indexed = _items(text)
    items = [item for item, _ in indexed]
    lengthened: set[int] = set()
    for i, item in enumerate(items):
        nxt = items[i + 1] if i + 1 < len(items) else None
        if isinstance(item, Token) and (nxt is None or isinstance(nxt, Pause)):
            lengthened |= _final_lengthened(item)

    reading = Reading()
    air = 1.0
    group: BreathGroup | None = None
    full_start: int | None = None  # first speech offset after the last full breath
    since_full = 0.0  # seconds (speech + pauses) since then
    last_pause: Pause | None = None

    def close(end: int, reset: PauseKind | None, inhale: bool) -> None:
        nonlocal group
        if group is not None:
            group.air_at_end = air
            group.end = end
            group.reset = reset.value if reset else None
            group.ends_in_inhale = inhale
            group.text = text.text[group.start : group.end]
            reading.breath_groups.append(group)
        group = None

    clock = 0.0
    for item, sentence_index in indexed:
        if isinstance(item, Pause):
            duration, refill = cfg.pause(item.kind)
            if item.tts_seconds is not None:  # level-2 prediction (#10)
                duration = item.tts_seconds
            if item.refill is not None:
                refill = item.refill
            gate = (
                cfg.optional_syntax_below_air
                if item.kind is PauseKind.SYNTAX
                else cfg.optional_inhale_below_air
            )
            if item.optional and air >= gate:
                # Syntax allows a breath here, but the reader does not need one yet (#8).
                refill = 0.0
                if item.kind is PauseKind.SYNTAX:
                    duration = 0.0
            reading.timeline.append(
                Segment(clock, duration, item.kind.value, item.start, item.end, sentence_index)
            )
            clock += duration
            reading.pause_seconds += duration
            since_full += duration
            if group is not None and refill <= 0:
                group.duration += duration  # a micro-pause belongs to the exhale
            if refill > 0:
                if group is not None and group.overflow_at is None:
                    group.seconds_since_full_breath = since_full
                close(item.end, item.kind, inhale=True)
                # A reader who ran dry has already gasped mid-phrase: refill from empty.
                air = min(1.0, max(air, 0.0) + refill)
                last_pause = item
                if air >= 1.0:
                    full_start, since_full = None, 0.0
            continue
        if full_start is None:
            full_start = item.start
        if group is None:
            group = BreathGroup(
                start=item.start,
                end=item.end,
                air_at_start=air,
                min_air=air,
                full_breath_start=full_start,
            )
            if air < 1.0 and last_pause is not None:
                group.after_pause, group.after_pause_at = last_pause.kind.value, last_pause.start
        token_seconds = 0.0
        rule = [phoneme_duration(p, cfg, id(p) in lengthened) for p in item.phonemes]
        if item.tts_seconds is not None and sum(rule) > 0:
            # Level 2 (#10): the predicted token time, spread over our phonemes in proportion
            # to their rule durations.
            scale = item.tts_seconds / sum(rule)
            rule = [d * scale for d in rule]
        # An unknown spelling still occupies speech time. A neutral airflow multiplier
        # accounts for that time without inventing consonants, vowels, or lexical stress.
        costs = (
            (p.start, d, cfg.airflow[p.cls.value]) for p, d in zip(item.phonemes, rule, strict=True)
        )
        if item.estimated_seconds is not None and not rule:
            costs = iter([(item.start, item.estimated_seconds, 1.0)])
        for offset, d, airflow in costs:
            token_seconds += d
            cost = d * airflow / cfg.tank_seconds
            air -= cost
            since_full += d
            group.duration += d
            group.air_used += cost
            reading.speech_seconds += d
            if air < group.min_air:
                group.min_air = air
            if air < 0:
                if group.overflow_at is None:
                    group.overflow_at = offset
                    group.overflow_token = (item.start, item.end)
                    group.seconds_since_full_breath = since_full
                # The reader gasps right here and goes on (#41): later groups must not
                # inherit a drained tank and overflow on a short phrase.
                group.gasps += 1
                air = 1.0
                full_start, since_full = None, 0.0
        group.end = item.end
        reading.timeline.append(
            Segment(clock, token_seconds, None, item.start, item.end, sentence_index)
        )
        clock += token_seconds
    if group is not None:
        if group.overflow_at is None:
            group.seconds_since_full_breath = since_full
        close(group.end, None, inhale=False)
    return reading
