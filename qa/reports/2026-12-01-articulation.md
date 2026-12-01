# ART001–ART003 articulation rules on user texts: evaluation

Issue #46. Revision `3d3bdf0` (`origin/dev/9-articulation`, PR #45, not merged yet), branch defaults:
ART001 `junction_threshold 5.0`, ART002 `min_onset_run 3`, `min_sibilants 5`, ART003 `clash_chain 3`,
`max_unstressed_run 6`. 16 user texts (3,458 words), read aloud **at normal speed**. Ratings:
`qa/ratings/2026-12-01-articulation.csv`. Controls: `qa/controls/` (see its `MANIFEST.yaml`).

```sh
uv run python qa/rate.py sheet qa/user-texts --feature articulation   # then keep ART* rows
uv run airlint check qa/controls/twisters qa/controls/euphony qa/controls/latin-probe.txt
uv run airlint check qa/user-texts --config art.yaml                  # sensitivity
```

## Verdict as a writer

- **ART001 (junction clusters) works.** 4 findings, 2 real stumbles («часть старых», «данных в сжатом»),
  0 on classic prose and poetry, and every constructed junction twister caught. Ship as is.
- **ART002 (onset/sibilant repeats) is borderline.** 1 useful finding in 6. It catches every twister,
  but also Chekhov's «Слышен собачий визг». Ship at `info` severity.
- **ART003 (stress rhythm) at the branch defaults is unusable.** 35 findings, 34 false positives, 0 useful.
  20 of them are "stress clashes" through a pronoun or particle («помогли **нам** стать», «назад **мы**
  сдали», «Звучал **мне** долго»). With D13 (`clash_chain 4`, which the branch doesn't apply yet) and
  `max_unstressed_run 7`, it drops to 3 findings and keeps both real positives.

## Results at the branch defaults

| Rule | Findings | useful | debatable | false positive | Precision | FP / 1000 words |
|---|---|---|---|---|---|---|
| ART001 | 4 | 2 | 1 | 1 | 50% | 0.3 |
| ART002 | 6 | 1 | 2 | 3 | 17% | 0.9 |
| ART003 | 35 | 0 | 1 | 34 | 0% | 9.8 |
| **all** | **45** | **3** | **4** | **38** | **7%** | **11.0** |

Missed problems in the user texts: none. I read every text at speed looking for knots; the only
stumbles were the three useful findings above. ART001 and ART002 never fire on Latin, product names or
acronyms (`latin-probe.txt`: PostgreSQL, MySQL, mysqldump, Ctrl+Shift+X, S3, СУБД, YAML, 5 ГБ, iOS,
GitHub, pg_dump, API, CLI: 0 findings), because expanded tokens break the phrase. So #30 doesn't leak in.

### FP per 1000 words by genre

| Genre | Words | FP @ branch defaults | per 1000 | FP @ recommended | per 1000 |
|---|---|---|---|---|---|
| Business email / letter | 571 | 7 | 12.3 | 1 | 1.8 |
| Docs / README / FAQ | 589 | 3 | 5.1 | 0 | 0 |
| Blog / newsletter / essay | 1,098 | 16 | 14.6 | 2 | 1.8 |
| Marketing | 373 | 3 | 8.0 | 1 | 2.7 |
| News | 185 | 0 | 0 | 0 | 0 |
| Fiction (Chekhov + dacha) | 617 | 9 | 14.6 | 2 | 3.2 |
| **all** | 3,458 | 38 | 11.0 | 6 | 1.7 |

## Controls

**Positive: 10 tongue-twister sentences I wrote (`qa/controls/twisters/`): 9 of 10 caught.**

| Sentence | Caught by |
|---|---|
| «текст вступительной речи и контекст встроенных функций» | ART001 /kstfst/, /kstfstr/ |
| «Процесс производства продуктов питания постоянно проверяется» | ART002 /p/ ×6 |
| «Шесть сушёных шишек…» | ART002 sibilants |
| «Специалист с сопроводительным списком спешно сверял счета» | ART001 + ART002 ×2 |
| «Из-за встреч с шестью страховщиками…» | ART001 /tɕʂʂ/ (D1 works) + ART002 |
| «Агентств страховых в стране…» | ART001 /ntstfstr/, /xfstr/ + ART002 |
| «В тот год снег шёл всю ночь…» | ART003 clash ×6 |
| «Это рассматривалось исследователями как недоразумение» | ART003 run of 10 |
| «Сшитые штаны шёлковой шерсти щедро шуршали» | ART002 /ʂ/ ×4 + sibilants |
| **«Карл у Клары украл кораллы, а Клара у Карла украла кларнет»** | **missed** |

The miss is the most famous Russian tongue twister. Its difficulty is the /kr/–/kl/–/rl/ alternation of
liquids, not a repeated onset (the vowel-initial «украл» breaks the run) and not sibilants. No rule
models liquid alternation.

**Negative: 5 classic euphonious passages (`qa/controls/euphony/`, 725 words, all public domain).**

| Text | Words | Branch defaults | Recommended |
|---|---|---|---|
| Пушкин, «Зимнее утро» | 121 | 1 (ART003 «Еще ты дремлешь») | 0 |
| Пушкин, «К *** (Я помню чудное мгновенье…)» | 103 | 2 (ART003 «Звучал мне долго», «забыл твой голос») | 0 |
| Лермонтов, «Парус» | 59 | 1 (ART003 «ним луч солнца») | 0 |
| Пушкин, «Метель» (opening) | 263 | 6 (5 ART003 unstressed runs + ART002 «друг без друга дышать») | 2 |
| Бунин, «Антоновские яблоки» (opening) | 179 | 4 (ART003 «все мёд пьют», «ест их с сочным», …) | 0 |
| **all** | 725 | **14 (19.3 / 1000)** | **2 (2.8 / 1000)** |

ART001 fires 0 times on the classics, which is exactly right. Every ART003 clash in the poems runs through
«мне», «твой», «ты», «их», «так», «ним».

## Top false positives (read aloud at speed)

1. **«Звучал мне долго голос нежный»** (Пушкин): ART003 clash through «мне». The most euphonious line in
   Russian poetry, flagged for rhythm.
2. **«помогли нам стать»**, **«назад мы сдали»**, **«спасло нас осенью»**, **«стороны мы делаем»**: personal
   pronouns counted as stressed. D13 says they don't extend a chain; the branch still counts them.
3. **«Слышен собачий визг»** (Chekhov): ART002 sibilant run. Sound painting, no stumble.
4. **«вас в список»**: ART001 /sfspʲ/. An everyday phrase («добавим вас в список»), completely fluent.
5. **«поставить подписку на паузу»**: ART002 /p/ ×3. Audible alliteration, but fluent, and a common
   collocation.
6. **«микроменеджмента и сосредоточились»**, **«синхронизируются автоматически»**: ART003 unstressed runs of
   6–7. Long Russian words; nothing blurs at speed. Still fires at run 7 for «микроменеджмента…».
7. **«слезящихся глазах»** (Chekhov): ART002. The word itself is long; nothing to fix.
8. **«понимать друг друга»**, **«ещё три раза»**: ART003 chain of 3 content words. Fluent set phrases.

Useful, for contrast: «часть **старых**» (/stʲst/, I slurred it), «данных **в сжатом**» (/xvʐʐ/, I stumbled),
«в **т**ёмной **т**еме **т**еперь» (t-t-t).

## Threshold sensitivity (ART003; ART001 and ART002 at branch values)

| clash_chain | max_unstressed_run | User texts | Euphony controls | Twister positives kept | Golden ART cases |
|---|---|---|---|---|---|
| 3 (branch) | 6 (branch) | 35 | 13 | 2/2 | pass, except «Вот мой дом» xfail |
| 4 (D13) | 6 | 14 (0 clashes) | 5 | 2/2 | pass |
| **4** | **7** | **3** | **1** | **2/2** | **pass** |
| 4 | 8 | 1 | 0 | 2/2 | **breaks** `art003-unstressed-run` (run of 7) |

ART002 `min_sibilants 6` removes both Chekhov FPs and keeps the twisters, **but loses the golden folk
twister «Шла Саша по шоссе и сосала сушку»** (exactly 5 sibilants). The Chekhov phrases also have 5
sibilants with 4 place changes, so neither count nor place changes separates them. Keep 5 and accept it.

**Recommended defaults:** ART001 unchanged (`junction_threshold 5.0`, `in_word_threshold 7.0`);
ART002 unchanged, severity `info`; ART003 `clash_chain 4` with pronouns and possessives excluded (D13),
`max_unstressed_run 7`. That gives 13 findings on the user texts: 3 useful, 4 debatable, 6 FP.
Precision 23% (useful + debatable 54%), 1.7 FP per 1000 words.

## Messages and spans

Checked on all 45 findings plus the controls:

- **Spans are the junction or the run, never the whole sentence** ✅ («часть старых», «данных в сжатом»).
- **ART001 shows the phonemes and the words** ✅: `Hard junction /kstfst/ in «текст вступительной»`. But IPA
  is opaque to most writers. Add the letters («…кст вст…») and a hint («a reader has to say 6 consonants
  in a row»).
- **ART002** ✅ shows the repeated sound and the words. For sibilant runs the IPA string
  (`/szstɕʂʂssɕː/`) means nothing to a writer; «7 hissing sounds (с, ш, щ, ч) in 6 syllables» does.
- **ART003 doesn't show where the stresses are.** `Stress clash: 3 stressed syllables in a row in «помогли
  нам стать»` should mark them («помогли́ на́м ста́ть»), so the writer can check the stress placement.
  Half these findings would have been obviously wrong to the writer at a glance.
- **None of the three rules says what to do.** A short hint per rule would turn "debatable" into
  "useful": reorder, use a synonym, add a vowel-initial word between.

## Issues filed

| Issue | Labels | What |
|---|---|---|
| #49 | bug, role:dev | ART003: apply D13 (chain ≥ 4; pronouns, possessives and particles don't extend a chain) |
| #50 | bug, role:dev | ART messages: stress marks for ART003, letters next to IPA, a fix hint |
| #51 | role:research | ART thresholds: `max_unstressed_run 7`, `min_sibilants` stays 5; liquid-alternation gap («Карл у Клары») |
