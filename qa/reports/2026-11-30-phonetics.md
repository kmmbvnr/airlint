# Phonetic pipeline (#5) on user texts: evaluation

Issue #27. `main` at `6612204`, base install (RUAccent stress, `silero-stress` not installed),
16 texts in `qa/user-texts/` (3,458 words, 3,412 tokens). Per-text dumps: `qa/reports/phonetics/`.

```sh
uv run python qa/dump_phonetics.py qa/user-texts     # ~4 s, writes qa/reports/phonetics/*.txt
```

Method: I read every sentence of every dump aloud (stressed form) and checked expansions,
sentence boundaries and pauses. I spot-checked the phoneme column on ~35 words with known traps
(assimilation, чт/чн, -тся, -ого, ъ, double consonants, loanwords). Then I probed edge strings
that the user texts don't contain (dates, times, URLs, abbreviations; see "Probes"). The error
counts below are from the 16 user texts only; probe-only errors are listed separately.

## Summary

| Type | Errors | Per 1000 words | Impact on breath groups | Bug |
|---|---|---|---|---|
| Normalisation | 41 | 11.9 | **High**: fake full stops, dropped words, unpronounceable Latin clusters | #29, #30, #31 |
| Segmentation | 14 | 4.0 | **Medium–high**: merged units (missing pauses), wrong sentence count | #32 |
| Stress | 10 | 2.9 | Low for AIR/RHY, medium for ART003 | #33 |
| ё | 5 | 1.4 | Low (stress moves in 3 of 5) | #33 |
| Transcription | 6 | 1.7 | Negligible | none |

The good news: Chekhov's «Хамелеон» (420 words of 19th-century dialogue, ellipses, «Гм!..»,
non-breaking spaces) comes through with **zero** errors, and so does `fiction-dacha-dialogue`.
Ordinary Russian prose is in good shape. The errors cluster in exactly the texts people write at
work: docs, emails, letters, newsletters. Numbers, abbreviations, Latin names and line layout
are where it breaks.

## Normalisation: 41 errors, 11.9 / 1000 words

| Subtype | Count | Example (as written → pipeline) | Expected |
|---|---|---|---|
| Date «N месяца» read as cardinal | 9 | «15 декабря» → «пятнадцать декабря» | «пятнадцатого декабря» |
| Numeric date | 2 | «от 25.11.2026» → «двадцать пять одиннадцать две тысячи двадцать шесть» | «от двадцать пятого одиннадцатого две тысячи двадцать шестого (года)» |
| Ordinal with «-го» | 2 | «подключились 31-го» → «тридцать первый» | «тридцать первого» |
| Case agreement | 1 | «в течение 14 дней» → «четырнадцать» | «четырнадцати» |
| Abbreviation not expanded | 3 | «Исх.», «на 12 л. в 1 экз.» → «исх», «л», «экз» (each dot becomes a full stop) | «исходящий», «листах», «в одном экземпляре» |
| Numbered list «1.» | 6 | «1. Сдать…» → «один <full stop> сдать…» | list marker: no word, item pause |
| Latin word letter by letter | 9 | «PostgreSQL» → «постгрескл», «MySQL» → «мискл», «iOS» → «иос», «Ctrl» → «ктрл», «issues» → «иссуес» | «постгрэс-кью-эль», «май-эс-кью-эль», «ай-о-эс», «контрол», «ишьюз» |
| Acronym | 8 | «S3» → «с три», «5 ГБ» → «пять гэбэ», «ИП» → «ип», «СУБД» → «субд», «YAML» → «уайэйэмэл», «X» → «кс» | «эс три», «пять гигабайт», «и-пэ», «эс-у-бэ-дэ», «ямл», «икс» |
| Token dropped | 1 | «утилиты pg_dump или mysqldump» → «утилиты или мисклдумп» | «пэ-гэ-дамп» |

Worst five, read aloud:

1. **«1. Сдать 15 декабря всё…»** (`email-client-delay`, ×3; `ai-readme-cli-tool`, ×3): a numbered
   list becomes «один. сдать пятнадцать декабря…». Every item gets a fake one-word sentence, which
   is a guaranteed idle reset. RHY001 (telegraph) will fire on every numbered list in plain text.
2. **«Исх. № 147 от 25.11.2026»** (`letter-procurement-clarification`): «Исх.» becomes a separate
   sentence, the date is three cardinals. A reader says «исходящий номер сто сорок семь от двадцать
   пятого одиннадцатого…».
3. **«утилиты pg_dump или mysqldump»** (`ai-readme-cli-tool`): `pg_dump` vanishes, `mysqldump`
   becomes /mʲɪˈskldump/ with a /skld/ cluster. That's a free ART001 finding on a word nobody
   stumbles on.
4. **«Поддерживаются PostgreSQL и MySQL. SQLite — просто как файл.»** (`readme-cli-tool`): «постгрескл»,
   «мискл», «склит». Two syllables instead of six for PostgreSQL (≈ 0.8 s too short), plus
   impossible clusters.
5. **«второй этап, который мы обещали сдать 15 декабря»** (`email-client-delay`): «пятнадцать» instead
   of «пятнадцатого» is two syllables short. Every date in business mail is affected.

## Segmentation: 14 errors, 4.0 / 1000 words

| Subtype | Count | Example | Expected |
|---|---|---|---|
| Bold question + answer on the next line merged | 6 | `**Когда списываются деньги?**`⏎`В день подключения…` → one sentence | two sentences: `?` inside `**…**` ends the sentence |
| Inline code right before «.» | 3 | «…командой `bakup list`, восстановить — `bakup restore <дата>`. По умолчанию…» → one sentence | split after «.»: masked code leaves spaces before the dot and razdel doesn't split |
| Single line break, no pause | 5 | «Дмитрий Колесов⏎руководитель проекта», «Директору ООО «Северный терминал»⏎А. В. Григорьеву» → read straight through | a line break in plain text is at least a comma-sized pause, a paragraph-sized one in signatures and address blocks |

Worst: the six merged FAQ entries in `docs-faq-billing`. Each question and its answer become one
sentence, so sentence-level counts (RHY003 cadences) are off. The question pause is still there.
The single-line-break case matters more for AIR001: a signature or an address block reads as one
long phrase.

Not counted, but at risk (see #16): Markdown list items without final punctuation are joined by
dash pauses only. `- быстрая установка⏎- простая настройка⏎- поддержка PostgreSQL` is one sentence
with two partial refills.

## Stress: 10 errors, 2.9 / 1000 words

| Word in context | Pipeline | Expected | Text |
|---|---|---|---|
| «почти себе под нос» | с+ебе | себ+е | essay-read-aloud |
| «Ноябрь выдался насыщенным» | н+оябрь | ноя+брь (the lower-case heading «ноябрь» is right) | ai-newsletter-product-update |
| «уверены в своих силах» | св+оих | сво+их | ai-blog-remote-team |
| «ООО «Северный терминал»» | сев+ерный | с+еверный | letter-procurement-clarification |
| hyphenated compounds get only the last stress: «демо-встреча», «месяц-полтора», «эспрессо-машина», «офлайн-режим» ×2, «один-два» | демо-встр+еча… | secondary stress on the first part: д+емо-встр+еча, м+есяц-полтор+а… | blog, landing, newsletters, readme |

Stress depends on context and capitalisation. Analysing each text lower-cased changes the stress
of 8 of 3,412 tokens. That fixes 4 errors above (Ноябрь, своих, себе, Северный) and breaks 2
correct ones («Цены» → цен+ы, Chekhov's «выражение его» → +его). So lower-casing is not a fix,
just evidence that the model is unstable on these words.

## ё: 5 errors, 1.4 / 1000 words

All five are the same pattern: ё restored on a homograph where the reading without ё is right.

| As written | Pipeline | Expected | Text |
|---|---|---|---|
| «Все включали камеру» (plural verb) | всё | все | blog-remote-team |
| «Самое долгожданное» | самоё | с+амое | newsletter-product-update |
| «Оплата и счета» | счёта | счет+а | docs-faq-billing |
| «Акты и счета-фактуры» | счёта-фактуры | счет+а-факт+уры | docs-faq-billing |
| «укрепит берег» | берёг (a verb) | б+ерег | news-embankment |

No missed ё found: texts that omit ё («распознает») are restored correctly.

## Transcription: 6 errors, 1.7 / 1000 words

Good overall. Regressive voicing («Тбилиси» /dbʲ/, «сделал» /zdʲ/, «отдаёт» /dː/), чт → /ʂt/,
-ого → /əvə/, -тся → /tsə/, double consonants, ъ + е (/zje/) and «конечно» /ʂn/ are all right.

| Word | Pipeline | Expected |
|---|---|---|
| «легче» | /ˈlʲektɕɪ/ | /ˈlʲexʲtɕɪ/ (г → х before ч) |
| «интернет» ×3, «кафе» ×2 | soft /tʲ nʲ fʲ/ before е | hard in these loanwords (/ɪntɛrˈnɛt/, /kɐˈfɛ/). Orthoepy allows both; no duration effect |

## Probes: edge strings not in the user texts

Run with `qa/dump_phonetics.py --stdout` on one-line inputs:

| Input | Pipeline | Expected | Problem |
|---|---|---|---|
| «В 2024 г. мы выросли» | «в две тысячи двадцать четыре год» | «в две тысячи двадцать четвёртом году» | case, «г.» |
| «К 2030 году», «С 1 января», «До 5 марта» | «к две тысячи тридцать году», «с один января», «до пять марта» | «тридцатому», «первого», «пятого» | case |
| «в 10:30» | «в десять <colon>» | «в десять тридцать» | **minutes dropped** |
| «с 9:00 до 18:00» | «с девять ноль до восемнадцать ноль» | «с девяти до восемнадцати» | time format |
| «№7» | «номер» | «номер семь» | **number dropped** |
| «XIX век», «1990-х гг.» | «девятнадцать век», «тысяча девятьсот девяностый годы» | «девятнадцатый», «девяностых годов» | ordinals |
| «в 3-м квартале» | «в третий квартале» | «в третьем» | case |
| «3,5 %» | «три целых пять десятых процентов» | «…процента» | case |
| «напр. в 3-м», «в 9 ч. утра» | «напр <full stop>», «ч <full stop>» | «например», «часов», no stop | **fake full stops** |
| «https://example.com», «info@example.com» | «хттпс <colon> ексампл <full stop> ком», «инфо ексампл <full stop> ком» | URL/e-mail as one unit, no stop | **fake full stops** |
| «Готово 🎉 Проверьте» | one sentence, no pause | a pause at the emoji | debatable |
| `1) первый пункт⏎2) второй пункт` | one sentence, bracket pauses only | one item per line | segmentation |

Fine: «т. е.» → «то есть», «т. к.» → «так как», «2-й этаж» → «второй», «1 500 ₽» → «одна тысяча
пятьсот рублей», «+7 (495) 123-45-67» (no dash pauses), «См. рис. 2 и табл. 3 на с. 15» (expanded,
cases slightly off).

## Impact for a writer, ranked

1. **Fake full stops and dropped words** (abbreviation dots, numbered lists «1.», URLs, «№7», «10:30»).
   A fake full stop is a full breath reset plus a 0.55 s pause, so it can hide a real AIR001. A run
   of fake one-word sentences triggers RHY001/RHY002/RHY003 on perfectly normal text: every numbered
   list, every letter header. The writer can't fix this, because there is nothing wrong in their text.
2. **Latin names and acronyms spelled letter by letter.** Every technical text has them. They create
   consonant clusters no reader produces («мисклдумп», «постгрескл», «ктрл»), so ART001/ART002 will
   flag product names. Durations also come out short by 0.5–1 s per name.
3. **Missing pauses at line breaks and merged sentences** (signatures, address blocks, bold Q&A,
   inline code before «.»). These make breath groups longer than they are read, so AIR001 false
   positives land on emails and letters. That's the genre where a writer most wants a correct answer.
4. **Number case and dates.** One or two syllables (≈ 0.2–0.4 s) per date or number. Rarely enough to
   flip AIR001 alone, but frequent: 14 occurrences in 3,458 words of ordinary business text.
5. **Stress and ё.** They move vowel length inside a word (≈ 0.05–0.1 s) but don't change the syllable
   count. They matter for ART003 (unstressed runs, clashes) and for how quotes in messages look, not
   for breath groups.
6. **Transcription.** Negligible.

## Bugs filed

| Rank | Issue | Type |
|---|---|---|
| 1 | #29 | Normalisation: fake full stops and dropped words (abbreviations, numbered lists, URLs, №, times, pg_dump) |
| 2 | #30 | Normalisation: Latin words and acronyms spelled letter by letter |
| 3 | #32 | Segmentation: line breaks give no pause; bold Q&A and inline code before «.» merge sentences |
| 4 | #31 | Normalisation: number case and dates |
| 5 | #33 | Stress and ё (one list) |

Transcription: no issue (negligible impact).

## Notes for the next evaluations

- On every run, the pipeline prints `[transformers] PyTorch was not found. Models won't be available…`
  to stderr (from RUAccent's import). Harmless, but a writer will read it as an error.
- The silero stress backend (`airlint[neural]`) was not evaluated. A follow-up could run the same dumps
  with it and diff the stress column.
