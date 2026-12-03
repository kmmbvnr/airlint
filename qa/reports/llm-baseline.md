# Can a blind read-aloud judge find the same defects as airlint?

On 92 Russian passages, airlint reached 72.5% precision and 76.9% recall against the corpus labels. Across three independent blind passes, GPT-6.2 Astra reached 56.8% precision and 50.0% recall. The model found all 10 labelled syntax problems every time, including four delayed predicates airlint missed, while airlint found substantially more breath, articulation and rhythm problems.

## Family scores

Precision counts findings that overlap a same-family label. Recall counts labels overlapped by at least one same-family finding. The model columns pool three passes over the same texts. Their denominators represent repeated judgements of 78 unique spans.

| Family | CLI precision | CLI recall | Model precision | Model recall |
|---|---:|---:|---:|---:|
| Breath | 9/15 (60.0%) | 9/10 (90.0%) | 10/10 (100%) | 10/30 (33.3%) |
| Articulation | 40/58 (69.0%) | 36/38 (94.7%) | 57/61 (93.4%) | 66/114 (57.9%) |
| Rhythm | 12/13 (92.3%) | 10/20 (50.0%) | 11/57 (19.3%) | 11/60 (18.3%) |
| Syntax | 5/5 (100%) | 5/10 (50.0%) | 30/62 (48.4%) | 30/30 (100%) |
| **Overall** | **66/91 (72.5%)** | **60/78 (76.9%)** | **108/190 (56.8%)** | **117/234 (50.0%)** |

| Model pass | Precision | Recall | Cohen’s κ against CLI |
|---|---:|---:|---:|
| 1 | 34/61 (55.7%) | 37/78 (47.4%) | .235 |
| 2 | 37/66 (56.1%) | 40/78 (51.3%) | .288 |
| 3 | 37/63 (58.7%) | 40/78 (51.3%) | .288 |

For κ, each passage gets one binary outcome per judge: did any finding hit any labelled span in the matching family? Pairwise model κ was .840 (1 vs 2), .794 (1 vs 3) and .910 (2 vs 3). All 20 unlabelled controls necessarily score negative for this measure even if a judge flags them. Precision still charges those findings. κ here measures consistency in finding a labelled defect, not agreement on exact offsets or advice.

## Protocol and limits

The corpus revision was `cd3b206f3d7a86a5a22095ce00b23227c9feeb3c`. The 92 passages contain 1,451 words by the repository’s word counter, with 78 labels in 72 positive passages. The other 20 are controls. The [fixed English prompt](../llm-baseline/prompt.md) was committed at `84f4fc8` before the first judgement. Each of the 276 ephemeral Codex sessions received that prompt, a delimiter and one Russian passage. Sessions used `gpt-6.2-astra` with an empty temporary working directory, without filenames, labels, prior responses or CLI results. The raw outputs preserve the original offsets. All 190 model findings had valid bounds.

Both systems received plain text, with no genre or mode supplied. The CLI used its default rules backend. AIR002 maps to syntax, AIR001 to breath, ART to articulation and RHY to rhythm. Both systems use the same half-open character overlap function from `qa/evaluate.py`. Each matching prediction and each covered label count once, allowing more than one prediction per label. Secondary labels count. A plausible finding without a matching label still lowers measured precision. One model may describe a breath problem as syntax; the family mismatch matters to this score.

These examples were written to test airlint’s rules. They contain unusually concentrated defects and explicit controls, and the labels encode project decisions about what counts as a problem. The scores support comparisons on this benchmark. Estimating usefulness in ordinary drafts requires a separate writer-rated sample.

## Execution cost

The local CLI used no network for inference and took 3.726 seconds for the corpus, or 2.57 seconds per 1,000 words, including process startup. All three model passes together took 866.2 seconds of elapsed time with up to three concurrent sessions, or 199.0 elapsed seconds per 1,000 passage-words processed (4,353 across the passes). Summing individual session times gives 2,519.0 seconds, or 578.7 seconds per 1,000 words. These measurements include session startup and model-service latency.

| Pass | Summed session seconds | Input tokens | Cached input tokens included | Output tokens |
|---|---:|---:|---:|---:|
| 1 | 860.8 | 1,218,978 | 995,840 | 9,277 |
| 2 | 802.3 | 1,218,921 | 1,074,816 | 8,962 |
| 3 | 855.9 | 1,218,979 | 1,108,224 | 9,567 |

The token figures include Codex session instructions and the frozen prompt for every passage. They describe this isolated-session protocol. [Per-session timing and usage](../llm-baseline/runs/measurements.jsonl)

## What the diagnoses sound like

These examples compare a particular labelled family and span. A judge can miss that target while giving sensible advice about another feature of the same sentence. IDs name the source files in `corpus/defects`.

| Model found the target, CLI missed it | Writer’s reading |
|---|---|
| `air002-02-direktor` | «Директор, который … руководил … и добился …, подал в отставку.» The resignation is the news. The model identifies what the listener is waiting for. The CLI warns about breath at «продукции». |
| `air002-05-uchenye` | «Учёные, сотрудники …, изучавшие …, пришли к неожиданному выводу.» The affiliation and the study compete for attention while the subject waits for its verb. The syntax diagnosis gives the writer a reason to move the discovery forward. |
| `air002-07-parenthetical` | «Этот метод, как показали …, по всей видимости, работает.» The second aside arrives just where I expect «работает». Removing or moving either aside would help. |
| `air002-08-kompaniya` | «Компания, являющаяся одним из ведущих производителей …, объявила о слиянии.» The listener has to hold the company description until the merger finally arrives. Moving the announcement forward preserves the information. |
| `rhy004-03-report` | «В первом квартале … Во втором квартале … В третьем квартале …». By the third opening I can predict the fourth beat. That repetition is audible even when the individual sentences are comfortable. |

| CLI found the target, model missed it | Writer’s reading |
|---|---|
| `air001-02-prikaz` | «В целях обеспечения надлежащего контроля … приказываю назначить …». The preliminaries use most of my breath before the instruction starts. A break around «приказываю» would help. |
| `air001-07-novost` | The governor’s trip, the school’s capacity, the pool and the opening date occupy a single sentence. The capacity or opening date deserves a fresh sentence. |
| `art003-01-clash-snow` | «В тот год снег шёл всю ночь.» The succession of stressed monosyllables gives the line a heavy beat. I hear the effect, although a fiction writer may want to keep it. |
| `rhy001-01-reklama` | «Это свобода. Быстро. Точно. Без компромиссов.» The four successive pitch resets make each promise compete for the same emphasis. Combining two beats would help. |
| `rhy001-02-produkt` | «Лёгкий. Тонкий. Мощный.» The specifications are easy to pronounce individually, but the repeated full stops stall the pitch. One sentence could carry all three. |

| Both missed the labelled family | Writer’s reading |
|---|---|
| `rhy004-02-ai-lecture` | Five declarations about photosynthesis have a similar didactic cadence. The sequence of facts is clear, but the delivery would benefit from one shorter beat. |
| `rhy004-05-recipe` | «Сначала … Затем … После этого … В конце …». The parallel beats are audible and useful for keeping track of the steps. I would keep the structure. |
| `rhy004-08-nature` | The leaves, birds and animals each get one sentence. The final contrast between days and nights gives the paragraph an ending. A strict monotony warning would overstate the problem. |
| `rhy004-09-bio` | Four life milestones receive roughly equal weight. The cadence is flat, especially where the university and department follow one another. Giving the decisive event more space would help. |
| `rhy004-07-product` | «Приложение позволяет … Встроенный календарь помогает … Система уведомлений …». The features change, but each sentence makes the same kind of promise. I hear the catalogue rhythm the label describes. |

The four delayed predicates are now examples in the [parser comparison](https://github.com/kmmbvnr/airlint/issues/75#issuecomment-7369282806). The quarterly report and other four-sentence misses are in the [RHY004 calibration issue](https://github.com/kmmbvnr/airlint/issues/94#issuecomment-7369283253). One breath label deserves separate adjudication. All three model passes marked the uphill sentence in `air001-09-split-contrast`. The CLI finds a natural break at «холма | где стояла …», which I can take comfortably despite the missing comma. [Label review and reproduction](https://github.com/kmmbvnr/airlint/issues/100)

## Reproduction

From the repository root, run `uv run python qa/llm-baseline/score.py` to recompute the counts, agreement and individual label hits. Raw responses are named `qa/llm-baseline/runs/<pass>/<text-id>.json`. The scorer uses the archived CLI findings. To repeat the local measurement at the pinned revision with the rules backend and installed Russian parser, run `uv run airlint check --format json corpus/defects`. A new model pass can produce different findings with the same prompt.
