# Rhythm profiles of Russian prose

## What the corpus can answer

Twenty-four Russian Wikipedia excerpts each share a topic with two independently prompted AI drafts. One prompt requests a popular-science explanation and the other requests infostyle. Both sets came from the same in-session Claude model (`claude-opus-5-5`, as recorded by the corpus). The corpus contains zero documented human edits of those drafts. Measuring an editing effect requires a licensed edited version linked to its original draft. The literary excerpts provide a descriptive reference. The deliberately constructed defects and controls show the range of the test fixtures.

## Measurement

The script calls `airlint.analyze_text` once per file. It uses the Russian prose defaults from airlint revision `cd3b206f3d7a86a5a22095ce00b23227c9feeb3c`, an 8 s tank, rule-based durations, RUAccent 1.6.0 (tiny2.1 and dictionary), spaCy 3.8.18 and ru_core_news_sm 3.8.0. Durations and pauses are simulated. There are no recordings in this comparison.

- Group duration includes speech and internal micro-pauses. The closing inhale pause is excluded.
- Each five-group window advances one group within a document. Its coefficient of variation (CV) is the population standard deviation divided by the mean duration. Texts shorter than five groups contribute no windows.
- Pause share is total modelled pause time divided by total modelled elapsed time.
- An idle reset is a group shorter than 1.5 s ending in one of RHY001's full-reset kinds, including end of text. Counts include isolated events and dialogue. The denominator follows the corpus manifest's whitespace word count.

## Reproduction

From the repository root, run the command below. It prints the estimates and regenerates both figures. The measurement used NumPy 2.5.5 and Matplotlib 3.11.2. Use a base installation with the locked development dependencies and the Russian parser model available.

```sh
uv run --locked --with matplotlib==3.11.2 python docs/research/spikes/rhythm_profiles.py
```

[Corpus manifest](../../corpus/MANIFEST.md) · [Topic mapping](../../corpus/topics.yaml) · [Analysis script](spikes/rhythm_profiles.py)

## Observed distributions

| Section | Texts | Words | Groups | Group seconds, median [Q1, Q3] | Windows | Median CV | Pause share | Idle resets / 1,000 words |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| Literary excerpts | 23 | 6,124 | 708 | 2.90 [1.66, 4.46] | 616 | 0.508 | 18.38% | 16.98 |
| Wikipedia excerpts | 24 | 6,473 | 593 | 4.73 [2.96, 7.16] | 497 | 0.505 | 12.81% | 4.33 |
| Default AI prompt | 24 | 4,528 | 508 | 4.11 [2.72, 5.40] | 412 | 0.397 | 15.52% | 4.64 |
| Infostyle AI prompt | 24 | 3,901 | 929 | 1.56 [0.98, 2.60] | 833 | 0.500 | 28.17% | 73.06 |
| Defects and controls | 92 | 1,460 | 206 | 2.58 [0.98, 3.72] | 25 | 0.341 | 16.95% | 45.89 |

Group and window summaries pool observations within each section. Longer texts can contribute more observations. Each histogram has unit area. The box plots show the median and quartiles, with whiskers extending to the most extreme observations within 1.5 interquartile ranges of the box.

![Distribution of modelled group durations](rhythm-profiles/durations.svg)

Each timeline shows the text at the lower median rank when texts in its section are sorted by their median group duration. Each uses the same horizontal time scale.

![Speech and pauses in one text per section](rhythm-profiles/timelines.svg)

## Topic-matched differences

Each estimate is the mean of 24 within-topic differences (AI draft minus Wikipedia excerpt). Each topic has equal weight. Brackets show 95% percentile intervals from 10,000 bootstrap draws of 24 topics with replacement, seed 37. These intervals describe sensitivity to the topic sample. They exclude model, parser and speaker uncertainty.

| Document measure | Default prompt | Infostyle prompt |
|---|---:|---:|
| Median group duration, seconds | −0.90 [−1.31, −0.50] | −3.43 [−3.85, −3.00] |
| Median five-group CV | −0.121 [−0.163, −0.082] | +0.001 [−0.053, +0.061] |
| Pause share, percentage points | +2.82 [+2.01, +3.57] | +15.46 [+14.26, +16.57] |
| Idle resets per 1,000 words | +0.57 [−1.30, +2.45] | +69.49 [+58.08, +81.12] |

The infostyle drafts had shorter groups and more idle resets than their matched Wikipedia excerpts, while their estimated CV difference was close to zero. The default drafts had lower CV, with little evidence of a difference in idle resets. Relative variability and actual group length thus describe different features of these texts.

Topic matching leaves differences in register, passage length and intended audience. One generation session supplies both sets of drafts. The literary section samples several excerpts from some authors, and the defect fixtures deliberately concentrate selected constructions. These comparisons cannot establish an authorship classifier or an effect of human editing.
