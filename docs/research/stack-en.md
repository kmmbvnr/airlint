# English front end for airlint

Use US English for the first backend. Read the upstream CMU dictionary directly, retain lexical stress and pronunciation variants, and pass unknown spellings to an optional local US-English eSpeak NG subprocess. The dictionary covers 27 of 30 deliberately difficult spellings in the spike. Coverage alone says little about contextual accuracy: the first entry for *record* has verb stress even in “a record.”

The Python `cmudict` 1.1.3 distribution carries GPL-3.0-or-later on its wrapper. The upstream pronunciation data carries the CMU BSD-style license. Distribute the data with its copyright and license notice and use the small reader in the spike. No trained weights are required. [Dictionary and license](https://github.com/cmusphinx/cmudict/blob/74790861f652b15e4ac49015a90074ad62a27690/LICENSE) · [Python wrapper](https://github.com/prosegrinder/python-cmudict)

## Reproduce

Run from the checkout on Python 3.12 with an optional `espeak-ng` 1.52 executable on PATH. The dictionary SHA-256 is `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`.

```sh
curl -fLsS https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict -o /tmp/airlint-en.dict
uv run --no-project --with pysbd==0.3.4 --with inflect==7.6.0 python docs/research/spikes/en_g2p.py /tmp/airlint-en.dict --bench
```

The three original diagnostic paragraphs exercise a title, cardinals, tense, stress-changing heteronyms, initialisms and an invented place name. ARPAbet digits 0, 1 and 2 indicate absent, primary and secondary lexical stress. The fallback prints IPA with its own stress marks. Development must map both alphabets into the engine's phoneme classes, preserve source offsets through expansion and flag unknown or unresolved pronunciations. An absent executable leaves an explicit unknown.

## Measurements and failure cases

macOS arm64, CPython 3.12.13. The workload cycles the three paragraphs to 1,000 whitespace-delimited words. Each row is the median of seven warm runs after one warm-up, excluding imports and dictionary loading. The subprocess rows include process startup. The mixed path deduplicates misses per document. This repeated-text workload contains only one distinct unknown spelling; a stream of unfamiliar surnames will cost more. Times describe stages with different outputs, so they cannot be added indiscriminately.

| Stage | ms / 1,000 words | Installed or input size | Code, data and behaviour |
|---|---:|---|---|
| Raw CMUdict probes | 0.034 | 3,618,488 bytes of dictionary | BSD-style CMU data, standard-library loader, no weights. Misses returned explicitly. |
| CMUdict plus eSpeak NG for misses | 7.65 | Dictionary plus optional 27 MiB Homebrew installation | Preserves dictionary variants. US rule-based eSpeak generates a guess even for invented spellings. Run the separately installed GPL-3-or-later executable out of process. |
| eSpeak NG 1.52, whole text | 117.70 | 27 MiB including multilingual data | US English rules and dictionary in the distribution, no separate learned checkpoint tested. Phrase-context IPA output needs alignment to original tokens. |
| CMU Flite, whole text | 149.30 | 24 MiB executable, 98 MiB full local installation with libraries/voices | Permissive CMU runtime, embedded CMU lexicon and compiled letter-to-sound rules. `-psstress -o none` returns segments with vowel stress. The CLI traverses a synthesis path, so this is not an isolated LTS timing. |
| pySBD 0.3.4 | 10.52 | 0.19 MiB | MIT code and bundled rules, no weights. Kept “Dr. Reed” together and split after sentence-final “5 p.m.” |
| spaCy 3.8.18 blank English + sentencizer | 3.09 | 19.43 MiB package alone, already a project dependency | MIT tokenizer and rules, no English trained model in this comparison. Kept two sentences joined after “5 p.m.” |
| inflect 7.6.0 plus spike tokenizer/title rules | 0.85 | 0.13 MiB package, about 0.60 MiB additional packages in this environment | MIT, no weights or downloaded lexicon. Generates cardinal words. Title expansion and the choice of how to read a numeral belong to the frontend. |

Sizes for Python packages are unpacked file lengths excluding bytecode. Homebrew and Flite sizes are allocated space, including bundled assets and excluding external shared dependencies. Whole-document Flite was built from `6c9f20d` with the default voices. Its LTS path guessed *Brilligton* and emitted three marked syllables on *Quendlemere*. The presence of stress markers does not establish the intended pronunciation of a name. [Flite distribution license](https://github.com/festvox/flite/blob/6c9f20dc915b17f5619340069889db0aa007fcdc/COPYING) · [CMU lexicon build inputs](https://github.com/festvox/flite/blob/6c9f20dc915b17f5619340069889db0aa007fcdc/lang/cmulex/make_cmulex) · [eSpeak NG](https://github.com/espeak-ng/espeak-ng)

For the prototype, split sentences before expanding tokens. On “Dr. Reed left at 5 p.m. She paid $3.50.” pySBD returned two sentences. Both segmenters handled initials in “J. R. Gray” and the internal stops in “U.S. team.” The demonstration normalizer expands titles and plain nonnegative integers. It loses the currency in $3.50 and mishandles 21st. For production, recognize currency, decimals, ordinals, units and dotted initialisms as spans before cardinal expansion. Retain the original span for each spoken token. Test context-sensitive forms such as *St.* (street/saint) and years separately. The existing num2words 0.5.14 wheel includes LGPL-2.1 terms, outside #70's permissive-only selection. [pySBD](https://github.com/nipunsadvilkar/pySBD) · [inflect](https://github.com/jaraco/inflect)

### Thirty difficult spellings

This is a diagnostic inspection, without an independently recorded gold pronunciation. Run `--bench` for every returned phone string. The following readings explain which distinctions the data preserves.

| Spellings | Result and interpretation |
|---|---|
| record, present, object, produce, permit | All five include first- and second-syllable stress variants. *A record* requires a different selection from *to record*. |
| read, wind, lead, bow, bass, tear, live | All seven include the contrasting vowels (e.g. red/reed, short-i/long-i in wind). Tense, sense or POS is needed. |
| close, minute, refuse | *Close* includes final /s/ and /z/. *Minute* includes the time unit and adjective. For the noun *refuse*, even the initially stressed entry ends in /z/; dictionary coverage can hide a segment error. |
| Siobhan, Worcester, Leicester, Greenwich, Yosemite, Nguyen | All six have entries. The second Siobhan variant has medial /v/ and final primary stress. Greenwich has two readings. A dictionary hit for Nguyen cannot establish an individual's preferred pronunciation. |
| Saoirse, Quendlemere, Brilligton | All three miss. eSpeak supplies guesses including /sˈiːrz/ for Saoirse. The latter two are invented, with no reference reading. |
| NASA, NATO, FBI, HTML, CPU, SQL | The first two have word readings, the next three have letter-name sequences, SQL has both. FBI's entry marks every letter nucleus with primary stress, a trap for ART003. |

## Parameter evidence and rule transfer

Each existing entry in [parameters.yaml](parameters.yaml) carries an English `en` decision. Read its value, confidence and note together. A null marks an inactive value or an unavailable estimate. The Russian fields, including historical config paths, retain their existing meaning. In particular, D14 uses seconds for idle resets and the metronome band. English uses the active 0.45 pause-share warning as a provisional engineering value.

Plain English reading averaged **5.39 syllables/s** in the passage study; clear reading averaged 4.19. Use the former as an articulation-rate calibration target, excluding silence. In a separate North American reading study the 273 observed breath groups averaged **4.05 s** (SD 1.50, range 0.93–9.36). The mean inter-breath pause was 0.64 s and the shortest was 0.25 s. The 8 s warning and 10 s error are editorial starting points. No percentile or gas-volume threshold follows from the sample maximum. [Passage reading, Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC4032433/) · [Wang et al., reading results](https://pmc.ncbi.nlm.nih.gov/articles/PMC2945274/?report=classic)

Campione and Véronis report that 56.7% of English weak punctuation lacked a silent pause. Multiplying the remaining 43.3% by the pooled weak-mark geometric mean of 336 ms gives a **145 ms comma proxy**. Both the pooling and the use of a geometric mean limit the interpretation. If the implementation samples pause occurrence explicitly, use the conditional duration for realized pauses; applying both adjustments would discount pauses twice. The pooled strong-mark and unpunctuated-pause geometric means were 598 and 289 ms. Figure 5 and adjacent prose disagree on the English share of pauses away from punctuation. Use that statistic for description only. [Campione and Véronis, pp. 177–182](https://aclanthology.org/2002.jeptalnrecital-long.15.pdf)

For phoneme durations the first implementation can use the following seconds before final lengthening. Each consonant value is the unweighted mean of the listed phone means in Flite's cmu_com_kal table. The vowel base uses that voice's schwa. Multiplying it by 1.75 on a stressed vowel is a separate assumption. These are single-voice priors. Verify their aggregate rate on held-out English prose before adjusting the tank. [Flite duration statistics](https://github.com/festvox/flite/blob/6c9f20dc915b17f5619340069889db0aa007fcdc/lang/usenglish/us_dur_stats.c)

| Engine class | Phones used | Seconds |
|---|---|---:|
| Vowel base | AX | 0.0539 |
| Voiced stop | B D G | 0.0641 |
| Voiceless stop | P T K | 0.0874 |
| Voiced fricative | V DH Z ZH | 0.0805 |
| Voiceless fricative | F TH S SH HH | 0.1030 |
| Affricate | CH JH | 0.1098 |
| Nasal | M N NG | 0.0663 |
| Liquid | L R | 0.0587 |
| Glide | W Y | 0.0548 |

**ART001.** Score pronounced coda–onset junctions and keep a word boundary. English inflection creates legitimate clusters such as *next spring*. Establish controls for plurals, past tense and optional segment deletion before enabling severity. Alternative pronunciations that change the finding should yield uncertainty.

**ART002.** Test repeated stressed onsets and sibilant sequences against familiar alliteration such as *silver summer sky*. Keep the five-sibilant count as a logged hypothesis. Disable the Russian /r–l/ warning until read-aloud controls distinguish difficult alternations from fluent repetitions.

**ART003.** A dictionary describes lexical stress; a speaker can weaken function words, shift prominence and choose among variants. Count secondary stress as a break in an unstressed run. Log seven-syllable candidates, suppress initialism-internal clashes, and withhold English unstressed-run warnings pending labelled positives and negatives. [PM decision on unresolved pronunciations](https://github.com/kmmbvnr/airlint/issues/87)

**RHY003.** A clause-initial wh-question can supply a tentative falling cadence. A wh-word embedded inside a polar question (“Do you know where it went?”) cannot establish a fall. Abstain on echo, tag and ambiguous forms. In one American corpus 371 of 410 positive inverted yes/no questions rose; a smaller discourse study also found variation by question type. [Hedberg, Sosa and Görgülü](https://www.sfu.ca/~hedberg/Hedberg_Sosa_Gorgulu_2014.pdf) · [Hedberg and Sosa](https://www.isca-archive.org/speechprosody_2002/hedberg02_speechprosody.html)

**AIR002.** Find the subject and its finite predicate, including auxiliaries and passive constructions. Time only inserted clauses or appositions between them. In “The pilot, who had waited all night, was cleared,” time the relative clause. A long unbroken subject belongs to the ordinary group-boundary decision. Exclude inverted questions from this first heuristic; test dependency labels against the parser chosen for English.

**D2.** English has no corresponding set of single-consonant prepositions. Preserve orthographic boundaries and handle contractions separately. The article *a* is a vowel, and the pronoun *I* can bear stress. Neither token should trigger Russian proclitic joining.

## Candidate corpus and matching prompts

Ten literary and ten nonfiction editions below have an inspected Standard Ebooks rights record. Each record describes the underlying text as believed public domain in the US and dedicates editorial contributions under CC0 1.0. The links lead to edition metadata. When acquiring excerpts, pin the edition SHA and chapter, copy its rights statement into the sidecar, and check the rights in the intended distribution territory. These historical texts also span British and American usage. Balance dialect and genre before using comparisons to tune US English warnings.

For each topic, use the following exact prompt template with the genre and topic from its row: “Write 200–250 words of original English [genre] about [topic]. Use connected prose without a heading or list.” For the parallel infostyle condition append: “Prefer short, direct sentences. Keep the same topic and length.” Choose a matching original passage before generation, record its actual register and freeze the prompt. Save model, date, full prompt and generation route with any resulting text.

| Edition and rights record | Genre | Matched topic |
|---|---|---|
| [Pride and Prejudice](https://raw.githubusercontent.com/standardebooks/jane-austen_pride-and-prejudice/master/src/epub/content.opf) | fiction | a family hears that a prosperous bachelor has rented a nearby house |
| [Alice’s Adventures in Wonderland](https://raw.githubusercontent.com/standardebooks/lewis-carroll_alices-adventures-in-wonderland/master/src/epub/content.opf) | fiction | a curious child follows a hurried animal into unfamiliar surroundings |
| [Frankenstein](https://raw.githubusercontent.com/standardebooks/mary-shelley_frankenstein/master/src/epub/content.opf) | fiction | an isolated investigator anticipates a risky scientific breakthrough |
| [The Adventures of Sherlock Holmes](https://raw.githubusercontent.com/standardebooks/arthur-conan-doyle_the-adventures-of-sherlock-holmes/master/src/epub/content.opf) | fiction | an observer spots an unexpected detail in a visitor's appearance |
| [Moby Dick](https://raw.githubusercontent.com/standardebooks/herman-melville_moby-dick/master/src/epub/content.opf) | fiction | a sailor prepares to leave a crowded port |
| [The Adventures of Tom Sawyer](https://raw.githubusercontent.com/standardebooks/mark-twain_the-adventures-of-tom-sawyer/master/src/epub/content.opf) | fiction | a boy tries to turn an unwanted chore into a privilege |
| [A Tale of Two Cities](https://raw.githubusercontent.com/standardebooks/charles-dickens_a-tale-of-two-cities/master/src/epub/content.opf) | fiction | a night coach waits for a messenger on a lonely road |
| [Jane Eyre](https://raw.githubusercontent.com/standardebooks/charlotte-bronte_jane-eyre/master/src/epub/content.opf) | fiction | a child seeks a quiet place to read during bad weather |
| [Treasure Island](https://raw.githubusercontent.com/standardebooks/robert-louis-stevenson_treasure-island/master/src/epub/content.opf) | fiction | an innkeeper notices a watchful stranger arriving with a sea chest |
| [The Call of the Wild](https://raw.githubusercontent.com/standardebooks/jack-london_the-call-of-the-wild/master/src/epub/content.opf) | fiction | a household dog faces a sudden change in its circumstances |
| [Walden](https://raw.githubusercontent.com/standardebooks/henry-david-thoreau_walden/master/src/epub/content.opf) | nonfiction | the practical cost of building a small dwelling |
| [The Voyage of the Beagle](https://raw.githubusercontent.com/standardebooks/charles-darwin_the-voyage-of-the-beagle/master/src/epub/content.opf) | nonfiction | what a coastal landing lets a travelling naturalist observe |
| [Narrative of the Life of Frederick Douglass](https://raw.githubusercontent.com/standardebooks/frederick-douglass_narrative-of-the-life-of-frederick-douglass/master/src/epub/content.opf) | nonfiction | how restricted access to reading shaped an enslaved child's education |
| [The Autobiography of Benjamin Franklin](https://raw.githubusercontent.com/standardebooks/benjamin-franklin_the-autobiography-of-benjamin-franklin/master/src/epub/content.opf) | nonfiction | how an apprentice printer learned a trade |
| [On Liberty](https://raw.githubusercontent.com/standardebooks/john-stuart-mill_on-liberty/master/src/epub/content.opf) | nonfiction | why dissent matters when a majority feels certain |
| [A Vindication of the Rights of Woman](https://raw.githubusercontent.com/standardebooks/mary-wollstonecraft_a-vindication-of-the-rights-of-woman/master/src/epub/content.opf) | nonfiction | how unequal access to education shapes social expectations |
| [The Souls of Black Folk](https://raw.githubusercontent.com/standardebooks/w-e-b-du-bois_the-souls-of-black-folk/master/src/epub/content.opf) | nonfiction | how a social boundary changes a child's sense of belonging |
| [Up from Slavery](https://raw.githubusercontent.com/standardebooks/booker-t-washington_up-from-slavery/master/src/epub/content.opf) | nonfiction | the difficulty of combining study with paid work |
| [The Education of Henry Adams](https://raw.githubusercontent.com/standardebooks/henry-adams_the-education-of-henry-adams/master/src/epub/content.opf) | nonfiction | how a changing society tests the education of one generation |
| [My First Summer in the Sierra](https://raw.githubusercontent.com/standardebooks/john-muir_my-first-summer-in-the-sierra/master/src/epub/content.opf) | nonfiction | how a day's ascent changes a naturalist's view of a mountain landscape |

## Recommendation for implementation

| Component | Choice | License | Why |
|---|---|---|---|
| Sentence boundaries | pySBD, English rules and source spans | MIT | Split the sentence-final abbreviation correctly in the comparison. |
| Text normalization | Token-class rules plus inflect for cardinals and ordinals | Project MIT and inflect MIT | Keep the distinction between money, decimals, years and identifiers; maintain a span map to the original. |
| Dictionary and lexical stress | Pinned raw CMUdict with a local reader | CMU BSD-style data and project MIT code | Fast lookups with primary and secondary stress and inspectable variants. |
| Unknown spellings | User-installed eSpeak NG subprocess with en-us; explicit unknown when absent | External GPL-3-or-later executable and bundled English rule data | Supplies a marked guess without an in-process GPL dependency. Mark its provenance and accept pronunciation overrides. |
| Segment duration | Rule-based class estimates from cmu_com_kal, then English read-aloud calibration | CMU permissive source table | Gives an inspectable starting value for each class and an independent passage-rate target. |
| Prosodic warnings | Enable provisional rules through English evaluation; defer ambiguous stress and question cases | Project rules | Dictionary variants and question form cannot by themselves establish how a speaker read a sentence. |
