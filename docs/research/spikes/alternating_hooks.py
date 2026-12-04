"""Issue #93. Run from the repository root with the default Russian rules backend."""

from collections import Counter
from pathlib import Path
import re

from airlint import analyze_text
from airlint.rules.rhy import dialogue_lines

# Original Russian diagnostic copy for this spike; see the provenance in the report.
CASES = {
    "landing-storage": "Свободно. Мы заберём коробки прямо из квартиры. Бережно. Каждую вещь упакует наш сотрудник. Удобно. Курьер приедет вечером после работы. Спокойно. Ваша мебель хранится в сухом помещении.",
    "landing-calendar": "Легко. Запись открывается прямо на телефоне. Быстро. Клиент выбирает подходящее время. Точно. Напоминание приходит за день до встречи. Просто. Расписание всегда доступно администратору.",
    "landing-laundry": "Чисто. Мы бережно отстираем вашу одежду. Удобно. Курьер заберёт бельё у вашей двери. Вовремя. Заказ вернётся в выбранную вами пятницу. Выгодно. За доставку платить отдельно не придётся.",
    "parallel-seasons": "Весна. С реки уходит последний лёд. Лето. По вечерам над водой кружатся стрекозы. Осень. Вдоль берега тянутся стаи уток. Зима. У пристани замерзают лодки.",
    "parallel-lab": "Утро. Лаборант проверяет температуру раствора. Полдень. Лаборант проверяет температуру раствора. Вечер. Лаборант проверяет температуру раствора. Полночь. Лаборант проверяет температуру раствора.",
    "punchline": "Весь вечер мы собирали велосипед из старых деталей. Перед самым рассветом он наконец поехал. Назад.",
}


def windows(text):
    # A blank line or dialogue line breaks the run; a single prose line wrap does not.
    pieces = re.split(r"\n[ \t]*\n", text)
    for paragraph in pieces:
        start = 0
        for lo, hi in [*dialogue_lines(paragraph), (len(paragraph), len(paragraph))]:
            prose = paragraph[start:lo].strip()
            start = hi
            if not prose:
                continue
            groups = analyze_text(prose, lang="ru").breath_groups
            for i in range(len(groups) - 6):
                run = groups[i : i + 7]
                if all(g.reset == "full_stop" for g in run):
                    yield [g.duration for g in run]


def counts(text):
    eligible = list(windows(text))
    hits = sum(
        all((d < 1.5) == (i % 2 == 0) for i, d in enumerate(run)) for run in eligible
    )
    return Counter(texts=1, eligible=len(eligible), windows=hits, flagged=int(hits > 0))


def main():
    for name, pattern in [
        ("infostyle", "corpus/ai/*-infostyle-*.txt"),
        ("literary", "corpus/human/literary/*.txt"),
        ("nonfiction", "corpus/human/nonfiction/*.txt"),
        ("before", "examples/telegraph-landing/before.txt"),
        ("after", "examples/telegraph-landing/after.txt"),
        ("qa-coffee", "qa/user-texts/landing-coffee-subscription.txt"),
    ]:
        total = Counter()
        for p in sorted(Path(".").glob(pattern)):
            total.update(counts(p.read_text()))
        assert total["texts"], pattern
        print(name, dict(total))
    for name, text in CASES.items():
        print(name, dict(counts(text)))
    sentences = CASES["parallel-seasons"].split(". ")
    for name, text in {
        "separate-paragraphs": ". ".join(sentences[:4])
        + ".\n\n"
        + ". ".join(sentences[4:]),
        "dialogue": "— " + CASES["parallel-seasons"],
        "interrupted": ". ".join(sentences[:4])
        + ".\n— Да.\n"
        + ". ".join(sentences[4:]),
    }.items():
        print(name, dict(counts(text)))


if __name__ == "__main__":
    main()
