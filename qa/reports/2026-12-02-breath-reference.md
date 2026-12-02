**Caveat: the reference here is an AI annotator's silent reading (claude-opus-5-5, QA session), not a human recording and not verified. Treat every number as "model vs one careful AI reading", not as accuracy.**

# Breath points: model vs reference annotation (#65)

`main` at `096c76b` (D12 tank 8 s is in the defaults; RHY001–004 merged; #8 comma refills not yet).
Five corpus texts annotated in `qa/gold/` (format and re-marking: `qa/gold/README.md`). Data appendix with
every disagreement: [`2026-12-02-breath-ref.md`](2026-12-02-breath-ref.md), section "Breath points vs
reference annotation".

```sh
uv run python qa/gold/apply_gold.py --write --spans 8
uv run python qa/evaluate.py --label breath-ref
```

Breath-group boundaries are identical under the default config and `qa/configs/tank8.yaml`, because the
tank size doesn't move refill points. So there is one table. `--no-syntax` is not possible until #8
lands; re-run then.

## Numbers

Model inhale = end of every non-final breath group. One-to-one pairing within ±2 words, closest first.

| Text | Reference inhales | Model inhales | Precision | Recall | Extra model inhales on a reference "pause, no breath" |
|---|---|---|---|---|---|
| Claude infostyle «aurora» | 21 | 42 | 50% | 100% | 21 of 21 |
| Bunin, «Лёгкое дыхание» | 19 | 11 | 100% | 58% | 0 of 0 |
| Chekhov, «Тоска» | 36 | 42 | 69% | 81% | 13 of 13 |
| Wikipedia «Антибиотики» | 21 | 16 | 94% | 71% | 1 of 1 |
| Wikipedia «Полярное сияние» | 29 | 20 | 80% | 55% | 4 of 4 |
| **all** | **126** | **131** | **70%** | **73%** | **39 of 39** |

The disagreements split cleanly:

- **The model inhales where the reader only pauses** (precision side). Every one of the 39 extra model inhales
  lands on a spot I marked as a pause without a breath: a full stop between short sentences, a dash, or the
  «!»/«?» before a dialogue tag.
- **The reader inhales where the model doesn't** (recall side): clause commas in long periods and
  unpunctuated phrase boundaries in encyclopedic prose.

## The 5 worst disagreements

1. **Short-sentence chains, model inhales at every full stop.** Claude infostyle: «Где смотреть? ‖ Мурманск. ‖
   Норвегия. ‖ Исландия. ‖ Финская Лапландия. ‖ Аляска. ‖ Канада. ‖ Когда? ‖ С сентября по март.» That's 8
   model inhales where I take 2. For RHY001 this is fine: an idle full reset *is* the telegraph signal. But
   breath-group statistics (mean breath, CV, count) treat these pseudo-breaths as real, so infostyle texts
   look more fragmented than they're read.
2. **Dialogue tag after «!»/«?».** Chekhov: «— Извозчик, на Выборгскую! ‖ — слышит Иона.», «— Какие все
   подлецы! ‖ — острит военный.» The model fully resets at «!». A reader says the tag on the same breath, lower,
   as one unit with the line. That's 6 of Chekhov's 13 extra inhales. The other 7 are short utterances within
   one speaker's turn or after an ellipsis («Да ты спишь, что ли? ‖ На Выборгскую!», «тово… ‖ сын…», «и помер… ‖
   Божья воля»): the same pattern as item 1.
3. **Clause commas in long periods.** Bunin: «…из числа хорошеньких, богатых и счастливых девочек, ‖ что она
   способна, но шаловлива…»; «никто не бегал так на коньках, как она, ‖ ни за кем на балах…». 7 of the 8 Bunin
   misses follow a comma: mostly parallel or coordinated clauses (the D9 pattern that #8 implements), plus one
   «ни…, ни…» enumeration («…растрёпанных волос, ‖ ни заголившегося…»). The eighth, «…обрисовывались груди ‖ и
   все те формы», has no comma: it's item 4's pattern.
4. **Unpunctuated boundary after a long subject or adverbial.** Wikipedia «Полярное сияние»: «При столкновении
   энергичных частиц плазменного слоя с верхней атмосферой ‖ происходит возбуждение…»; «…в конце пути частицы
   ‖ и плотность атмосферы падает…». The reader breathes where no punctuation is (#8, requirement 3).
5. **A mid-sentence dash gets an inhale.** «Полярное сияние — ‖ небесное шоу», «Дальше — ‖
   физика», «Антибиотик — ‖ это химическое вещество», «Лучшее время — ‖ около полуночи». The model gives every
   dash a partial refill. A reader makes a short pause on the same breath. Most of these are copula dashes
   standing for «есть»/«это»; the rest are other mid-sentence dashes («Выше — красным», «Чем сильнее буря — тем
   ярче…», «частиц — солнечный ветер», «то для Юпитера — линии излучения…»).

## Limits of this reference

- **Not independent of the D9 proposal.** I proposed D9 (clause-comma refills) in #11. The recall misses
  (items 3 and 4) are mostly that same pattern, so this annotation can't *validate* D9; it only shows it's
  consistent with my reading. Only the owner's reading aloud can confirm it.
- **"39 of 39 extras land on a pause" is close to tautological.** I marked almost every punctuation mark with
  either `‖` or `/`, and the model only inhales at punctuation, so any extra model inhale almost has to land on
  a `/`. The useful information is *which* punctuation (items 1, 2, 5), not the count.
- **One annotator, five texts, 1,186 words.** No inter-annotator agreement is possible yet.
- **Sanity check on the annotation itself** (`apply_gold.py --spans`): the longest stretch between two reference
  inhales is 7.8 s of engine-timed speech, within research's 95th-percentile breath group (7.9 s, #1). Before
  this check, two `nf-aurora` stretches came out at 7.9–8.0 s («так, например, если для Земли… в видимом
  диапазоне,» and «при этом наблюдаются… (нейтральные молекулы…) состоянии.»). On rereading I breathe inside
  both, so I re-marked those two `/` as `‖`. No other changes after seeing the model output.

## Recommendation

**No parameter changes on this data alone** (per the PM). Items 2 and 5 (dialogue tags, the copula dash)
are candidates to check when the owner verifies these texts by reading aloud. If the verification
confirms them, they become new dev issues. Items 3 and 4 are already #8.
