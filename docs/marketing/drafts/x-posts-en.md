# X / Twitter posts (EN)

Status: draft. Phase: post 3 can go **now** (it is about the method, for NLP/TTS people).
Posts 1–2 wait for the **MVP**, so that a reader who clicks finds rules that fire.
English support does not exist yet: every post says "Russian first".
`[REPO]` = repo link, once the repo is public.

---

## 1. Origin

I edited a long AI-written text and saw why it never sounds alive: an LLM can't read aloud.

My favourite editing trick: say the sentence in your head and notice where you stumble or run out of air.

I'm building a linter that does it. Russian first. [REPO]

---

## 2. Comma vs full stop

"I came, I saw, I conquered" is one breath.
"I came. I saw. I conquered." is three: the voice drops and you inhale each time.

airlint models that difference: air spent per sound, refills at pauses. It flags where a reader runs out, stumbles, or drones. Russian first.

---

## 3. TTS without the voice

To find monotone prose, I take a TTS model (Silero v5_cis_base, MIT), keep its duration and pitch predictors, and drop the vocoder.

440 sentences/s on one CPU core. Reading aloud with no sound.

Notes and numbers: [REPO]/docs/research/stack.md
