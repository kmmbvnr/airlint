# Paired recordings for English pause placement (#237)

Google FLEURS, English (US) validation, supplies two recorded readings per prompt. This is read informational prose. Speaker identities and the independence of readers across prompts are unknown. The dataset is licensed under CC BY 4.0. The texts and audio originate with the FLEURS contributors. Our derivatives select two readings, align transcript spans to ASR timings and compare them with airlint. [Pinned dataset card, authors and license](https://huggingface.co/datasets/google/fleurs/blob/70bb2e84b976b7e960aa89f1c648e09c59f894dd/README.md)

## Split and scoring contract

The two manifests were committed before inference at `eb3eb59`. Starting from validation TSV order, exclude all readings of the first 20 distinct prompt IDs used in #222. Keep prompts with at least two recordings. Sort by the SHA-256 digest of UTF-8 `airlint-237:` followed by the decimal ID. Take the first 60 prompt groups for development and the next 60 for independent evaluation. Keep the first two recordings per group in TSV order. Each panel has 120 recordings of 60 texts. Developers use only the development manifest and reference records. Research and QA evaluate one frozen candidate. No selection depends on observed pauses.

An aligned word row is [source word index, recognizer word index, source start, source end, ASR onset seconds, ASR offset seconds]. Both indices start at zero. Source offsets are half-open Python Unicode character offsets in the full original prompt, with original casing and punctuation. Decode mono 16 kHz audio to normalized samples and quantize to signed 16-bit PCM for Vosk small-en-us-0.15. Match lowercase source tokens to the recognized sequence in order. Numerals, non-ASCII letters, alternative spellings and ASR deletions can reduce coverage. The same reference rows serve both revisions.

Compare durations on local clocks. Clip error includes all file silence and all simulated pauses. Word error compares duration of the matching span against its ASR offset minus onset. At a boundary, compare the following word's onset minus the preceding word's offset to the sum of intervening modeled pause segments. Word-internal time counts only toward its modeled word. Include zero-gap predictions. Require adjacent words in both source and recognition and unique spans in both backends. Exclude intervening modeled speech, empty separators and separators containing alphanumerics. Report punctuation and plain whitespace separately. Cross-version comparisons use exactly the intersection of scorable sites for each recording. No global time shift, rate fitting or nearest-neighbour event matching.

A gap of at least 150 ms is a positive on either clock. Report true positives, false positives, false negatives, true negatives and precision/recall (undefined for a zero denominator). Report word and full-clip mean absolute error for both backends, scoring each recording equally for the clip metric and each eligible token equally for the word metric. Count shared source boundaries observed above cutoff in neither, one or both readings. The two readings of a text have the same airlint prediction but may have different pauses. These references measure gaps between ASR word times. Breath intake, listener preference and exact phoneme boundaries require different annotations.

## Replay

Use the English model cache and pinned FLEURS/Vosk downloads from the [#222 protocol](https://github.com/kmmbvnr/airlint/blob/dbc7e8b7073562b6d34470e2e68362c82a1c94b5/docs/research/english-recorded-timing.md). Point `FLEURS_DIR` at the directory containing dev.tsv and dev.tar.gz, and `VOSK_MODEL` at the extracted recognizer. Run from the repository root. Set `PYTHONPATH` to the desired revision’s src directory or use its installed wheel. The scoring process verifies the effective English parser on every unique prompt.

```sh
study=docs/research/spikes/en-pause-recordings
uv run --no-project --with numpy==2.5.5 --with soundfile==0.14.0 --with vosk==0.3.44 \
  python "$study/replay.py" reference "$study/dev.tsv" "$FLEURS_DIR" "$VOSK_MODEL" > reference.jsonl
AIRLINT_OFFLINE=1 uv run --locked --extra english-neural \
  python "$study/replay.py" score "$study/dev.tsv" "$FLEURS_DIR" reference.jsonl > before.jsonl
# Repeat the score command with the candidate engine and save its output as after.jsonl.
python3 "$study/replay.py" compare before.jsonl after.jsonl
```

## Development baseline

At `6e7cc2a400f785b551e23dd91e01da69fb75993f`, both parser-enabled backends scored 1,961 words and 1,600 boundaries. The [development reference rows](dev-reference.jsonl) contain text and derived timing intervals. Use this frozen file when comparing revisions.

| Backend | Clip MAE, s | Word MAE, ms | Plain space TP / FP / FN / TN | Punctuation TP / FP / FN / TN |
|---|---:|---:|---|---|
| Rules | 1.806 | 72.8 | 2 / 5 / 50 / 1438 | 6 / 6 / 27 / 66 |
| Kokoro | 1.629 | 93.2 | 2 / 3 / 50 / 1440 | 6 / 6 / 27 / 66 |

Of 600 whitespace sites scorable in both readings of a prompt, 564 had no ≥150 ms gap, 29 had one reading with a gap, and 7 had a gap in both. For 41 shared punctuation sites those counts were 22, 13 and 6. Across all recordings, the development panel contains 52 eligible whitespace events and 33 punctuation events. These are recording counts, so repeated readings of the same site can contribute twice.
