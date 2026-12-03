# RHY004 calibration on four-group runs

**Retain the shipped default pending a fresh editorial evaluation.** Four groups with a mean duration of 2.5–5.0 s recovered all ten calibration spans and all three new synthetic positives. As a general breath-group rule it also advised varying sentence length in seven human passages, often while highlighting clauses within sentences. The most promising extension restricts the wider test to four complete consecutive sentences in one paragraph. The PM decision and proposed next evaluation are in [#98](https://github.com/kmmbvnr/airlint/issues/98).

## Comparisons

At `cd3b206` all settings used the same default Russian rules reading, dialogue exclusions, population CV < 0.10, inclusive mean-duration band and overlapping-window merge. The [script](spikes/rhy004_calibration.py) changes only the window and band for the first four rows. The experimental fifth row additionally checks sentence offsets and paragraph continuity for each candidate window before merging. Interpreting CV over breath groups as evidence of repeated sentences is only justified when the units coincide.

| Window and band in seconds | Calibration spans hit / 10 | Unmatched defect findings across 92 texts | Literary findings / 23 texts | Wikipedia findings / 24 texts | New positives / 3 | Deliberate parallels / 2 | Existing golden anchors / 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5, 3.6–4.8 (shipped) | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| 4, 3.6–4.8 | 4 | 0 | 1 | 1 | 0 | 0 | 2 |
| 5, 2.5–5.0 | 2 | 0 | 1 | 0 | 0 | 0 | 2 |
| 4, 2.5–5.0 | 10 | 0 | 5 | 2 | 3 | 1 | 2 |
| 4, 2.5–5.0, sentence-aligned (exploratory) | 10 | 0 | 0 | 0 | 3 | 1 | 2 |

A calibration hit overlaps the labelled offset range. For the mixed fixture 10, the broad rule selected exactly [0,180), stopping before the contrasting ending. All ten broad-setting defect findings hit their respective labels. The two previously tuned golden fixtures appear separately. The three new promotional/administrative positives and two intentional parallels were [committed before scoring](https://github.com/kmmbvnr/airlint/commit/0025bd8). They test generalization beyond the calibration texts but share a synthetic author and a target rhythm. The stations instruction triggered even with sentence alignment. The clock passage did not.

## Editorial review of all seven new findings

The ratings below are this researcher's text-based editorial judgements after inspecting each source in context. No human listener panel or read-aloud observations were collected. Offsets are half-open Unicode character indices in the pinned files. The spike prints the full spans and neighbouring text for review.

| Text and offsets | Rating | Editorial reason |
|---|---|---|
| [Chekhov, *The Man in a Case*](../../corpus/human/literary/lit-chekhov-futlyar.txt), 127–344 | false-positive | The span begins after a colon naming two hunters and ends at a semicolon within a biographical aside. Its measured regularity comes from subdivisions of different constructions. |
| [Chekhov, *Gooseberries*](../../corpus/human/literary/lit-chekhov-kryzhovnik.txt), 113–298 | false-positive | The rain intensifies, then the viewpoint shifts to the hunters and dogs. The finding ends mid-description. Varying sentence lengths would address a different unit. |
| [Garshin, *Attalea princeps*](../../corpus/human/literary/lit-garshin-attalea.txt), 659–820 | debatable | Darkness, wind and snow accumulate through measured phrases. The first sentence includes a semicolon; the parallel pacing supports the winter scene. |
| [Pushkin, *The Shot*](../../corpus/human/literary/lit-pushkin-vystrel.txt), 1164–1386 | debatable | The balanced clauses about lending and returning books create a pointed contrast. Their symmetry makes the character observation work. |
| [Tolstoy, *After the Ball*](../../corpus/human/literary/lit-tolstoy-posle-bala.txt), 0–252 | false-positive | The two long dance sentences contain a qualification and a sequence of actions. Several breaths fit inside them; four equal sentences are absent. |
| [Bread](../../corpus/human/nonfiction/nf-bread.txt), 1401–1639 | false-positive | The finding joins medical advice to the next paragraph on etymology and stops at an abbreviation. Those passages have different functions. |
| [Volcanoes](../../corpus/human/nonfiction/nf-volcano.txt), 1540–1793 | false-positive | A definition with an explanatory dash and relative clause is followed by a classification. The internal groups are even; the two sentences already differ in shape. |

## Labels and limits

Keep the four-quarter report (*rhy004-03*) as a positive example of repetitive sentence construction. For *rhy004-04-history*, allow an advisory finding while treating the chronology as an editorial choice. The recipe (*05*) also uses parallel instructions to make a procedure easy to follow. Recommend recording these two as optional style findings rather than mandatory defects when evaluating precision. Keep the exact labelled prefix of *10*; the short ending is a deliberate contrast. This report proposes label changes for PM/QA review. No corpus labels were edited.

The sentence-aligned guard was devised after inspecting the seven additional findings. Its zero on those passages is an in-sample result. To decide whether to ship, have editors rate fresh four-sentence instructional, chronological, fictional and promotional passages that actually satisfy the timing gate. Compare the shipped rule with an additional guarded four-sentence path, preserving the old five-group path. The table measures each path alone.

## Reproduction

From the repository root with the locked development dependencies and Russian models:

```sh
uv run --locked airlint check corpus/defects/rhy004*.txt --explain
uv run --locked python docs/research/spikes/rhy004_calibration.py
```

The CLI exits 1 for other reported rules and produces no default RHY004 finding on these ten texts. The spike prints matched spans, local review context, all surviving guarded spans and totals.
