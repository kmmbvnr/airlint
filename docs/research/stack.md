# Russian NLP and TTS stack for airlint

Status: **DRAFT** (issue #2, last updated 2026-11-30). Stages marked *pending* are not tested
yet. Do not treat them as decisions. Every measured number comes from a script in
[`spikes/`](spikes/), run on macOS arm64 (M-series), Python 3.11, 1 CPU thread unless noted.

## Summary (current recommendation)

| Stage | Choice | Fallback | Status |
|---|---|---|---|
| Sentence/token segmentation | razdel (MIT) | stanza tokenizer | provisional, test pending |
| Stress + ё restoration | **silero-stress** (MIT code + weights) | RUAccent `tiny2.1` + dictionary (MIT) | **measured** |
| G2P / phonemes | own rule-based G2P, stress-driven, outputs espeak-ng IPA symbols | espeak-ng **as a subprocess** | pending |
| Dependency parsing | pending: stanza / spaCy / slovnet | | pending |
| TTS durations (level 2) | **Piper ONNX `ru_RU-denis-medium`** (CC0 data), graph cut at the duration predictor | `ru_RU-dmitri-medium` (CC0) | **proven** |
| TTS F0 / energy (PRO001) | open: Piper has no F0 predictor | | pending |

## Licensing constraints (affect several stages)

- **espeak-ng is GPL-3.0**
  ([repo](https://github.com/espeak-ng/espeak-ng)), and so is **phonemizer**
  ([repo](https://github.com/bootphon/phonemizer)), which loads libespeak-ng in-process.
  Do not import or link either from airlint. Calling the `espeak-ng` binary as a separate
  process is acceptable as an optional backend.
- **Piper runtime:** the MIT repo [rhasspy/piper](https://github.com/rhasspy/piper) is archived.
  Development moved to [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl), which
  is GPL-3.0. airlint needs neither: we load the `.onnx` voice with onnxruntime (MIT) and
  build phoneme IDs ourselves.
- **Piper voice licenses** follow their training data
  ([model cards](https://huggingface.co/rhasspy/piper-voices/tree/main/ru/ru_RU)): denis = CC0,
  dmitri = CC0, ruslan = CC BY-NC-SA 4.0 (**excluded**), irina = "Unknown" (**excluded**).
- **Silero TTS:** most models are CC BY-NC 4.0 ([LICENSE](https://github.com/snakers4/silero-models/blob/master/LICENSE),
  **excluded**). The exception is `v5_cis_base` / `v5_cis_base_nostress`, including `ru_*`
  speakers, which are MIT ([LICENSE_CIS](https://github.com/snakers4/silero-models/blob/master/LICENSE_CIS)).
- Stanza is Apache-2.0 ([LICENSE](https://github.com/stanfordnlp/stanza/blob/main/LICENSE)). spaCy, natasha,
  slovnet and razdel are MIT. UDPipe is MPL-2.0.

## Stage: stress placement and ё restoration (measured)

Script: [`spikes/stress_compare.py`](spikes/stress_compare.py) on
[`spikes/checkset.tsv`](spikes/checkset.tsv). The check set has 20 sentences and 107 scored
words: homographs замок/мука/атлас/белки, все/всё, missing ё, numbers, names, abbreviations
and Latin words.

| Candidate | Correct | Speed (sent/s) | Load | Runtime deps | License |
|---|---|---|---|---|---|
| silero-stress 1.5 | **104/107 (97%)** | **739** | 1.0 s | torch (~600 MB on macOS) + 54 MB model | MIT code + weights |
| RUAccent 1.6 `turbo3.1` + dict | 103/107 (96%) | 110 | 3 s | onnxruntime, transformers, 12 MB + models from HF | MIT code + weights |
| RUAccent 1.6 `tiny2.1` + dict | 102/107 (95%) | 294 | — | same | MIT |
| RUAccent 1.6 `tiny2.1`, tiny_mode | 102/107 (95%) | 174 | — | same | MIT |

Errors:
- Both miss «отрезом атла́са», giving «а́тласа», and «много бе́лков», giving «белко́в».
- silero misses the first «мука́», giving «му́ка». RUAccent turbo3.1 misses the second
  «му́ка» and «белки́» (squirrels).
- ё restoration (её, ещё, ждёт, ушёл, придёт, партнёрами) is correct in both.

**Decision: silero-stress.** It is the most accurate, about 7× faster, and single-threaded. #5
requires ≥ 200 sentences/s for the *whole* phonetic pipeline. RUAccent turbo3.1 alone is at
110 sentences/s, which fails that. The cost of silero-stress is a torch dependency. Keep stress
behind an interface. RUAccent `tiny2.1` + dictionary is the fallback when torch is not
wanted, for example a slim install.

Integration notes for #5:
- silero marks stress on clitics (`н+а`, `+и`, `н+е`). Strip it from the clitic list as #5
  specifies.
- Both tools leave numbers (`2024`, `18:30`) and Latin (`Python`, `CI`) untouched. Normalize
  them (num2words ru, spelling of acronyms) **before** stress placement, so the expanded
  words get stress.
- Both tools mark stress with `+` before the vowel. `ё` carries its own stress.

## Stage: TTS durations without a vocoder (proven)

Script: [`spikes/piper_durations.py`](spikes/piper_durations.py). Outputs:
[`spikes/output/`](spikes/output/).

- A Piper voice is one VITS ONNX graph with inputs `input` (phoneme IDs), `input_lengths` and
  `scales` = [noise_scale, length_scale, noise_w].
- The node `/Ceil` outputs `w_ceil`, the integer frames per input symbol.
  `onnx.utils.extract_model(model, out, ["input","input_lengths","scales"], ["/Ceil_output_0"])`
  produces a 26 MB graph that keeps only `enc_p` and `dp`. The flow and the HiFi-GAN decoder
  are removed.
- **Frame = 256 samples / 22 050 Hz = 11.61 ms.** Verified by running the full model:
  samples / sum(frames) = 256.00 on all three voices.
- **Speed: ~180 sentences/s** (109 symbols, 1 thread). The #10 target is 20.
- Set `noise_w = 0` for deterministic durations, because the duration predictor is stochastic.
- Input IDs: `^`, `_`, then for each IPA codepoint the symbol and `_`, then `$`. The
  symbol→ID map is `phoneme_id_map` in the voice's `.onnx.json`.
- The stress mark `ˈ` and the palatalization mark `ʲ` are separate symbols and get frames.
  For alignment, fold `ˈ` into the next vowel, `ʲ` into the previous consonant, and each pad
  into the previous symbol.
- **Pause predictions are voice-specific.** For the same comma («сломан, и мы»), comma + space
  = irina 592 ms, denis 186 ms, dmitri 116 ms. Use them as relative cues, not absolute truth.
- **No F0 or energy predictor** in VITS. PRO001 needs another source (pending).

Plan for #10: generate the phoneme input with our own G2P in espeak's IPA inventory, using the
stress from silero-stress. Then Piper gets our stress instead of espeak's dictionary stress,
and alignment to character offsets is ours by construction.

## Pending in this issue

- Segmentation: razdel vs stanza vs spaCy on the check set (quotes, dialogue dashes, `т. е.`, `18:30`).
- G2P: espeak-ng output vs a rule-based G2P vs `russian_g2p` (MIT, last push 2022) vs Epitran.
- Dependency parsing: stanza, spaCy `ru_core_news_*`, natasha/slovnet, UDPipe 2. Check
  accuracy on subject→predicate distance and on the commas before «что»/«который».
- F0: Silero `v5_cis_base` `ru_*` (MIT): do durations or pitch come out? FastSpeech2-type
  Russian models with pitch/energy predictors (ESPnet, Coqui, NeMo). The fallback is
  synthesizing audio and running a pitch tracker.
- English support per stage.
