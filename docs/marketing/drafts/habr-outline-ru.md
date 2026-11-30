# План статьи на Хабр (RU)

Status: outline. Phase: **now** (research article). A second, shorter "demo" article follows at
the MVP (section at the end).

Why a research article first: Habr's rules ([help/rules](https://habr.com/ru/docs/help/rules/))
allow promotion only in company blogs or once in «Я пиарюсь». An article that shares knowledge,
with a relevant GitHub link, belongs in the normal hubs. So the article must be useful to a
reader who never installs airlint.

Hubs: «Natural Language Processing», «Python», «Машинное обучение»; for the MVP article also
«Подготовка технической документации».
Facts: [stack.md](../../research/stack.md), research #1 (literature.md on PR #24), CONCEPT.md.

## Варианты заголовка

1. «Как научить программу читать текст вслух, не произнося ни звука»
2. «TTS без голоса: достаём из Silero длительности и тон, чтобы проверять тексты»
3. «Где читатель задыхается: модель дыхания для редактуры русского текста»
4. «Почему нейротекст звучит мёртво, и при чём тут дыхание»

Recommendation: 2 for the "now" article (concrete, technical, fits the NLP hub); 4 for the MVP
article (wider audience). Avoid «детектор ИИ» in any title (PM decision).

## Структура (now: research article)

1. **Зачем** (короткое вступление, 1 абзац). Цитата автора про чтение вслух. Что такое
   «запинаешься» и «не хватает воздуха» в цифрах. Одна фраза о том, что это инструмент
   редактуры, не детектор.
2. **Модель бака**. Воздух тратится на звуки, паузы доливают. Таблица из CONCEPT
   («задыхается / телеграф / метроном / живой ритм»).
   Числа из исследований #1: дыхательная группа ≈ 4 с в чтении (Wang et al. 2010),
   95-й перцентиль 7,9 с (Székely et al. 2020); вдох на границе абзаца 100 %, предложения 94 %,
   клаузы 65 %, внутри клаузы 34 % (Кривнова 2010).
3. **Пунктуация врёт**. Campione & Véronis 2002: почти половина слабых знаков без паузы,
   15,7 % пауз вне знаков. Отсюда синтаксический разбор: «тесные» запятые перед «что» и
   «который» против запятых между самостоятельными клаузами (решения D8–D9).
4. **Русскому нужно ударение**. Без ударения длительности плывут. Сравнение RUAccent и
   silero-stress на 107 трудных словах (замок, мука, атлас, белки): 95–97 %. Где ошибаются оба.
5. **Фонемы со смещениями**. russian_g2p, вендоринг, сопоставление офсетов через `+`.
   Ловушка «C++».
6. **TTS без вокодера**. Silero `v5_cis_base`: вызываем только `dur_predictor` и
   `pitch_predictor`. Кадр 12,5 мс, ~440 предложений/с на одном ядре. Piper как
   альтернатива: обрезка ONNX-графа на `/Ceil`.
7. **Лицензионные мины**. espeak-ng и phonemizer под GPL-3.0; большинство моделей Silero
   CC BY-NC, кроме `v5_cis_base` (MIT); голоса Piper с разными лицензиями данных.
   Этот раздел полезен всем, кто делает русский TTS.
8. **Что дальше**. Правила пишутся (честно: пока линтер молчит). Ссылка на репозиторий
   и на `docs/research/`.

## Демо-примеры для статьи

Use only these until real airlint output exists. Label them «как это будет размечено» (how it
will be marked), not «вывод airlint».

| Пример | Что показывает |
|---|---|
| «Пришёл, увидел, победил» vs «Пришёл. Увидел. Победил.» | Один выдох против трёх сбросов тона и воздуха |
| «Это не просто инструмент. Это свобода. Быстро. Точно. Без компромиссов.» | Телеграф и «забивание гвоздей» |
| Ряды длительностей `[4.3, 3.7, 0.8, 4.1]` с vs `[1.1, 0.9, 1.2, 0.8]` с | Короткий удар после длинных фраз — норма; серия коротких — телеграф |
| «встреч с шестью» → /tʃ s ʃ/ | Стык согласных |
| «процесс производства продуктов» | Повтор согласных |
| «Подготовленный …, содержащий …, отчёт был представлен» | Сказуемое «подвешено»: интонация висит, пока не прозвучит глагол |
| Breath-group bar chart for one paragraph (needs the visualisation from plan §6) | The "metronome" seen at a glance |

## Вторая статья (MVP)

Title 4. Structure: a real flat paragraph (from the evaluation corpus, with a license line),
airlint output on it, the human edit, airlint output after. Install in one command. What the
rules don't do yet. Only after the prerequisites in plan §7.
