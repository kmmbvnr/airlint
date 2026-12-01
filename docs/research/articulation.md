# Articulation rules: research notes (#51)

Answers to QA's questions on #51 (data from #46): ART003 `max_unstressed_run`, ART002 sibilants,
and the uncaught «Карл у Клары» twister. Script:
[`spikes/alternation_features.py`](spikes/alternation_features.py). Output:
[`spikes/output/alternation_features.txt`](spikes/output/alternation_features.txt).

## Sources opened

- **Goldstein, Pouplier, Chen, Saltzman & Byrd (2007).** "Dynamic action units slip in speech
  production errors". *Cognition* 103(3):386–412, doi:10.1016/j.cognition.2006.05.010.
  [PDF](https://sail.usc.edu/%7Edbyrd/goldsteinetal_COGNIT1551.pdf).
  - Articulatory recordings of repeated phrases like *cop top*.
  - The alternating onsets share a repeated element (the coda), so one articulator cycles twice
    as often as the other (2:1 coordination).
  - 2:1 modes are less stable than 1:1. Under pressure, such as a faster rate, the system slides
    toward 1:1. Gestures then intrude partially into the wrong consonant: errors that are
    neither a clean /t/ nor a clean /k/.
  - Lesson for airlint: **difficulty comes from alternating similar gestures around a repeated
    anchor**, not from how many hard sounds a phrase contains.
- **Vidović Zorić & Liker (2020).** "Speech errors and articulatory gestures: an
  electropalatographic investigation". *Suvremena lingvistika* 46(90):205–222,
  doi:10.22210/suvlin.2020.090.02. [Record](https://hrcak.srce.hr/clanak/362820). Abstract
  only: electropalatography of /r/ and /l/ errors in a Croatian tongue twister. It supports the
  claim that r/l alternation produces errors below the level of the whole sound, which
  transcription misses. *Full text not opened.*
- **Not opened, so not relied on:** Wilshire (1999, *Language and Speech* 42:57–82) on the
  tongue-twister paradigm and phoneme similarity. A search summary says similar phonemes were
  about 4× more likely to be swapped, but I have not verified that.

## 1. Liquid alternation («Карл у Клары»): worth an ART002 extension

The difficulty is р/л switching inside obstruent + liquid clusters that repeat one anchor
consonant (к in кар-кл-кр-кор-кл-кар-кр-кл). That is the anchored-alternation pattern from
Goldstein et al.

Prototype feature `anchored_liquid_switches`, computed on orthography:
- Use a window of 6 syllables.
- Keep the syllables that contain a liquid. Require ≥ 3 liquid syllables that share one
  obstruent (the anchor).
- Count the р↔л switches between consecutive liquid syllables. The score is the maximum over
  windows.

| Text | anchored_liquid_switches | plain liquid_switches |
|---|---|---|
| «Карл у Клары украл кораллы…» | **3** | 3 |
| «Корабли лавировали…» | 0 | 2 |
| other 8 folk twisters (sibilant, stop and vowel twisters) | 0 | 0 |
| corpus `human/literary`, 405 sentences: share ≥ 3 | **0.0%** | 3.2% |
| corpus `human/literary`, 405 sentences: share ≥ 2 | 0.2% | 23.7% |

The anchor condition removes all literary false positives at threshold 3, while plain р/л
switching would flag 3% of classic prose.

**Recommendation:** add it to ART002 as a sub-check, "liquid alternation", with
`liquid_alternation_min_switches: 3`, `liquid_alternation_window: 6` and severity `info`.
Compute it on G2P output (R/R0 vs L/L0) instead of letters.

**Caveats:** the positive set has one twister of this type, and the prototype works on
orthography. QA should validate it on more liquid twisters and on user texts before it ships.

## 2. ART002 sibilants: no better simple feature found

I tested the hypothesis QA suggested: count switches between dental (с з ц) and post-alveolar
(ш ж щ ч) place across consecutive sibilant syllable onsets. **Refuted:**
- «Шла Саша по шоссе…» = 2, and Chekhov's «Слышен собачий визг» = 2, «…слезящихся глазах…» = 2.
- 9.9% of literary sentences score ≥ 2.

The feature does not separate the twister from the false positives. That matches QA's
observation that raw place changes do not separate them either.

The anchor idea does not transfer directly. In «Шла Саша по шоссе» the repeated material is
the vowel frame (а-а / о-е), not a consonant. A feature that would capture this (sibilant
alternation inside a repeated syllable frame) needs reduplication detection, which is more than
a threshold tweak.

**Recommendation:** keep QA's proposal: `min_sibilants: 5` with `info` severity. Revisit with a
syllable-frame repetition feature if users report misses.

## 3. ART003 `max_unstressed_run`: 7 (data-driven)

No source opened gives a perceptual limit for unstressed runs in Russian. QA's data is the
only evidence:
- At run 6, the 14 findings are all ordinary long words, read fluently.
- At run 7, 3 findings remain. All twisters and golden cases are still caught.
- At run 8, a golden case is lost.

**Recommendation: 7**, confidence `derived` (QA #46), not `source`.
