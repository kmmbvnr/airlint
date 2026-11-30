# Team workflow

Three executors work in parallel. Each is a separate Claude session. A project manager (PM)
session reviews their work and creates new issues.

| Role | Label | Owns |
|---|---|---|
| Developer | `role:dev` | `src/`, `tests/` (unit), CI, packaging |
| Tester (QA) | `role:qa` | Uses airlint as an end user on real texts and judges the output: are findings right, useful, clearly worded? `tests/golden/`, `qa/`, evaluation reports, bug and tuning issues |
| Researcher | `role:research` | `docs/research/`, `corpus/`, parameter tables |
| PM | — | issues, reviews, merges, `docs/` top level |

## Picking up work

1. List your queue: `gh issue list --label role:<you> --label status:ready`.
   Take the lowest-numbered issue whose dependencies ("Depends on") are closed.
2. Claim it: swap `status:ready` for `status:in-progress` and comment `Taking this (<role>)`.
   All sessions share one GitHub account, so labels and comments are the only way to claim.
   Do not take an issue someone else marked `status:in-progress`.
3. Work on a branch `<role>/<issue-number>-<slug>`, e.g. `dev/4-air-tank`.
4. Open a PR with `Closes #N` in the body. Add label `status:review` to the **issue**.
5. Leave a report comment on the issue: what was done, how to check it, open questions.

## The issue is the log

The issue thread is the project's memory. Any session (or a new person) must be able to
rebuild the context from the issue alone, without the chat that produced the work.

- On claim: comment your plan (3–6 bullets) and any assumptions.
- While working: after each meaningful step, comment what changed, with **links to the commits**
  (`https://github.com/kmmbvnr/airlint/commit/<sha>`) and to files/lines on the branch.
  Push often; never keep work only locally.
- Decisions: when you choose between options, write the choice and the reason in the issue.
- Problems: write what failed, the exact command and the error output.
- On finish: a final report comment: summary, PR link, how to verify (commands), what is left
  out, follow-up ideas.
- Commit messages reference the issue: `#N: <what changed>`.
- Resuming someone else's issue: read the whole thread, the linked commits and the PR first.

## Review

- The PM reviews every PR. Outcomes:
  - **approved**: PM merges (squash) and the issue closes.
  - **changes requested**: PM comments, sets the issue back to `status:in-progress`.
    The executor fixes it in the same PR.
- Developer PRs are merged by the PM on code review + green CI + the issue's acceptance tests.
  QA does **not** gate merges.
- Questions to the PM: comment on the issue and add label `question`. The PM answers there.

## QA = the end user

QA's job is to answer "how well does the linter work for a writer?", not "does the PR pass".
After each user-visible feature lands on `main`, the PM opens a concrete QA issue
"[qa] Evaluate <feature> on real texts" with a checklist. QA runs the released `main` on real
texts, reads every finding aloud, and rates it with the rubric in `qa/RUBRIC.md` (useful / false
positive / right place but bad message / missed). Results go into `qa/reports/` plus `bug`
(role:dev) and tuning (role:research) issues with the exact text and expected behaviour.

## Rules

- Every issue is concrete and closeable: one result, a checklist, a clear "done when".
  No open-ended or "ongoing" issues. When you finish one, take the next from your queue.
  The PM keeps every queue filled.

- Never push to `main` directly. Never force-push someone else's branch.
- Keep PRs small: one issue, one PR.
- Do not commit corpus texts without a license/source line in the manifest.
- Write issues, PRs, comments, code and docs in English. Test texts are Russian.
