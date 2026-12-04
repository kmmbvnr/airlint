# Independent US English read-aloud evaluation

**Release verdict on merged main f8ecfbd. Keep US English experimental.** On the 92 target passages, rules found 22/27 required spans and flagged 0/47 protected negatives. Kokoro found 27/30 and flagged 1/51. Syntax recovered the restrictive-clause defect and three fresh substitutions, but both backends missed the two labelled syntax spans on the independent exhaustive panel. On 120 held-out recordings, Kokoro recovered 31/45 punctuation pauses at 50% precision and 4/53 whitespace pauses. These limits matter to writers deciding where to break a sentence or pause aloud. [Tested revision](https://github.com/kmmbvnr/airlint/commit/f8ecfbd98933f801a6d09dfeeb5ce0be2f9490e6)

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

## Research holdout

The original 52 evaluation passages and the 40-passage extension total 92 (30 positives, 51 negatives, 11 optional). The extension was frozen at 896d95a. The two SHA-256 digests are 64f47857c8fd9958c74a5ab2d4cc6f1746e56538f6f65158ec7c7bbe6fd2e0e8 and 44effc6cab96a741e90bffa24b73816a8f69959a35dfe403526c7e33190746a2. Run the same scorer on both files and pool counts by backend. Per-case rows retain all other findings for inspection in the [holdout audit](../ratings/224-english-holdout.csv).

| Target | Rules baseline hit | Rules candidate hit | Rules negative violations | Kokoro baseline hit | Kokoro candidate hit | Kokoro negative violations |
|---|---:|---:|---:|---:|---:|---:|
| AIR001 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 | 0/3 |
| AIR002 | 0/3 | 3/3 | 0/7 | 0/3 | 3/3 | 0/7 |
| ART001 | 1/3 | 1/3 | 0/3 | 1/3 | 1/3 | 0/3 |
| ART002 | 2/3 | 3/3 | 0/3 | 2/3 | 3/3 | 0/3 |
| ART003 | 2/3 | 2/3 | 0/6 | 2/3 | 2/3 | 0/6 |
| RHY001 | 3/3 | 3/3 | 0/9 | 3/3 | 3/3 | 0/9 |
| RHY002 | 3/3 | 3/3 | 0/4 | 3/3 | 3/3 | 0/4 |
| RHY003 | 3/3 | 3/3 | 0/6 | 3/3 | 3/3 | 0/6 |
| RHY004 | 0/3 | 1/3 | 0/6 | 0/3 | 3/3 | 0/6 |
| PRO001 | n/a | n/a | n/a | 3/3 | 3/3 | 1/4 |

Targeted precision and recall are 22/22 and 22/27 for rules, 27/28 and 27/30 for Kokoro. The one Kokoro negative violation also occurred at baseline. Both backends flagged four optional targets. Every rule has a demonstrated positive and a protected negative on an applicable backend. Three labelled positives per rule cannot establish robust coverage. The separate development set gave 17/18 target hits for rules and 19/20 for Kokoro with zero negative violations in either mode.

## Exhaustive family comparison

Each pair below gives precision (matched findings / findings), then recall (covered labels / labels). Here, unlike in the research table, every prediction in these four families counts. PRO001 is outside the published comparison. A dash means that no prediction was made. The six human passages and sixteen QA-authored passages total 15 labels. Small denominators, different languages, author mix and constructed difficulty limit any claim of comparable population performance.

| Family | English baseline rules | English candidate rules | English baseline Kokoro | English candidate Kokoro | Russian 92 published rules |
|---|---|---|---|---|---|
| Breath | 5/7, 5/7 | 5/6, 5/7 | 6/10, 6/7 | 6/8, 6/7 | 9/15, 9/10 |
| Syntax | —, 0/2 | —, 0/2 | —, 0/2 | —, 0/2 | 5/5, 5/10 |
| Articulation | 4/5, 3/3 | 4/5, 3/3 | 4/5, 3/3 | 4/5, 3/3 | 40/58, 36/38 |
| Rhythm | 4/4, 2/3 | 5/5, 3/3 | 5/5, 3/3 | 5/5, 3/3 | 12/13, 10/20 |

The exhaustive syntax misses occur in the delayed vote and nested porter sentences. The contract reproduction developed separately for #233 now gives the correct span, with five protected controls on both backends. That repair did not recover either of these two labelled spans on the independent panel. In the 24-case panel, the shorter catalog repeat still misses RHY004, the weak run misses ART003, and Kokoro reports the repetitive announcements only from sentence two. The last case is a miss under the frozen first-sentence anchor despite useful feedback on five of six sentences. Conversely a metronome warning over the full 421-character longer clerk passage and a silent varied edit demonstrate RHY004 on both backends. [#233 retest](https://github.com/kmmbvnr/airlint/pull/232#issuecomment-7402894679)

## Gap checks and published prose

* **Stress and names.** “I am not quite sure where we left the spare key” is silent on both backends. “Stack black glass blocks flat” retains ART003 at [0,29). Siobhán, Nguyễn, Søren and Łukasz now have positive durations and correct character spans. Estimates range from 0.384–0.621 s with rules and 0.675–0.900 s with Kokoro. This tests accounting for speech; it cannot verify a particular speaker's pronunciation.
* **Formatting and entry points.** The targeted QA panel runs through both TXT and Markdown CLI inputs. A two-line heading shifts locations by ten Unicode characters. TXT check_text agrees on rule, start, end and message for all 24 cases in both modes. Messages containing a line number refer to line three after the heading. Cached and missing English dependency models report the active parser.
* **Published AI-assisted prose.** The original and revised project READMEs are genuine public editing artifacts. They include code, links and an intentional Russian rhythm example. Across the original and revised README respectively, the older English engine produced 17 and 2 findings with rules, 25 and 1 with Kokoro. The candidate produces 16 and 2, 24 and 1. The project history supports an AI-assisted editing workflow; it does not provide token-level authorship. [Original README](https://github.com/kmmbvnr/airlint/blob/eb60ec7/README.md) · [Published edit](https://github.com/kmmbvnr/airlint/pull/217)

## Recorded speech

QA replayed the #222 script on the installed 63d2a47 wheel, with the pinned English parser and real af_heart Kokoro. All model calls explicitly set the duration backend. ARCTIC contains 12 short prompts read by three identified speakers. FLEURS contains 20 longer prompts with unverified individual speaker identities. Vosk boundaries supply a reproducible reference with alignment uncertainty. [Research data and replay](https://github.com/kmmbvnr/airlint/blob/e64f716/docs/research/english-recorded-timing.md)

| Sample | Recorded duration | Predicted duration, rules / Kokoro | Clip MAE, rules / Kokoro | Matched words | Word MAE, rules / Kokoro |
|---|---:|---:|---:|---:|---:|
| ARCTIC, 36 clips | 109.511 s | 121.205 / 128.403 s | 0.374 / 0.530 s | 330 | 56.5 / 73.3 ms |
| FLEURS, 20 clips | 190.560 s | 158.445 / 171.869 s | 2.068 / 1.881 s | 318 | 75.8 / 86.8 ms |

Baseline FLEURS word MAE was 74.7 / 86.9 ms and clip MAE was 2.061 / 1.867 s. At the pre-#237 checkpoint, neither backend recovered any of the 12 FLEURS gaps at the prespecified 150 ms cutoff, spanning eight whitespace and four punctuation sites. The candidate predicts two unmatched whitespace gaps with rules and one with Kokoro. The ARCTIC comparison has zero qualifying observed gaps in 289 boundaries, so recall is undefined. A gap of this duration does not establish an inhalation.

The cutoff can hide a correctly located short pause. In FLEURS clip 9230849245336389657, “When you call someone who is thousands of miles away, you are using a satellite,” the aligned gap at “away, you” is 330 ms. Both backends recognize a breath-group boundary at the comma, but predict 145 ms and 125 ms respectively. This is a timing miss under the protocol. Conversely, one speaker's hesitation inside a phrase is weak evidence for a general editorial rule.

The research energy-peak comparison agrees with lexical stress on 22/27 usable ARCTIC tokens and 23/37 FLEURS tokens. A first-syllable guess scores 20/27 and 35/37. Acoustic peaks cannot establish listener agreement with stress-clash or unstressed-run advice.


## Release-like verification

The wheel from 13cbd63771fcd58ca2f072cd1b7a25e38bad48af includes the syntax companion and automatic backend selection. I installed both neural extras offline in a new Python 3.12 environment and ran outside the checkout. English and Russian CLI and API defaults chose real TTS when cached, and rules in an empty cache. Explicit TTS returned exit 2 when its weights were absent. Setup instructions went to stderr and piped JSON remained parseable. The English syntax metadata identified the cached parser or the English rules fallback. The full suite passed 733 cases and the separate golden run passed 108. On 94 Russian defect files per forced backend every diagnostic and every pre-existing summary value matched the baseline; the new duration_backend field records the choice. [Runtime checks](https://github.com/kmmbvnr/airlint/pull/234#issuecomment-7403015626)

On the 92 research holdout texts, the public check_text API and the installed CLI agreed on every rule and span. All 92 Markdown variants retained the same findings after translating the heading offset, with both engines. All editorial scores use explicit backend selection regardless of the new default.

Final writer ratings on 1,357 words were 9 useful, 5 debatable and 1 false positive with rules; 10 useful, 5 debatable and 2 false positives with Kokoro. At baseline these counts were 13/5/9 and 13/6/12. Fewer false positives came at the cost of some useful warnings. The first Cather passage includes a footnote numeral adjoining Ántonia in the extracted text; its new Kokoro breath finding is rated debatable. [Per-finding final ratings](../ratings/224-english-writer-final.csv)

On the merged [main revision 268fbaf](https://github.com/kmmbvnr/airlint/commit/268fbaf8d8e810b8dcdf3e234fb961dab65b2b0b), a freshly installed wheel reproduced the complete per-case output of both targeted panels and the exhaustive family panel byte for byte. The final README demonstration reproduces one ART001 at column 5 and a silent edit with either parser. [Demo and GIF verification](https://github.com/kmmbvnr/airlint/pull/234#issuecomment-7403069160)

## Follow-up on five-consonant junctions (#239)

QA applied the three frozen policies to six reserved phrases and ran the shipped rule in both backends. The six-phone cutoff caught 0/1 difficult phrases, flagged 0/4 easy phrases and left the one uncertain case silent. The blanket five-phone policy caught the difficult case but also flagged the easy “held strips” and the uncertain “gasped shrilly”. The narrower place/manner exception caught the difficult and uncertain phrases and protected all four easy cases. The difficult “grasped shredded” and the uncertain “gasped shrilly” share exactly S P T | SH R. These editorial readings give no general basis for changing the default. Retain the documented miss until listener evidence can distinguish which junctions merit a warning. [Independent QA on six reserved controls](https://github.com/kmmbvnr/airlint/pull/243#issuecomment-7403124925)

## Fresh recorded-pause evaluation (#237)

QA independently aligned the 120 held-out FLEURS recordings from 60 prompts and reproduced research's reference SHA-256, 5917b3825c4a969dd03545239b53543960a0574b0e7687ef5f22f0d6867daf96. Both wheels scored exactly 2,071 common words and 1,686 common boundaries. These prompts were excluded from the original 20-clip FLEURS evaluation. Scoring used the preregistered 150 ms cutoff, exact adjacent-word spans, and both recordings of each prompt. Different readers can phrase the same text differently. [Protocol and replay](https://github.com/kmmbvnr/airlint/tree/7f9e21a/docs/research/spikes/en-pause-recordings) · [Independent results](https://github.com/kmmbvnr/airlint/issues/237#issuecomment-7403201257)

| Recording metric | Rules, both wheels | Kokoro before | Kokoro 9c21cc7 |
|---|---:|---:|---:|
| Punctuation precision | 7/13 (54%) | 7/8 (88%) | 31/62 (50%) |
| Punctuation recall | 7/45 (16%) | 7/45 (16%) | 31/45 (69%) |
| Whitespace precision | 4/14 (29%) | 4/13 (31%) | 4/13 (31%) |
| Whitespace recall | 4/53 (8%) | 4/53 (8%) | 4/53 (8%) |
| Word MAE | 71.4 ms | 92.1 ms | 88.6 ms |
| Clip MAE | 1.672 s | 1.507 s | 1.510 s |

At punctuation, Kokoro picked up 24 more recorded pauses and added 30 more false positives. For the earlier satellite sentence it now predicts 275 ms at the correct comma against the aligned 330 ms gap. Only nine of 41 punctuation sites scorable in both readings had a pause in both recordings; 16 had a pause in one. Both readings had a pause at just five of 620 whitespace sites. Treat the longer modeled punctuation pauses as estimates. Independent writer checks on the 92 target passages, exhaustive family scores, and six human-source documents found no change in target decisions, family counts or human-document finding spans between the checkpoint and 9c21cc7.

## Final release check on merged main

The installed wheel recovered the original delayed predicate “archivist … resigned” at [4,140) and the independent “curator … retired” at [4,112). Three further combinations recovered the full subject-to-verb span despite the parser attaching the verb inside the subordinate clause. Both backends agreed on “curator … blackout … wept”, “surveyor … hurricane … retired” and “surveyor … blackout … laughed”. They stayed silent when the council voted, the crew departed, the landslide subsided or the meeting ended. An unmapped subject, intervening noun or final verb each led to abstention. The frozen exhaustive syntax score remained 0/2. [Inputs, exact spans and reproduction](https://github.com/kmmbvnr/airlint/pull/244#issuecomment-7403322480)

On the original 20 FLEURS recordings, Kokoro now finds 4/4 observed punctuation pauses and 0/8 observed whitespace pauses. Six unmatched predictions give 4/10 overall precision and 4/12 recall, up from 0/12 recall at the earlier checkpoint. Clip MAE was 1.887 s and word MAE was 82.3 ms. On the fresh 120 recordings the integrated wheel reproduced every count in the #237 table above. The six #239 controls still support keeping the current junction threshold.

QA rebuilt merged main in a separate environment. Its wheel and the tested integrated PR wheel have identical SHA-256, `4ecd47e34824d376f66662ae63db0f0badf89e8c76cd0d666cc25b896e605687`. The full suite passed 763 tests and the golden suite passed 108. The 24 QA controls, 92 research holdout passages and 22 exhaustive passages reproduced the acoustic candidate's complete output. The 52 development rows retained the checkpoint's target counts. The six human-source passages retained every finding span and their writer ratings. All diagnostics and existing summary values matched the baseline on 94 Russian files in each forced backend.

All 92 English inputs agreed on rule IDs and source spans across the API, TXT CLI and Markdown CLI after translating the heading offset, in both forced backends. In both languages the installed CLI and API selected TTS with cached weights and rules in an empty offline cache. Explicit TTS exited 2 with missing weights. The English syntax metadata identified spaCy with the cached parser and the English rules fallback without it.
