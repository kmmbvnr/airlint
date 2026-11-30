import pytest

from airlint.lang.ru.g2p import phonemize_token, word_phonemes
from airlint.phonetics import PhonemeClass as C
from airlint.phonetics import Token


def ipa(stressed_word, **kw):
    """Transcribe a word written with "+" before the stressed vowel."""
    stress = stressed_word.find("+")
    norm = stressed_word.replace("+", "")
    phs = word_phonemes(norm, stress if stress >= 0 else None, **kw)
    return " ".join(p.full() + ("ˈ" if p.stressed else "") for p in phs)


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        # vowel reduction
        ("мол+око", "m ɐ l oˈ k ə"),
        ("гор+ода", "ɡ ɐ r oˈ d ə"),
        ("+окна", "oˈ k n ə"),
        ("окн+о", "ɐ k n oˈ"),
        ("пят+ак", "pʲ ɪ t aˈ k"),
        ("д+ядя", "dʲ aˈ dʲ ə"),
        ("п+оле", "p oˈ lʲ ɪ"),
        ("жен+а", "ʐ ɨ n aˈ"),
        ("цен+а", "ts ɨ n aˈ"),
        # palatalisation, iotation, ь/ъ
        ("+ель", "j eˈ lʲ"),
        ("объ+ём", "ɐ b j oˈ m"),
        ("соловь+и", "s ə l ɐ vʲ j iˈ"),
        ("ж+ить", "ʐ ɨˈ tʲ"),
        ("ш+ило", "ʂ ɨˈ l ə"),
        # voicing
        ("л+одка", "l oˈ t k ə"),
        ("сд+елал", "z dʲ eˈ l ə l"),
        ("гр+иб", "ɡ rʲ iˈ p"),
        ("встр+еч", "f s t rʲ eˈ tɕ"),
        ("тв+ой", "t v oˈ j"),
        # spelling exceptions and clusters
        ("чт+о", "ʂ t oˈ"),
        ("кр+асного", "k r aˈ s n ə v ə"),
        ("мн+ого", "m n oˈ ɡ ə"),
        ("уч+иться", "ʊ tɕ iˈ ts ə"),
        ("сч+астье", "ɕː aˈ s tʲ j ɪ"),
        ("ч+естный", "tɕ eˈ s n ɨ j"),
        ("с+олнце", "s oˈ n ts ɨ"),
        ("ч+увство", "tɕ uˈ s t v ə"),
        ("дв+адцать", "d v aˈ ts ə tʲ"),
        ("кл+асс", "k l aˈ sː"),
        ("по-р+усски", "p ə r uˈ sː kʲ ɪ"),
    ],
)
def test_transcription(word, expected):
    assert ipa(word) == expected


def test_vowelless_clitic_keeps_voicing_until_context():
    assert ipa("в", devoice_final=False) == "v"
    assert ipa("в") == "f"


def phonemes(word, stress, start=0):
    token = Token(text=word, norm=word, start=start, end=start + len(word), stress=stress)
    phonemize_token(token)
    return token


def test_phoneme_classes():
    classes = {p.symbol: p.cls for p in phonemes("щелчок", 4).phonemes}
    assert classes["ɕː"] is C.VOICELESS_FRICATIVE
    assert classes["tɕ"] is C.AFFRICATE
    assert classes["l"] is C.LIQUID
    assert classes["k"] is C.VOICELESS_STOP
    assert {p.cls for p in phonemes("мой", 1).phonemes} == {C.NASAL, C.VOWEL, C.GLIDE}
    assert phonemes("звон", 2).phonemes[0].cls is C.VOICED_FRICATIVE
    assert phonemes("бал", 1).phonemes[0].cls is C.VOICED_STOP
    assert phonemes("цех", 1).phonemes[0].cls is C.AFFRICATE


def test_syllables_offsets_and_stress():
    token = phonemes("молоко", 5, start=10)
    assert [[p.symbol for p in s.phonemes] for s in token.syllables] == [
        ["m", "ə"],
        ["l", "ɐ"],
        ["k", "o"],
    ]
    assert [s.stressed for s in token.syllables] == [False, False, True]
    assert [(s.start, s.end) for s in token.syllables] == [(10, 12), (12, 14), (14, 16)]
    assert token.phonemes[-1].stressed and token.phonemes[-1].is_vowel


def test_syllable_split_after_sonorant():
    token = phonemes("карта", 1)
    assert ["".join(p.symbol for p in s.phonemes) for s in token.syllables] == ["kar", "tə"]


def test_source_indices_follow_letters():
    phs = word_phonemes("класс", 2)
    assert [(p.src_start, p.src_end) for p in phs] == [(0, 1), (1, 2), (2, 3), (3, 5)]
