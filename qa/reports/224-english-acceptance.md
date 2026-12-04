# Independent US English read-aloud evaluation

## Sources and scoring

The production baseline is 59565fab7ac4f193b0d7316062569de1f11a89ad. QA froze its [24 target controls](../controls/english/224-editorial.tsv) at 0e9e974 before running either backend. The [22 additional exhaustive passages](../controls/english/224-exhaustive.jsonl) were frozen at 5727924 before running them. Both panels use model editorial judgments in a neutral US reading. The [protocol](../controls/english/224-protocol.md) describes the scoring and human-source selection. Neither panel has human listener annotations.

Research froze 52 development rows at ce2b61c and 52 held-out rows at 80f918f. Each split has 40 AI-authored draft/edit passages and 12 paragraphs from human authors. Only the named rule and marked interval were judged. Findings outside that target cannot lower target precision. Development is reported separately from evaluation. The Russian 92-passage benchmark counts all unlabelled predictions against precision. Only our exhaustive English comparison uses that convention.

| Historical Russian default rules | Matched findings / findings (precision) | Covered spans / labelled spans (recall) |
|---|---:|---:|
| Breath | 9/15 | 9/10 |
| Syntax | 5/5 | 5/10 |
| Articulation | 40/58 | 36/38 |
| Rhythm | 12/13 | 10/20 |

The published Russian benchmark excludes pitch. Its separate TTS writer evaluation rated 10 of 21 PRO001 findings useful, eight debatable and three false positives. These numbers measure writer utility, not reference-span recall. [Russian family benchmark](llm-baseline.md) · [Pitch and reference inhales](131-integrated-level2.md)

## Writer sample

QA took the first paragraph of at least 65 words from each author's first two chapters. This yielded 1,357 words from Jane Addams, Willa Cather and Booker T. Washington. One Addams paragraph contributed 838 words, so pooled results give this author more weight. Washington is also in the research development set. This is a writer audit, not a second source-disjoint holdout. All six inputs, their pinned sources and hashes are in the [sample](../controls/english/224-human/manifest.json). The [baseline ratings](../ratings/224-english-writer-baseline.csv) include every distinct finding from either backend with its source offsets. Rules produced 27 and Kokoro 31 findings. The weak auxiliary in “am not quite sure” led to a separate neutral-prose reproduction in [#229](https://github.com/kmmbvnr/airlint/issues/229).

## Running the panels

Install the wheel and its neural extras in a fresh environment. Set AIRLINT_OFFLINE=1 and AIRLINT_CACHE to the acquired model cache. Run the scripts with that environment's Python. The panel runner invokes its sibling airlint executable, requests an explicit backend for both passes, and checks the public TXT API. The research scorer validates source offsets, counts matching predictions and labels separately for exhaustive rows, and returns passage-level counts for targeted rows.

```sh
python qa/controls/english/evaluate_224.py panel.json
python qa/controls/english/score_224.py qa/controls/english/224-exhaustive.jsonl family.json
git show 80f918f:corpus/en-read-aloud/eval.jsonl > /tmp/224-eval.jsonl
python qa/controls/english/score_224.py /tmp/224-eval.jsonl research-holdout.json
```
