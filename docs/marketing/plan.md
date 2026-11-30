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

## 3. Channels

Checked on **2026-11-30**. "Active" means a post within the last 30 days (Telegram channels:
last post date in the public `t.me/s/<name>` preview; chats show only member and online counts).
Sizes are what the page showed that day. Reddit blocks automated reads, so Reddit rules come
from mirrors and third-party guides: **re-read the sidebar before posting**.

Timing columns: **Now** = build-in-public / research phase (before any rule fires).
**MVP** = RU launch, after the prerequisites in section 7. **EN** = after English support.

### 3.1 Russian

| Channel | Link | Size / activity (2026-11-30) | Self-promo rules | Best format | When |
|---|---|---|---|---|---|
| **Habr**: hubs «Natural Language Processing», «Python», «Подготовка технической документации» | [NLP hub](https://habr.com/ru/hubs/natural_language_processing/articles/), [tech writing hub](https://habr.com/ru/hubs/technical_writing/articles/) | NLP hub: 128K+ reach / 30 days, new articles daily. Tech-writing hub: 32K+ reach | [Rules](https://habr.com/ru/docs/help/rules/): promotion only in company blogs or **once** in «Я пиарюсь» (that hub is not indexed, not in "Best"). A technical article whose aim is to share knowledge, with a relevant GitHub link, is fine in normal hubs | A long technical article: the model, the measurements, the failures. No "try our product" | **Now**: research article (stack, licenses, Silero without vocoder). **MVP**: "how it works + demo" article |
| **vc.ru** | [rules](https://vc.ru/rules) (dated 2019-10-18) | Large business audience | Links to own non-commercial projects allowed "while in the community's interest"; commercial promo banned; ad-only blogs get restricted | A story post: "why AI drafts read flat and what an editor does about it", with before/after | MVP |
| **Telegram, editing / copywriting channels** (via the owner's outreach, not ads) | [Главред](https://t.me/glvrdru) 69K, [Молянов](https://t.me/molyanov_blog) 31.5K, [Это работа для редактора](https://t.me/glvrd_job) 23K, [Миша, давай по новой](https://t.me/misha_davai_po_novoi) 19.2K (AI for authors), [Что почитать редактору](https://t.me/redaktoru) 14.9K (daily digest), [Плавучая редакция](https://t.me/editboat) 12.5K, [Сарычева](https://t.me/svarila_kompotique) 11.2K, [Марфицин](https://t.me/writingtools) 8.3K, [Канал Иры Моториной](https://t.me/redachredach) 8.2K, [Света редачит](https://t.me/duchaks) 5K | All posted within 30 days | Channels, not chats: the author decides. Many sell ads; we don't buy | A short personal note to the author with one before/after example (drafts/outreach-editor-ru.md) | MVP. «Что почитать редактору» can pick up the Habr article **now** |
| **Telegram, tech-writing chats** | [Технические писатели](https://t.me/technicalwriters) 5 232 members, [DocOps-сообщество](https://t.me/docsascode) 1 232 members | 1 741 / 470 online | Chat rules are pinned inside (read after joining). Norm: a question beats an announcement | Ask for feedback: "would you run this in CI next to Vale?" | MVP |
| **Telegram, NLP / speech** | [Natural Language Processing chat](https://t.me/natural_language_processing) 6 542, [Распознавание и синтез речи chat](https://t.me/speech_recognition_ru) 4 064, [Speech Technology](https://t.me/speechtech) 1.75K, [Silero News](https://t.me/silero_news) 1.44K, [Душный NLP](https://t.me/stuffyNLP) 6.7K (Yandex), [gonzo-обзоры ML статей](https://t.me/gonzo_ML) 24.8K, [Data Science by ODS.ai](https://t.me/opendatascience) 37.8K | Channels posted within 30 days; chats active (1–2.7K online) | Chats: share as a question or finding. Channels: author's choice | "We use Silero `v5_cis_base` durations and pitch without the vocoder to give writers feedback" + numbers | **Now** (speech chat, research findings). MVP for the rest |
| **Telegram, Python chats** | [ru_python](https://t.me/ru_python) 17 614 | 3.5K online | Usually no ads; show code, ask questions | "Show your project" only if the chat allows it | MVP, low priority |
| **Telegram, own channel** (owner's) | — | — | Ours | Build-in-public notes: one finding per post | **Now**, if the owner wants a channel. Otherwise post to his existing accounts |
| **Podcasts: Радио-Т** | [radio-t.com](https://radio-t.com/) | Episode 1040 on 2026-11-28 (weekly) | Listeners suggest topics on the episode's prep page ("Предложить тему", collection opens Wednesday) | One link to the Habr article | After the Habr article (Now/MVP) |
| **Podcasts: Podlodka** | [chat](https://t.me/podlodka) 3 965 members | Active chat | Guests are invited | Pitch only after MVP, with a demo | Later |
| **Dzen** | dzen.ru | Not checked in depth | — | Cross-post of the vc.ru story | Skip for now: low fit for a CLI tool; revisit after a web playground exists |
| **Pikabu** | [Лига писателей](https://pikabu.ru/community/) (≈3.7K subscribers per a snapshot, date unknown) | No copywriting/editing community found | Community rules vary | Humorous before/after | **Skip**: weak fit, moderation risk |

### 3.2 English (mostly after English support; NLP/speech posts can come earlier)

| Channel | Link | Size / activity | Self-promo rules | Best format | When |
|---|---|---|---|---|---|
| **Hacker News, Show HN** | [Show HN rules](https://news.ycombinator.com/showhn.html) | — | Must be something people **can try now**, without signup. Not for landing pages, blog posts, or "can't try yet". Don't ask for upvotes | Title `Show HN: airlint – …`, a first comment from the author: why, how, limits | **MVP + public repo + one-command install**. Russian-only is OK if the demo shows Russian with an English gloss; better after a web playground |
| **Hacker News, regular post** | news.ycombinator.com | — | Articles are normal submissions | The method write-up in English | After the EN method post |
| **Reddit r/LanguageTechnology** | reddit.com/r/LanguageTechnology | ≈67K (directory, unverified) | Practical NLP; recent rule against ChatGPT-generated speculation (via mirror) | Method + numbers, link to code | MVP (method post in English) |
| **Reddit r/MachineLearning** | reddit.com/r/MachineLearning | Very large | `[P]` project posts are common; there is a recurring self-promotion thread | `[P]` with the TTS-predictor angle, or the self-promo thread | EN method post |
| **Reddit r/Python** | reddit.com/r/Python | Very large | "Showcase" flair; must link to source and describe the project (mod posts, 2024) | Showcase: what it does, target audience, comparison (Vale, proselint) | MVP (PyPI release required) |
| **Reddit r/writing** | reddit.com/r/writing | Very large | **No self-promotion** outside the weekly self-promotion thread; product posts are removed (wiki via mirror) | Weekly thread only | EN |
| **Reddit r/editors** | reddit.com/r/editors | ≈110K | **Wrong audience**: it is for video / post-production editors | — | **Skip** |
| **Reddit r/opensource** | reddit.com/r/opensource | — | Since 2026-10-24 bans projects that are "made with AI, use AI or are for AI", needs ≥ 1 year age and several contributors ([Help Net Security](https://helpnetsecurity.com/2026/10/26/reddit-r-opensource-ai-ban)) | — | **Skip**. airlint is built with AI agents and uses neural models |
| **Lobsters** | [about](https://lobste.rs/about) | — | Invite-only; self-promo < 25% of activity; new users can't post self-promo for 70 days, can't use `show` | — | Only if the owner already has an account with history |
| **Product Hunt** | producthunt.com | — | Don't ask for votes; repeat launches within 6 months may be reviewed (secondary sources) | Needs a web playground and visuals | **Later** (EN + playground). Low value for a CLI |
| **dev.to** | dev.to | — | Posts need real content; single-project promo → `#showdev` (2020 tag guideline) | Cross-post of the EN method article with `#showdev #python #nlp` | EN |
| **X / Bluesky / Mastodon / LinkedIn** | owner's own accounts | — | Own feed | Short posts and the origin thread (drafts/) | RU posts now on owner's accounts; EN after MVP |
| **Mastodon: fosstodon.org** | fosstodon.org | Page did not render for the checker | FOSS-focused instance | Hashtags `#nlp #python #writing` | EN |
| **Newsletter: PyCoder's Weekly** | [submit](https://pycoders.com/submit) | Weekly | Submit form for projects and articles; no guarantee | One link to the repo or article | MVP (after PyPI) |
| **Newsletter: Write the Docs** | [newsletter](https://www.writethedocs.org/newsletter/) | Monthly (2026 issues seen) | Built from their Slack discussions | Start a thread in their Slack (testing-docs / linting channels) | EN |
| **Newsletter: NLP News (S. Ruder)** | [newsletter.ruder.io](https://newsletter.ruder.io/) | Latest archived posts 2024; feed built 2026-06 | Curated by the author | — | **Skip**: no visible 2025–2026 issues |

### 3.3 GitHub and package indexes

| Place | Link | Status (2026-11-30) | How to get in | When |
|---|---|---|---|---|
| **Repo topics** | github.com/topics | `prose-linter` 57 repos, `writing-tool` 823, `russian-nlp` 73, `linter` 6 823, `readability` 963, `text-to-speech` 14 393 | Set on the repo: `prose-linter`, `linter`, `writing-tool`, `readability`, `russian`, `russian-nlp`, `prosody`, `text-to-speech`, `nlp`, `python`, `cli` | When the repo goes public |
| **keon/awesome-nlp** | [repo](https://github.com/keon/awesome-nlp) | ★19.2K, pushed 2026-11-20 | PR to "NLP per Language" (it has no Russian subsection yet) or "Speech and Text" | MVP |
| **vinta/awesome-python** | [repo](https://github.com/vinta/awesome-python) | ★338K, pushed 2026-11-28 | Strict quality bar; PR to "Natural Language Processing" | Later (needs users and stars) |
| **testthedocs/awesome-docs** | [repo](https://github.com/testthedocs/awesome-docs) | ★906, pushed 2026-11-28 | PR to the linters section | MVP |
| **yowainwright/awesome-writing-tools** | [repo](https://github.com/yowainwright/awesome-writing-tools) | ★167, pushed 2026-11-06 | PR | MVP |
| **writing-resources/awesome-scientific-writing** | [repo](https://github.com/writing-resources/awesome-scientific-writing) | ★1K, pushed 2026-09-15 | PR (linters section) | EN |
| **caramelomartins/awesome-linters** | [repo](https://github.com/caramelomartins/awesome-linters) | ★1.1K, last push **2024-08** | PR may sit unmerged | Low priority |
| awesome-russian-nlp | — | **No such list found** on GitHub search | — | — |
| **PyPI** | pypi.org | No `airlint` release yet | Release from CI | Prerequisite for MVP |
| **Hugging Face Space** | huggingface.co/spaces | — | A Gradio playground (base install, no torch) | MVP+ (see section 6) |

### 3.4 What we learned and how it changes the plan

1. **The repo is private.** Every channel above needs a public link. Making it public (with a
   clear "early, rules landing" note) is the first prerequisite.
2. **Show HN needs "try it now".** No Show HN before rules fire and install is one command.
3. **AI-made projects are unwelcome in some communities** (the r/opensource ban; [Cybernews](https://cybernews.com/tech/codeberg-bans-vibe-coded-projects/)
   reports a Codeberg policy against vibe-coded projects, not checked at the source). Be open that the project is built with AI agents if asked; don't
   pick fights; skip those venues.
4. **Habr punishes ads, rewards knowledge.** The first Habr article must be a research piece
   that is useful even to someone who never installs airlint.
5. **The owner has a dev audience already** (Viewflow, ★2.9K on GitHub). Use it for
   credibility in the Habr bio and the Show HN comment.

## 4. Contacts

Public professional information only: name or public handle, role, a public page, why they'd
care, and the angle. **No private emails or phone numbers.** Where a contact route is needed,
use the public one: a GitHub issue/discussion on their repo, the "contact" line in their channel
description, or the contact form on their institutional page. Checked 2026-11-30.

Priority: **P1** = contact in the phase shown; **P2** = only with something to show;
**cite** = mention and link their work, don't write to them.

### 4.1 Editors, writing authors, channels (RU)

| Who | Role | Public page | Why they'd care | Angle | Phase / prio |
|---|---|---|---|---|---|
| Максим Ильяхов | Author of «Пиши, сокращай» (with Л. Сарычева) and the Главред text checker | [t.me/glvrdru](https://t.me/glvrdru) (69K), [glvrd.ru](https://glvrd.ru) | Главред flags stop-words; airlint looks at a different layer (breath and rhythm). Complementary, not a competitor | "Your checker finds the words to cut. This finds where the reader runs out of air, and where over-cut text turns into a telegraph" | MVP, P1 |
| Людмила Сарычева | Co-author of «Пиши, сокращай», editor | [t.me/svarila_kompotique](https://t.me/svarila_kompotique) (11.2K) | Channel on texts and dramaturgy, editing and copywriting ([Unisender list, 2023](https://www.unisender.com/ru/blog/kanaly-v-telegram-kotorye-polezno-chitat-esli-vy-rabotaete-s-tekstom/)) | The "living rhythm" table: long exhale, then a short punch | MVP, P1 |
| Александр Марфицин | Editor, UX writing; channel literally named "editor's tools" | [t.me/writingtools](https://t.me/writingtools) (8.3K) | Reviews tools for editors | A new kind of editor's tool; ask for a critical look | MVP, P1 |
| Игорь Горшеев | Curator of the daily editors' digest «Что почитать редактору» (~120 sources) | [t.me/redaktoru](https://t.me/redaktoru) (14.9K), [redaktoru.ru](http://redaktoru.ru/) | Picks articles, not products | Send the Habr article link through the editorial contact in the channel description | **Now** (after the Habr article), P1 |
| Михаил Шумовский | Writes on using neural networks in authors' work | [t.me/misha_davai_po_novoi](https://t.me/misha_davai_po_novoi) (19.2K) | His readers edit AI drafts every day | "Why an AI draft reads flat, shown on one paragraph" | MVP, P1 |
| Павел Молянов | Copywriting and content marketing | [t.me/molyanov_blog](https://t.me/molyanov_blog) (31.5K) | Copywriters fighting flat AI drafts | Before/after on a sales text | MVP, P2 |
| Светлана Дучак | Editor; guides for editors and chief editors | [t.me/duchaks](https://t.me/duchaks) (5K) | Editorial workflow | "A pre-read check before the editor" | MVP, P2 |
| Владимир Лалош | UX writing, «Плавучая редакция» | [t.me/editboat](https://t.me/editboat) (12.5K) | Short interface texts: weaker fit (rhythm needs paragraphs) | Only if he asks | P2 |

### 4.2 Researchers (from `docs/research/`, verified in #1)

| Who | Role | Public page | Their work we use | Angle | Phase / prio |
|---|---|---|---|---|---|
| Éva Székely | Speech-synthesis researcher, KTH Royal Institute of Technology | [KTH profile](https://www.kth.se/profile/szekely) | Breathing and speech planning in spontaneous TTS (ICASSP 2020); 95th-percentile breath-group 7.9 s backs our tank size | "Your breath-group work, turned around: feedback to the writer instead of breaths in the voice" (drafts/outreach-researcher-en.md) | MVP, P1 |
| Jürgen Trouvain | Phonetician, Saarland University | [homepage](https://www.coli.uni-saarland.de/~trouvain/) | Werner, Trouvain & Möbius 2022: breath vs non-breath pauses in read speech | Ask whether our refill-by-boundary table matches their data | MVP, P1 |
| Gerrit Kentner | Linguist, implicit prosody in silent reading (Frankfurt) | [homepage](https://user.uni-frankfurt.de/~kentner/) (timed out on 2026-11-30; his 2012 *Cognition* paper is linked there) | Rhythm guides parsing in silent reading; Kentner et al. 2023 on prosody in spoken prose | "A tool that applies implicit prosody to editing; is the premise sound?" | EN, P2 |
| Ryan Heuser | Assistant Professor of Digital Humanities, Cambridge; author of Prosodic | [ryanheuser.com](https://ryanheuser.com), [GitHub](https://github.com/quadrismegistus/prosodic) | Prior art: metrical parsing of English/Finnish | Prose rhythm vs verse meter; possible EN collaboration | EN, P2 |
| Георгий Мороз (George Moroz) | Linguist, HSE Linguistic Convergence Laboratory | [HSE page](https://www.hse.ru/en/org/persons/103489498), [GitHub](https://github.com/agricolamz) | Moroz 2024 on Russian speech rate, used for our syllables/s | Russian speech-rate data; sanity check of the tank in seconds | MVP, P2 |
| О. Ф. Кривнова | Phonetician (MSU); «Дыхательные паузы в слитной речи», *Речевые технологии* 3/2010 | No current public profile found | Inhale share by boundary type (paragraph 100%, sentence 94%, clause 65%) | Cite in the Habr article | **cite** |
| Campione & Véronis; Wang et al. 2010 | Pause and breath-group studies | see [literature.md on #24](https://github.com/kmmbvnr/airlint/blob/research/1-literature/docs/research/literature.md) | Pause durations by punctuation; breath groups ≈ 4 s | — | **cite** |

### 4.3 Maintainers of tools we use or sit next to

| Who | Role | Public page | Why they'd care | Angle | Phase / prio |
|---|---|---|---|---|---|
| Alexander Veysov | Silero models | [snakers4](https://github.com/snakers4), [t.me/silero_news](https://t.me/silero_news) (1.4K), [t.me/snakers4](https://t.me/snakers4) (2.6K) | We use `v5_cis_base` duration and pitch predictors **without the vocoder**, an unusual use of their MIT model | Share the spike and numbers; ask if the predictor call is stable across versions | **Now**, P1 (as a GitHub discussion or a note, not a pitch) |
| Alexander Kukushkin | natasha / razdel | [GitHub kuk](https://github.com/kuk), [lab.alexkuk.ru](https://lab.alexkuk.ru) | razdel is our splitter; we found two edge cases (`г.` and `табл.`) | Report the two cases as a razdel issue with examples (useful to him, not promo) | Now, P2 |
| Den4ikAI | RUAccent maintainer | [GitHub](https://github.com/Den4ikAI/ruaccent), [HF](https://huggingface.co/Den4ikAI) | RUAccent tiny2.1 is our default stresser; our benchmark (#19) measures it | Share the benchmark when #19 lands | After #19, P2 |
| Nickolay V. Shmyrev | Alpha Cephei (Vosk), Russian speech-tech community | [GitHub](https://github.com/nshmyrev), [alphacephei.com](https://alphacephei.com) | Speech-tech person with a Russian audience | The TTS-predictor angle | MVP, P2 |
| Joseph Kato | Creator of Vale, the prose linter | [jdkato.io](https://jdkato.io), [vale.sh](https://vale.sh) | Vale is what docs teams run in CI; airlint could sit next to it | Output format compatibility (a Vale-style JSON or a Vale plugin) | EN, P2 |
| Bastien Gallay | lucid-lint (cognitive-accessibility prose linter, EN/FR) | [repo](https://github.com/bastien-gallay/lucid-lint) | Closest neighbour (★5, pushed 2026-11-23); no breath model | Exchange notes; link each other in "related tools" | MVP, P2 |

### 4.4 Organisations and events

| Org / event | Link | Why | Angle | When |
|---|---|---|---|---|
| ODS.ai (Open Data Science) | [t.me/opendatascience](https://t.me/opendatascience) (37.8K) | Largest Russian DS community | A talk or post at their events after the MVP | MVP |
| Dialogue (computational linguistics conference) | [dialogue-conf.org](https://www.dialogue-conf.org/) | The Russian venue for this research | Short paper on the method + corpus. The 2027 page lists the conference with **dates still blank** (checked 2026-11-30); watch for the CFP | When the CFP opens |
| PyCon Russia | [pycon.ru](https://pycon.ru/) | Python audience | Talk "A linter that breathes". 2027 conference: 24 July, Moscow. No CFP posted yet | When the CFP opens |
| Write the Docs | [writethedocs.org](https://www.writethedocs.org/) | Docs-as-code people who already lint prose | A Slack thread after EN support | EN |
| Радио-Т | [radio-t.com](https://radio-t.com/) | Weekly RU tech podcast that takes listener topics | Suggest the Habr article as a topic | After the Habr article |

## 5. Launch sequence

Dates are proposals from 2026-11-30. Phases 1 and 2 move with the gates, not with the calendar.
Russian New Year holidays (1–11 January) are a dead zone for RU channels: nothing big then.

### Phase 0: build in public (2026-12-01 → 2026-12-25)

**Gate (must be true before the first post with a link):**
- [ ] The repo is public, with the README "Status: early" note kept ([P1](#7-proposed-prerequisite-issues-for-devqa)).
- [ ] Repo description and topics set (§3.3). Social preview image (P11).
- [ ] The PyPI name `airlint` is reserved (free on 2026-11-30; a similar name, `airflint`, is
      an Airflow linter, so keep "prose linter" next to the name everywhere).

Posts without a link can start before the gate.

| When (proposed) | What | Draft | Channel |
|---|---|---|---|
| Week of 12-01 | Origin thread | [thread-origin-ru.md](drafts/thread-origin-ru.md) | Owner's X / Telegram |
| Week of 12-01 | Telegram post | [telegram-post-ru.md](drafts/telegram-post-ru.md) | Owner's channel |
| Week of 12-08 | Habr research article «TTS без голоса…» (weekday morning MSK: common advice, not measured) | [habr-outline-ru.md](drafts/habr-outline-ru.md) | Habr NLP + Python hubs |
| Same week | X posts RU 2–3, EN 3 | [x-posts-ru.md](drafts/x-posts-ru.md), [x-posts-en.md](drafts/x-posts-en.md) | Owner's X |
| After the article | Send the link to «Что почитать редактору»; suggest it as a Радио-Т topic; share in the speech chat | — | §3.1 |
| Any time | Useful reports to maintainers: razdel edge cases (issue), Silero predictor note (discussion) | — | GitHub |

Success signal for phase 0: Habr article rating and comments; repo stars; 2–3 people who say
"I'd try this on my texts". Write the numbers into the phase-1 issue.

### Phase 1: MVP and Russian launch (proposed window 2027-01-19 → 2027-02-28)

**Gate:**
- [ ] AIR001 (#6) and RHY001–RHY004 (#7) fire on `main`; AIR002 (#8) and ART001–003 (#9) are a plus.
- [ ] QA has evaluated them on real texts (#12) and the false-positive rate on the demo
      texts is known and stated.
- [ ] `pip install airlint` / `uvx airlint check file.md` works from PyPI (P2).
- [ ] A before/after example in the README, with real output (P3).
- [ ] A breath-map picture or GIF (P4, P5).
- [ ] Every claim in the phase-1 drafts re-checked against real output (P7).
- [ ] Nice to have: the web playground (P6).

| When | What | Draft | Channel |
|---|---|---|---|
| Launch day (Tue/Wed) | Habr demo article (title 4) | habr-outline-ru.md, last section | Habr + tech-writing hub |
| Same week | vc.ru story with before/after | adapt telegram-post-ru.md | vc.ru |
| Same week | Outreach to 3–5 editors (§4.1 P1) | [outreach-editor-ru.md](drafts/outreach-editor-ru.md) | Public contact routes |
| Week 2 | Tech-writing chats: "would you run it next to Vale in CI?" | — | t.me/technicalwriters, t.me/docsascode |
| Week 2 | awesome-nlp, awesome-docs, awesome-writing-tools PRs | — | GitHub |
| Week 2–3 | Researchers (§4.2 P1) | [outreach-researcher-en.md](drafts/outreach-researcher-en.md) | Institutional contact |
| Week 3 | r/Python Showcase; PyCoder's Weekly submission | — | §3.2 |
| When CFPs open | Dialogue 2027 short paper; PyCon Russia (24 July 2027) talk | — | §4.4 |

Show HN can come at the end of phase 1 **if** the playground exists, because a Russian-only CLI is
hard to "try now" for HN readers. Otherwise it waits for phase 2.

### Phase 2: English (after English support; no date until there is an issue for it)

**Gate:** English pipeline (G2P with stress, parser, duration source) behind the existing interfaces (P9);
English demo texts; QA run on English; the playground has English.

Order: Show HN ([show-hn-en.md](drafts/show-hn-en.md)) → EN thread
([thread-origin-en.md](drafts/thread-origin-en.md)) → r/LanguageTechnology / r/MachineLearning
`[P]` method post → dev.to `#showdev` → Write the Docs Slack → Product Hunt only with the playground.

## 6. Other PR ideas

| Idea | What it is | Why it helps | Cost / owner | When |
|---|---|---|---|---|
| **Breath map** | A picture of a paragraph: one bar per breath group, height = seconds, red where the tank runs dry | One image explains the product; works in every channel, no language needed | dev (P4) | MVP |
| **Before/after on a flat AI draft** | A paragraph from an LLM, airlint output, the human edit, output after | The core demo, honest because the human does the fix | qa + marketing (P3) | MVP |
| **Web playground** | Paste text, get the breath map. Hugging Face Space or a static page | Lets editors try it without Python; required for Product Hunt, helps Show HN | dev (P6) | MVP+ |
| **"Rhythm profiles" article** | Distributions of breath-group length in human-edited vs raw AI texts from the corpus (#3), with caveats | Shareable chart. **Must not claim detection** (PM decision): frame it as "what flat looks like", not "how to tell AI" | research (P8) | After #3 and #12 |
| **Read it aloud yourself** | A 60-second video: the owner reads a flat paragraph and runs out of air where airlint says | Proof that the model matches a human | owner | MVP |
| **Editor plugin** | VS Code extension or an LSP server using the JSON output | Where writers and tech writers work | dev (P10) | After MVP |
| **Vale-compatible output** | Output format that Vale users can plug into CI | Docs teams adopt it without a new workflow | dev (P10) | After MVP |
| **Talks** | Dialogue (method paper), PyCon Russia 2027 (24 July), ODS meetups | Credibility with NLP people; content for Habr | owner | CFPs in 2027 |
| **Collaborations** | Главред-style tools (complementary layer), lucid-lint (EN/FR neighbour), Silero (unusual use of their model) | Cross-links from established audiences | owner | MVP |
| **Habr "license traps" spin-off** | A short article on GPL/NC traps in Russian TTS (from stack.md) | Useful to every Russian TTS developer; brings the NLP audience | marketing + research | Phase 0 |

Ideas rejected: an "AI score" or "humanizer" mode (contradicts the PM decision); paid ads in
Telegram channels (no budget, and authors' own words carry more weight for this audience).

## 7. Proposed prerequisite issues (for dev/QA)

**Not created**: the PM creates them. Ids P1–P11 are used in §5.

| Id | Proposed title | One line | Role | Phase |
|---|---|---|---|---|
| P1 | [pm] Make the repository public | Review history for secrets, keep the "early" status note, add CONTRIBUTING and a short "related tools" section, then switch visibility | PM / dev | 0 |
| P2 | [dev] Publish to PyPI from CI | Reserve `airlint` on PyPI now; add a tag-triggered trusted-publishing workflow so `uvx airlint check` works | dev | 0 (reserve), 1 (release) |
| P3 | [qa] Before/after demo texts with real output | 3 licensed Russian paragraphs (flat AI draft, telegraph, breathless), their human edits, airlint output before and after, stored in `examples/` and shown in the README | qa | 1 |
| P4 | [dev] Breath-map visualisation | `airlint check --format svg/html` draws one bar per breath group with tank level and findings, for README and posts | dev | 1 |
| P5 | [dev] Reproducible terminal demo | A `vhs`/asciinema script that records a demo GIF from `examples/`, regenerated in CI so the GIF never lies | dev | 1 |
| P6 | [dev] Web playground | A Hugging Face Space (base install, no torch) with a text box and the breath map | dev | 1 (nice to have) / 2 |
| P7 | [qa] Launch fact-check of marketing drafts | Before each phase, run every example in `docs/marketing/drafts/` through `main` and mark each claim true/false | qa | 1, 2 |
| P8 | [research] Rhythm profiles of raw vs edited texts | From the corpus (#3), plot breath-group length distributions with caveats; no detection claims | research | after #3, #12 |
| P9 | [dev] English pipeline behind the language interfaces | English segmentation, G2P with stress, parser and duration source, per stack.md "English (later)" | dev + research | 2 |
| P10 | [dev] Editor integration | Vale-compatible output or an LSP/VS Code extension on top of `--format json` | dev | after 1 |
| P11 | [pm] Repo metadata | Description, topics (§3.3), homepage and a social preview image | PM | 0 |

## Drafts index

| File | Language | Phase |
|---|---|---|
| [x-posts-ru.md](drafts/x-posts-ru.md) | RU | 0 |
| [x-posts-en.md](drafts/x-posts-en.md) | EN | #3 in 0; #1–2 in 1 |
| [thread-origin-ru.md](drafts/thread-origin-ru.md) | RU | 0 |
| [thread-origin-en.md](drafts/thread-origin-en.md) | EN | 1–2 |
| [telegram-post-ru.md](drafts/telegram-post-ru.md) | RU | 0 |
| [habr-outline-ru.md](drafts/habr-outline-ru.md) | RU | 0 (research), 1 (demo) |
| [show-hn-en.md](drafts/show-hn-en.md) | EN | end of 1 or 2 |
| [outreach-editor-ru.md](drafts/outreach-editor-ru.md) | RU | 1 |
| [outreach-researcher-en.md](drafts/outreach-researcher-en.md) | EN | 1 |
