# Russian read-speech timing check

**On 40 human recordings, Level 2 reduced pooled word-duration mean absolute error from 66.1 ms to 60.1 ms against an automatic acoustic reference. Both backends detected only one of 15 reference gaps at unpunctuated boundaries.** This supports a modest duration improvement on this sample. It leaves the proposed benefit for unpunctuated micro-pauses unverified.

## Results

The selection contained 421.92 s of recorded audio, with 22 recordings tagged female and 18 male. The number of distinct speakers cannot be recovered from the TSV. Of 696 written and 697 recognized tokens, 587 matched by spelling and order. Requiring a unique matching timeline segment in both backends excluded six more. The paired analysis covers 581 tokens (83.5% of written tokens); 115 written and 116 recognized tokens are outside it. Each backend emitted 696 spoken segments in total. Frequent and clearly recognized words may be overrepresented.

| Word timing, same 581 tokens | Rules | TTS |
|---|---:|---:|
| Mean absolute duration error | 66.1 ms | 60.1 ms |
| Mean prediction minus reference | +18.7 ms | +11.9 ms |
| Tokens with lower absolute error | 260 | 321 |
| Recordings with lower mean absolute error | 14 | 26 |

For the prespecified repeated-word check, recording `8615352657490921896.wav` (prompt 1617) contains *южной* at word indices 7 and 20. In the first occurrence it belongs to a geographic name; in the second it modifies a boundary. Vosk assigns 360 ms to each. Rules gives 389 ms both times. TTS gives 366 ms and 301 ms: it improves the first estimate and worsens the second. Its signed change is −64.5 ms against an estimated change of zero. This demonstrates context-sensitive output; it gives no evidence that this particular change matches the reader. An automatic aligner's boundary resolution limits the interpretation of the equal reference durations. The sample and protocol do not isolate a rare-word or length-dependent slowdown.

| Emitted pauses ≥150 ms at the same 418 unpunctuated boundaries | Rules | TTS |
|---|---:|---:|
| Reference events | 15 | 15 |
| Predicted events | 5 | 4 |
| True positives / false positives / false negatives | 1 / 4 / 14 | 1 / 3 / 14 |
| Precision | 20.0% | 25.0% |
| Recall | 6.7% | 6.7% |

The TTS precision change amounts to one fewer false alarm. It adds no net true positives. Reference gaps come from recognized word endpoints. Alignment errors, unrecognized speech and short silences absorbed into word intervals can change those labels. The score describes the complete configured backend, including syntax gates that can suppress optional model cues; it does not evaluate an isolated duration head. The default synthetic voice differs from the recorded readers. These data cannot establish a population improvement, a human-annotated pause threshold, or an ability to locate breaths.

## Protocol fixed before backend evaluation

Use the first 40 distinct prompt IDs in file order in Google's Russian FLEURS development TSV, taking the first recording per prompt. Use the raw punctuated text exactly as recorded in the TSV. Pin release revision `70bb2e84b976b7e960aa89f1c648e09c59f894dd`. Evaluate both shipped timing backends on each identical text at airlint `cb28d3c`, RUAccent stress and default syntax, with the default Dmitriy voice and time scale for TTS. Do not tune rates, pause gates or alignment parameters on this sample.

Use Vosk 0.3.45 and its small Russian 0.22 recognizer on the original 16 kHz audio, unconstrained by the written prompt. Word start/end estimates from this independent recognizer serve as a silver timing reference. They have no manual boundary validation. Align the recognizer words to written tokens by exact monotonic matching blocks (SequenceMatcher with autojunk off). Written tokens are contiguous Unicode letters/digits; lowercase and fold ё to е for matching. Retain a token only when its written offsets also match exactly one spoken timeline segment from each backend. Report all attrition. Use pooled word MAE and signed bias in ms, plus the number of recordings with smaller MAE under each backend. The spoken duration is the token's emitted timeline duration, including the level-2 convention for short following spaces.

For pauses, score pairs consecutive in the written tokens, recognizer output and both spoken timelines, separated solely by whitespace in the source. A reference event is an interword alignment gap ≥150 ms. A prediction is an emitted pause ≥150 ms between those tokens. Report events, true/false positives and false negatives, precision and recall. This measures alignment gaps; the recordings have no respiration channel or expert inhalation labels.

For context, choose the first matched spelling of at least four letters that occurs twice within the same recording with different immediate written neighbours (file/token order). Compare its observed and predicted durations and the signed change. If unavailable, compare across recordings and identify the speaker confound. Count improved, worsened and tied token errors overall.

## Sources and access

| Source inspected | Annotation and coverage | Access and use here |
|---|---|---|
| [Skrelin et al., CORPRES](https://aclanthology.org/L10-1188.pdf) | 60 hours, four female and four male professional readers, six annotation levels. The paper describes orthographic word boundaries, phonetic-event labels and prosodic pause types. Forty percent was manually segmented and fully annotated. | The paper was readable; I could not verify a downloadable timed excerpt and its reuse permission. No CORPRES material scored. |
| [MFA description](https://mfa-models.readthedocs.io/en/latest/corpus/Russian/Russian%20LibriSpeech.html) and [original RuLS release](https://openslr.org/96/) | Russian LibriVox audiobooks; MFA lists 13 speakers. All 1,400 original development manifest entries contain a file path, clip duration, score, normalized text and source text. None contains word times. | OpenSLR describes the release as public domain in the USA. The MFA page lists compatible tools and links to the original archive. It does not distribute a reference word alignment there. |
| [Google FLEURS release and card](https://huggingface.co/datasets/google/fleurs/blob/70bb2e84b976b7e960aa89f1c648e09c59f894dd/README.md) | Human read prompts paired with audio, raw and normalized text. The Russian TSV provides a prompt ID, recording filename, duration in samples and gender category. It has no speaker ID or interword labels. | CC BY 4.0. Use the pinned Russian validation audio and TSV locally; see [release files](https://huggingface.co/datasets/google/fleurs/tree/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/ru_ru). |
| [Alpha Cephei Vosk model list](https://alphacephei.com/vosk/models) | The small Russian recognizer supplies timestamped word hypotheses from the recorded signal. Recognition and word-boundary errors propagate to the comparison. | The 0.22 small Russian model is listed under Apache 2.0. The preregistered Vosk 0.3.45 Python release lacks a macOS arm64 wheel. Version 0.3.44 was selected before the first backend run; see the [amendment](https://github.com/kmmbvnr/airlint/issues/111#issuecomment-7370295072). |

## Reproduction

From the repository root with the Russian parser, RUAccent and airlint's verified Silero model installed. The script reads local data and prints aggregates plus the prespecified within-recording comparison. The following downloads are for local evaluation. The report and script contain no audio or transcript files.

```sh
mkdir -p /tmp/airlint-ru-timing
data_dir=/tmp/airlint-ru-timing
base=https://huggingface.co/datasets/google/fleurs/resolve/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/ru_ru
curl -fLsS "$base/dev.tsv" -o "$data_dir/dev.tsv"
curl -fLsS "$base/audio/dev.tar.gz" -o "$data_dir/dev.tar.gz"
curl -fLsS https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip -o "$data_dir/vosk.zip"
unzip -q "$data_dir/vosk.zip" -d "$data_dir"
uv run --locked --with torch==2.15.0 --with vosk==0.3.44 python docs/research/spikes/ru_read_timing.py "$data_dir"
```

FFmpeg decodes each recording to mono 16 kHz signed PCM. The run used Python 3.12, one Torch CPU thread and the default language models. SHA-256 hashes for the TSV, validation audio archive and Vosk model archive respectively:

```text
25d9dc88a7533fc0f303354a8e6d3c8186c557229c9a0024487090a11226171e
4dc533cd0f312f749bd6d0fe968f3183288d938e07ed97dc141d9f10570457f9
961d5ff98a17f4aa6de69864d0aa71fa5bac682301d2b5d17a3f24c5c99a46d4
```
