import pytest

from airlint.rules import REGISTRY, Rule, register

RESERVED = {
    "AIR001": "breath-overflow",
    "AIR002": "suspended-predicate",
    "RHY001": "telegraph",
    "RHY002": "pause-heavy",
    "RHY003": "cadence-hammering",
    "RHY004": "metronome",
    "ART001": "consonant-cluster",
    "ART002": "consonant-repeat",
    "ART003": "stress-rhythm",
    "PRO001": "pitch-monotony",
}


def test_reserved_ids():
    assert {rid: r.name for rid, r in REGISTRY.items()} == RESERVED


def test_duplicate_registration_rejected():
    with pytest.raises(ValueError):
        register(Rule("AIR001", "dup", REGISTRY["AIR001"].default_severity, "x"))
