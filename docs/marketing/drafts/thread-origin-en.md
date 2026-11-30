# Origin thread (EN, 6 posts)

Status: draft. Phase: **MVP** (English readers need something they can run; until English
support exists, say "Russian first" and gloss the examples). Each post ≤ 280 characters.
Same facts as the RU thread.

---

**1/6**
I edited a long AI-written text and saw why it never sounds alive: an LLM can't read aloud.

My favourite editing trick is to say a sentence in my head and notice where I stumble or run out of air.

**2/6**
Read aloud, prose fails in three ways:
- you run out of air mid-phrase;
- your tongue trips on a consonant pile-up;
- the rhythm lulls you: phrases of one length, the same drop at every full stop.

I'm building a linter that finds all three.

**3/6**
The model is a tank of air. Every sound spends some; "s", "sh", "f" spend more than vowels. A comma rarely gives a breath; a full stop almost always does.

In read speech a breath group averages about 4 seconds (Wang et al., 2010). The tank holds 6.

**4/6**
The catch: punctuation lies. Nearly half of commas and other weak marks get no pause at all, and one pause in six falls where there is no mark (Campione & Véronis, 2002).

So the linter parses the syntax instead of counting commas.

**5/6**
The opposite failure is telegraph text. "I came, I saw, I conquered" is one breath. "I came. I saw. I conquered." is three.

This is not an AI detector. It shows where the rhythm goes flat, and a person fixes it. It works on any text.

**6/6**
Open source (MIT). Russian first; English later. Rules: [list what fires at launch].

[REPO]
