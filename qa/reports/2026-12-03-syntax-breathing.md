# Syntax-aware breathing on Russian prose

Yes. With syntax enabled, 37 of the 46 literary AIR001 warnings whose endpoints disappeared were false alarms in my silent reading. One useful warning also disappeared.
On the labelled defects, AIR001 precision rose from 91% to 100%, while recall fell from 100% to 90%.
AIR002 was useful on the lunar illuminance example. Two of its four real-text messages misidentified either part of the subject or the verb.

## AIR001 on the original tank-8 sample

Tested `871dbce` with the installed Russian spaCy model. Each pair uses the same executable, texts, modes and tank. The single setting changed was `syntax.enabled`. I used the 165 IDs in the original tank-8 results CSV with their source and labels from `d5255b1`; later corpus additions would otherwise change the denominators. The separate user sample comes from #39.

| Section | Words | Punctuation only: count / per 1,000 | Syntax: count / per 1,000 |
|---|---:|---:|---:|
| Literary (23) | 6,000 | 86 / 14.3 | 50 / 8.3 |
| Nonfiction (24) | 6,408 | 162 / 25.3 | 122 / 19.0 |
| AI (36) | 6,412 | 71 / 11.1 | 29 / 4.5 |
| Defects (82) | 1,392 | 19 / 13.6 | 15 / 10.8 |
| User sample (16) | 3,458 | 20 / 5.8 | 12 / 3.5 |

The defect scorer excludes explicitly acceptable secondary findings from its precision denominator. Without syntax, 10 findings were correct, eight acceptable and one false positive (10/11 precision, 10/10 recall). With syntax, nine were correct, six acceptable and zero false positives (9/9 precision, 9/10 recall). The lost label is the uphill walk in `air001-09-split-contrast`. I can breathe before «где стояла старая пожарная вышка». Its label is under [review](https://github.com/kmmbvnr/airlint/issues/100).

## What disappeared in literature

I matched warnings within the same text by their end offset, where the flagged breath group ends. Of 86 original endpoints, 40 remained and 46 disappeared; syntax introduced ten new endpoints. Ten of the 46 disappeared spans still overlapped a warning at a different endpoint. The other 36 no longer overlapped a warning.

The [individual ratings](../ratings/2026-12-03-syntax-breathing.csv) identify every reviewed span by ID and character offsets. Of the 46 old endpoints, 37 were false positives, eight debatable, and one useful. «Тут он принялся переписывать мою подорожную, а я занялся рассмотрением картинок» makes the benefit audible: the new actor and action give the reader a breath. In contrast, Pushkin’s question «если мы друг без друга дышать не можем … то нельзя ли …» still taxes the listener. The proposed inhale between «дышать» and «не можем» breaks the verb phrase.

I also rated the first syntax-on AIR001 in each of the 21 literary texts with a warning: 14 false positives, six debatable, one useful. This samples across authors; it does not estimate precision for all 50 warnings. The useful example was Bunin’s long parallel description of the schoolgirl. Phrasing at «счастливых девочек, что она способна» would help.

## AIR002 on all current human, AI and user texts

| Text | Rating | What the writer hears |
|---|---|---|
| Chekhov, Student | Right place, bad message | «Иван Великопольский … шел» really hangs, but the stated insertion starts with his surname. Start after the full name. |
| Wikipedia, Antibiotics | Debatable | «определение … гласит» is delayed by a short attribution. Keeping the author and date here works as an introduction. |
| Wikipedia, Moon | Useful | The conditions between «Освещённость» and «составляет» delay the measurement. Naming both ends of the dependency makes the warning actionable. |
| Wikipedia, Volcano | False positive | The verb is «образует». The supposed verb «игла» is a noun inside a parenthetical example. |

No AIR002 warnings appeared in the 48 AI texts or 16 user texts. Seconds make the delay intelligible when the anchors are correct. In the defect controls the director, scientists, method and company sentences each defer their main verb through a substantial insertion, and all four miss AIR002. These are useful cases for the [parser comparison](https://github.com/kmmbvnr/airlint/issues/75). The half-caught set also contains a misleading success: in «Старый дом … наконец купили», the house is the object of «купили».

## Five reference texts

**Caveat: the reference here is an AI annotator's silent reading (claude-opus-5-5, QA session), not a human recording and not verified. Treat every number as "model vs one careful AI reading", not as accuracy.**

Same one-to-one matching within two words as [the original reference](2026-12-02-breath-reference.md). Punctuation-only reproduces the reference report's figures.

| Text | Reference inhales | Model inhales, off → on | Precision, off → on | Recall, off → on |
|---|---:|---:|---:|---:|
| Infostyle aurora | 21 | 42 → 42 | 50 → 50% | 100 → 100% |
| Bunin | 19 | 11 → 15 | 100 → 80% | 58 → 63% |
| Chekhov | 36 | 42 → 50 | 69 → 66% | 81 → 92% |
| Antibiotics | 21 | 16 → 20 | 94 → 80% | 71 → 76% |
| Aurora | 29 | 20 → 24 | 80 → 71% | 55 → 59% |
| All | 126 | 131 → 151 | 70 → 66% | 73 → 79% |

Disagreement 3 improved slightly in aggregate. Bunin gained one matched inhale, but «девочек, что она способна» and «как она, ни за кем» still have no refill. Disagreement 4 improved at «с верхней атмосферой | происходит возбуждение». The other reference spot after «в конце пути частицы» still has no inhale; the model goes on to «плотность атмосферы | падает».

## Boundary inspection and follow-ups

I inspected the CLI timelines for the comma triplet, Bunin, the aurora article and all ten AIR002 defect files. «Пришёл, увидел, победил» remained one 1.9-second group. The project/predicate split in «проект | получил» and the completed insertion in «документы, | приняла» read naturally. The report, director, scientists, house, method, company and book examples had no interior breath; the long and short boy examples each remained one group.

A scan of all 140 unpunctuated syntax resets in the current corpus found none immediately after the standalone prepositions в, на, с, от, по, из, за, без, для, при, между, о, к or до. It did find breaks inside noun phrases, including «рачка | эпишуры» and «3474 | километров». The observed failures concern where a split is permitted or what the parser attached. This sample gives no basis for changing the 75%/60% gates or the three-second AIR002 threshold.

Filed [noun reported as verb](https://github.com/kmmbvnr/airlint/issues/106), [inhales inside phrases](https://github.com/kmmbvnr/airlint/issues/107), [surname included in insertion](https://github.com/kmmbvnr/airlint/issues/108), [missed parallel clause refill](https://github.com/kmmbvnr/airlint/issues/109) and [object reported as subject](https://github.com/kmmbvnr/airlint/issues/110).

To repeat the current corpus and reference measurements:

```sh
uv sync
printf 'syntax:\n  enabled: false\n' > /tmp/airlint-no-syntax.yaml
uv run python qa/evaluate.py --label breath-ref --out /tmp/airlint-ref
uv run python qa/evaluate.py --config /tmp/airlint-no-syntax.yaml --label punctuation --out /tmp/airlint-ref
uv run airlint check --explain corpus/defects/air002*.txt
uv run airlint check --format json qa/user-texts
uv run airlint check --no-syntax --format json qa/user-texts
```
