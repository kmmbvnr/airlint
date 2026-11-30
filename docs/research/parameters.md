# airlint parameters (#1)

Generated from [`parameters.yaml`](parameters.yaml) (the YAML wins if they differ). Source ids point to
[`literature.md`](literature.md). `confidence`: **source** = a verified source states it; **derived** = computed
from sourced values (see note); **assumption** = no source yet.

| parameter | value | unit | source | confidence | config path |
|---|---|---|---|---|---|
| `speaking_rate_read_syl_per_s` | 5.5 (range 4.8–6.7) | syllables/s | zhemerova2009 citing Krivnova 2007 (150-210 ms per syllable, secondary); moroz2024 citing Stepanova 2011 (5.31) — articulation rate of read Russian prose, pauses excluded | source |  |
| `tank_seconds` | 6.0 | s | wang2010, D11 — air = 1.0 lasts this long in neutral speech | derived | `engine.tank_seconds` |
| `max_breath_seconds` | 6.0 | s | wang2010 (reading max 9.36 s), szekely2020 (95th pct 7.9 s, podcast) — warning at 6 s; an error level around 8 s fits the 95th percentile | derived | `rules.AIR001.params.max_breath_seconds` |
| `pause_comma_s` | 0.175 (range 0.15–0.34) | s | campione2002b (weak punctuation 336 ms when a pause occurs; 46% of weak marks have no pause), campione2002a (brief-pause peak ~150 ms) — expected value 0.54 x 336 ms = 181 ms, which matches the CONCEPT value. Better model: pause in 54% of commas (outside tight-comma contexts), 336 ms when present | derived | `engine.pauses.comma.duration` |
| `refill_comma` | 0.0 | share of tank | CONCEPT | assumption | `engine.pauses.comma.refill` |
| `pause_semicolon_s` | 0.35 (range 0.3–0.4) | s | campione2002b (colon and semicolon are counted with "weak" punctuation, 336 ms geometric mean) | derived | `engine.pauses.semicolon.duration` |
| `pause_colon_s` | 0.35 (range 0.3–0.4) | s | campione2002b (colon and semicolon are counted with "weak" punctuation, 336 ms geometric mean) | derived | `engine.pauses.colon.duration` |
| `pause_dash_s` | 0.35 (range 0.3–0.4) | s | campione2002b (colon and semicolon are counted with "weak" punctuation, 336 ms geometric mean) ; dash not measured there | derived | `engine.pauses.dash.duration` |
| `refill_partial` | 0.5 | share of tank | CONCEPT ("partial refill"; 0.5 from defaults.yaml) | assumption | `engine.pauses.{semicolon,colon,dash}.refill` |
| `pause_full_stop_s` | 0.6 (range 0.5–0.6) | s | campione2002b (strong punctuation 598 ms, read speech, 5 languages); zhemerova2009 citing Bondarko (514 ms mean pause in read Russian, secondary) | source | `engine.pauses.full_stop.duration` |
| `pause_paragraph_s` | 0.8 | s | defaults.yaml placeholder | assumption | `engine.pauses.paragraph.duration` |
| `inhale_min_pause_s` | 0.25 | s | wang2010 (minimum inter-breath pause 0.25 s in reading); kallay2019 (intakes 0.30-0.35 s) | source |  |
| `pause_share_natural` | 0.15–0.25 | share of total time | wang2010, werner2022, campione2002b — per breath cycle: breath group 4.05 s + inter-breath pause 0.64 s; plus 0.5 non-breath pause (werner2022 2:1 ratio) x ~0.34 s; pause share = (0.64 + 0.17) / (4.69 + 0.17) = 17%, inside the CONCEPT band | derived |  |
| `pause_share_max` | 0.35 (range 0.35–0.5) | share of total time | CONCEPT | assumption | `rules.RHY002.params.max_duty_cycle` |
| `idle_reset_air` | 0.75 (range 0.75–0.8) | share of tank left at a full stop | CONCEPT | assumption | `rules.RHY001.params.idle_reset_air` |
| `telegraph_run` | 4 | consecutive breath groups | D6 | assumption | `rules.RHY001.params.min_run` |
| `max_falls_per_10s` | 4 (range 4–5) | terminal falls per 10 s of speech | CONCEPT | assumption | `rules.RHY003.params.max_falls_per_10s` |
| `metronome_band` | 0.6–0.8 | share of tank per breath group | D10 | assumption |  |
| `metronome_window` | 5 (range 4–5) | breath groups | CONCEPT | assumption | `rules.RHY004.params.window` |
| `stressed_to_unstressed_vowel_ratio` | 1.75 (range 1.5–2.0) | ratio | CONCEPT — to be split into 1st pre-stressed and other unstressed positions | assumption |  |
| `max_unstressed_run` | 6 | syllables | D4 | assumption | `rules.ART003.params.max_unstressed_run` |
| `stress_clash_chain` | 3 | adjacent stressed syllables | D4 | assumption |  |
| `airflow_voiceless_vs_voiced_consonant` | 2.7 | ratio of expelled air volume per consonant | vanhattum (28.9 ml vs 10.8 ml, 30 speakers) | source |  |
| `airflow_voiceless_fricative_vs_vowel` | 2.0 | ratio of airflow rate | none opened (an unverified textbook figure gives fricatives ~300 vs vowels ~150 cm3/s) — use as the air-cost multiplier for voiceless fricatives/affricates; vowels = 1.0 | assumption |  |
| `inhale_probability_by_boundary` | paragraph 1.0, sentence 0.94, clause 0.65, within_clause 0.34 | share of boundaries with an inhale | krivnova2010 (10 Russian readers) — candidate basis for refill amounts per boundary type | source |  |
| `pretonic1_to_stressed_vowel_ratio` | 0.47 (range 0.45–0.5) | ratio of durations | balsaityte (native /a/ 100/220 ms, /o/ 56/115 ms); Bondarko 1998 via balsaityte (100/200, secondary) | source |  |
| `pretonic2_to_stressed_vowel_ratio` | 0.36 (range 0.25–0.41) | ratio of durations | balsaityte (/a/ 90/220, /o/ 41/115); Bondarko 1998 (50/200, secondary) | source |  |
| `pause_no_punctuation_s` | 0.29 | s | campione2002b (289 ms geometric mean) — duration for predicted syntactic pauses without punctuation (#8 inhale allowance) | source |  |
| `pause_share_outside_punctuation` | 0.157 (range 0.075–0.337) | share of all pauses | campione2002b | source |  |
| `comma_pause_realisation_rate` | 0.54 | share of commas read with a pause | campione2002b (46% of weak punctuation without pause, nearly all commas) | source |  |

Totals: {'source': 10, 'derived': 7, 'assumption': 13}.

## CONCEPT thresholds: status

| CONCEPT value | Status | Evidence |
|---|---|---|
| Breath group 5–6 s (tank) | supported, set to 6 s (D11) | read speech averages 4.05 s, SD 1.5 (wang2010); 95th percentile 7.9 s (szekely2020). English data |
| Comma 150–200 ms, no inhale | supported as an expected value | 54% of commas paused, ~336 ms when paused (campione2002b) |
| Semicolon/dash/colon 300–400 ms | partly supported | counted with weak punctuation, 336 ms (campione2002b); dash not measured |
| Full stop ≥ 550 ms | supported (598 ms) | campione2002b; Russian read speech 514 ms mean pause (Bondarko via zhemerova2009, secondary) |
| Inhale at full stop / paragraph only | refined | Russian readers inhale at 100% of paragraphs, 94% of sentences, 65% of clauses, 34% inside clauses (krivnova2010) |
| Idle reset at > 75–80% tank | assumption | no source |
| Pause share 15–25% natural | derived ≈ 17% | wang2010 + werner2022 + campione2002b |
| Pause share 35–50% chopped | assumption | no source |
| 4–5 terminal falls / 10 s | assumption | no source |
| Stressed vowel 1.5–2× reduced | supported, about 2.1× vs 1st pretonic and about 2.8× vs 2nd | balsaityte; Bondarko 1998 (secondary) |
| Voiceless fricatives leak more air | supported for voiceless vs voiced consonants (2.7×) | vanhattum. The vowel baseline is unsourced |
