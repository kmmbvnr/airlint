# Russian NLP and TTS stack for airlint

Status: **final for review** (issue #2, 2026-11-30). Every measured number comes from a script in
[`spikes/`](spikes/), run on macOS arm64 (M-series), Python 3.11, 1 CPU thread unless noted.

## Summary (current recommendation)

| Stage | Choice | Fallback | Status |
|---|---|---|---|
| Sentence/token segmentation | **razdel** 0.5 (MIT) | stanza tokenizer | **measured** |
| Stress + ё restoration | base install: **RUAccent `tiny2.1` + dictionary** (MIT, onnxruntime); with `airlint[neural]`: **silero-stress** (MIT, torch). `stress_backend: auto` = silero if the extra is installed, else ruaccent | the other one | **measured** |
| G2P / phonemes | **russian_g2p `Grapheme2Phoneme`** (MIT, pure Python, ~500 lines), vendored, fed our stress, called per word | espeak-ng as a subprocess, only for cross-checks (ignores our stress) | **measured** |
| Dependency parsing + POS | **spaCy `ru_core_news_sm` 3.8** (MIT), fed razdel tokens | stanza 1.15 (Apache-2.0) as an opt-in accurate mode | **measured** |
| TTS durations + pitch (level 2, PRO001) | **Silero `v5_cis_base`** (MIT), `dur_predictor` + `pitch_predictor` only, our stress marks; ships in the `airlint[neural]` extra | Piper ONNX `ru_RU-denis-medium` (CC0 data): documented alternative, **not implemented in the MVP** | **proven** |

**Packaging** (PM decision on [#5](https://github.com/kmmbvnr/airlint/issues/5#issuecomment-7277594999), which wins if this file differs):
- **Base install** (`pip install airlint`): razdel, spaCy `ru_core_news_sm`, RUAccent `tiny2.1` +
  dictionary (onnxruntime), vendored russian_g2p. **No torch.** CI runs this path.
- **Extra `airlint[neural]`**: torch, silero-stress, and Silero TTS `v5_cis_base` for level 2 (#10).
- Config `stress_backend: auto | ruaccent | silero`. `auto` = silero if the extra is installed,
  otherwise ruaccent.
- **Performance budget:** ≥ 100 sentences/s for the full level-1 pipeline, **including the spaCy
  parse**, on the base install. Report both stress paths.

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
| silero-stress 1.5 | **104/107 (97%)** | **740** | 1.0 s | torch (~600 MB on macOS) + 54 MB model | MIT code + weights |
| RUAccent 1.6 `turbo3.1` + dict | **105/107 (98%)** | 104 | 3 s | onnxruntime, transformers, 12 MB + models from HF | MIT code + weights |
| RUAccent 1.6 `tiny2.1` + dict | 104/107 (97%) | 217–294 | — | same | MIT |
| RUAccent 1.6 `tiny2.1`, tiny_mode | 102/107 (95%, before the gold fix below) | 174 | — | same | MIT |

Errors (check set re-scored in #19 after a **gold correction**: s20 «белки прыгали» is бе́лки,
squirrels, and «много белков» is белко́в, the genitive plural of белок. My first gold had both
backwards, and Wiktionary confirms the corrected forms):
- All three miss «отрезом атла́са», giving «а́тласа».
- silero misses the first «мука́» and «бе́лки». RUAccent misses one «мука».
- ё restoration (её, ещё, ждёт, ушёл, придёт, партнёрами) is correct in both.

**Decision (see Packaging above).** Base install: **RUAccent `tiny2.1` + dictionary**. It needs
no torch, scores 102/107 and runs at 294 sentences/s. With `airlint[neural]`: **silero-stress**.
It is the most accurate here (104/107) and about 2.5× faster than tiny2.1 (739 sentences/s,
single-threaded), at the cost of torch. Both sit behind one stress interface. RUAccent
`turbo3.1` is not used: it is no more accurate than `tiny2.1` on the hard set and runs at
about 110 sentences/s. **#19 confirmed the default** on a 325-word hard set (below): the gap is
0.6 points, far under the 3-point threshold.

Integration notes for #5:
- silero marks stress on clitics (`н+а`, `+и`, `н+е`). Strip it from the clitic list as #5
  specifies. RUAccent leaves most one-vowel words unmarked. Treat an unmarked one-vowel word
  as stressed unless it is a clitic.
- Both tools leave numbers (`2024`, `18:30`) and Latin (`Python`, `CI`) untouched. Normalize
  them (num2words ru, spelling of acronyms) **before** stress placement, so the expanded
  words get stress.
- Both tools mark stress with `+` before the vowel. `ё` carries its own stress.

## Stage: stress, hard benchmark (#19)

Script: [`spikes/stress_compare.py`](spikes/stress_compare.py). Set:
[`spikes/stress_hard.tsv`](spikes/stress_hard.tsv), generated from
[`spikes/stress_hard_src.py`](spikes/stress_hard_src.py). Output:
[`spikes/output/stress_hard.txt`](spikes/output/stress_hard.txt).

**Set:** 87 sentences, 325 scored words.
- 119 hard words: 27 homographs in context, 27 past-tense forms with moving stress, 16 short
  adjectives, 23 rare/borrowed/orthoepic-trap words, 11 proper names, 15 ё-words written with е.
- 206 regular words.

**Gold:**
- Every hard word except names is checked automatically against the rendered
  [ru.wiktionary](https://ru.wiktionary.org) page of its lemma
  ([`spikes/verify_gold_wiktionary.py`](spikes/verify_gold_wiktionary.py),
  [output](spikes/output/verify_gold_wiktionary.txt)). 106 of 108 checked forms were found.
- «ве́рны́» is printed with both stresses on the page, so both are accepted.
- «маркетинг» has no stress marks on its page. That gold is flagged as unverified, and both
  norms are accepted.
- The check **caught three of my own gold errors** (бе́лки, белко́в, щавеля́). Wiktionary confirms
  that a form exists, not which homograph sense the context needs. The sense is the annotator's
  call and is written in the notes column.

| Category | n | silero-stress | RUAccent turbo3.1 | RUAccent tiny2.1 (default) |
|---|---|---|---|---|
| homograph | 27 | 96.3% [82–99] | 96.3% [82–99] | 92.6% [77–98] |
| past tense | 27 | 100% [88–100] | 96.3% [82–99] | 96.3% [82–99] |
| short adjective | 16 | 100% [81–100] | 100% [81–100] | 100% [81–100] |
| rare / borrowed | 23 | 87.0% [68–95] | 91.3% [73–98] | 95.7% [79–99] |
| proper name | 11 | 100% [74–100] | 100% [74–100] | 100% [74–100] |
| ё written as е | 15 | 100% [80–100] | 100% [80–100] | 100% [80–100] |
| regular | 206 | 100% [98–100] | 99.0% [97–100] | 99.0% [97–100] |
| **all** | **325** | **98.8% [96.9–99.5]** | 98.2% [96.0–99.2] | **98.2% [96.0–99.2]** |

Brackets are Wilson 95% confidence intervals. Pooled with the 107-word check set: silero 98.4%
[96.7–99.2], tiny2.1 97.9% [96.1–98.9].

**Paired comparison, silero vs tiny2.1, same 325 words:** 6 discordant words.
- silero right, tiny2.1 wrong: стре́лки (clock hands), поняла́, это (unmarked), только (unmarked).
- tiny2.1 right, silero wrong: маркетинг, краси́вее.
- Exact McNemar two-sided p ≈ 0.69, so there is no significant difference.

**Shared misses:**
- у́же («narrower»): every backend outputs уже́ («already»).
- щавеля́: every backend outputs щаве́ля.

**RUAccent-specific behaviour:** it sometimes leaves a multi-syllable word unmarked («Это»,
«только»). #5 must treat an unmarked multi-syllable word as "stress unknown". Fall back to a
dictionary lookup or to the first vowel, and never assume no stress.

**Recommendation: keep RUAccent `tiny2.1` + dictionary as the base default.**
- The gap to silero-stress is 0.6 points on the hard set and 0.5 pooled, far below the PM's
  3-point threshold, and the confidence intervals overlap almost entirely.
- silero stays the `[neural]` choice for speed (about 1 600 vs about 280 sentences/s here).
  tiny2.1 is not less accurate in a measurable way.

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

## Stage: G2P (measured)

Script: [`spikes/g2p_spike.py`](spikes/g2p_spike.py). Output:
[`spikes/output/g2p_spike.txt`](spikes/output/g2p_spike.txt). It runs the check set plus all
1 217 sentences of the UD Taiga test set for the symbol inventory.

| Candidate | Takes our stress? | Reduction, devoicing, assimilation | License | Verdict |
|---|---|---|---|---|
| espeak-ng 1.52 (CLI) | **no**: `+` is read as «плюс», `ˈ` is spelled out, `'` is ignored; stress always comes from espeak's own dictionary (замок → zamˈok in every context) | yes | GPL-3.0 | cross-check only |
| phonemizer | same engine as espeak | yes | GPL-3.0 | no |
| Epitran 1.35 `rus-Cyrl` | no stress at all | **no reduction** («замок» → zamok) | MIT | no |
| **russian_g2p 1.1 `Grapheme2Phoneme`** ([repo](https://github.com/nsu-ai/russian_g2p), last push 2022) | **yes**, `+` *after* the stressed vowel | yes: «процесс» → P R A TS E0 S, «производства» → …TS T V…, «сч» → SH0, final devoicing, iotation (ещё → J0 I SH0 O0) | MIT (© 2018 NSU-AI) | **chosen** |

Results with silero-stress → russian_g2p, per word:
- **836 sentences/s** for stress and G2P together, with silero. The base path (RUAccent tiny2.1
  at 294/s) plus spaCy sm (~450/s) gives an estimated **~150 sentences/s** for level 1. That is
  above the ≥ 100 budget, but an estimate. The developer measures it in #5.
- **Inventory: 53 symbols.** Vowels A E I O U Y; `0` = stressed on a vowel, palatalized on a
  consonant. Consonants: B D G P T K F S SH KH V Z ZH GH M N L R J, affricates TS TSH DZ DZH,
  SH0 = щ. All 53 map to the #5 classes (see `CLASSES` in the script).
- **38 of 11 601 words (0.3%) raise an error.** All are normalization cases for #5:
  numbers with suffixes («10-й», «3-го», «30-е»), emoji glued to words, Latin, and words that
  already carry a combining acute accent U+0301 («хо́луй»). Normalize these before G2P:
  expand numbers, drop emoji, turn U+0301 into stress.
- Calling it per word keeps offsets but loses cross-word effects. Per-word and phrase-level
  output differ in 628 of 1 217 sentences, mostly voicing assimilation at word joins and clitic
  merging. Rules ART001/ART002 (clusters at word boundaries) need the junction. Apply a small
  voicing-assimilation pass across word boundaries in airlint, or run
  `phrase_to_phonemes` per phrase and align by word.
- Unstressed vowels come out as A, I, U and Y. The output does not distinguish the 1st
  pre-stressed position ([ʌ], longer) from the 2nd and later ones ([ə], shorter). airlint can
  derive the position from the distance to the stressed vowel. #1 gives the duration ratios.
- The project is unmaintained (last push 2022). Vendor the two modules
  (`Grapheme2Phoneme.py`, `RulesForGraphemes.py`, plus `modes/` and
  `data/Phonetic_Exclusions.txt`) and keep the MIT notice.

Offsets (for #5). Run razdel on the **original** text. Run the stresser on the whole
sentence. Its output differs from the input only by inserted `+` signs and е→ё swaps of
the same length. This was verified for both backends on all 1 217 UD Taiga test sentences:
silero-stress and RUAccent `tiny2.1` + dictionary made 0 other edits once a literal `+` was masked. Map offsets by counting `+`. Two cases break this, and the spike handles both:
- razdel splits `зам+ок` at the `+`, so never tokenize the stressed text;
- a literal `+` in the input («C++») must be swapped for a placeholder (`＋`) before stressing.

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
on nsubj→head out of domain, but at 12–17 sentences/s it alone breaks the level-1 budget of
≥ 100 sentences/s. spaCy sm is 30× faster, small, MIT, and `lg` gives nothing over `sm`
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

**Decision for #10 (accepted by the PM): Silero `v5_cis_base` as the level-2 backend**, shipped in
`airlint[neural]`. It is the only candidate found with an MIT license, a pitch predictor and
character-level input. Piper is a **documented alternative, not implemented in the MVP**. The
Hugging Face scan of other Russian acoustic models is under "Other candidates checked and
excluded" below.

## Stage: TTS durations without a vocoder, Piper (proven; documented alternative, not implemented in the MVP)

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

If Piper is used, its input must be espeak-style IPA. Our G2P (russian_g2p) emits its own
symbols, so a russian_g2p → espeak-IPA mapping table would be needed. That table is not done.
The alternative is espeak-ng itself, which brings back espeak's context-free stress. This is
one more reason to prefer Silero, which takes letters and our stress marks.

## Other candidates checked and excluded

- **UDPipe 2**: code is MPL-2.0, but the trained models are CC BY-NC-SA per the
  [README](https://github.com/ufal/udpipe). Excluded.
- **Other Russian acoustic models on Hugging Face** (searched 2026-11-30 for fastspeech2, fastpitch,
  matcha, vits and tts with ru/russian): `bene-ges/tts_ru_ipa_fastpitch_ruslan` is CC BY-NC 4.0,
  `matreek/matcha-tts-ru-100m` is CC BY-NC-SA 4.0, and most F5-TTS Russian checkpoints are
  CC BY-NC. F5-TTS also has no per-symbol duration predictor by design (not checked on
  these checkpoints). Nothing beats Silero `v5_cis_base`.
- **Silero TTS v3–v5 `ru` main models**: CC BY-NC. **Piper ruslan / irina**: NC / unknown data license.

## Notes for #8 (syntax-aware breathing)

Checked on three sentences with spaCy `ru_core_news_sm`. Script: [`spikes/syntax_notes.py`](spikes/syntax_notes.py), output: [`spikes/output/syntax_notes.txt`](spikes/output/syntax_notes.txt).
- «…, что придёт» → `что` = `mark` on a `ccomp`. «Директор, который …,» → `который` =
  `nsubj` of an `acl:relcl` clause. Tight commas can be identified from the tree: a comma
  directly before a `mark` of `ccomp`, or before the start of an `acl:relcl` subtree.
- «Подготовленный … отчёт, содержащий …, был представлен»: the subject head «отчёт» is only 6
  tokens from the predicate. The stuffy part is the participial phrase *inside the subject's
  left subtree*. AIR002 should measure the speech time from the **left edge of the subject
  subtree** (`token.left_edge`) to the predicate, not from the subject head. On this sentence that is 11 tokens
  instead of 6. Only count subjects that precede their predicate: in «не будет дождя» the
  subject follows the verb, and the distance comes out negative.

## English (later)

Not evaluated in this issue. The language-specific stages are segmentation, stress, G2P and the
TTS voice. The parser stays spaCy (`en_core_web_sm`, MIT). The Russian choices with no
English counterpart (razdel, silero-stress, russian_g2p, Silero `v5_cis_base` ru speakers) must
sit behind interfaces, as #5 already requires. English candidates are left for a separate
issue and are unverified here.

## Install footprint of the recommended stack

| Component | Size | Needs network at runtime? |
|---|---|---|
| razdel | < 1 MB | no |
| spaCy + `ru_core_news_sm` | ~50 MB + spaCy | no (model installed as a wheel) |
| RUAccent `tiny2.1` + dictionary (base) | onnxruntime (~80 MB) + transformers tokenizer (~60 MB) + models from HF | download once (cache), then offline |
| silero-stress + torch CPU (`[neural]`) | 54 MB model + torch (~600 MB on macOS arm64; Linux CPU wheels are smaller) | no (model ships in the wheel) |
| russian_g2p (vendored) | ~50 KB code + exclusions list | no |
| Silero `v5_cis_base` (level 2, optional) | 92 MB | download once with `airlint models download` |
| Piper `denis` (documented alternative, not in the MVP) | 60 MB (26 MB after cut) + onnxruntime | download once |

No stage needs a GPU. Torch is the heaviest dependency, and only `airlint[neural]` pulls it in.
The base install has level 1 only. Level 2 and PRO001 need the extra.
