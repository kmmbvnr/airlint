# Corpus evaluation: summary and QA reading (#12)

`main` at `c548112` (corpus #47, ART #45, AIR #26). Rules implemented: AIR001, ART001–ART003.
Not yet: RHY001–004 (#7), AIR002 and comma refills (#8), PRO001 (#10). Re-run when they land.

Generated reports (one command each, 12 s for the 165 texts):

```sh
uv run python qa/evaluate.py --label baseline                       # defaults on main (tank 6 s)
uv run python qa/evaluate.py --label tank8 --config qa/configs/tank8.yaml \
    --comments qa/reports/2026-12-01-corpus-comments.yaml            # D12 (tank 8 s), not on main yet
```

- [`2026-12-01-baseline.md`](2026-12-01-baseline.md), [`-texts.csv`](2026-12-01-baseline-texts.csv)
- [`2026-12-01-tank8.md`](2026-12-01-tank8.md), [`-texts.csv`](2026-12-01-tank8-texts.csv): the
  setting the PM decided (D12). All numbers below are from this run unless stated.

**`--backend tts` and `--no-syntax` don't exist yet** (#10, #8). The harness takes `--config`, so each
will be one more config/flag run once implemented.

## 1. Defects: precision and recall

| Rule | Recall | Precision (tank 8) | Precision (tank 6) | QA reading |
|---|---|---|---|---|
| AIR001 | 10/10 (100%) | 91% (1 false on a control) | 71% (4 false) | Good. The one false finding is a 9.3 s sentence with a contrast comma («…, а сегодня за окном ледяной дождь»): D9 / #8. |
| ART001 | 10/10 (100%) | 58% | 58% | Lower bound: 2 of the 8 "false" findings are real knots the labels miss («обязательств по», «ведомств важно»). 5 are the same pattern: a consonant + **вст/встр** onset («нас встретил» ×2, «планировать встречи», «направились к старому», «усталость все»). Read aloud: fluent. |
| ART002 | 8/10 (80%) | 57% | 57% | Lower bound: 4 of the 6 "false" findings are real («статистически значимой взаимосвязи», «предпринимателей проект получил первую премию»…). Misses: «как-как», «то, что» repeats (by design after D3). |
| ART003 | 2/10 (20%) | 20% | 20% | **The 8 misses are label errors**, not rule errors (below). 12 "false" findings are 6–9-syllable unstressed runs in officialese; at `max_unstressed_run 7` (my #46 recommendation) 5 remain. |

### Label problems (corpus review requested by the corpus manifest)

Read aloud and counted with the pipeline's stresses:

- `art003-01-clash3` «сел, встал, взял шарф», `-02-clash4` «дуб, клён, ель, вяз», `-07-clash-names` «Пётр,
  Глеб, Лев, Марк», `-08-clash-imperatives` «Встань, сядь, жди, молчи»: every stress is separated by a
  **comma**. A comma is a pause, and a list of monosyllables is a deliberate staccato, not a clash. The
  rule is right not to fire. `-01` is also labelled "chain of 3 (D4)", which D13 replaced with 4.
- `art003-03` «была неопределённость» (run 4), `-04` «не по-настоящему» (run 3), `-05` «нужна
  переквалифицированная» (run 5), `-10` «необыкновенно красиво» (run 4): all below the decided threshold
  of 6. They read normally aloud.
- The labels mark only the target defect, so real secondary problems count as false positives
  (ART001 ×2, ART002 ×4 above). Precision for ART001/ART002 is understated.

→ #61.

## 2. Noise on good writing (`human/literary`, 23 classics, 6,000 words)

| Rule | tank 6 s | tank 8 s |
|---|---|---|
| AIR001 | 26.0 / 1000 | 15.0 / 1000 |
| ART001 | 1.7 | 1.7 |
| ART002 | 3.3 | 3.3 |
| ART003 | 3.2 | 3.2 |
| **all** | **34.2** | **23.2** |

On my user texts (#39), tank 8 gave 1.2 AIR001 FP per 1000 words. On the classics it's 15, because
19th-century periods are long and built on commas: Chekhov, Bunin, Turgenev. Every one I read aloud
breathes at its commas. Until #8 gives clause commas a partial refill (D9), AIR001 will flag the
classics. The longest groups (Bunin's «Лёгкое дыхание» 19 s, Dostoevsky) are genuinely long periods;
I'd call them *debatable*, not wrong.

### The 10 worst false positives (tank 8, read aloud)

| # | Text | Rule | Span | QA |
|---|---|---|---|---|
| 1 | Chekhov, «Скрипка Ротшильда» | AIR001 8.1 s | «Городок был маленький, хуже деревни, и жили в нем почти одни только старики, которые умирали так редко, что даже досадно.» | A famous rhythmic opening; breath at «деревни,». Needs D9 (#8). |
| 2 | Chekhov, «Тоска» | AIR001 8.1 s | «Извозчик чмокает губами, вытягивает по-лебединому шею, приподнимается и … машет кнутом.» | A chain of actions with commas, each a short breath. |
| 3 | Bunin, «Господин из Сан-Франциско» | AIR001 8.0 s | «Он был твердо уверен, что имеет полное право на отдых, на удовольствия, на путешествие…» | Parallel «на…, на…, на…». Message: «8.0 s (longer than 8 s)» (#42). |
| 4 | Pushkin, «Метель» | ART003 | «бледную и семнадцатилетнюю» (run 7) | Fluent at speed. |
| 5 | Chekhov, «Тоска» | ART003 | «оглядывается на седока» (run 7) | Fluent. |
| 6 | Turgenev, «Хорь и Калиныч» | ART001 /sfstrʲ/ | «Нас встретил» | Everyday phrase; the вст- onset pattern again. |
| 7 | Pushkin, «Метель» | ART002 /d/ ×3 | «друг без друга дышать» | Fluent alliteration. |
| 8 | Tolstoy, «После бала» | ART002 sibilants | «через всю залу шла» | No stumble. |
| 9 | Bunin, «Лёгкое дыхание» | ART003 clash ×4 | «пришло к **ней** всё **то**» | **Bug**: «ней», «то» should not extend a chain (D13). `chain_weak_words` has only nominative forms. |
| 10 | Bunin, «Господин из Сан-Франциско» | ART003 clash ×4 | «**него** был **тот** довод» | Same bug: «него», «тот». Also «**меня** верст пять» (Turgenev). |

The full list of findings on human texts, with these comments, is at the end of `2026-12-01-tank8.md`.

## 3. Separability: Wikipedia nonfiction vs Claude (24 topic-matched pairs + 12 infostyle)

This is **Claude-only** (all AI texts are claude-opus-5-5, generated in-session), against Wikipedia leads.

| Metric (tank 8) | Wikipedia | Claude default | Claude infostyle | AUC default | Paired |
|---|---|---|---|---|---|
| duty cycle (pause share) | 0.12 | 0.15 | 0.27 | **0.89** | 0.92 |
| breath max s | 19.5 | 9.9 | 6.1 | **0.02** | 0.00 |
| breath mean s | 7.2 | 5.2 | 2.0 | **0.14** | 0.08 |
| words / sentence | 17.2 | 13.2 | 5.9 | **0.13** | 0.08 |
| breath CV | 0.66 | 0.49 | 0.66 | 0.14 | 0.12 |
| AIR001 / 1000 | 26.4 | 16.1 | 0.0 | 0.17 | 0.17 |
| ART003 / 1000 | 16.2 | 8.8 | 1.6 | 0.31 | 0.25 |
| ART001, ART002 / 1000 | | | | 0.53, 0.60 | ~0.5 |

What it means:

- **The rhythm features separate the two sets almost perfectly**: pause share AUC 0.89, longest breath
  group 0.02, mean breath group 0.14. In 22 of 24 topics the Claude text has a higher pause share than
  the Wikipedia article on the same topic.
- **The direction is the opposite of "AI suffocates".** Claude writes *shorter, more evenly sized*
  sentences (CV 0.49 vs 0.66) than Wikipedia. Wikipedia is the one that suffocates: it gets more AIR001,
  and twice the ART003 (long Latin-Greek terms). The "infostyle" prompt pushes this to the extreme: 6
  words per sentence and 27% pauses. That's the telegraph mode from the concept.
- So the AI signal for Claude lives in the **RHY rules** (telegraph, pause-heavy, metronome), which
  aren't implemented yet. AIR001 and ART rules don't detect AI; they find hard-to-read text of any
  origin, which is mostly human encyclopedic prose here. Expect RHY001/RHY002/RHY004 to carry the
  separation when #7 lands; re-run this then.
- Caveat: Wikipedia leads are a dense register. A topic-matched human *popular-science* source would
  be a fairer comparison than an encyclopedia, which the corpus can't offer under a free license yet.

## 4. Gold breath points

None in the corpus yet (manifest: "needs a human reading aloud"). The harness doesn't compute
breath-point accuracy. That needs a few texts read aloud and annotated; I can do 5 texts if the PM wants it.

## Issues filed and comments

| Where | What |
|---|---|
| #60 `bug` `role:dev` | ART003 `chain_weak_words` misses oblique pronouns and demonstratives (ней, него, меня, то, тот…) |
| #61 `role:research` | Corpus labels: 8 of 10 ART003 defect texts conflict with D4/D13; secondary defects unlabelled |
| #51 (comment) | ART001 false positives on «…с/в + вст-/ст-» junctions («нас встретил») |
| #42 (comment) | «Breath group lasts 8.0 s (longer than 8 s)» |
| #8 (comment) | AIR001 on the classics, 15/1000 at tank 8, all clause-comma breaths (D9) |
