# Show HN (EN)

Status: draft. Phase: **MVP, not before**. HN's [Show HN rules](https://news.ycombinator.com/showhn.html)
require that people can try the project now, without signup. Post only when:
the repo is public, `pip install airlint` (or `uvx airlint`) works, at least AIR001 and the
RHY rules fire, and the README has a before/after example. A web playground makes it much
easier for non-Russian readers.

Fill `[...]` with real output before posting. Do not ask anyone to upvote.

---

## Title options (≤ 80 characters)

1. `Show HN: airlint – a prose linter that models breathing (Russian first)`
2. `Show HN: A linter that reads your text aloud and finds where you run out of air`
3. `Show HN: airlint – find where prose runs out of breath or drones`

Recommendation: 1. It says what it is and sets the language expectation up front.

## First comment (by the author)

I edit a lot of text, and my favourite trick is to say each sentence in my head and notice
where I stumble or run out of air. After editing a long AI-written draft, I realised that
this is exactly what a language model can't do. So I tried to make a program do it.

airlint turns a text into phonemes with stress, then runs a simple "air tank" over them.
Each sound spends some air (voiceless consonants more than vowels), and pauses refill it.
A full stop almost always gives a breath; a comma rarely does. Punctuation is a poor guide
to pauses, so it uses a dependency parse to decide where a reader can inhale.

It flags three things:
- a phrase longer than one comfortable breath (the default tank is 6 s; read-speech breath
  groups average about 4 s);
- consonant pile-ups at word junctions;
- flat rhythm: runs of breath groups of near-equal length, or runs of sentences shorter than 1.5 s.

It is not an AI detector and doesn't guess who wrote the text. It points at the flat or
breathless spot, and you fix it.

Russian only for now: stress, phonemes and the parser are language-specific. English is next.
The optional level 2 takes the duration and pitch predictors from an MIT-licensed TTS model
(Silero v5_cis_base) and skips the vocoder.

Example: [one short Russian paragraph, its English gloss, and the airlint output]

What it doesn't do yet: [fill at launch]. The thresholds come from the phonetics literature.
We are still tuning them on a corpus, so expect false positives.

I'd like to hear from editors and from people who work on prosody or TTS.

Code (MIT): [REPO]
