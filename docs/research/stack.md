# Russian NLP and TTS stack for airlint

Status: **DRAFT** (issue #2, last updated 2026-11-30). Stages marked *pending* are not tested
yet. Do not treat them as decisions. Every measured number comes from a script in
[`spikes/`](spikes/), run on macOS arm64 (M-series), Python 3.11, 1 CPU thread unless noted.

## Summary (current recommendation)

| Stage | Choice | Fallback | Status |
|---|---|---|---|
| Sentence/token segmentation | **razdel** 0.5 (MIT) | stanza tokenizer | **measured** |
| Stress + ё restoration | **silero-stress** (MIT code + weights) | RUAccent `tiny2.1` + dictionary (MIT) | **measured** |
| G2P / phonemes | own rule-based G2P, stress-driven, outputs espeak-ng IPA symbols | espeak-ng **as a subprocess** | pending |
| Dependency parsing + POS | **spaCy `ru_core_news_sm` 3.8** (MIT), fed razdel tokens | stanza 1.15 (Apache-2.0) as an opt-in accurate mode | **measured** |
| TTS durations + pitch (level 2, PRO001) | **Silero `v5_cis_base`** (MIT), `dur_predictor` + `pitch_predictor` only, our stress marks | Piper ONNX `ru_RU-denis-medium` (CC0 data), durations only, no torch | **proven** |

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

## Stage: sentence segmentation (measured)

Script: [`spikes/segment_compare.py`](spikes/segment_compare.py). Output:
[`spikes/output/segment_compare.txt`](spikes/output/segment_compare.txt). 12 tricky paragraphs:
`т. е.`, initials, dialogue dashes and quotes, telegraph style, versions, `г.`, quotes spanning
a sentence end, `...`, `см. рис.`, `?!`, a missing space after `!`.

| Splitter | Exact cases | Speed (paragraphs/s) | Offsets | License |
|---|---|---|---|---|
| **razdel 0.5** | 10/12 | **65 000** | yes (`start`, `stop`) | MIT |
| stanza 1.15 tokenizer | 11/12 | 620 | yes | Apache-2.0 |
| spaCy `ru_core_news_sm` (parser-based) | 9/12 | 840 | yes | MIT |

razdel fails on `2024 г. … Это` (no split) and on `табл. 2` (false split). stanza fails only
on `табл. 2`. spaCy also breaks `т. е.` and `См. рис.`.

**Decision: razdel** for sentences and tokens. It is 100× faster than the rest, MIT, gives
character offsets, and comes from the same author family as slovnet/natasha. Missed splits
after `г.` are harmless for airlint, because the next sentence just starts without a pause.
False splits after `табл.`/`рис.` insert a fake full stop. Add a small abbreviation
post-filter (`рис.`, `табл.`, `с.`, `ст.`, `г.` followed by a digit) in #5.

## Stage: dependency parsing (measured)

Script: [`spikes/parser_compare.py`](spikes/parser_compare.py). Output:
[`spikes/output/parser_compare.txt`](spikes/output/parser_compare.txt). Gold tokens from UD
test sets go in, and the parsers produce tags and trees. The first 300 sentences of each set
were used. The UD files are downloaded for evaluation only and are not committed:
[UD_Russian-Taiga](https://github.com/UniversalDependencies/UD_Russian-Taiga) (CC BY-SA 4.0;
web, fiction, social media, **out of domain for all parsers**) and
[UD_Russian-SynTagRus](https://github.com/UniversalDependencies/UD_Russian-SynTagRus)
(CC BY-NC-SA 4.0; **in domain for stanza**, whose default ru processors are `syntagrus_*` per its `resources.json`).

`nsubj→head` = share of gold subjects attached to the correct head. This is the link AIR002
(suspended predicate) depends on. LAS compares universal relations without subtypes.

| Parser | Taiga UAS / LAS | Taiga nsubj→head | SynTagRus UAS / LAS | SynTagRus nsubj→head | sent/s (1 thread) | Size | License |
|---|---|---|---|---|---|---|---|
| stanza 1.15 (default ru) | **82.4 / 76.3** | **84.6** | 94.8 / 93.0 | 96.4 | 12–17 | 324 MB models + torch | Apache-2.0 |
| **spaCy `ru_core_news_sm` 3.8** | 75.9 / 68.5 | 80.6 | 89.9 / 85.9 | 92.3 | **390–520** | 44 MB | MIT (trained on Nerus) |
| spaCy `ru_core_news_lg` 3.8 | 75.2 / 68.2 | 77.9 | 89.6 / 86.1 | 93.1 | 370–480 | 644 MB | MIT |
| natasha/slovnet 0.6 | 69.2 / 62.9 | 69.6 | 83.5 / 80.2 | 84.1 | ~2 000 | ~30 MB | MIT |

**Decision: spaCy `ru_core_news_sm`.** stanza is clearly the most accurate, by about 4 points
on nsubj→head out of domain, but at 12–17 sentences/s it alone breaks the #5 budget of
≥ 200 sentences/s. spaCy sm is 30× faster, small, MIT, and `lg` gives nothing over `sm`
here. slovnet is fastest but loses about 11 points on subjects. Feed razdel tokens into spaCy
as a pre-tokenized `Doc` (as the spike does), so offsets stay razdel's.
Offer stanza as an opt-in `--parser stanza` for users who want accuracy over speed.

Caveat: nsubj→head at about 81% out of domain means about 1 in 5 subjects is attached wrongly.
AIR002 should require a confident pattern, for example a nominative noun subject plus a
finite verb head, and stay a warning, not an error.

## Stage: TTS durations and pitch, Silero v5_cis_base (proven, recommended)

Script: [`spikes/silero_dur_pitch.py`](spikes/silero_dur_pitch.py). Outputs:
[`spikes/output/silero_dur_pitch_*.txt`](spikes/output/).

- Package: `https://models.silero.ai/models/tts/ru/v5_cis_base.pt` (92 MB, torch.package).
  Listed in [`models.yml`](https://github.com/snakers4/silero-models/blob/master/models.yml) as `v5_cis_base`.
  License **MIT** per the README section "V5 CIS Base Models" and
  [LICENSE_CIS](https://github.com/snakers4/silero-models/blob/master/LICENSE_CIS). 29 `ru_*` speakers.
  The other Silero TTS models are CC BY-NC and must not be used.
- The model is FastPitch-like. The TorchScript module has the children `tacotron` (encoder +
  mel decoder), `vocoder`, `dur_predictor` and `pitch_predictor`. `tacotron.forward` *takes*
  durations and pitch as inputs, so both predictors can be called without the decoder or the
  vocoder.
- **Input is letters plus a `+` stress symbol**, one ID per character (`pk.symbol_to_id`), not
  phonemes. Mapping back to character offsets is therefore trivial, and **our stresser
  decides the stress**: the model has no built-in stresser, so we pass silero-stress output.
- Duration in frames = `max(0, round(exp(log_dur) − 1))`. This is the same formula as the model's
  forward(), which also caps the first symbol at 5 frames.
- **Frame = 600 samples at 48 kHz = 12.5 ms.** Every synthesized length is an exact multiple of
  600 (40 200, 166 800, 515 400 samples). The predictor total runs 4–9 frames above the
  synthesized length because forward() adjusts pauses and trims the end. Treat that as a known
  bias of ~1–6% per sentence.
- **Pitch**: one value per symbol in normalized units, not Hz. On the test sentence it peaks on
  stressed vowels (+0.64, +0.77) and declines to −0.84 at the clause end. That is what PRO001
  needs: compare contour shape and range per breath group, where normalized units are fine.
- Pauses: the comma symbol gets 288 ms and the full stop 250 ms (speaker `ru_dmitriy`).
- **Speed: ~440 sentences/s** for both predictors, 1 thread, 55 symbols.
- Cost: requires torch, which silero-stress already pulls in.

**Decision for #10: Silero `v5_cis_base` as the level-2 backend.** It is the only candidate
found so far with an MIT license, a pitch predictor and character-level input. Keep Piper as
the "no torch" alternative for durations only. Not checked yet: FastSpeech2/FastPitch Russian
models in ESPnet, Coqui or NeMo, which are likely to have research-only data licenses.

## Stage: TTS durations without a vocoder, Piper (proven, alternative)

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
- **No F0 or energy predictor** in VITS. PRO001 uses Silero (above).

Plan for #10: generate the phoneme input with our own G2P in espeak's IPA inventory, using the
stress from silero-stress. Then Piper gets our stress instead of espeak's dictionary stress,
and alignment to character offsets is ours by construction.

## Pending in this issue

- G2P: espeak-ng output vs a rule-based G2P vs `russian_g2p` (MIT, last push 2022) vs Epitran.
- Dependency parsing: UDPipe 2 is not tested (MPL-2.0; its models are CC BY-NC-SA, so
  probably excluded). Check the tight-comma cases («что», «который») on the parsed trees.
- Quick license scan of FastSpeech2/FastPitch Russian models (ESPnet, Coqui, NeMo) to confirm
  that none beats Silero `v5_cis_base`.
- English support per stage.
