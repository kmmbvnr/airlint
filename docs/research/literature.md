# Literature for airlint (issue #1): DRAFT, in progress

Status values: **verified** (primary page opened, metadata matches), **exists but different**
(a real work, but the title, venue or content differs from CONCEPT.md), **not found**,
**secondary** (a number quoted from a citing paper; the original was not opened).
Everything below is paraphrased.

## References from CONCEPT.md

| Id | Reference as given in CONCEPT.md | Status | Correct citation and link |
|---|---|---|---|
| szekely2020 | Székely et al., ICASSP 2020, "Breathing and Speech Planning in Spontaneous Speech Synthesis" | verified | É. Székely, G. E. Henter, J. Beskow, J. Gustafson. ICASSP 2020, pp. 7649–7653, doi:10.1109/ICASSP40776.2020.9054107. [PDF](https://www.speech.kth.se/tts-demos/szekely2020breathing.pdf) |
| szekely2019 | Székely et al., Interspeech 2019 | verified | É. Székely, G. E. Henter, J. Beskow, J. Gustafson, "Spontaneous conversational speech synthesis from found data", Interspeech 2019, doi:10.21437/Interspeech.2019-2836. [PDF](https://www.speech.kth.se/tts-demos/is19/szekely2019spontaneous.pdf) |
| yang2023 | Yang et al., ICASSP 2023, "Duration-Aware Pause Insertion…" | verified | D. Yang, T. Koriyama, Y. Saito, T. Saeki, D. Xin, H. Saruwatari. ICASSP 2023, doi:10.1109/ICASSP49357.2023.10096402. [arXiv:2302.13652](https://arxiv.org/abs/2302.13652) |
| delmonte2015 | Delmonte & Tripodi 2015 | verified | R. Delmonte, R. Tripodi, "Semantics and Discourse Processing for Expressive TTS", EMNLP 2015 workshop LSDSem, pp. 32–43. [ACL W15-2704](https://aclanthology.org/W15-2704.pdf) |
| krivnova2010 | O. F. Krivnova (MSU), "Dialogue" conference | **exists but different venue** | О. Ф. Кривнова, «Дыхательные паузы в слитной речи: локализация и акустико-физиологические характеристики», *Речевые технологии* 3/2010, pp. 71–76 (XXII session of the Russian Acoustical Society). It is not a Dialogue paper. [PDF](https://narodnoe.org/downloads/states/16880) |
| fodor2002 | Fodor 2002, Implicit Prosody Hypothesis | verified | J. D. Fodor, "Psycholinguistics cannot escape prosody", Speech Prosody 2002. [PDF](https://mail.sprosig.org/sp2002/pdf/fodor.pdf). The companion paper "Prosodic disambiguation in silent reading" (NELS 32, 2002) was not opened. |
| hwang2011 | Hwang & Steinhauer 2011 | verified | H. Hwang, K. Steinhauer, "Phrase length matters: the interplay between implicit prosody and syntax in Korean 'garden path' sentences", *J. Cognitive Neuroscience* 23(11), 2011. [PDF](https://www.mcgill.ca/neurocoglab/files/neurocoglab/hwang_steinhauer_jocn-2011_phrase_length_matters.pdf) |
| franz2022 | Franz, Knoop, Kentner, Menninghaus 2022–2023, "Prosodic Phrasing and Syllable Prominence in Spoken Prose" | **exists but different** | The 2022 title is an OSF coding-manual preprint with more co-authors (not opened). The opened journal paper is Kentner, Franz, Knoop, Menninghaus 2023, *Journal of Phonetics* 97:101225 (pre-boundary lengthening in read prose). [PDF link](https://user.uni-frankfurt.de/~kentner/KentnerFranzKnoopMenninghaus2023.pdf) failed to download (TLS error), so this one is **not yet opened**. |
| redford2026 | Redford, Kallay & Mayr 2026 (JML), "Pausing to breathe…" | **not found** | No JML paper with this title was found. The closest is J. E. Kallay, U. Mayr, M. A. Redford, "Characterizing the coordination of speech production and breathing", ICPhS 2019. [PDF](https://assta.org/proceedings/ICPhS2019Microsite/pdf/full-paper_842.pdf) |
| naijo2021 | Naijo, Ito, Nose, Interspeech 2021, "Sentence Speakability" | **exists but different** | The real title is "Improvement of automatic English pronunciation assessment with small number of utterances using sentence speakability" (Interspeech 2021). It is about L2 pronunciation scoring, not prose. Only listings were checked ([dblp](https://dblp.uni-trier.de/rec/conf/interspeech/NaijoIN21.html)), so the full text is **not opened**. Low relevance. |
| prosodic | Prosodic v3 | verified | [quadrismegistus/prosodic](https://github.com/quadrismegistus/prosodic). Metrical parser for English and Finnish. **GPL-3.0**: reference only, do not integrate. |
| lucidlint | lucid-lint | verified | [bastien-gallay/lucid-lint](https://github.com/bastien-gallay/lucid-lint). Rust cognitive-load linter for EN/FR, MIT OR Apache-2.0. It has no breath or prosody model. |
| catpaw | CATPAW | verified (web page) | "Computer-Aided Thinking, Primarily about Writing". [Page](https://catpaw.us.reclaim.cloud/sentence_length_introduction) colour-codes sentences in 4 word-length bands (<9, 9–16, 17–24, ≥25). A visualizer with no audio model. |

## New sources with numbers

| Id | Citation | Status | What airlint uses |
|---|---|---|---|
| wang2010 | Y.-T. Wang, J. R. Green, I. S. B. Nip, R. D. Kent, J. F. Kent, "Breath group analysis for reading and spontaneous speech in healthy adults", *Folia Phoniatr. Logop.* 62(6):297–302, 2010, doi:10.1159/000316976. [PMC2945274](https://pmc.ncbi.nlm.nih.gov/articles/PMC2945274/) | verified | 16 North American English speakers, breath located with a pneumotach. **Passage reading**: breath-group duration mean 4.05 s, SD 1.5, range 0.93–9.36 s (273 groups); per-speaker means 3.50 ± 0.62 s. Inter-breath pause 0.64 ± 0.24 s, **minimum 0.25 s**. Inspiration 0.55 ± 0.12 s. Spontaneous speech has longer groups (4.88 s mean, max 14 s). → tank size, max group, minimum inhale pause. |
| szekely2020 | (above) | verified | Podcast speech (English): the 95th percentile of single breath-group duration is **7.9 s**. → upper bound for AIR001. |
| kallay2019 | (above) | verified | 6 English speakers reciting a passage. Breath intakes average 301–351 ms. Articulation rate 4.41 syllables/s before a breath and 3.67 before a non-breath pause. Breaths are more likely after longer and faster utterances. |
| yang2023 | (above) | verified | Pause bins for TTS: brief < 300 ms, medium 300–700 ms, long > 700 ms. A silence over 50 ms at a word transition without punctuation counts as a respiratory pause. |
| krivnova2010 | (above) | verified | 10 Russian speakers reading a 3–3.5 min text. **Share of boundaries with an inhale**: paragraph 100%, sentence inside a paragraph 94%, clause inside a sentence 65%, phrase inside a clause 34%. The clause is the basic breathing unit. No durations given. → refill probability per boundary type, and evidence for D9. |
| zhemerova2009 | С. Б. Жемерова, «Темпоральные характеристики интонации речи дикторов телевидения», *Речевые технологии* 1/2009, pp. 22–31. [PDF](https://narodnoe.org/downloads/states/18685) | verified | Russian TV news readers: tempo 7.0–7.8 syllables/s. Syntagms 8.5–10.6 syllables and 1.2–1.6 s. Inter-syntagm pause means 267–348 ms. Only 17–54% of syntagm boundaries carry a pause. The paper also quotes: **Krivnova 2007**, mean syllable 150–210 ms at medium tempo = 4.76–6.67 syllables/s (secondary), and **Bondarko et al.**, mean pause 496 ms in spontaneous and 514 ms in read Russian (secondary). |
| moroz2024 | Г. А. Мороз, «Скорость русской речи на основе билингвальных и диалектных устных корпусов», in *Состав науки* (Podlesskaya Festschrift), М.: Буки Веди, 2024, p. 366ff. [PDF](https://publications.hse.ru/pubs/share/direct/883060605.pdf) | verified | Dialect/bilingual spontaneous speech: about 4.1 syllables/s (3.6–4.7 across corpora). Quotes **Stepanova 2011**: 5.31 syllables/s, SD 1.93 (secondary). |
| balsaityte | Д. Балшайтите, В. Кодзис, «Количественная редукция гласных на месте графических „а“ и „о“ после твердых согласных в русской речи в Литве» (Vilnius University, c. 2015; venue to confirm). [PDF](https://epublications.vu.lt/object/elaba:59599031/59599031.pdf) | verified | Native Russian speakers (in Lithuania), after hard consonants. /a/: stressed 220 ms, 1st pretonic 100, 2nd pretonic 90, post-tonic 130. /o/: 115, 56, 41, 62. Quotes **Bondarko 1998**: stressed /a/ ≈ 200 ms, 1st pretonic ≈ 100, 2nd pretonic ≈ 50 (secondary). → stressed:1st pretonic ≈ 2:1. |

## Still to do

- Airflow by phoneme class. One textbook figure (vowels ~150 cm³/s, fricatives ~300 cm³/s, attributed to Ohala 1990) is **unverified**: the Oxford page did not load.
- Pause share of speaking time (duty cycle) in read speech: Grosjean & Collins 1979, Campione & Véronis 2002 (not yet opened).
- AI-text detection through rhythm and burstiness: so far only GPTZero vendor pages, no peer-reviewed source. Not opened yet.
- Russian pause durations by punctuation type: the Krivnova & Chardin 1999 paper on pausing in TTS is not yet found.
