# US English acceptance controls and optional acoustic model

The [frozen cases](spikes/english-controls.yaml) give source text, half-open Unicode spans, pronunciation or editorial expectations and provenance. The Douglass excerpt is human-authored. All judgements, including those on the human passage, were generated for this research task. Use the cases alongside the [stack](stack-en.md) and the [PM pronunciation decision](https://github.com/kmmbvnr/airlint/issues/87). QA owns independent human read-aloud ratings.

## Acoustic protocol fixed before inference

Use the first two distinct prompt IDs in the pinned US English FLEURS validation TSV, 1590 and 1544. Read the first recording for each. Run the full written prompts through one US English voice at normal speed. Compare total predicted time against the untrimmed duration of each recorded waveform and report signed differences. The recording includes leading and trailing silence. Report the time unit and whether each pitch quantity is a predictor output or measured from a waveform. Two utterances are an integration check only. Do not select a voice, speed or threshold based on agreement.
