# US English timing in recorded readings

At engine revision `59565fab7ac4f193b0d7316062569de1f11a89ad`, the rules backend had lower mean absolute word-duration error than Kokoro on both samples. Kokoro had lower whole-clip error on the longer FLEURS sample. Both missed every observable pause of at least 150 ms there. These results describe the baseline before the English changes in #223. The independently frozen editorial passages were excluded from this experiment.

## Speakers and material

The primary sample comprises the first twelve parallel prompts (a0001–a0012) read by each of three American English CMU ARCTIC speakers, BDL, CLB and SLT. Repeated prompts allow speaker comparisons while limiting text diversity. The CMU distribution permits reuse under its attribution and notice terms. Research data here consist of measurements; download the audio from the pinned mirror. [Corpus paper](https://www.cs.cmu.edu/~awb/papers/ssw5/arctic.pdf) · [CMU license](https://huggingface.co/datasets/kth-tmh/cmu_arctic/blob/8c47484d8875cfac5a6b605e6cc364320ab123ba/LICENSE) · [Speaker metadata](https://raw.githubusercontent.com/LCAV/pyroomacoustics/master/pyroomacoustics/datasets/cmu_arctic.py)

After the primary run yielded zero unpunctuated gaps of 150 ms, we fixed two supplementary analyses before scoring them. One includes punctuated boundaries on the same recordings. The other uses the first recording for each of the first 20 distinct prompts in Google FLEURS US English validation order. FLEURS supplies longer passages. Individual speaker identities in that sample are unverified. [Issue record](https://github.com/kmmbvnr/airlint/issues/222) · [FLEURS authors, dataset card and CC BY 4.0 terms](https://huggingface.co/datasets/google/fleurs/blob/70bb2e84b976b7e960aa89f1c648e09c59f894dd/README.md)

## Duration

Each paired cell gives rules / Kokoro (af_heart), both with default English settings. Clip duration includes recorded leading and trailing silence and all modeled pauses. Word times come from Vosk small-en-us-0.15 recognition. We match recognized words to the source in sequence and retain only exact matches with a unique source span in both timelines. ASR boundaries introduce timing error, and difficult pronunciations can drop out of this comparison.

| Sample | Clips | Recorded s | Predicted s | Clip MAE s | Matched words / source tokens | Word MAE ms |
|---|---:|---:|---:|---:|---:|---:|
| BDL | 12 | 34.711 | 40.402 / 42.801 | .474 / .674 | 109 / 114 | 55.6 / 74.2 |
| CLB | 12 | 40.240 | 40.402 / 42.801 | .160 / .228 | 110 / 114 | 62.2 / 72.4 |
| SLT | 12 | 34.560 | 40.402 / 42.801 | .487 / .687 | 111 / 114 | 51.7 / 73.3 |
| ARCTIC pooled | 36 | 109.511 | 121.205 / 128.403 | .374 / .530 | 330 / 342 | 56.5 / 73.3 |
| FLEURS | 20 | 190.560 | 156.882 / 171.079 | 2.061 / 1.867 | 318 / 407 | 74.7 / 86.9 |

## Pauses and stress

At adjacent source and ASR words, compare the end-to-start ASR gap to the longest intervening modeled pause. Exclude intervening spoken segments. Apply the same inclusive 150 ms cutoff to each. In ARCTIC there were zero reference or predicted events at 268 whitespace boundaries and 21 punctuation boundaries. Recall is undefined. FLEURS contained 8 reference events at 225 whitespace boundaries and 4 at 19 punctuation boundaries. Both backends predicted zero events in either stratum, giving 0/12 recall and undefined precision. This is evidence of missed timing opportunities on the baseline. A timed gap alone cannot identify an inhalation.

For dictionary-unambiguous disyllables with primary stress on one syllable and no secondary stress, we compared lexical stress position to the louder of two local energy peaks. We used 25 ms RMS windows, 10 ms hops, 3 dB prominence and 70 ms minimum separation. Only words with exactly two distinct peaks of unequal height give a result. Frication, alignment error and phrase emphasis can shift the louder peak. We have no manual syllable alignment or listener prominence labels.

| Sample | Eligible words | Two usable peaks | Louder peak agrees with lexical stress | Always predict first syllable |
|---|---:|---:|---:|---:|
| BDL | 21 | 13 | 11 | 11 |
| CLB | 21 | 6 | 3 | 4 |
| SLT | 21 | 8 | 8 | 5 |
| ARCTIC pooled | 63 | 27 | 22 | 20 |
| FLEURS | 76 | 37 | 23 | 35 |

In ARCTIC the louder peak matched 16/20 first-stressed and 6/7 second-stressed tokens. In FLEURS those counts were 21/35 and 2/2. This proxy gives insufficient evidence to calibrate an editorial stress warning. Human prominence judgments would address a different question.

## Replay

Use the committed [measurement script](spikes/en_recorded_timing.py) with the engine revision above. Run from the research checkout with uv, curl, unzip and the English backend prerequisites installed. The commands place downloads and the pinned engine in a temporary directory. The model cache can be reused.

```sh
d=$(mktemp -d)
git archive 59565fab7ac4f193b0d7316062569de1f11a89ad src | tar -x -C "$d"
export PYTHONPATH="$d/src"
base=https://huggingface.co/datasets/MikhailT/cmu-arctic/resolve/b88ad416e092c4dfdffc6071f4b8e2d057a160f9/data
for f in bdl-00000-of-00001-0c683a89629915f1.parquet clb-00000-of-00001-8f46506de584c7ae.parquet slt-00000-of-00001-3dd3ad8fa62951ad.parquet; do
  curl -fLsS "$base/$f" -o "$d/$f"
done
curl -fLsS https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o "$d/vosk.zip"
unzip -q "$d/vosk.zip" -d "$d"
fleurs=https://huggingface.co/datasets/google/fleurs/resolve/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/en_us
curl -fLsS "$fleurs/dev.tsv" -o "$d/dev.tsv"
curl -fLsS "$fleurs/audio/dev.tar.gz" -o "$d/dev.tar.gz"
uv run --locked --extra english-neural airlint models download kokoro-en-v1
measure() {
  uv run --locked --extra english-neural --with pyarrow==26.0.1 --with soundfile==0.14.0 --with scipy==1.18.1 --with vosk==0.3.44 python docs/research/spikes/en_recorded_timing.py "$@"
}
measure "$d" > "$d/arctic.jsonl"
measure "$d" "$d" > "$d/fleurs.jsonl"
measure --summary < "$d/arctic.jsonl"
measure --summary < "$d/fleurs.jsonl"
```

Verify the three parquet files in the order above and then the Vosk ZIP by SHA-256. FLEURS and Kokoro checksums appear in the [earlier acoustic spike](english-acoustics.md).

```text
1b2a86eaed50ea338325ad718e3f2e8e91acf32105aa2eeef08a3c2aa60723c6
4cc4b4342d49d542b1c4c4f2684bb02aab1eb9c8a654c186639ef7b692c508bf
9f76b0da2b34679c65b4d55014377a9f6a04f8f9a73dc8af9134f9481a4d6ad7
30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498
```

## Candidate replay for #224

We repeated all 56 clips offline on [candidate 63d2a47](https://github.com/kmmbvnr/airlint/commit/63d2a47cb577751c0e5fe0c85de57028210067e8), forcing rules and Kokoro in separate analyses. Every analysis reported the registered `spacy-en-core-web-sm` parser (English model 3.8.0). Clip order, recordings, ASR matches and stress-proxy observations matched the baseline throughout. All recorded and predicted measurements for the 36 ARCTIC clips were identical. The following FLEURS results show baseline → candidate.

| Measure | Rules | Kokoro |
|---|---:|---:|
| Total predicted time, s (recorded 190.560 s) | 156.882 → 158.445 | 171.079 → 171.869 |
| Mean absolute clip error, s (20 clips) | 2.061 → 2.068 | 1.867 → 1.881 |
| Mean absolute word error, ms (318 words) | 74.7 → 75.8 | 86.9 → 86.8 |
| Whitespace gaps ≥150 ms, TP / FP / FN | 0 / 0 / 8 → 0 / 2 / 8 | 0 / 0 / 8 → 0 / 1 / 8 |
| Punctuation gaps ≥150 ms, TP / FP / FN | 0 / 0 / 4 → 0 / 0 / 4 | 0 / 0 / 4 → 0 / 0 / 4 |

The candidate added pauses at different sites from the readers' measured pauses. Both backends missed all 12 observable FLEURS events again. Whole-clip error grew slightly for both. Word-level error grew by 1.1 ms for rules and fell by 0.1 ms for Kokoro at the displayed precision. This sample gives no consistent evidence that the candidate improved acoustic timing. Independent editorial accuracy is measured separately in [#224](https://github.com/kmmbvnr/airlint/issues/224).

For a paired replay, retain the baseline outputs and run the following commands in the same shell as the baseline protocol. The environment check aborts if either analysis falls back to a different parser.

```sh
mkdir "$d/candidate"
git archive 63d2a47cb577751c0e5fe0c85de57028210067e8 src | tar -x -C "$d/candidate"
export PYTHONPATH="$d/candidate/src"
uv run --locked airlint models download spacy-en-core-web-sm
export AIRLINT_REPLAY_PARSER=spacy-en-core-web-sm AIRLINT_OFFLINE=1
measure "$d" > "$d/arctic-candidate.jsonl"
measure "$d" "$d" > "$d/fleurs-candidate.jsonl"
measure --summary < "$d/arctic-candidate.jsonl"
measure --summary < "$d/fleurs-candidate.jsonl"
```
