# Small Task (bug fix, small addition: the default)

Back to [AGENTS.md](../../AGENTS.md). One screen version → [QUICK_RUN_SHEET](QUICK_RUN_SHEET.md).

## Mode gate (the first message of every task)
> **Small task, fast feature or full project?** Small = one issue, one worktree, one PR: 5 min research, your go, 5–10 min to fix and test, then PR and review in the background. Fast feature = one small, low-risk addition: 5 min to a suggestion, your go, 5 min to build ([NEW_FEATURE_FAST](NEW_FEATURE_FAST.md)). Full = discovery, numbered decisions, a plan in batches, a tracker, hours to days. **Recommend: small task** (we're timeboxed).

Use the full process ([FULL_PROJECT](../full-project/FULL_PROJECT.md)) only when Doug asks, or when the task **grows** (several PRs, product decisions, many modules): then put a decision on Pending (a: narrow and stay small, b: switch to full project).

## The clock (fits a 1-hour interview)
| Stage | Box | What happens |
|---|---|---|
| **1. Research** | 5 min | In parallel: a Researcher finds the cause and 2–3 possible fixes; a Tester reproduces it on the real API with 3–5 variations and checks the impact. Ends with one short suggestion to Doug |
| **Doug's go** | clock stops | One decision, with a recommendation. Ask a blocking question by minute 1–2; don't save it for the end |
| **2. Execute** | 5 min, 10 at most | Failing test → smallest fix → the same variations again → full suite and lint |
| **3. PR and review** | no fixed limit, but quick | Subagents write and lint the PR, then a fresh Reviewer checks it, until APPROVED. Meanwhile the Main Session stays free and the next task's research starts |

- **Every step still happens, with its file** (TRACKER, EVIDENCE, TEST_PLAN, DECISIONS, REVIEW). Go faster by working in parallel, writing less and deciding sooner, never by skipping proof.
- **Decide small, easily undone things yourself** and tell Doug in one line. Ask about scope, data, permissions or anything hard to undo.
- **Show each step:** one line to Doug when it happens, with the clock and the file that proves it, like the [nine lines](NEW_FEATURE_FAST.md#show-every-step).
- **Out of time?** Stop, say in two lines what is proved and what isn't, and offer: a) 5 more minutes, b) a smaller fix, c) park. Never call something fixed without the "after" run.
- The one-off repo setup ([PROJECT_SETUP](../PROJECT_SETUP.md)) comes before the first clock.

## What "small" skips, and what it never skips
A small task skips only the big-project overhead: discovery write-ups, the initiative folder and its planning/tracking files, large test plans. **Every PR still goes through the full cycle:** validate → worktree → failing test → fix → checks → commit → push → PR body + AI reviewer guide + engineering details → **Claude Reviewer** until APPROVED → Doug's ack → merge → verify. Skip a step only when Doug says so for that task.

## Do (same standards as big projects; each rule lives at its link)
1. **Investigate and find the root cause fast,** on latest `origin/<default branch>` → [WORKTREES](../shared/WORKTREES.md).
2. **Validate first:** reproduce, impact, perspective as a Pending item; no code until Doug acks → [VALIDATE_FIRST](../shared/VALIDATE_FIRST.md).
3. **Debate first:** nothing new starts without Doug's go. Say what you found in a few lines (cause, evidence, planned fix). Ask before building if the fix is bigger than expected → [DECISIONS](../shared/DECISIONS.md).
4. **Worktree, port and lease** → [WORKTREES](../shared/WORKTREES.md).
5. **Local checks, commit, push, Python rules** → [CHECKS_AND_TESTS](../shared/CHECKS_AND_TESTS.md).
6. **Test 3–5 variations besides the reproduction,** before and after the fix, **on the real API as well as in tests** ([EVIDENCE](../shared/EVIDENCE.md)); report any other bug you find as a separate issue → [picker list](../shared/CHECKS_AND_TESTS.md#edge-cases-pick-3-5-variations).
7. **Raise the PR** (body and two comments that make sense without our folder; `pr-lint` before posting, `pr-check` PASS after) → [PR_PROCESS](../shared/PR_PROCESS.md). Small tasks have no batches: tell Doug each PR is ready.
8. **Review loop, mandatory:** after `pr-check` PASS, post `## Ready for review (round 1)` and start a fresh Claude Reviewer right away, one PR at a time. Each round = one summary verdict + a thread for every finding (`wt.py review-post`). **One round by default; a second only after CHANGES REQUESTED** → [REVIEW_LOOP](../shared/REVIEW_LOOP.md).
9. **Merge gate:** Reviewer APPROVED + CI green + Doug's ack → [MERGE_GATE](../shared/MERGE_GATE.md).
10. **Verify** after merge (main green, the reproduction now passes on main) and report with evidence.
11. **The Main Session orchestrates, subagents do the work, in parallel** → [ORCHESTRATION](../shared/ORCHESTRATION.md) · [SESSIONS](../shared/SESSIONS.md). Briefs → [templates/SUBAGENT_BRIEF.md](../templates/SUBAGENT_BRIEF.md) (skip the initiative-only items).

## Don't (reserved for big projects)
- No handoff, specs or audit; the project folder's short files are enough.
- No discovery write-ups. If something needs deciding, put a compact 5-part decision on Pending.
- No feature flag unless the change is user-visible and unfinished, or Doug asks.

## Where things go
- The **PR body, AI reviewer guide and engineering details** are the record on GitHub.
- **Project folder** (in the main checkout so every task is visible in one place; git-excluded, never committed; created by `wt-up`): `/workspaces/<repo>/projects/<initiative>--<worktree-slug>/`, e.g. `issue-02--issue-02-tenant-leak/`, with `SUMMARY.md` (problem, evidence, impact, decision, fix, PR), `FINDINGS.md`, `TEST_PLAN.md` (cases + the last result of each), `TRACKER.md` (append-only history, one line per event: [format](../templates/TRACKER.md)), `REVIEW.md` (verdicts), `EVIDENCE.md` (findings only), `evidence_tracking_log.md` (every run, automatic) + `evidence/` ([EVIDENCE](../shared/EVIDENCE.md)). Short but in full sentences (findings explained, then the ID); written **as you go** by the Researcher/Tester/Developer, not at the end. Templates: [templates/small-task/](../templates/small-task/SUMMARY.md). The Master keeps `projects/INDEX.md`. Doug may copy the folder into the repo at the end.
- Session status lives in `<repo>/agent-control/sessions/<id>/STATUS.md`.
- Out of context mid-task: write branch, worktree, port, PR and next step to STATUS.md, so another session can continue from that and the PR.
