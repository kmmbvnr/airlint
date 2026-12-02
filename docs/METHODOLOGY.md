# Методология: PM-агент и параллельные Claude-исполнители через GitHub issues

На проекте airlint один Claude-PM координирует работу нескольких исполнителей Claude.
У каждого исполнителя своя роль, и все работают параллельно. Для связи они используют только git и GitHub issues. Эту методологию можно перенести в другой проект.
В разделе «Уроки airlint» описан опыт, из которого выросли правила.

## Принципы работы

- **Issue — это и задача, и журнал.** Всё, что нужно для работы, лежит в issue и в репозитории,
   а не в чате. Любая сессия (или человек) восстанавливает контекст по треду: план, шаги со ссылками
   на коммиты, решения с причинами, ошибки с командами.
- **У каждой задачи есть один результат**, список шагов и условие «готово, когда…».
  Так исполнитель может закрыть задачу и взять следующую. Поручение «следить за PR» такого условия не даёт.
- **PM пополняет очереди**, чтобы у каждой роли всегда была хотя бы одна задача с меткой `status:ready`.
- **PM принимает решения и записывает их.** Спорные места решает PM, решения попадают
   в журнал решений (`docs/CONCEPT.md → Decisions log`) с номером (D1, D2…) и источником данных.
   Решение в журнале важнее исходного текста задачи.
- **Тестировщик работает как конечный пользователь.** PM сам проверяет код, результаты CI и критерии
  задачи перед мержем. После мержа тестировщик оценивает фичу на реальных данных и заводит задачи
  на исправление ошибок и подстройку параметров.
- **Данные важнее мнений.** Для изменения порога или параметра нужно измерение из отчёта тестировщика
  или источника, который проверил исследователь.

## Обязанности исполнителей

- **PM** ведёт задачи и журнал решений, отвечает за документы верхнего уровня в `docs/`.
  В этой сессии он принимает решения, создаёт задачи, проводит ревью и мержит PR.
- **Разработчик** (`role:dev`) отвечает за `src/`, модульные тесты в `tests/`, CI и пакет.
  Результат его работы — PR с кодом и тестами.
- **Тестировщик** (`role:qa`) готовит эталонные кейсы в `tests/golden/`, пишет отчёты в `qa/`
  и заводит задачи по найденным ошибкам.
- **Исследователь** (`role:research`) проверяет источники и указывает их для каждого параметра
  в `docs/research/`, а тексты для корпуса собирает в `corpus/`.
- **Маркетолог** (`role:marketing`) работает как субагент PM. Он готовит план продвижения и хранит черновики
  в `docs/marketing/`. Все материалы остаются внутри репозитория.

Готовую задачу помечают `status:ready`. Когда исполнитель берёт её в работу, он ставит
`status:in-progress`, а при передаче на ревью — `status:review`. Для заблокированных задач
используют `status:blocked`. Метка `question` означает, что нужен ответ PM, а `bug` обозначает ошибку.

## Работа с Git

- **Один репозиторий, git worktree на роль.** PM сидит в корне на `main`; исполнители в
  `.worktrees/<role>` (в `.git/info/exclude` добавлено `.worktrees/`):
  ```sh
  git worktree add --detach .worktrees/dev origin/main   # и так же qa, research, marketing
  ```
  Для каждой задачи исполнитель создаёт ветку от `origin/main`, поскольку PM работает в корне на `main`.
  ```sh
  git fetch && git switch -c <role>/<N>-<slug> origin/main
  ```
- В имени ветки `<role>/<issue>-<slug>` указывают роль и номер задачи, а сообщение коммита
  пишут в формате `#N: что изменилось`.
- На каждую задачу открывают отдельный PR и добавляют `Closes #N` в описание. Только PM выполняет squash-мерж.
- **Нельзя:** пушить в `main` исполнителям; force-push чужой ветки; мержить свой PR.
  Свою ветку после ребейза — только `--force-with-lease`.
- **Ребейз после каждого мержа зависимостей.** Если задача опирается на ещё не смерженный PR,
  исполнитель ответвляется от его ветки и ребейзится на `main` после мержа.
- PM ревьюит PR в отдельном временном worktree (`git worktree add --detach <scratch>/prN origin/<branch>`),
  гоняет тесты и проверяет фичу руками, потом удаляет worktree.

## Цикл PM

Мой повторяющийся промпт (каждые 10 минут через cron в сессии, плюс Monitor на новые комментарии и PR):

```
PM check-in for <owner>/<repo> (you are the project manager; see docs/WORKFLOW.md).
Run `gh issue list --state all --json number,title,labels,state,updatedAt` and
`gh pr list --state all --json number,title,state,isDraft,headRefName,updatedAt`, then read new
comments on recently updated issues/PRs. Then:
(1) answer issues labelled `question` and remove the label;
(2) review PRs whose issue is `status:review` yourself: check out the branch in a scratch worktree,
    run the tests and the issue's acceptance checks, check the diff against the acceptance criteria
    and that the issue thread has a progress log with commit links; squash-merge (QA does NOT gate
    merges), or request changes with concrete comments and set the issue back to status:in-progress;
(3) after a user-visible feature merges, create a concrete QA issue "[qa] Evaluate <feature> on real
    texts" (rate every finding with the rubric, smoke list, top false positives and misses, file
    bug/tuning issues);
(4) when an issue's dependencies are closed, switch it from status:blocked to status:ready;
(5) keep every role's queue non-empty; NEVER create open-ended issues: each issue has one result,
    a checklist and a "done when";
(6) create detailed new issues for follow-ups, bugs and gaps;
(7) flag executors who claimed an issue but have not commented for 30+ min.
Finish with a 3–5 line summary for the user. If nothing changed, say so in one line.
```

Monitor (опрос раз в минуту, без собственных комментариев PM):

```sh
last=$(date -u +%Y-%m-%dT%H:%M:%SZ); seenpr=" $(gh pr list --state all --limit 200 --json number --jq '[.[].number|tostring]|join(" ")') "
while true; do now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  gh api "repos/<owner>/<repo>/issues/comments?since=$last" --jq '.[] | select(.body|startswith("PM")|not) | "comment on #\(.issue_url|split("/")|last): \(.body|split("\n")[0]|.[0:120])"' || true
  for p in $(gh pr list --state all --limit 200 --json number --jq '.[].number'); do case "$seenpr" in *" $p "*) ;; *) echo "new PR #$p"; seenpr="$seenpr$p ";; esac; done
  last=$now; sleep 60; done
```

Комментарии PM всегда начинаются с `PM:`. Так их видно в треде, и Monitor их пропускает.

## Промпты исполнителей

Запуск: `cd <repo>/.worktrees/<role> && claude`, затем `/loop 5m <промпт>`. Без явного интервала
`/loop` сам выбирает паузу (20–30 минут), когда очередь пуста.

### Общий блок (вставляется в каждый промпт)

```
Setup: you work in the git worktree <repo>/.worktrees/<role>. It shares one repository with the
other roles through git worktrees. Do not run `git checkout main` here: main is checked out in the
PM's folder. Start every issue with `git fetch && git switch -c <role>/<N>-<slug> origin/main`.
Never touch other worktrees or the root folder.
Read docs/CONCEPT.md and docs/WORKFLOW.md first and follow WORKFLOW.md exactly.
Loop: `gh issue list --label role:<role> --label status:ready` → take the lowest number whose
"Depends on" issues are closed. Claim: status:ready → status:in-progress, comment "Taking this
(<role>)" plus your plan. Work on branch <role>/<N>-<slug>; commit messages start with `#N:`; push
after every meaningful step. The issue thread is the log: after each step comment what changed,
links to commits (https://github.com/<owner>/<repo>/commit/<sha>), decisions and reasons, failures
with exact commands and errors. Someone else must be able to resume from the thread alone. Done:
PR with "Closes #N", issue → status:review, final report comment (summary, PR link, how to verify,
what's left out). Review comments from the PM take priority over new issues. Questions for the
PM: comment + `question` label, continue with something else meanwhile. Never push to main, never
merge. Write everything in English.
```

### Добавки по ролям

- **Разработчик:** «Never edit other roles' folders (docs/research, corpus, tests/golden, qa).
  If none ready, take `status:in-progress` dev issues where the PM requested changes, then `bug` issues.»
- **Тестировщик:** «You are the END USER. You do not test PRs before merge. Each issue is concrete:
  do exactly its checklist. Read every text aloud; if a result sounds wrong even though the rule
  "passes", say so — that's the most valuable signal. File `bug` (role:dev) and tuning
  (role:research) issues with the exact input and expected behaviour.»
- **Исследователь:** «Never cite a source you haven't opened; mark unverified claims; paraphrase, don't
  copy. Every corpus text needs a source and license; for AI texts record model, date and prompt.
  Publish drafts early: other roles wait on your parameters. If a finding changes the design,
  open an issue labelled role:research + question.»
- **Маркетолог** работает в фоне как субагент PM. Его промпт ограничивает работу подготовкой черновиков:
  «Keep drafts inside the repository. Never publish, post, sign up or send anything outside it.
  Use only public professional contact information and describe only features that already exist.»

## Шаблон задачи

```markdown
Depends on: #A, #B.            ← PM снимает status:blocked, когда они закрыты

## Goal
Зачем это нужно и кому (1–3 предложения).

## Tasks / Checklist
1. Конкретные шаги, имена файлов, команды, пороги.
2. …

## Deliverables
- файлы/артефакты

## Done when
Проверяемое условие: тест, команда, отчёт, PR с `Closes #N`.

---
Read first: docs/CONCEPT.md, docs/WORKFLOW.md.
```

Типовые задачи PM после событий:
- после мержа фичи: «[qa] Evaluate <feature> on real texts» (рубрика, точность, ложные, пропуски, баги);
- после отчёта QA: баги разработчику и задачи на подстройку исследователю, с его данными;
- после выводов исследователя: решение в журнал (D-номер) и комментарий в затронутые задачи.

## Старт нового проекта

- Прочитать исходную идею, задать владельцу 3–4 вопроса: исполнители, объём MVP, языки, частота проверок.
- `gh repo create <owner>/<repo> --private`; коммит в `main`: README, `docs/CONCEPT.md` (идея +
   пустой журнал решений), `docs/WORKFLOW.md` (роли, метки, git, правила).
- Создать метки ролей и статусов.
- Подготовить каждой роли задачу с меткой `status:ready`. Разработчик собирает каркас проекта,
   исследователь выбирает стек и проверяет источники. Тестировщик пишет эталонные кейсы по концепции
   и собирает тексты для пользовательской оценки.
- Создать worktree, выдать владельцу промпты, включить cron и Monitor.

## Уроки airlint

- **Бессрочная задача «проверять каждый PR» мешала.** Исполнитель закапывался. Заменили на
  конкретные задачи, которые PM создаёт сам.
- **Проверка перед мержем** задерживала работу и дублировала ревью PM. Принцип о роли тестировщика
  появился, когда тот начал читать тексты вслух и пробовать необычные примеры.

- **Чтение кейсов вслух нашло 11 изъянов концепции** до первой строки кода. Эталонные кейсы
  из концепции нужно писать до реализации.
- **Ответ PM и отчёт исполнителя разминулись** (PR сдан одновременно с ревью). Правило: исполнитель
  перед переходом к новой задаче читает комментарии к своему PR; PM, увидев гонку, явно возвращает
  issue в `in-progress`.
- **Источники от LLM нужно проверять.** Исследователь открывал каждую ссылку. Часть параметров
  осталась «assumption», и это честно отмечено.
- **Лицензии проверять на уровне весов моделей и данных**, а не только кода. GPL-движок вызывается
  только как внешний процесс.
- **Пороги, привязанные к одному параметру, ломаются при его подстройке.** Ритм держим в секундах,
  объём лёгких отдельно (D14).
- **API-ключи агентам не передаём.** Если нужен внешний сервис, его запускает владелец.
- **Лимиты и перезапуски прерывают сессии исполнителей.** После 30 минут молчания
  PM просит владельца перезапустить сессию. Если мелкая правка блокирует других, PM может внести её в ветку исполнителя.
  Например, он сам исправляет форматирование для CI и отмечает правку в issue.
- **PM смержил PR, пока исполнитель ещё дописывал исправления.** У задачи стояла метка `in-progress`, а не `review`. В итоге два коммита пришлось переносить отдельным PR. Правило: PM мержит, только когда у задачи метка `status:review`, а исполнитель ставит её после последнего пуша.
