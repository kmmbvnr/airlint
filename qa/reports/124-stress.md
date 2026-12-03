# Russian stress on writer texts after #117

Compared [6e1c8e2](https://github.com/kmmbvnr/airlint/commit/6e1c8e230be1e60a05f5fe3b9967ed02780eae44) with [d061a2e](https://github.com/kmmbvnr/airlint/commit/d061a2eb15df0ac3ce1b62c0e66c2a2e2ecc93ea). Both backends now give the intended reading at all 15 original locations. The correction matters when reading aloud even where the writer sees no diagnostic. Two held-out cases still expose errors in Silero clitics and one plural subject defeats both backends. See [#135](https://github.com/kmmbvnr/airlint/issues/135) and [#136](https://github.com/kmmbvnr/airlint/issues/136).

The same 16 original files in `qa/user-texts` went through the public linter at level 1 with only the stress backend overridden. All target token offsets matched the original text. In the table, + precedes a stressed vowel. Brackets give the one-based indices of stressed syllables in the phonetic output.

| Original file or control | Source context | Intended | RUAccent before → after | Silero before → after |
|---|---|---|---|---|
| blog-remote-team.md | Все включали | вс+е | вс+ё [1] → вс+е [1] | вс+ё [1] → вс+е [1] |
| newsletter-product-update.md | Самое долгожданное | с+амое | само+ё [3] → с+амое [1] | с+амое [1] → с+амое [1] |
| docs-faq-billing.md | Оплата и счета | счет+а | сч+ёта [1] → счет+а [2] | счет+а [2] → счет+а [2] |
| docs-faq-billing.md | Акты и счета-фактуры | счет+а-факт+уры | счёта-факт+уры [4] → счет+а-факт+уры [2,4] | счета-факт+уры [4] → счет+а-факт+уры [2,4] |
| news-embankment.txt | укрепит берег | б+ерег | бер+ёг [2] → б+ерег [1] | б+ерег [1] → б+ерег [1] |
| essay-read-aloud.md | почти себе под нос | себ+е | с+ебе [1] → себ+е [2] | себ+е [2] → себ+е [2] |
| ai-newsletter-product-update.md | Ноябрь выдался | но+ябрь | н+оябрь [1] → но+ябрь [2] | но+ябрь [2] → но+ябрь [2] |
| ai-blog-remote-team.md | в своих силах | сво+их | св+оих [1] → сво+их [2] | сво+их [2] → сво+их [2] |
| letter-procurement-clarification.txt | Северный терминал | с+еверный | сев+ерный [2] → с+еверный [1] | с+еверный [1] → с+еверный [1] |
| blog-remote-team.md | демо-встреча | д+емо-встр+еча | демо-встр+еча [3] → д+емо-встр+еча [1,3] | демо-встр+еча [3] → д+емо-встр+еча [1,3] |
| blog-remote-team.md | месяц-полтора | м+есяц-полтор+а | месяц-полтор+а [5] → м+есяц-полтор+а [1,5] | месяц-полтор+а [5] → м+есяц-полтор+а [1,5] |
| landing-coffee-subscription.txt | эспрессо-машина | эспр+ессо-маш+ина | эспрессо-маш+ина [5] → эспр+ессо-маш+ина [2,5] | эспрессо-маш+ина [5] → эспр+ессо-маш+ина [2,5] |
| ai-newsletter-product-update.md | Офлайн-режим | офл+айн-реж+им | офлайн-реж+им [4] → офл+айн-реж+им [2,4] | офлайн-реж+им [4] → офл+айн-реж+им [2,4] |
| newsletter-product-update.md | Офлайн-режим | офл+айн-реж+им | офлайн-реж+им [4] → офл+айн-реж+им [2,4] | офлайн-реж+им [4] → офл+айн-реж+им [2,4] |
| readme-cli-tool.md | один-два | од+ин-дв+а | од+ин-два [2] → од+ин-дв+а [2,3] | один-дв+а [3] → од+ин-дв+а [2,3] |
| control-1 | Все подписали заявку. | вс+е | вс+ё [1] → вс+е [1] | вс+е [1] → вс+е [1] |
| control-2 | Все жильцы уже спят. | вс+е | вс+е [1] → вс+е [1] | вс+е [1] → вс+е [1] |
| control-3 | Он все подготовил заранее. | вс+ё | вс+ё [1] → вс+ё [1] | вс+ё [1] → вс+ё [1] |
| control-4 | Мы всё подготовили заранее. | вс+ё | вс+ё [1] → вс+ё [1] | вс+ё [1] → вс+ё [1] |
| control-5 | Ты всё-таки пришёл. | вс+ё-таки | вс+ё-таки [1] → вс+ё-таки [1] | всё-так+и [3] → всё-так+и [3] |
| control-6 | Кто-то вышел во двор. | кт+о-то | кт+о-то [1] → кт+о-то [1] | кт+о-то [1] → кт+о-то [1] |
| control-7 | Скажи-ка мне правду. | скаж+и-ка | скаж+и-ка [2] → скаж+и-ка [2] | скажи-к+а [3] → скажи-к+а [3] |
| control-8 | Он берёг письмо. | бер+ёг | бер+ёг [2] → бер+ёг [2] | бер+ёг [2] → бер+ёг [2] |
| control-9 | Все уже подписали заявку. | вс+е | вс+ё [1] → вс+ё [1] | вс+ё [1] → вс+ё [1] |
| control-10 | Она собрала все книги. | вс+е | вс+е [1] → вс+е [1] | вс+е [1] → вс+е [1] |

No ART003 finding overlaps any of the 15 original target spans. Across the full originals, RUAccent went from 14 to 13 ART003 findings and Silero from 15 to 14. Both dropped the same six-unstressed-syllable claim at [843,873) in letter-procurement-clarification.txt, «договоров гражданско-правового». All remaining ART003 messages on both revisions quote the exact original substring. No new ART003 finding appeared.

### Reproduction

From each pinned revision with the same installed Russian models, run the command below. For a full original, replace the call to make_source with read_source from airlint.sources and pass its file path. The first 15 table rows identify the original locations.

```sh
uv run python - <<'PY'
from airlint import REGISTRY, load_config
from airlint.linter import lint
from airlint.sources import make_source
for backend in ("ruaccent", "silero"):
    cfg = load_config(known_rules=set(REGISTRY), overrides={"stress_backend": backend})
    for text in ("Все уже подписали заявку.", "Ты всё-таки пришёл.", "Скажи-ка мне правду."):
        result = lint(make_source("example", text, "text"), cfg)
        print(backend, text, [t.stressed_form for t in result.analysis.text.tokens])
PY
```
