# Rating rubric: one finding, read aloud

QA rates airlint as a writer would. For every finding: open the text, **read the sentence aloud**
(really aloud, or at least moving the lips) at a normal reading pace, then pick one label.
Rate the finding as reported: the span it points to and the message it shows.

| Label | Use when |
|---|---|
| `useful` | Right place, a real problem I hear, and the message tells me what to change. |
| `right-place-bad-message` | A real problem at the right place, but the message is unclear, misleading, or gives me nothing to act on. |
| `false-positive` | I read it aloud and it's fine. Or the span points somewhere the problem isn't. |
| `debatable` | A style choice: reasonable writers would keep it. Flagging it is not wrong, but not a defect either. |
| `missed` | For the text as a whole: a problem I hear that airlint didn't flag. Add a row and quote it. |

Decision order when in doubt:

1. Did I stumble, run out of air, or hear a drone at this spot? No → `false-positive` or `debatable`.
2. Is it a deliberate effect that works (a punchline, a stylised list, dialogue)? → `debatable`.
3. Yes, a real problem → does the message tell me *where* and *what to do*? Yes → `useful`, no → `right-place-bad-message`.
4. Points at the wrong span (e.g. the whole paragraph for a two-word junction) → `right-place-bad-message`
   if the problem is inside the span and easy to find, otherwise `false-positive`.

Write a `comment` for every label except a plain `useful`: what I heard, or what the message
should have said. These comments are what dev and research act on.

The messages below are invented for the examples; real ones will differ.

## `useful`

1. **AIR001** on «В соответствии с решением общего собрания участников общества с ограниченной
   ответственностью принятым в связи с необходимостью приведения учредительных документов…»
   Message: *"Breath group lasts 9.8 s; air runs out at «учредительных». Split the sentence or add a pause."*
   I ran out of air at the same word. The message names the spot and the fix.
2. **ART001** on «текст вступительной речи». Message: *"Hard junction /kst fst/ in «текст вступительной»."*
   I stumbled exactly there; the phonemes show why.
3. **RHY001** on «Это свобода. Быстро. Точно. Без компромиссов.» Message: *"Four very short sentences in a
   row (0.4–0.9 s each): the reading stalls at every full stop. Join some of them."*
   I hear the hammering. The message explains it and suggests a fix.

## `right-place-bad-message`

1. **AIR002** on «Новый закон, разработанный депутатами… и вызвавший бурные споры…, вступает в силу».
   Message: *"Suspension 6.1 s."* Right problem, but it doesn't name the subject («закон») and the verb
   («вступает»), or say "move the verb closer". Comment: *name subject + verb, suggest reordering.*
2. **ART002** on the whole sentence «Мы оптимизировали процесс производства продуктов питания.» with
   message *"Consonant repeat (p) ×5"*. The repeat is real, but "(p)" is phonetic notation a writer may not
   read, and the span is the whole sentence. Comment: *quote «процесс производства продуктов»; say "five
   words in a row start with п".*
3. **RHY004** on a 5-sentence paragraph. Message: *"CV=0.03 < min_cv"*. The drone is real, but the message
   is internal metrics. Comment: *say "all five sentences are the same length (≈4 s); vary them".*

## `false-positive`

1. **ART001** on «Через неделю мы снова приехали в страну.» I read it aloud: nothing to stumble on;
   «в» is part of «страну» (decision D2).
2. **AIR001** on «Я долго смотрел на него из окна, пытаясь понять, как добраться до машины и не промочить
   ноги.» One comfortable breath at a normal pace.
3. **RHY003** on «Ты правда придёшь? Сегодня? Одна?» These are rising yes/no questions, not falls (D5).

## `debatable`

1. **RHY001** on «Он открыл дверь. В комнате темно. Пахнет пылью. Никто не ждёт.» Chopped on purpose: a
   suspense opening in fiction. Fine to point out, but many writers would keep it.
2. **ART003** on «В тот год снег шёл всю ночь.» A drumming chain of stressed monosyllables. It's an effect,
   not a mistake.
3. **AIR001** on a long periodic sentence in an essay that I can read with breaths at the commas, though it
   is heavy. Some editors would split it, some wouldn't.

## `missed`

Quote the exact words in `span`, set `rule` = `missed`, and say which rule should have caught it.

1. «…потому что в связи с тем что в результате проведённой проверки было установлено что…» (no finding).
   Comment: *three nested «что», I lost the thread; AIR002 or AIR001 expected.*
2. «Сегодня мы расскажем о том, как сделать так, чтобы…» (no finding). Comment: *«как сделать так, чтобы»
   repeats, mumbling; possibly ART002.*
3. A paragraph of five 4-second sentences of the same shape (no finding). Comment: *metronome, RHY004
   expected.*

## Aggregates (`qa/rate.py summary`)

- **Precision** = useful / rated findings. Also reported: (useful + right-place-bad-message) / rated, i.e. how
  often airlint points at a real problem, whatever the wording.
- **FP per 1000 words** = false-positive / words × 1000, over all texts in the run, including texts with no
  findings.
- **Missed**: count of `missed` rows. Compare between runs on the same texts only.
- `debatable` counts neither for nor against precision's numerator; it lowers precision. Look at it
  separately: many debatable findings on one rule usually mean it should be `info` severity.
