"""Development controls for conservative US English articulation evidence (#223)."""

import pytest

import airlint


def findings(text, rule, **settings):
    config = airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", **settings}
    )
    return [d for d in airlint.check_text(text, config=config) if d.rule_id == rule]


def test_seven_lexically_unstressed_syllables_keep_the_source_span():
    text = "The caricaturist Ekaterina signed the print."
    (d,) = findings(text, "ART003")
    assert text[d.start : d.end] == "caricaturist Ekaterina"
    assert d.metrics == {"run": 7, "stressed": False}


@pytest.mark.parametrize(
    "text",
    [
        "The caricaturist, Ekaterina, signed the print.",  # pause
        "The caricaturist unexpectedly signed the print.",  # secondary stress
        "The caricaturist Delacroix signed the print.",  # no marked stress on this name
        "They found the caricaturist comparable to Daumier.",  # disagreeing stress variants
        "It was that he would have been the one to go.",  # possible strong function words
    ],
)
def test_uncertain_or_short_weak_runs_stay_quiet(text):
    assert not [d for d in findings(text, "ART003") if not d.metrics["stressed"]]


def test_difficult_sibilant_run_and_simple_negative_controls():
    text = "Today she sells seashells by the seashore."
    (d,) = findings(text, "ART002")
    assert text[d.start : d.end] == "she sells seashells"
    assert d.metrics == {"sibilants": 6, "place_changes": 3}
    for control in [
        "The silver summer sky faded.",
        "She selects several sizes.",
        "Fresh Swiss. Cheese arrived.",
        "Fresh fish reached the shore.",
        "We observed gestures in speech errors.",
        "The model measures speech inserted there.",
    ]:
        assert not findings(control, "ART002")


def test_uncertain_sibilant_position_does_not_support_a_warning():
    text = "Fresh Swiss tissues."
    assert not findings(text, "ART002")
    (d,) = findings(text, "ART002", pronunciations={"tissues": "T IH1 SH UW0 Z"})
    assert text[d.start : d.end] == "Fresh Swiss tissues"


def test_a_repeated_onset_can_include_words_with_a_weak_first_syllable():
    text = "Packing permits prevent proper placement of the drums."
    (d,) = findings(text, "ART002")
    assert text[d.start : d.end] == "Packing permits prevent proper placement"
    assert d.metrics == {"count": 5, "onset": "P", "stressed_onsets": 3}
    assert not findings("Repeat return remember revise resolve.", "ART002")


@pytest.mark.parametrize(
    "text",
    [
        "I am not quite sure where we left the spare key.",
        "We might just ask where the bus stops.",
        "Please tell me what the clerk said.",
    ],
)
def test_neutral_auxiliaries_pronouns_and_clause_words_break_a_stress_clash(text):
    assert not findings(text, "ART003")


def test_weak_words_preserve_genuine_adjacent_content_beats():
    text = "We might stack black glass blocks flat."
    (d,) = findings(text, "ART003")
    assert text[d.start : d.end] == "stack black glass blocks flat"
    assert d.metrics == {"run": 5, "stressed": True}
