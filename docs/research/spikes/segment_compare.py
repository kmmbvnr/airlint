"""Spike for #2: sentence segmentation on tricky Russian cases.

Each case lists the expected sentences. A case passes when the splitter returns exactly
those sentences (whitespace-trimmed).

Usage: python -I segment_compare.py [razdel] [spacy_sm] [stanza]
"""

import os
import sys
import time

CASES = [
    ["Он ушёл в 18:30, т. е. за полчаса до конца смены.", "Потом вернулся."],
    ["Доклад сделал С. П. Иванов из МГУ.", "Вопросов не было."],
    ["«Ты где?» — спросила она.", "— «Дома», — ответил он."],
    ["Это не просто инструмент.", "Это свобода.", "Быстро.", "Точно."],
    ["Мы обновили Python до версии 3.12 и перезапустили CI.", "Всё работает."],
    ["Купите: молоко, хлеб, яйца; заодно — сыр (если будет).", "И не забудьте сдачу!"],
    ["Цена выросла на 5 % в 2024 г. и ещё на 3 % в 2025 г.", "Это много?"],
    ["Он сказал: «Приду завтра.", "Жди».", "И ушёл."],
    ["Пришёл, увидел, победил...", "А потом?"],
    ["См. рис. 3 и табл. 2 на с. 15.", "Там всё видно."],
    ["Вторая глава (см. выше) короче!", "Но интереснее?!", "Да."],
    ["Привет!Как дела?", "Хорошо."],
]


def s_razdel():
    from razdel import sentenize

    return lambda t: [s.text for s in sentenize(t)]


def s_spacy():
    import spacy

    nlp = spacy.load("ru_core_news_sm", exclude=["ner", "lemmatizer", "attribute_ruler"])
    return lambda t: [s.text for s in nlp(t).sents]


def s_stanza():
    import stanza

    nlp = stanza.Pipeline("ru", dir=os.environ.get("STANZA_DIR") or stanza.resources.common.DEFAULT_MODEL_DIR,
                          processors="tokenize", verbose=False, use_gpu=False)
    return lambda t: [s.text for s in nlp(t).sentences]


SPLITTERS = {"razdel": s_razdel, "spacy_sm": s_spacy, "stanza": s_stanza}


def main():
    for name in sys.argv[1:] or list(SPLITTERS):
        fn = SPLITTERS[name]()
        ok, fails = 0, []
        t0 = time.perf_counter()
        for case in CASES:
            got = [s.strip() for s in fn(" ".join(case))]
            if got == case:
                ok += 1
            else:
                fails.append(got)
        dt = time.perf_counter() - t0
        print(f"## {name}: {ok}/{len(CASES)} cases, {len(CASES) / dt:.0f} paragraphs/s")
        for f in fails:
            print("   FAIL:", " | ".join(f))


if __name__ == "__main__":
    main()
