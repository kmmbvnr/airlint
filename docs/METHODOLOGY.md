# Методология: PM-агент и параллельные Claude-исполнители через GitHub issues

Документ можно переносить в другие проекты. Он описывает, как один Claude-PM ведёт проект, а несколько
Claude-исполнителей (разработчик, тестировщик, исследователь, маркетолог) работают параллельно.
Связь между ними идёт только через git и GitHub issues. Методология сложилась на проекте airlint;
раздел «Уроки» объясняет, почему правила именно такие.

## 1. Принципы

1. **Issue — это и задача, и журнал.** Всё, что нужно для работы, лежит в issue и в репозитории,
   а не в чате. Любая сессия (или человек) восстанавливает контекст по треду: план, шаги со ссылками
   на коммиты, решения с причинами, ошибки с командами.
2. **Каждая задача конкретная и закрываемая.** Один результат, чек-лист, «готово, когда…».
   Бессрочных задач («ongoing», «следить за PR») нет. Исполнитель закрыл задачу и взял следующую.
3. **PM держит очереди непустыми.** У каждой роли всегда есть хотя бы одна задача `status:ready`.
4. **PM принимает решения и записывает их.** Спорные места решает PM, решения попадают
   в журнал решений (`docs/CONCEPT.md → Decisions log`) с номером (D1, D2…) и источником данных.
   Решение в журнале важнее исходного текста задачи.
5. **Тестировщик — это конечный пользователь, а не шлагбаум перед мержем.** PM мержит сам
   по ревью кода, CI и критериям задачи. Тестировщик оценивает смерженную фичу на реальных данных
   и заводит баги и задачи на подстройку.
6. **Данные важнее мнений.** Пороги и параметры меняются, только когда есть измерение
   (отчёт тестировщика, источник исследователя).

## 2. Роли

| Роль | Метка | Владеет | Результат задачи |
|---|---|---|---|
| PM (эта сессия) | — | issues, ревью, мерж, `docs/` верхнего уровня, журнал решений | решения, новые задачи, мержи |
| Разработчик | `role:dev` | `src/`, `tests/` (unit), CI, пакет | PR с кодом и тестами |
| Тестировщик | `role:qa` | `tests/golden/`, `qa/` | эталонные кейсы, отчёты оценки, баги |
| Исследователь | `role:research` | `docs/research/`, `corpus/` | проверенные источники, параметры с источниками, корпус |
| Маркетолог (субагент PM) | `role:marketing` | `docs/marketing/` | план продвижения, черновики (ничего не публикует) |

Метки статуса: `status:ready` → `status:in-progress` → `status:review` (или `status:blocked`).
Дополнительно: `question` (нужен ответ PM), `bug`.

## 3. Git

- **Один репозиторий, git worktree на роль.** PM сидит в корне на `main`; исполнители в
  `.worktrees/<role>` (в `.git/info/exclude` добавлено `.worktrees/`):
  ```sh
  git worktree add --detach .worktrees/dev origin/main   # и так же qa, research, marketing
  ```
  `main` занят корнем, поэтому исполнители каждую задачу начинают новой веткой от `origin/main`:
  `git fetch && git switch -c <role>/<N>-<slug> origin/main`.
- **Ветки:** `<role>/<issue>-<slug>`. **Коммиты:** `#N: что изменилось`.
- **PR:** один issue — один PR, в теле `Closes #N`. Мерж — squash, делает только PM.
- **Нельзя:** пушить в `main` исполнителям; force-push чужой ветки; мержить свой PR.
  Свою ветку после ребейза — только `--force-with-lease`.
- **Ребейз после каждого мержа зависимостей.** Если задача опирается на ещё не смерженный PR,
  исполнитель ответвляется от его ветки и ребейзится на `main` после мержа.
- PM ревьюит PR в отдельном временном worktree (`git worktree add --detach <scratch>/prN origin/<branch>`),
  гоняет тесты и проверяет фичу руками, потом удаляет worktree.

## 4. Цикл PM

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

## 5. Промпты исполнителей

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
- **Маркетолог (запускается PM как фоновый субагент):** «Do NOT publish, post, sign up or send
  anything outside the repo. Drafts only. Contacts: public professional info only. Don't claim
  features that don't exist yet.»

## 6. Шаблон задачи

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

## 7. Старт нового проекта

1. Прочитать исходную идею, задать владельцу 3–4 вопроса: исполнители, объём MVP, языки, частота проверок.
2. `gh repo create <owner>/<repo> --private`; коммит в `main`: README, `docs/CONCEPT.md` (идея +
   пустой журнал решений), `docs/WORKFLOW.md` (роли, метки, git, правила).
3. Создать метки ролей и статусов.
4. Первая волна задач: каркас (dev), выбор стека и проверка источников (research), эталонные кейсы
   из концепции и набор для пользовательской оценки (qa). У каждой роли есть задача `status:ready`.
5. Создать worktree, выдать владельцу промпты, включить cron и Monitor.

## 8. Уроки airlint

- **Бессрочная задача «проверять каждый PR» мешала.** Исполнитель закапывался. Заменили на
  конкретные задачи, которые PM создаёт сам.
- **QA как шлагбаум тормозил мерж** и дублировал ревью PM. Пользу дали чтение вслух и нестандартные
  входы, то есть взгляд пользователя. Отсюда принцип 5.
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
- **Сессии исполнителей останавливаются** (лимиты, перезапуски). PM отмечает молчание больше 30 минут
  и просит владельца перезапустить. Мелкую механическую правку, которая блокирует других
  (например, форматирование для CI), PM может сделать в чужой ветке сам и записать это в issue.
