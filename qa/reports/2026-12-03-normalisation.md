# Russian normalisation and breathing boundaries

The spurious stops in the #29 numbered list, outgoing letter header, attachment abbreviations, URL, email and time abbreviation are gone. An actual sentence ending after «в 9 ч.» still resets the breath. Two common quantity expressions still sound wrong, and the signature now draws a false telegraph warning.

Compared the parent of #84, `cd3b206`, with main `789393e` (includes #84, #103 and #104). Both ran in the same Python environment using the default Russian backend. I inspected the QA phonetic dump, the CLI findings and the public lint analysis on the exact same decoded inputs. Single CRLFs were kept in the control files. The table uses ‹…› for pauses and / for a sentence boundary; a final word without punctuation at end of input needs no artificial full stop.

## #31 date and quantity contexts

All nine issue-table rows are represented below, including their alternative examples. Each normalized word maps to the original written token. Offsets are half-open Unicode ranges in the given input; repeated ranges are shown once. The diagnostic line/column conversion was also checked against the original source. The isolated controls need no editorial warning simply because a number expanded.

| Source | Parent reading | Integrated reading | Distinct original token ranges |
|---|---|---|---|
| сдать 15 декабря | сдать пятнадцать декабря | сдать пятнадцатого декабря | [0,5), [6,8), [9,16) |
| до 22 декабря | до двадцать два декабря | до двадцать второго декабря | [0,2), [3,5), [6,13) |
| с 7 декабря | с семь декабря | с седьмого декабря | [0,1), [2,3), [4,11) |
| от 25.11.2026 | от двадцать пять одиннадцать две тысячи двадцать шесть | от двадцать пятого одиннадцатого две тысячи двадцать шестого | [0,2), [3,13) |
| подключились 31-го | подключились тридцать первый | подключились тридцать первого | [0,12), [13,18) |
| пройдёт 30-го | пройдёт тридцатый | пройдёт тридцатого | [0,7), [8,13) |
| в течение 14 дней | в течение четырнадцать дней | в течение четырнадцати дней | [0,1), [2,9), [10,12), [13,17) |
| В 2024 г. | в две тысячи двадцать четыре год ‹full_stop› | в две тысячи двадцать четвёртом году ‹full_stop› | [0,1), [2,6), [7,9) |
| К 2030 году | к две тысячи тридцать году | к две тысячи тридцатому году | [0,1), [2,6), [7,11) |
| С 1 января | с один января | с первого января | [0,1), [2,3), [4,10) |
| До 5 марта | до пять марта | до пятого марта | [0,2), [3,4), [5,10) |
| XIX век | девятнадцать век | девятнадцатый век | [0,3), [4,7) |
| 1990-х гг. | тысяча девятьсот девяностый годы ‹full_stop› | тысяча девятьсот девяностых годов ‹full_stop› | [0,6), [7,10) |
| в 3-м квартале | в третий квартале | в третьем квартале | [0,1), [2,5), [6,14) |
| 3,5 % | три целых пять десятых процентов | три целых пять десятых процента | [0,3), [4,5) |

All listed expansions agree with the issue’s target readings. For «от 25.11.2026» every expanded date word points to [3,13); the formal numeric-month pronunciation is consistent with the stipulated reading. For «3,5 %» the four number words point to [0,3), and «процента» to [4,5). The extra syllables do not move the highlight.

## Boundary and spoken-form controls

| Input | Parent | Integrated | Expected result / verdict |
|---|---|---|---|
| Исх. № 147 от 25.11.2026 | исх ‹full_stop› / номер сто сорок семь от двадцать пять одиннадцать две тысячи двадцать шесть | исходящий номер сто сорок семь от двадцать пятого одиннадцатого две тысячи двадцать шестого | One header, no full stop after Исх. Pass. |
| на 12 л. в 1 экз. | на двенадцать л ‹full_stop› в один экз ‹full_stop› | на двенадцать листов в один экземпляров ‹full_stop› | One terminal stop only. Boundary passes; case agreement fails (#128). |
| напр. в 3-м квартале | напр ‹full_stop› в третий квартале | например в третьем квартале | No stop after напр. Pass. |
| в 9 ч. утра | в девять ч ‹full_stop› утра | в девять часов утра | No stop between часов and утра. Pass. |
| в 9 ч. Потом закройте окно. | в девять ч ‹full_stop› потом закройте окно ‹full_stop› | в девять часов ‹full_stop› / потом закройте окно ‹full_stop› | A full stop before Потом. Pass. |
| Пишите на info@example.org. Далее. | пишите на инфо ексампл ‹full_stop› орг ‹full_stop› / далее ‹full_stop› | пишите на инфо собака ексампл точка орг ‹full_stop› / далее ‹full_stop› | Say собака and точка; reset only after the address. Pass. |
| Откройте https://example.org. Далее. | откройте хттпс ‹colon› ексампл ‹full_stop› орг ‹full_stop› / далее ‹full_stop› | откройте ексампл точка орг ‹full_stop› / далее ‹full_stop› | No internal stop; retain the following real stop. Pass. |
| №7 | номер семь | номер семь | Speak both the number sign and seven. Pass. |
| в 10:30 | в десять тридцать | в десять тридцать | Speak ten thirty without a colon pause. Pass. |
| с 9:00 до 18:00 | с девять ноль до восемнадцать ноль | с девять до восемнадцать | Keep one phrase; case should be с девяти до восемнадцати (#127). |
| утилиты pg_dump или mysqldump | утилиты или мисклдумп | утилиты пг думп или мисклдумп | Both identifier parts audible; letter-name quality remains in #30. |
| Итоги: ⏎ 1) Первый пункт ⏎ 2. Второй пункт ⏎ | итоги ‹colon› / один ‹bracket› первый пункт / два ‹full_stop› второй пункт | итоги ‹colon› / первый пункт ‹full_stop› / второй пункт ‹full_stop› | Colon and two item ends, with neither marker spoken. Pass. |
| Дмитрий Колесов ⏎ руководитель проекта ⏎ | дмитрий колесов / руководитель проекта | дмитрий колесов ‹full_stop› / руководитель проекта | Name and job title separate; one CRLF produces one boundary. Pass. |
| Высота 10 см. Потом измерьте ширину. | высота десять смотри потом измерьте ширину ‹full_stop› | высота десять смотри потом измерьте ширину ‹full_stop› | Should be сантиметров and a full stop. Known failure #90. |

The CRLF list points to «Первый» at [11,17) and «Второй» at [28,34). The letters of pg_dump map to [8,10) and [11,15) in its control. The underscore and list markers are outside the word ranges.

## Original documents

Counts use CLI sentence segmentation and diagnostics. The README inline-code control is in the human-style README; the AI README contains the pg_dump control.

| Original file in qa/user-texts | Sentences, parent → integrated | Findings, parent → integrated | Writer’s check |
|---|---:|---:|---|
| email-client-delay.txt | 16 → 18 | 3 → 5 | Numbered instructions no longer speak the item number. The signature separates Дмитрий Колесов from руководитель проекта. RHY001 now asks the writer to alter that conventional sign-off; RHY003 spans into it (#129). |
| letter-procurement-clarification.txt | 12 → 14 | 11 → 10 | Исх. № 147 and the numeric date are one header. The address and initials stay recognisable. The attachment has no interior full stop, but still sounds wrong in the two cases (#128). |
| ai-readme-cli-tool.md | 27 → 29 | 2 → 2 | pg_dump is present in the installation paragraph. Both diagnostic rule IDs and source spans remained identical; neither finding points into the identifier. |
| readme-cli-tool.md | 21 → 22 | 2 → 2 | The period following masked bakup restore ends the sentence before «По умолчанию». Both diagnostic spans stayed unchanged. |
| docs-faq-billing.md | 16 → 22 | 0 → 0 | All six bold questions end before their answers. The opening group ends with the question pause after «деньги»; the answer opens with «В день подключения». No findings on either revision. |

Every finding on those five documents maps to an in-bounds original slice and the original start column. The email’s articulation highlight «часть старых» still quotes those exact words. The new signature warning likewise points at real text, but suggests editing the wrong thing. Offset integrity and diagnostic usefulness are separate checks.

[Clock-time agreement](https://github.com/kmmbvnr/airlint/issues/127) · [Attachment quantities](https://github.com/kmmbvnr/airlint/issues/128) · [Signature false alarm](https://github.com/kmmbvnr/airlint/issues/129) · [Known см. ambiguity](https://github.com/kmmbvnr/airlint/issues/90) · [Integrated number-case issue](https://github.com/kmmbvnr/airlint/issues/31)

Run the following at either pinned revision, using the same input files. For a table control, save its exact input as a .txt file and pass that path to both commands.

```sh
uv run python qa/dump_phonetics.py qa/user-texts --stdout
uv run airlint check qa/user-texts --format json
uv run airlint check qa/user-texts/docs-faq-billing.md --explain
printf 'Итоги:\r\n1) Первый пункт\r\n2. Второй пункт\r\n' > /tmp/crlf-list.txt
uv run airlint check /tmp/crlf-list.txt --explain
```
