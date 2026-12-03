"""US pronunciation from the pinned BSD-licensed CMU dictionary (see CMUdict-LICENSE)."""

from __future__ import annotations

import gzip
import re
import shutil
import subprocess
from collections import defaultdict
from functools import cache, lru_cache
from importlib.resources import files

from airlint.phonetics import Phoneme, Syllable, Token
from airlint.phonetics import PhonemeClass as C

VOWELS = {
    "AA": "ɑ",
    "AE": "æ",
    "AH": "ʌ",
    "AO": "ɔ",
    "AW": "aʊ",
    "AY": "aɪ",
    "EH": "ɛ",
    "ER": "ɝ",
    "EY": "eɪ",
    "IH": "ɪ",
    "IY": "i",
    "OW": "oʊ",
    "OY": "ɔɪ",
    "UH": "ʊ",
    "UW": "u",
}
CONSONANTS = {
    "B": ("b", C.VOICED_STOP),
    "D": ("d", C.VOICED_STOP),
    "G": ("ɡ", C.VOICED_STOP),
    "P": ("p", C.VOICELESS_STOP),
    "T": ("t", C.VOICELESS_STOP),
    "K": ("k", C.VOICELESS_STOP),
    "DH": ("ð", C.VOICED_FRICATIVE),
    "V": ("v", C.VOICED_FRICATIVE),
    "Z": ("z", C.VOICED_FRICATIVE),
    "ZH": ("ʒ", C.VOICED_FRICATIVE),
    "F": ("f", C.VOICELESS_FRICATIVE),
    "TH": ("θ", C.VOICELESS_FRICATIVE),
    "S": ("s", C.VOICELESS_FRICATIVE),
    "SH": ("ʃ", C.VOICELESS_FRICATIVE),
    "HH": ("h", C.VOICELESS_FRICATIVE),
    "CH": ("tʃ", C.AFFRICATE),
    "JH": ("dʒ", C.AFFRICATE),
    "M": ("m", C.NASAL),
    "N": ("n", C.NASAL),
    "NG": ("ŋ", C.NASAL),
    "L": ("l", C.LIQUID),
    "R": ("ɹ", C.LIQUID),
    "W": ("w", C.GLIDE),
    "Y": ("j", C.GLIDE),
}
ARPABET = set(CONSONANTS) | {v + stress for v in VOWELS for stress in "012"}
Reading = tuple[str, ...]
IPA_TO_ARP = {ipa: arp for arp, (ipa, _) in CONSONANTS.items()} | {
    ipa: arp for arp, ipa in VOWELS.items()
}
IPA_TO_ARP.update(
    {
        "ə": "AH",
        "ɚ": "ER",
        "ɜ": "ER",
        "ɐ": "AH",
        "ɡ": "G",
        "ɾ": "D",
        "r": "R",
        "ᵻ": "IH",
        "ɒ": "AA",
        "ɑː": "AA",
    }
)


@cache
def dictionary() -> dict[str, tuple[Reading, ...]]:
    entries = defaultdict(list)
    with (
        files(__package__).joinpath("cmudict.dict.gz").open("rb") as data,
        gzip.open(data, "rt") as lines,
    ):
        for line in lines:
            word, *phones = line.partition("#")[0].split()
            entries[re.sub(r"\(\d+\)$", "", word)].append(tuple(phones))
    return {word: tuple(variants) for word, variants in entries.items()}


@lru_cache(maxsize=4096)
def guess(word: str) -> Reading:
    """A local OOV guess supplies timing only. Never launch a shell or send text off-device."""
    executable = shutil.which("espeak-ng")
    if executable is None or not re.fullmatch("[a-z'-]+", word) or len(word) > 100:
        return ()
    try:
        result = subprocess.run(
            [executable, "-q", "-v", "en-us", "--ipa", "--sep=|", "--stdin"],
            input=word,
            text=True,
            capture_output=True,
            timeout=2,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return ()
    phones = []
    for symbol in re.split(r"[|\s]+", result.stdout.strip()):
        stress = "1" if "ˈ" in symbol else "2" if "ˌ" in symbol else "0"
        symbol = symbol.strip("ˈˌː")
        if symbol in {"əl", "ən", "əm"}:
            phones.extend(("AH" + stress, {"əl": "L", "ən": "N", "əm": "M"}[symbol]))
            continue
        if len(symbol) > 1 and symbol.endswith("ɹ") and symbol[:-1] in IPA_TO_ARP:
            phones.extend((IPA_TO_ARP[symbol[:-1]] + stress, "R"))
            continue
        arp = IPA_TO_ARP.get(symbol)
        if arp is None:
            return ()
        phones.append(arp + stress if arp in VOWELS else arp)
    return tuple(phones)


_NOUN_VERB_STRESS = frozenset(
    "record present object produce permit refuse conduct conflict contest "
    "contract export import increase insult protest suspect".split()
)


def select_readings(word: str, previous: str, readings: tuple[Reading, ...]) -> tuple[Reading, ...]:
    """Resolve the noun/verb stress alternation only after a determiner or verb cue."""
    if len(readings) < 2 or word not in _NOUN_VERB_STRESS:
        return readings
    if previous in {"a", "an", "the", "this", "that", "my", "your", "his", "her", "our", "their"}:
        first_stressed = True
    elif previous in {"to", "please", "will", "would", "can", "could", "must", "should"}:
        first_stressed = False
    else:
        return readings
    selected = tuple(
        r
        for r in readings
        if next((p[-1] for p in r if p[-1].isdigit()), "") == ("1" if first_stressed else "0")
    )
    return selected or readings


def syllabify(token: Token, phones: Reading) -> list[Syllable]:
    # CMU does not align phones to letters. Every phone retains the written word's span.
    out = []
    group: list[Phoneme] = []
    has_vowel = False
    for code in phones:
        vowel = code[-1].isdigit()
        if vowel:
            if has_vowel:
                out.append(Syllable(group, any(p.stressed for p in group), token.start, token.end))
                group = []
            has_vowel = True
            ipa = {"AH0": "ə", "ER0": "ɚ"}.get(code, VOWELS[code[:-1]])
            cls = C.VOWEL
        else:
            ipa, cls = CONSONANTS[code]
        group.append(Phoneme(ipa, cls, token.start, token.end, vowel and code[-1] in "12"))
    if group:
        out.append(Syllable(group, any(p.stressed for p in group), token.start, token.end))
    return out
