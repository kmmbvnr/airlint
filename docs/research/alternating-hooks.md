# Alternating short hooks in Russian landing-page prose

The candidate for #93 examines every seven adjacent modelled breath groups ending at literal full stops. Groups 1, 3, 5 and 7 must be shorter than 1.5 s. The intervening three must each last at least 1.5 s. Scan each plain-text paragraph independently. Blank lines, dialogue lines and non-period resets interrupt a possible match. Single line wraps within prose preserve continuity.

The [spike](spikes/alternating_hooks.py) contains three original landing-page passages and deliberately parallel controls. Source: Codex research session for airlint #93, GPT-6, 2026-12-03. Generation instruction: “Write three Russian landing-page passages with four short promotional hooks and longer explanations, two deliberately parallel non-promotional passages, and one isolated punchline.” License: CC0 1.0 for the new diagnostic passages. Paragraph and dialogue variants reuse the seasons control. These designed cases test whether the acoustic pattern distinguishes editorial intent. Published-page observations below are separate from these fixtures.

## Result

**Keep four-in-seven out of the default RHY001 warning.** It detects the reported pattern, but both intentionally parallel controls trigger too. The season names locate the reader in time; the repeated lab observations make comparisons easy. In all three constructed landing-page passages the short units instead introduce successive sales claims. Both functions produce the same duration pattern.

Measured on `cd3b206f3d7a86a5a22095ce00b23227c9feeb3c`, using the default rules backend, RUAccent and the Russian parser. “Eligible” counts seven-group windows before the duration test. Overlapping windows can occur in one text.

| Cohort | Texts | Eligible windows | Matching windows | Texts flagged |
|---|---:|---:|---:|---:|
| Original CRM landing page | 1 | 2 | 1 | 1 |
| Revised CRM landing page | 1 | 0 | 0 | 0 |
| QA coffee-subscription page | 1 | 0 | 0 | 0 |
| AI infostyle | 24 | 1 | 0 | 0 |
| Human literary | 23 | 0 | 0 | 0 |
| Human nonfiction | 24 | 0 | 0 | 0 |
| Constructed promotional passages | 3 | 6 | 3 | 3 |
| Deliberate parallelism | 2 | 4 | 2 | 2 |
| Isolated punchline | 1 | 0 | 0 | 0 |
| Paragraph break, dialogue line, dialogue interruption | 3 | 0 | 0 | 0 |

The 47 human texts reproduce the issue's zero matches but contain **zero eligible windows**. They do not test whether the rule distinguishes a useful repetition from an unwanted one. The 24 infostyle samples provide only one opportunity. The original CRM example and its QA copy are byte-identical and count once. The CLI emits existing RHY001 findings in two other paragraphs of that example. The single candidate match is in the alternating-hook paragraph.

## Published landing pages

Two independently published Russian pages illustrate why page structure matters. The iiko delivery site uses three separate benefit headings with explanations. The booking service 24Запишись puts multiple short benefits inside a single sentence. Neither passage is an additional positive for the exact paragraph-local rule. Inserting punctuation or joining cards to create positives would change the input under test. The three additional positive cases in this study are constructed. No estimate of real-world recall or precision is available. [iiko delivery site](https://store.iiko.ru/delivery-site) · [24Запишись](https://24zapishis.ru/)

If the PM revisits a default, the useful next sample is independently sourced paragraphs with seven eligible groups, labelled by editors before seeing the score. Include instructional, parallel narrative and promotional passages. The duration-only result already explains why counting more arbitrary human texts is unlikely to settle the question.

## Reproduction

From the branch root with the project's Russian models installed:

```sh
uv run --locked airlint check examples/telegraph-landing/before.txt --explain
uv run --locked python docs/research/spikes/alternating_hooks.py
```

The first command exits 1 because it reports findings. The second prints the counts above. Corpus sources and licenses remain in the existing sidecars. No public website text was added to the corpus.
