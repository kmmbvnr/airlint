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
