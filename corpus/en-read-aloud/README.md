# US English read-aloud reference set

One JSON object per passage. Read UTF-8. The marked quote is exactly `text[start:end]` in Python Unicode code points. Run the complete text in prose mode, with the English language explicitly selected. Each passage has one adjudicated rule and span. Other rules and locations are unjudged. Pair drafts with edits by group; natural paragraphs from the same edition share a group.

These are GPT-6 researcher editorial judgments, made from the writing before inspecting either backend. Human denotes the **author of the source**, not the annotator. Historical US prose retains the Standard Ebooks spelling and punctuation, with whitespace normalized and inline markup removed. Every row names its source and rights. The original draft/edit pairs were generated for this study. No human listening panel has reviewed the labels.

For each rule, a positive hit requires a finding of that rule overlapping the marked interval. Count a negative violation once if any such finding overlaps. Report TP, FN, FP and TN by passage and rule. Exclude optional cases from these four counts and report their firing rate separately. This is precision on adjudicated targets. The Russian benchmark additionally counts every unlabelled finding as a false positive; name the scoring convention before comparing numbers. For PRO001 evaluate the real acoustic backend. Report rules-only PRO001 as inapplicable. Synthetic contour similarity is voice-specific.

| Rule | Intended reading difficulty |
|---|---|
| AIR001 | An extended uninterrupted spoken unit; edited versions introduce real recovery points. |
| AIR002 | A long insertion separates a subject from its finite predicate. |
| RHY001 | Successive chopped statements in routine prose. An isolated dramatic beat is a control. |
| RHY002 | Excessive reset time breaks the flow; a complete instruction provides a control. |
| RHY003 | A rapid succession of similar sentence endings. |
| RHY004 | Regularly spaced breath groups persist across a passage. |
| ART001 | A dense consonant junction between words. |
| ART002 | Repeated consonantal onsets interfere with the phrase. |
| ART003 | Consecutive strong beats or an extended weak-syllable stretch. Lexical stress alone cannot establish perceived prominence. |
| PRO001 | Matched sentence shapes invite a repeated melody. Evaluate predicted contour and editorial usefulness separately. |

Use `dev.jsonl` for development. QA owns the independent evaluation split. Preserve the commit and SHA-256 when scoring. Never tune on evaluation rows, their individual failures or their metrics. Genre and topic do not establish authorship or quality.

## Frozen files for #222

| File | Passages | Positive | Negative | Optional | Whitespace-delimited words |
|---|---:|---:|---:|---:|---:|
| dev.jsonl | 52 | 20 | 28 | 4 | 2,364 |
| eval.jsonl | 52 | 20 | 27 | 5 | 2,468 |
| eval-extension.jsonl | 40 | 10 | 24 | 6 | 2,873 |

QA scores both evaluation files as one 92-passage panel. It contains 30 draft/edit pairs and 32 paragraphs from eight authors. The panel matches the Russian evaluation in passage count. The deliberately difficult drafts supply the mandatory positives. Development uses 20 other pairs and 12 paragraphs from four other authors. A Douglass excerpt previously used in English research belongs to development. Texts, authors and topic groups are disjoint across the three files. All ten checks appear in each file. Pair members and paragraphs from the same book are related observations.

The freeze precedes evaluation. Use the development snapshot at `ce2b61c` for tuning. Verify evaluation bytes from commit `896d95a` with `shasum -a 256 corpus/en-read-aloud/*.jsonl`.

```text
6e9953bdb16fd6dee41e320b9eac55a0f120a0d98834ae2736d6eb0aed995eda  dev.jsonl
64f47857c8fd9958c74a5ab2d4cc6f1746e56538f6f65158ec7c7bbe6fd2e0e8  eval.jsonl
44effc6cab96a741e90bffa24b73816a8f69959a35dfe403526c7e33190746a2  eval-extension.jsonl
```

Historical literary prose and commissioned examples cover a limited range of English. Confirm performance on contemporary human drafts and with independent readers before generalizing. A separate [recording study](../../docs/research/english-recorded-timing.md) measures acoustic timing.
