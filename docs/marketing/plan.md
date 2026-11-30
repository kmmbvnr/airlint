# airlint promotion plan

Issue: [#23](https://github.com/kmmbvnr/airlint/issues/23). Owner of this file: marketing role.
Every text here is a draft. Nothing has been posted, sent or signed up for. The owner posts.

Contents: [1. What we can say](#1-what-we-can-say-today) ·
[2. Audiences](#2-audiences) · [3. Channels](#3-channels) · [4. Contacts](#4-contacts) ·
[5. Launch sequence](#5-launch-sequence) · [6. Other PR ideas](#6-other-pr-ideas) ·
[7. Proposed prerequisite issues](#7-proposed-prerequisite-issues-for-devqa) · [Drafts](drafts/)

## 1. What we can say today

Checked against `main` at c3d6d98 on 2026-11-30. Re-check this list before each phase:
no draft may claim anything from the right-hand column until it moves left.

| Exists now | Not yet (MVP or later) |
|---|---|
| The idea and the model: an "air tank" that spends breath per phoneme and refills at pauses ([CONCEPT](../CONCEPT.md)) | Any rule that fires. `airlint check` reports nothing yet (README: "Status: scaffold") |
| A CLI, config file and rule registry with 10 reserved rule ids (AIR, RHY, ART, PRO) | AIR001 breath-overflow ([#6](https://github.com/kmmbvnr/airlint/issues/6)), RHY001–004 telegraph / metronome ([#7](https://github.com/kmmbvnr/airlint/issues/7)), AIR002 ([#8](https://github.com/kmmbvnr/airlint/issues/8)), ART001–003 ([#9](https://github.com/kmmbvnr/airlint/issues/9)) |
| A Russian reading pipeline: sentence split, number/acronym normalisation, stress and ё, phonemes, with offsets back into the source ([#5](https://github.com/kmmbvnr/airlint/issues/5)) | Level 2: TTS duration and pitch predictor, PRO001 ([#10](https://github.com/kmmbvnr/airlint/issues/10)) |
| Measured stack research: stress models 95–97% on a hard set, parsers compared on UD Russian, Silero `v5_cis_base` durations and pitch without a vocoder ([stack.md](../research/stack.md)) | Verified prior-work survey and numeric parameters ([#1](https://github.com/kmmbvnr/airlint/issues/1)); the citations in CONCEPT are still unverified |
| MIT license, Python 3.12, `uv sync` install from source | Public repo (it is **private** today), PyPI package, web playground, editor plugin, English |
| | An evaluation corpus of human vs AI Russian texts ([#3](https://github.com/kmmbvnr/airlint/issues/3)) and any numbers on how well the rules work ([#12](https://github.com/kmmbvnr/airlint/issues/12)) |

Safe claims now: "I am building…", "the idea is…", "here is how the model works", "here is
what I measured while choosing the stack". Unsafe now: "airlint finds…", "try it".

**Positioning (PM decision, 2026-11-30, from research [#1](https://github.com/kmmbvnr/airlint/issues/1)).**
There is no strong evidence that rhythm alone detects AI-written text. airlint is an **editing
tool that makes prose sound alive and readable aloud**: it finds the places where a reader runs
out of breath, stumbles, or hears a monotonous, machine-like rhythm. AI drafts are the main use
case and the origin story, but it works on any text and is **not a classifier**.
Never say, in any phase: "AI detector", "detects / catches AI text", "tells human from AI",
"% AI", "humanizer", "bypass detectors". Say instead: "where the rhythm goes flat",
"what to fix so it sounds alive", "for AI drafts and for your own text".

The owner's quote that every story starts from (approved for use in #23):

> «Отредактировал большое полотно нейротекста и наконец понял, почему он никогда не сможет быть
> живым. LLM не умеет читать вслух! А это мой любимый приём редактуры: представить, как
> произносишь предложение, и следить, где запинаешься, где не хватает воздуха».

## 2. Audiences

Russian first. The English audiences matter only after English support exists, except the
NLP/TTS people, who can read about the method in English at any time.

| # | Audience | Their pain | Message for them | Proof they'd want | Phase |
|---|---|---|---|---|---|
| A1 | **Editors and literary editors** (RU) | They read every sentence aloud in their head; it is slow and they can't hand the habit to authors | "A linter that does the read-aloud pass you already do and points to the exact place air runs out" | Before/after on a real paragraph; the finding matches where they would have marked it | MVP |
| A2 | **Copywriters and content marketers editing AI drafts** (RU) | They get LLM drafts that read flat, and clients say "it sounds dead" without saying why. They need to know *what to fix*, not who wrote it | "Even, 3–4 second phrases with the same fall at the end lull the reader. airlint points at the flat stretch so you can break it up" | A flat LLM paragraph with breath-group lengths drawn out, then the same paragraph after a human edit | MVP (story can start now) |
| A3 | **Infostyle / «Пиши, сокращай» readers** | They learned to cut, and some cut into telegraph: «Быстро. Точно. Без компромиссов.» | "Short is not the same as easy to read. Four full stops in a row reset the breath four times" | RHY001 on their own over-cut text; the contrast punchline that is *not* flagged | MVP |
| A4 | **Technical writers and docs teams** (RU) | Long sentences with participles before the verb; docs-as-code teams already run linters (Vale, markdownlint) | "A CLI with exit codes and JSON output that runs in CI next to your other linters" | It runs on Markdown, skips code blocks, gives line:column | MVP |
| A5 | **Russian NLP / speech people** (researchers, ODS, Dialogue crowd) | — they are the curious ones, not users. Interest: a new use for TTS predictors | "TTS duration and pitch predictors, cut before the vocoder, as feedback for writers. Here is what we measured" | The stack.md numbers, open spikes, the license traps we found | Now |
| A6 | **Python / open-source developers** (RU and EN) | Curious about odd linters; may contribute | "A linter for prose that models breathing; MIT; here is the architecture" | Clean repo, tests, CI, a 1-command install | MVP |
| A7 | **English writers and editors** | Same as A1–A2 | Same, once English exists | English demo | Later (EN) |
| A8 | **English NLP / TTS people** | Same as A5 | "Breath groups from TTS research turned into authoring feedback; Russian first" | The method write-up in English | After MVP (method post) |

Notes:
- A2 is the biggest and the most motivated. The risk: they want an "AI detector". airlint is
  not one (PM decision above), and we say so up front. Message: it shows *where* the rhythm is
  flat, a human fixes it. The same check works on a human writer's own flat paragraph.
- A5 is the best audience **now**, because it can be served by research findings alone.
- Audiences that are a poor fit: students wanting to "humanize" AI essays to pass detectors.
  Don't target them; the angle invites the wrong expectations.
