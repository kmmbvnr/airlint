"""Build corpus/human/literary from Russian Wikisource (#3). Reproducible: re-run to refresh.

Each excerpt is 150-300 words of contiguous paragraphs. It starts at the first paragraph of
>= 40 words that is not an editorial note. Excerpts in pre-reform spelling (ѣ, і, ѳ, final ъ)
are rejected. All authors died before 1954, so the works are in the public domain in Russia
(life + 70 years) and in the US (published before 1930).

Usage: python -I build_literary.py
"""

import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("wiki", HERE / "wiki.py")
wiki = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wiki)

AUTHORS = {
    "Чехов": ("Чехов А. П.", 1904),
    "Пушкин": ("Пушкин А. С.", 1837),
    "Лермонтов": ("Лермонтов М. Ю.", 1841),
    "Тургенев": ("Тургенев И. С.", 1883),
    "Толстой": ("Толстой Л. Н.", 1910),
    "Бунин": ("Бунин И. А.", 1953),
    "Куприн": ("Куприн А. И.", 1938),
    "Гаршин": ("Гаршин В. М.", 1888),
    "Достоевский": ("Достоевский Ф. М.", 1881),
}
WORKS = [
    ("lit-chekhov-toska", "Тоска (Чехов)/Версия 2", "Чехов", 1886),
    ("lit-chekhov-student", "Студент (Чехов)", "Чехов", 1894),
    ("lit-chekhov-vanka", "Ванька (Чехов, 1884)", "Чехов", 1884),
    ("lit-chekhov-kryzhovnik", "Крыжовник (Чехов)", "Чехов", 1898),
    ("lit-chekhov-futlyar", "Человек в футляре (Чехов)/Версия 2", "Чехов", 1898),
    ("lit-chekhov-skripka", "Скрипка Ротшильда (Чехов)", "Чехов", 1894),
    (
        "lit-pushkin-smotritel",
        "Повести покойного Ивана Петровича Белкина (Пушкин)/Станционный смотритель",
        "Пушкин",
        1831,
    ),
    (
        "lit-pushkin-metel",
        "Повести покойного Ивана Петровича Белкина (Пушкин)/Метель",
        "Пушкин",
        1831,
    ),
    (
        "lit-pushkin-vystrel",
        "Повести покойного Ивана Петровича Белкина (Пушкин)/Выстрел",
        "Пушкин",
        1831,
    ),
    ("lit-lermontov-taman", "Герой нашего времени (Лермонтов)/СО/Тамань", "Лермонтов", 1840),
    ("lit-turgenev-bezhin", "Бежин луг (Тургенев)", "Тургенев", 1851),
    ("lit-turgenev-mumu", "Муму (Тургенев)/Версия 2", "Тургенев", 1854),
    ("lit-turgenev-khor", "Хорь и Калиныч (Тургенев)", "Тургенев", 1847),
    ("lit-tolstoy-posle-bala", "После бала (Толстой)", "Толстой", 1911),
    ("lit-tolstoy-sevastopol", "Севастополь в декабре месяце (Толстой)", "Толстой", 1855),
    ("lit-bunin-antonovskie", "Антоновские яблоки (Бунин)/Версия 2", "Бунин", 1900),
    ("lit-bunin-dykhanie", "Легкое дыхание (Бунин)/Версия 2", "Бунин", 1916),
    ("lit-bunin-gospodin", "Господин из Сан-Франциско (Бунин)/Версия 2", "Бунин", 1915),
    ("lit-kuprin-braslet", "Гранатовый браслет (Куприн)/Глава 3", "Куприн", 1911),
    ("lit-kuprin-olesya", "Олеся (Куприн)/Версия 2", "Куприн", 1898),
    ("lit-garshin-cvetok", "Красный цветок (Гаршин)", "Гаршин", 1883),
    ("lit-garshin-attalea", "Attalea princeps (Гаршин)", "Гаршин", 1880),
    ("lit-dostoevsky-nochi", "Белые ночи (Достоевский)", "Достоевский", 1848),
]
OLD = re.compile(r"[ѣіѳѢІѲ]|[б-джзй-нп-тф-щ]ъ\b")
EDITORIAL = re.compile(
    r"(?i)собрани[ея] сочинений|издани|том\b|источник|печатается по|примечани|глава\s+[IVX\d]"
)


def pick_start(paras):
    for i, p in enumerate(paras):
        if (
            wiki.words(p) >= 40
            and not EDITORIAL.search(p)
            and not p.lstrip().startswith(("—", "–"))
        ):
            return i
    return 0


def main():
    for wid, title, author, year in WORKS:
        _, revid, paras = wiki.paragraphs("ws", title)
        start = pick_start(paras)
        chosen, n = [], 0
        for p in paras[start:]:
            if n >= 150 and n + wiki.words(p) > 300:
                break
            chosen.append(p)
            n += wiki.words(p)
        text = "\n\n".join(chosen)
        if OLD.search(text):
            print(f"SKIP {wid}: pre-reform spelling in excerpt")
            continue
        if n > 360:  # a single huge paragraph: cut at a sentence end near 300 words
            sents = re.split(r"(?<=[.!?…])\s+", text)
            text, n = "", 0
            for s in sents:
                if n >= 150 and n + wiki.words(s) > 300:
                    break
                text += (" " if text else "") + s
                n += wiki.words(s)
        name, died = AUTHORS[author]
        out = HERE.parent / "human" / "literary"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{wid}.txt").write_text(text.strip() + "\n", encoding="utf-8")
        url = wiki.SITE["ws"] + wiki.urllib.parse.quote(title.replace(" ", "_"))
        (out / f"{wid}.yaml").write_text(
            "\n".join(
                [
                    f"id: {wid}",
                    "section: human/literary",
                    f'source: "{url}"',
                    f'source_title: "{title}"',
                    f"revision: {revid}",
                    f"paragraphs_from: {start}",
                    f'license: "public domain (author died {died}; Wikisource transcription of a public-domain text)"',
                    f'author_or_model: "{name}"',
                    f'date: "{year}"',
                    "prompt: null",
                    f"words: {n}",
                    "expected_defects: [none]",
                    'note: "good-rhythm reference prose; rules may still fire on archaic long periods, which is data for #12"',
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"wrote {wid} ({n} words, from paragraph {start})")


if __name__ == "__main__":
    main()
