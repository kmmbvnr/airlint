# Team workflow

Three executors work in parallel. Each is a separate Claude session. A project manager (PM)
session reviews their work and creates new issues.

| Role | Label | Owns |
|---|---|---|
| Developer | `role:dev` | `src/`, `tests/` (unit), CI, packaging |
| Tester (QA) | `role:qa` | `tests/golden/`, `qa/`, bug reports, evaluation reports |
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

## Review

- The PM reviews every PR. Outcomes:
  - **approved**: PM merges (squash) and the issue closes.
  - **changes requested**: PM comments, sets the issue back to `status:in-progress`.
    The executor fixes it in the same PR.
- Developer PRs that change behaviour also need a QA pass: QA comments `QA: pass` or files a bug.
- Questions to the PM: comment on the issue and add label `question`. The PM answers there.

## Rules

- Never push to `main` directly. Never force-push someone else's branch.
- Keep PRs small: one issue, one PR.
- Do not commit corpus texts without a license/source line in the manifest.
- Write issues, PRs, comments, code and docs in English. Test texts are Russian.
