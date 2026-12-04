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
