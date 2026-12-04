# Team workflow

Executors work in parallel in separate role sessions and worktrees. A project manager (PM)
session reviews their work and creates new issues.

| Role | Label | Owns |
|---|---|---|
| Developer | `role:dev` | `src/`, `tests/` (unit), CI, packaging |
| Tester (QA) | `role:qa` | Uses airlint as an end user on real texts and judges the output: are findings right, useful, clearly worded? `tests/golden/`, `qa/`, evaluation reports, bug and tuning issues |
| Researcher | `role:research` | `docs/research/`, `corpus/`, parameter tables |
| Marketing | `role:marketing` | Launch drafts in `docs/marketing/` and assigned public-facing copy. The owner controls external publication. |
| PM | — | issues, reviews, merges, `docs/` top level |

## Scope and decisions

Anyone may investigate read-only and open proposals. Before editing code, docs or fixtures, or doing release work, identify the GitHub issue and its PM-authorized scope. A PM-authored or PM-triaged ready issue with scoped acceptance criteria is sufficient. Executors choose how to implement and commit within scope. If the work expands, record the proposed change and obtain the PM decision in the issue before the additional edits. Urgent fixes follow the same rule. For an owner-authorized release, the PM records the target and authorization in the release issue before publishing.

Issues are the canonical living specification. Keep the current behaviour in the issue body or a clearly linked decision comment. Link dependencies, the implementation PR and validation. Mark superseding decisions in both directions and retain the history. CONCEPT, research and parameter documents provide context and measurements.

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
- The PM decides whether to merge based on code review, CI and acceptance checks. For a
  reproducible bug, QA can independently replay the original input and controls on the PR head.
  Record the tested SHA and verdict. A failed check on a claimed PR goes back to the developer
  as `status:in-progress` for rework in the same PR. After PM triage, a new, unclaimed actionable bug goes into
  the developer queue with `bug`, `role:dev` and `status:ready`.
- Questions to the PM: comment on the issue and add label `question`. The PM answers there.

## QA = the end user

QA evaluates how well the linter works for a writer.
After each user-visible feature lands on `main`, the PM opens a concrete QA issue
"[qa] Evaluate <feature> on real texts" with a checklist. QA runs the integrated revision on `main` on real
texts, reads every finding aloud, and rates it with the rubric in `qa/RUBRIC.md` (useful / false
positive / right place but bad message / missed). Results go into `qa/reports/` plus `bug`
(role:dev) and tuning (role:research) issues with the exact text and expected behaviour.

## Rules

- Every issue is concrete and closeable: one result, a checklist, a clear "done when".
  No open-ended or "ongoing" issues. When you finish one, take the next from your queue.
  The PM adds ready work when there is a concrete assignment.

- Never push to `main` directly. Never force-push someone else's branch.
- Keep PRs small: one issue, one PR.
- Do not commit corpus texts without a license/source line in the manifest.
- Use English for issues, PRs, comments, code and docs unless the assignment specifies another language. Test texts use the language under evaluation.
