# airlint — concept brief

Source: design conversation (Gemini share, 2026-11-28), owner's original idea.

## The idea

An editor's favourite trick is to read a sentence aloud in your head and notice where
you stumble or run out of air. LLMs cannot do that, which is one reason AI-written
prose never sounds alive. **airlint** is a prose linter that "reads aloud": it models
how much air a speaker spends along a phrase and where breathing is possible, and
flags the places a human reader would choke, stumble, or drone.

There is no existing tool that does this (as of the concept research). The pieces exist
separately: rhythm analysers (Prosodic v3), cognitive-load linters (lucid-lint),
breath-group prediction in TTS research, and psycholinguistics of implicit prosody.
airlint turns TTS-style pause/duration prediction into authoring feedback.

Primary language: **Russian**. English comes later — keep language-specific parts behind
interfaces.

## What "reading aloud" measures

| Reader's feeling | Physical cause | Linter metric |
|---|---|---|
| Out of breath | A speech unit runs > 5–6 s with no reset / inhale | Air-tank simulator over phoneme durations and pause types |
| Tongue twists | Hard consonant clusters at word junctions, syllable repeats | G2P transcription + penalty for clusters across word boundaries (e.g. «встреч с шестью» → /tʃ s ʃ/) |
| Robotic drone | Equal phrase lengths, symmetric rhythm (main LLM tell) | Variance of breath-group lengths, autocorrelation of pauses within a paragraph |
| "Stuffy" phrase | A pause exists but intonation hangs — main verb not yet said | Syntax tree depth + length of the "open" branch before the predicate |

## Architecture: three levels (MVP = levels 1 + 2)

### Level 1 — phonetic "leaky tank" (milliseconds, no GPU)

1. **G2P and stress.** Text → phoneme sequence (espeak-ng / phonemizer), plus a stress
   placer for Russian (e.g. RUAccent). Without stress, Russian rhythm is blind: a stressed
   vowel lasts 1.5–2× a reduced one; durations drift 20–30% without it.
2. **Air tank state machine.** `air = 1.0` ≈ 5 s of comfortable speech.
   - Each phoneme costs `base_duration × airflow_coefficient`.
   - Voiceless fricatives and affricates (с, ш, щ, ф, х, ц, ч) leak air faster than vowels
     and voiced stops.
   - Pauses by punctuation:
     - comma inside a construction: ~150–200 ms (micro-pause, no inhale);
     - semicolon, dash, colon: ~300–400 ms (partial refill);
     - full stop / paragraph: ≥ 550 ms (full reset to 1.0).
3. **Articulation rules.** A sliding window of 3–5 phonemes penalises:
   - clusters of ≥ 4 consonants across a word boundary;
   - repeats of identical / same-place consonants («для того чтобы», «процесс производства продуктов»);
   - rhythm gaps: 5–6 unstressed syllables in a row; two stressed syllables clashing at a junction.

### Level 2 — neural TTS without a vocoder

FastSpeech 2, VITS / Piper, Kokoro etc. predict per-phoneme duration, F0 and energy before
the vocoder. Cut the vocoder and keep the predictor outputs:
- context-aware slowdown on rare/long words;
- natural prosodic micro-pauses even without commas;
- the F0 curve: near-identical pitch spread and unit lengths over 3 sentences = "neural monotony".

### Level 3 — round trip TTS → VAD + ASR (later, not in MVP)

Synthesize → Silero VAD (continuous speech > 6 s = too long) → Whisper tiny/base; low token
log-probs or mismatches on clean synthetic audio mark phonetic mush.

## Where a naive air counter breaks

1. **Punctuation lies about pauses.** People inhale after a long subject (no comma) and almost
   never on the mandatory Russian comma before «что» / «который». Use a dependency parser:
   allow inhale at major syntactic group boundaries, forbid refill on tight function commas.
2. **Enough air, still suffocating.** Participial/adverbial clauses between subject and
   predicate keep intonation suspended. Penalise dependency distance measured in *seconds of
   speech* from subject to its verb.
3. **Russian rhythm needs stress** (see level 1).

## The opposite problem: chopped "telegraph" text

The same tank model detects it by tracking idle resets and the share of silence:

1. **Under-utilisation.** A full reset (. ! ?) while the tank is still > 75–80% (phrase < 1–1.5 s).
   One is an accent; 3–4 in a row is a telegram / "infostyle".
2. **Duty cycle.** Natural speech: pauses ≈ 15–25% of time. Runs of short sentences push it to
   35–50%.
3. **Too many terminal cadences.** > 4–5 full pitch falls per 10 s of speech = "hammering nails",
   the LLM trick: «Это не просто инструмент. Это свобода. Быстро. Точно. Без компромиссов.»
4. **Collapsed rhythmic variance.** Evaluate a sliding window of 4–5 breath groups: mean exhale
   time and spread together.

| Mode | Tank used per group | Spread in window (4–5 groups) | How it sounds |
|---|---|---|---|
| Suffocation | > 95–100% (> 5–6 s) | any | Need to take a breath mid-phrase |
| Chopped telegraph | < 25% (< 1.5 s) | low | Speech stalls on every full stop |
| Neural metronome | 50–70% (steady 3–4 s) | ≈ 0 | Enough air, but lulling even steps |
| Living rhythm | mean 45–80% | high | Long exhale alternates with a short punch |

- A contrast punchline is **not** penalised: `[4.3, 3.7, 0.8, 4.1] s` is healthy; `[1.1, 0.9, 1.2, 0.8] s` is flagged.
- Comma vs full stop: «Пришёл, увидел, победил» is one exhale without pitch drop;
  «Пришёл. Увидел. Победил.» resets air and pitch three times.
- Relax the detector for dialogue and short lists (mode flag).

## Prior work to verify (research track)

Tools: Prosodic v3 (quadrismegistus/prosodic), lucid-lint (Rust, EN/FR), CATPAW, burstiness checkers.
TTS breathing: Székely et al. (Interspeech 2019; ICASSP 2020 "Breathing and Speech Planning in
Spontaneous Speech Synthesis"); Yang et al. ICASSP 2023 "Duration-Aware Pause Insertion Using
Pre-Trained Language Model for Multi-Speaker TTS"; Delmonte & Tripodi 2015; O. F. Krivnova (MSU)
on Russian syntagmatic segmentation and breath pauses (Dialogue conference).
Psycholinguistics: Implicit Prosody Hypothesis (Fodor 2002; Hwang & Steinhauer 2011);
Franz, Knoop, Kentner, Menninghaus 2022–2023 "Prosodic Phrasing and Syllable Prominence in
Spoken Prose"; Redford, Kallay & Mayr 2026 (JML) "Pausing to breathe…"; Naijo, Ito, Nose,
Interspeech 2021 "Sentence Speakability".

**These citations came from an LLM and must be verified before use.**

## Decisions log

These historical PM decisions explain changes to the original concept. For current behaviour, follow the linked GitHub issues and any superseding decisions under the [team workflow](WORKFLOW.md#scope-and-decisions).

### 2026-11-30 — QA read-aloud review (#11)

| # | Topic | Decision | Affects |
|---|---|---|---|
| D1 | ART001 counts | Use a weighted **junction difficulty score**, not a raw consonant count. Count phonemes after voicing/place assimilation. Weight sibilant/affricate sequences that change place of articulation higher (/tʃ s ʃ/ must fire). | #9 |
| D2 | One-letter prepositions | в, с, к (and other single-consonant proclitics) belong phonetically to the next word: «в страну» is in-word /fstr/, so the in-word threshold applies. | #9 |
| D3 | «для того чтобы» | Out of scope for ART002. Wordiness is not an articulation problem. ART002 targets onset alliteration («процесс производства продуктов») and sibilant runs. | #9 |
| D4 | ART003 stress clash | Fire on chains of ≥ 3 adjacent stressed syllables, not on any 2. The unstressed-run threshold is tuned on the corpus (#12); start at 6. | #9, #12 |
| D5 | Questions and RHY003 | «?» counts as a terminal fall only when the sentence contains a question word (кто, что, где, когда, куда, откуда, почему, зачем, как, какой, чей, сколько). Yes/no questions rise (ИК-3) and don't count. | #7 |
| D6 | RHY001 run length | Default `telegraph_run = 4`. A run of 3 fires only when it is not framed by long breath groups (> 60% of the tank) on both sides. One triplet between long sentences is an accent. | #7 |
| D7 | Dialogue detection | Auto-switch to dialogue mode for lines that start with «—» or «–» (after optional whitespace), in both .txt and .md. | #7 |
| D8 | AIR002 measurement | Measure the speech time of the **material inserted** between the end of the subject group and the verb (acl, advcl, parentheticals, appositions), not from the subject start. A long plain subject is handled by the inhale allowance (#8). | #8 |
| D9 | Clause-boundary commas | A comma between two clauses that each have their own predicate (asyndetic compound, UD `parataxis` / `conj` with own `nsubj` or finite verb) allows a partial refill. So does a comma before a repeated parallel subordinate clause («где…, где…»). The tight-comma rule stays for a single subordinate clause right after its head. | #8 |
| D10 | Metronome band | Defined as a share of the tank: 0.6–0.8 (= 3–4 s at a 5 s tank). The "50–70%" in the table above is superseded. | #7 |
| D11 | Tank size | 5 s may be too small: a 31-syllable sentence with commas reads comfortably in one breath. Research (#1) must back the tank size and speaking rate with sources. Until then, the default is `tank_seconds: 6`. | #1, #6 |

### 2026-12-01: first measurements on real texts

| # | Topic | Decision | Evidence | Affects |
|---|---|---|---|---|
| D12 | Default tank size | `tank_seconds: 8` (was 6). Re-evaluate after #8 lands comma refills (D9); 7 s may then be enough. Research calibrates airflow vs tank in #43. | QA #39: precision 20% → 52% (81% with debatable), FP 11.0 → 1.2 per 1000 words, all 12 real problems kept. Matches the 95th-percentile breath group of 7.9 s (#1). | #6, #41, #43 |
| D13 | ART003 stress clash | A chain needs ≥ 4 adjacent stresses (was 3, D4). Particles, pronouns and possessives don't start or extend a chain. | Dev #9: 5.6 → 0 findings per 1000 words on user texts + classic prose; «В тот год снег шёл всю ночь» still fires. | #9 |
| D14 | Rhythm thresholds are in **seconds**, independent of the tank | Metronome band **3.6–4.8 s** per breath group (was 0.6–0.8 of the tank; equals that at the 6 s reference). Idle reset (RHY001) = a group shorter than **1.5 s** (CONCEPT: "< 1–1.5 s"). "Long framing group" for D6 = **> 3.6 s**. The tank is tuned for AIR001 precision (D12) and must not shift the rhythm rules. | Dev question on #7: at tank 8, the 0.6–0.8 band moved QA's metronome cases out of range. | #7 |

### 2026-12-02: syntax-aware breathing (#8)

| # | Topic | Decision | Evidence | Affects |
|---|---|---|---|---|
| D15 | Syntax inhales are **optional** | A clause-comma refill (D9, half the tank) and an unpunctuated inhale (a `syntax` pause of 0.29 s) are allowed, but the reader takes them only when needed. The clause-comma refill applies when less than 75% of the air is left. The unpunctuated inhale applies when less than 60% is left; otherwise it costs no time. An unpunctuated inhale goes before the verb group, after more than 1.5 s of unbroken speech, at a boundary that closes every constituent on its left. A left dependent shorter than 1 s stays with the verb. | Klimkov et al. 2017 (#63): unpunctuated breath breaks are predictable at 0.75–0.84 precision but only about 20–27% recall, so such a boundary allows a refill and never requires one. Dev #72: «Пришёл, увидел, победил» stays one breath; AIR001 on `human/literary` 14.3 → 8.0 per 1000 words; `defects/` AIR001 precision 91% → 100%, recall 100% → 90%. | #8, #73 |
| D16 | AIR002 fires only on a confident parse | The rule measures the speech time of whole projective `acl`/`appos`/`advcl`/`parataxis` subtrees between the subject group and a real verbal predicate. It fires above 3 s, with severity `warning`. A converb fallback covers spaCy's «Директор, выслушав…, согласился» misparse. If the parse is not confident, the rule stays silent: a miss is better than a false alarm. | Research #2: `ru_core_news_sm` gets nsubj→head right about 81% of the time out of domain. Dev #72: `defects/` precision 100%, recall 50%; the misses are parser errors. Stanza is tried as an opt-in in #75. | #8, #75 |

### 2026-12-03: level 2 (#10)

| # | Topic | Decision | Evidence | Affects |
|---|---|---|---|---|
| D17 | Level-2 backend | `--backend tts` uses Silero `v5_cis_base` (MIT) `dur_predictor` and `pitch_predictor` only. There is no decoder or vocoder, and no audio is produced. `rules` stays the default. The model is never downloaded silently; it only comes from `airlint models download`. `tts.time_scale: 0.86` maps the speaker's tempo onto the rules tempo, so D12 (tank 8 s) still holds. | Dev #78: before scaling, tts runs 13–20% slower than rules and AIR001 goes 225 → 291 on the corpus from tempo alone. After scaling, the per-paragraph ratio is 0.97–1.04. Speed is 183 sentences/s. | #10, #79 |
| D18 | PRO001 unit and thresholds (provisional) | The unit is the sentence: a contour of 4 equal stretches, compared over 3 sentences in a row. The rule fires when the mean correlation is ≥ 0.6, the range ratio is ≥ 0.6 and the length CV is < 0.15. It runs only under `--backend tts`. These values are provisional until research #80 and QA #79 report. | Dev #78: it fires on 6 of 9 `defects/rhy004-*`, 0 of 20 `none-*`, 0.7 per 1000 words on literary texts and 3.8 on AI texts. Per-vowel contours were too noisy (correlation 0.2–0.83 on one sample). | #10, #79, #80 |
