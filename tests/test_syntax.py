"""Syntax-aware breathing and AIR002 (#8): issue acceptance, D8, D9, and edge cases."""

import pytest

import airlint
from airlint import cli
from airlint.config import load_config
from airlint.phonetics import Pause, PauseKind
from airlint.rules import REGISTRY

LONG_SUBJECT = (
    "Решение о строительстве нового моста через реку в центре города "
    "было принято ещё в прошлый вторник."
)
CONVERB = (
    "Директор, внимательно выслушав все доводы сотрудников, долго взвешивая каждое "
    "возражение и советуясь по телефону с юристами из головного офиса, в конце концов согласился."
)


def pauses(text, **kw):
    return [i for s in airlint.analyze_text(text, lang="ru", **kw).text.sentences for i in s.items
            if isinstance(i, Pause)]  # fmt: skip


def fired(text, rule, **kw):
    return [d for d in airlint.check_text(text, lang="ru", **kw) if d.rule_id == rule]


def no_syntax():
    return load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"syntax": {"enabled": False}}, known_rules=set(REGISTRY)
    )


# --- issue acceptance ------------------------------------------------------------------------


def test_tight_comma_before_chto_has_no_refill():
    (comma,) = [p for p in pauses("Я знаю, что он придёт.") if p.kind is PauseKind.COMMA]
    assert not comma.refill
    assert len(airlint.analyze_text("Я знаю, что он придёт.", lang="ru").breath_groups) == 1


def test_long_subject_without_comma_allows_an_inhale_before_the_verb():
    text = LONG_SUBJECT
    (syn,) = [p for p in pauses(text) if p.kind is PauseKind.SYNTAX]
    assert text[: syn.end].endswith("в центре города")
    first, _ = airlint.analyze_text(text, lang="ru").breath_groups
    assert first.reset == "syntax" and first.ends_in_inhale


def test_twenty_word_participial_clause_fires_air002():
    text = (
        "Новый закон, разработанный депутатами профильного комитета ещё прошлой весной и вызвавший "
        "бурные споры среди экспертов, юристов и представителей малого бизнеса во многих регионах "
        "страны, вступает в силу с первого января."
    )
    (diag,) = fired(text, "AIR002")
    assert "«закон»" in diag.message and "«вступает»" in diag.message
    assert diag.severity == "warning"


# --- D8 / D9 -----------------------------------------------------------------------------------


def test_d8_long_plain_subject_is_not_air002():
    text = LONG_SUBJECT
    assert not fired(text, "AIR002")


def test_d8_converb_insertion_fires():
    text = CONVERB
    (diag,) = fired(text, "AIR002")
    assert "«Директор»" in diag.message and "«согласился»" in diag.message


@pytest.mark.parametrize(
    "text",
    [
        "Мой брат, кстати, тоже придёт на ужин.",
        "Директор согласился не сразу.",
        "Книга, которую ты мне подарил, оказалась интересной.",
    ],
)
def test_short_or_no_insertion_does_not_fire(text):
    assert not fired(text, "AIR002")


@pytest.mark.parametrize(
    ("text", "anchor"),
    [
        ("Городок был маленький, хуже деревни, и жили в нем почти одни старики.", "хуже деревни"),
        (
            "Извозчик чмокает губами, вытягивает по-лебединому шею, приподнимается и машет кнутом.",
            "губами",
        ),
        (
            "Первая часть отчёта посвящена истории вопроса, "
            "вторая описывает методику и результаты.",
            "истории вопроса",
        ),
    ],
)
def test_d9_comma_between_clauses_allows_refill(text, anchor):
    commas = [p for p in pauses(text) if p.kind is PauseKind.COMMA and p.refill]
    assert any(text[: p.start].endswith(anchor) for p in commas), [
        text[: p.start][-20:] for p in commas
    ]


def test_d9_repeated_parallel_subordinator():
    text = (
        "Когда мы наконец добрались до старого дома на краю деревни, где когда-то жила бабушка, "
        "где летом пахло яблоками и сеном, где по вечерам скрипели половицы, "
        "мы долго стояли у калитки."
    )
    refilled = [
        text[: p.start][-12:] for p in pauses(text) if p.kind is PauseKind.COMMA and p.refill
    ]
    assert any(s.endswith("бабушка") for s in refilled)
    assert any(s.endswith("и сеном") for s in refilled)
    assert not any(s.endswith("края деревни") for s in refilled)  # the first «где» is tight


# --- optional inhales are taken only when needed ----------------------------------------------


def test_veni_vidi_vici_stays_one_breath():
    assert len(airlint.analyze_text("Пришёл, увидел, победил.", lang="ru").breath_groups) == 1


def test_short_subject_stays_with_its_verb():
    text = "В прошлом году на большой конференции в столице нашей страны мы обсуждали новый проект."
    syn = [p for p in pauses(text) if p.kind is PauseKind.SYNTAX]
    assert syn, "expected an inhale point"
    assert all(not text[: p.end].endswith("мы") for p in syn)


def test_predicate_without_auxiliary():
    text = "Решение о строительстве нового моста через реку в центре города принято ещё во вторник."
    assert any(p.kind is PauseKind.SYNTAX for p in pauses(text))


# --- no-syntax fallback -------------------------------------------------------------------------


def test_no_syntax_config_is_punctuation_only():
    text = LONG_SUBJECT
    assert not [p for p in pauses(text, config=no_syntax()) if p.kind is PauseKind.SYNTAX]
    assert not fired(
        "Новый закон, разработанный депутатами профильного комитета ещё прошлой весной, "
        "вступает в силу.",
        "AIR002",
        config=no_syntax(),
    )


def test_cli_no_syntax_flag(capsys, tmp_path):
    p = tmp_path / "a.txt"
    p.write_text(CONVERB, encoding="utf-8")
    cli.main(["check", "--lang", "ru", str(p)])
    assert "AIR002" in capsys.readouterr().out
    cli.main(["check", "--lang", "ru", str(p), "--no-syntax"])
    assert "AIR002" not in capsys.readouterr().out


def test_converb_fallback_skips_the_verb_of_a_nested_clause():
    text = (
        "Директор, внимательно выслушав все многочисленные доводы и возражения, "
        "которые привели сотрудники, согласился."
    )
    (diag,) = fired(text, "AIR002")
    assert "«согласился»" in diag.message


def test_subordinator_word_list_vetoes_a_clause_parse():
    text = (
        "Возраст озера оценивается примерно в двадцать пять миллионов лет, что делает его древним."
    )
    commas = [p for p in pauses(text) if p.kind is PauseKind.COMMA]
    assert commas and not any(p.refill for p in commas)


def test_nested_chto_is_not_a_parallel_repeat():
    text = "Важно то, что то, что он сказал, оказалось правдой."
    assert not any(p.refill for p in pauses(text) if p.kind is PauseKind.COMMA)


BUREAUCRATIC = (
    "В соответствии с решением общего собрания участников общества с ограниченной "
    "ответственностью принятым в связи с необходимостью приведения учредительных документов "
    "в соответствие с требованиями действующего законодательства генеральному директору "
    "поручается обеспечить подготовку документов."
)


def test_bureaucratic_sentence_with_syntax_is_still_flagged():
    # A syntax inhale can shorten the group. Severity follows the whole sentence (#42).
    (diag,) = fired(BUREAUCRATIC, "AIR001")
    assert diag.metrics["sentence_seconds"] >= 10
    assert diag.severity == "error"
    (punct,) = fired(BUREAUCRATIC, "AIR001", config=no_syntax())
    assert punct.severity == "error"


@pytest.mark.parametrize(
    "ending", ["кислота только усилит раздражение.", "ветер лишь усилит боль."]
)
def test_air002_prefers_subject_in_post_colon_clause(ending):
    text = (
        "То же с обветриванием зимой, когда кожа сильно шелушится и покрывается "
        "микротрещинами: " + ending
    )
    assert not fired(text, "AIR002")


def test_air002_preserves_suspension_after_colon():
    text = "Подробности: " + CONVERB
    (diag,) = fired(text, "AIR002")
    assert diag.metrics["subject"] == "Директор"
    assert diag.metrics["verb"] == "согласился"
    assert text[diag.start : diag.end] == CONVERB.rstrip(".")


@pytest.mark.parametrize(
    ("file", "fragment"),
    [
        ("lit-pushkin-vystrel", "ни| было"),
        ("lit-pushkin-metel", "дышать| не можем"),
        ("ai-claude-opus-5-5-default-baikal", "рачка| эпишуры"),
        ("ai-claude-opus-5-5-default-moon", "3474| километров"),
    ],
)
def test_syntax_pause_preserves_dependent_phrases(file, fragment):
    from pathlib import Path

    path = next((Path(__file__).parents[1] / "corpus").rglob(file + ".txt"))
    text = path.read_text()
    before, after = fragment.split("|")
    boundary = text.index(before + after) + len(before)
    assert all(p.start != boundary for p in pauses(text) if p.kind is PauseKind.SYNTAX)


def test_parallel_complements_after_an_intervening_list():
    from pathlib import Path

    text = (Path(__file__).parents[1] / "corpus/human/literary/lit-bunin-dykhanie.txt").read_text()
    boundary = text.index(", что она способна")
    comma = next(p for p in pauses(text) if p.kind is PauseKind.COMMA and p.start == boundary)
    assert comma.optional and comma.refill
    assert any(g.end == boundary + 1 for g in airlint.analyze_text(text, lang="ru").breath_groups)


@pytest.mark.parametrize(
    "text",
    [
        "Старый дом, стоявший на окраине деревни у самого леса "
        "и много лет пустовавший после смерти прежних хозяев, наконец купили.",
        "Вязкая, кислая по составу, низкотемпературная магма, "
        "выдавливаясь из жерла, образует экструзивные купола (игла Монтань-Пеле, 1902 год).",
    ],
)
def test_air002_rejects_unlicensed_subject_predicate(text):
    assert not fired(text, "AIR002")


def test_personal_name_belongs_to_subject():
    text = (
        "Иван Великопольский, студент духовной академии, сын дьячка, "
        "возвращаясь с тяги домой, шел всё время заливным лугом по тропинке."
    )
    (diag,) = fired(text, "AIR002")
    assert diag.metrics["subject"] == "Иван Великопольский"
    assert "while «студент" in diag.message


def test_deep_dependency_subtree_preserves_source_order():
    from airlint.phonetics import Token
    from airlint.syntax import Tree

    tree = Tree([Token("дома", "дома", i, i + 1, head=i - 1 if i else None) for i in range(5000)])
    assert tree.subtree(0) == list(range(5000))
    assert tree.projective(1)


def test_stanza_uses_pretokenized_words_and_maps_ud(monkeypatch):
    import sys
    from types import SimpleNamespace

    from airlint.lang.ru.parse import StanzaParser
    from airlint.lang.ru.segment import segment

    text = "5 документов."
    tokens = list(segment(text).tokens)

    def pipeline(lang, **opts):
        assert lang == "ru" and opts["tokenize_pretokenized"]
        assert opts["download_method"] is None

        def process(sentences):
            assert sentences == [["пять", "документов"]]
            words = [
                SimpleNamespace(upos="NUM", deprel="nummod", head=2, feats=None),
                SimpleNamespace(upos="NOUN", deprel="root", head=0, feats="Case=Gen|Number=Plur"),
            ]
            return SimpleNamespace(sentences=[SimpleNamespace(words=words)])

        return process

    monkeypatch.setitem(sys.modules, "stanza", SimpleNamespace(Pipeline=pipeline))
    StanzaParser().parse_tokens(tokens)
    assert [(t.pos, t.dep, t.head) for t in tokens] == [
        ("NUM", "nummod", 1),
        ("NOUN", "root", None),
    ]
    assert tokens[1].feats == {"Case": "Gen", "Number": "Plur"}
    assert all(text[t.start : t.end] == t.text for t in tokens)


def test_requested_stanza_parser_reaches_cli(capsys, tmp_path, monkeypatch):
    from airlint.lang.ru import parse
    from airlint.models import ModelError

    def missing():
        raise ModelError("missing Stanza test model")

    monkeypatch.setattr(parse, "StanzaParser", missing)
    p = tmp_path / "doc.txt"
    p.write_text("Редактор подписал документы.")
    assert cli.main(["check", "--lang", "ru", "--parser", "stanza", str(p)]) == 2
    assert "missing Stanza test model" in capsys.readouterr().err
    assert cli.main(["check", "--lang", "ru", "--parser", "stanza", "--no-syntax", str(p)]) == 0
