"""US English syntax controls. Cached spaCy tests run after the explicit model download."""

import pytest

import airlint
from airlint.lang.en import syntax
from airlint.phonetics import Pause, PauseKind

RELATIVE = (
    "The superintendent, whose colleagues had reviewed every recommendation and examined "
    "the original estimates in considerable detail, withdrew the application."
)


def warnings(text):
    return [d for d in airlint.check_text(text, lang="en") if d.rule_id == "AIR002"]


def breaks(text):
    reading = airlint.analyze_text(text, lang="en")
    return [
        (i.kind, i.start)
        for s in reading.text.sentences
        for i in s.items
        if isinstance(i, Pause) and i.optional
    ]


def test_offline_relative_clause_with_irregular_transitive_verb(monkeypatch):
    monkeypatch.setattr(syntax, "_parser", lambda: None)
    (d,) = warnings(RELATIVE)
    assert RELATIVE[d.start : d.end].startswith("superintendent,")
    assert d.metrics["verb"] == "withdrew"
    assert not warnings("The superintendent, who spoke, withdrew the application.")
    assert not warnings(RELATIVE.replace("withdrew the application", "and the application"))
    sentence = "The river overflowed its banks, and the residents moved to the school."
    assert breaks(sentence) == [(PauseKind.COMMA, sentence.index(","))]
    assert not breaks("She painted the walls, and the windows too.")


@pytest.fixture
def model():
    if syntax._parser() is None:
        pytest.skip("requires the installed or explicitly downloaded en_core_web_sm model")


@pytest.mark.usefixtures("model")
def test_parsed_insertions_follow_the_main_subject_and_predicate():
    examples = [
        (RELATIVE, "superintendent", "withdrew"),
        (
            "The staff at the local emergency coordination center, a small group with "
            "representatives from every neighborhood in the county, withdrew the application.",
            "staff",
            "withdrew",
        ),
        (
            "The authors who had repeatedly studied the municipal records and examined the "
            "original source material in exceptional detail withdrew the paper.",
            "authors",
            "withdrew",
        ),
    ]
    for sentence, subject, verb in examples:
        text = "Opening.\r\n\r\n" + sentence
        (d,) = warnings(text)
        assert (d.start, d.end) == (text.index(subject), text.index(verb) + len(verb))
        assert (d.metrics["subject"], d.metrics["verb"]) == (subject, verb)
    assert not warnings(
        "The staff at the local emergency coordination center in the northern part of the "
        "county beside the community hospital withdrew the application."
    )


@pytest.mark.usefixtures("model")
def test_syntax_breaths_separate_subjects_and_independent_clauses():
    subject = "The staff at the local emergency coordination center will review the report."
    assert breaks(subject) == [(PauseKind.SYNTAX, subject.index(" will"))]
    for sentence in [
        "The river overflowed its banks, and the residents moved to the school.",
        "Once the river overflowed its banks, the residents moved to the school.",
    ]:
        assert (PauseKind.COMMA, sentence.index(",")) in breaks(sentence)
    assert not breaks("She signed, sealed, and delivered the letter.")
    assert not breaks("The inspectors checked the water, the windows, and the doors.")
    assert not breaks("They will review the report.")


@pytest.mark.usefixtures("model")
def test_english_air002_uses_predicted_duration_when_available(monkeypatch):
    from airlint.lang.en import tts

    def predict(text):
        for t in text.tokens:
            t.tts_seconds = 1.0

    monkeypatch.setattr(tts, "annotate", predict)
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", "duration_backend": "tts"}
    )
    (d,) = [d for d in airlint.check_text(RELATIVE, config=cfg) if d.rule_id == "AIR002"]
    assert d.metrics["seconds"] == len(RELATIVE.split(",")[1].split())


ASIDE = "in spite of the many written objections from the supervisors at the northern warehouse"
ASIDE_TEXT = f"The agreement, {ASIDE}, expired."


@pytest.mark.parametrize("parsed", [False, True])
def test_prepositional_aside_delays_subject_but_attached_modifier_does_not(parsed, monkeypatch):
    if not parsed:
        monkeypatch.setattr(syntax, "_parser", lambda: None)
    elif syntax._parser() is None:
        pytest.skip("requires the English dependency parser")
    (finding,) = warnings(ASIDE_TEXT)
    assert (finding.start, finding.end) == (4, ASIDE_TEXT.index("expired") + len("expired"))
    assert "after the main clause" in finding.message
    for text in (
        "The agreement expired.",
        f"The agreement {ASIDE} expired.",
        f"The agreement expired, {ASIDE}.",
        f"The agreement, {ASIDE}, and the contract.",
        "The agreement, despite objections, expired.",
    ):
        assert not warnings(text)


@pytest.mark.usefixtures("model")
def test_parsed_aside_after_complex_subject_and_irregular_main_predicate():
    text = (
        "The manager of the warehouse, with very little help from the members of the local "
        "organizing committee and several visiting delegates, took the chair."
    )
    (finding,) = warnings(text)
    assert (finding.metrics["subject"], finding.metrics["verb"]) == ("manager", "took")
    assert (finding.start, finding.end) == (text.index("manager"), text.index("took") + 4)


ARCHIVIST = (
    "The archivist whose staff had carefully cataloged the correspondence of the "
    "previous three administrations before the flood"
)


@pytest.mark.usefixtures("model")
@pytest.mark.parametrize(
    ("sentence", "subject", "verb"),
    [
        (ARCHIVIST + " finally resigned.", "archivist", "resigned"),
        (ARCHIVIST + " resigned.", "archivist", "resigned"),
        (ARCHIVIST + " finally retired.", "archivist", "retired"),
        (ARCHIVIST + " finally wept.", "archivist", "wept"),
        (ARCHIVIST.replace("flood", "blackout") + " finally resigned.", "archivist", "resigned"),
        (
            "The journalist whose editors had published the original accounts of the "
            "emergency response before the hurricane finally testified.",
            "journalist",
            "testified",
        ),
        (
            "The supervisors who had examined the safety records for dozens of industrial "
            "contractors after the earthquake eventually resigned.",
            "supervisors",
            "resigned",
        ),
    ],
)
def test_restrictive_relative_releases_the_outer_predicate(sentence, subject, verb):
    text = "Intro.\r\n\r\n" + sentence
    (finding,) = warnings(text)
    assert (finding.metrics["subject"], finding.metrics["verb"]) == (subject, verb)
    assert (finding.start, finding.end) == (text.index(subject), text.index(verb) + len(verb))


@pytest.mark.usefixtures("model")
@pytest.mark.parametrize(
    "sentence",
    [
        ARCHIVIST + ".",
        ARCHIVIST + " finally subsided.",
        ARCHIVIST.replace("flood", "mayor") + " finally retired.",
        ARCHIVIST.replace("flood", "power outage") + " finally ended.",
        ARCHIVIST.replace("flood", "committee") + " finally voted.",
        ARCHIVIST + " victims finally resigned.",
        ARCHIVIST + " and resigned.",
        ARCHIVIST.replace("the flood", "the deputy") + " finally resigned.",
        ARCHIVIST.replace("before", "because of") + ".",
        "The archivist whose staff had left before the flood resigned.",
        "The archivist resigned. The staff had spent months cataloging the correspondence.",
    ],
)
def test_restrictive_recovery_abstains_on_fragments_and_short_insertions(sentence):
    assert not warnings(sentence)
