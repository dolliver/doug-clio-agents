# Small Task (bug fix, small addition: the default)

Back to [AGENTS.md](../../AGENTS.md). One screen version → [QUICK_RUN_SHEET](QUICK_RUN_SHEET.md).

## Mode gate (the first message of every task)
> **Small task or full project?** Small = one issue, one worktree, one PR, ~20–30 min. Full = discovery, numbered decisions, a plan in batches, a tracker, hours to days. **Recommend: small task** (we're timeboxed).

Use the full process ([FULL_PROJECT](../full-project/FULL_PROJECT.md)) only when Doug asks, or when the task **grows** (several PRs, product decisions, many modules): then put a decision on Pending (a: narrow and stay small, b: switch to full project).

## What "small" skips, and what it never skips
A small task skips only the big-project overhead: discovery write-ups, the initiative folder and its planning/tracking files, large test plans. **Every PR still goes through the full cycle:** validate → worktree → failing test → fix → checks → commit → push → PR body + AI reviewer guide + engineering details → **Claude Reviewer** until APPROVED → Doug's ack → merge → verify. Skip a step only when Doug says so for that task.

## Do (same standards as big projects; each rule lives at its link)
1. **Investigate and find the root cause fast,** on latest `origin/main` → [WORKTREES](../shared/WORKTREES.md).
2. **Validate first:** reproduce, impact, perspective as a Pending item; no code until Doug acks → [VALIDATE_FIRST](../shared/VALIDATE_FIRST.md).
3. **Debate first:** nothing new starts without Doug's go. Say what you found in a few lines (cause, evidence, planned fix). Ask before building if the fix is bigger than expected → [DECISIONS](../shared/DECISIONS.md).
4. **Worktree, port and lease** → [WORKTREES](../shared/WORKTREES.md).
5. **Local checks, commit, push, Python rules** → [CHECKS_AND_TESTS](../shared/CHECKS_AND_TESTS.md).
6. **Raise the PR** (body for leaders/PMs, two engineering comments) → [PR_PROCESS](../shared/PR_PROCESS.md). Small tasks have no batches: tell Doug each PR is ready.
7. **Review loop, mandatory:** post `## Ready for review (round 1)` and start a fresh Claude Reviewer right away, one PR at a time. **One round by default; a second only after CHANGES REQUESTED** → [REVIEW_LOOP](../shared/REVIEW_LOOP.md).
8. **Merge gate:** Reviewer APPROVED + CI green + Doug's ack → [MERGE_GATE](../shared/MERGE_GATE.md).
9. **Verify** after merge (main green, the reproduction now passes on main) and report with evidence.
10. **The Main Session orchestrates, subagents do the work, in parallel** → [ORCHESTRATION](../shared/ORCHESTRATION.md) · [SESSIONS](../shared/SESSIONS.md). Briefs → [templates/SUBAGENT_BRIEF.md](../templates/SUBAGENT_BRIEF.md) (skip the initiative-only items).

## Don't (reserved for big projects)
- No initiative folder, handoff, tracker, test plan file, specs or audit.
- No discovery write-ups or `D-xx` files. If something needs deciding, put a compact 5-part decision on Pending.
- No feature flag unless the change is user-visible and unfinished, or Doug asks.

## Where things go
- The **PR body, AI reviewer guide and engineering details** are the record on GitHub.
- **Project folder** (in the main checkout so every task is visible in one place; git-excluded, never committed; created by `wt-up`): `/workspaces/<repo>/projects/small/<S-id>--wt-<dir>--<branch>/`, e.g. `S1-issue-02-tenant-leak--wt-02--fix-02-tenant-leak/`, with `SUMMARY.md` (problem, evidence, impact, decision, fix, PR), `FINDINGS.md`, `TEST_PLAN.md` (cases + results), `REVIEW.md` (verdicts), `EVIDENCE.md` + `evidence/` (every claim, via `wt.py evidence`; [EVIDENCE](../shared/EVIDENCE.md)). Short; **2 min each**; written **as you go** by the Researcher/Tester/Developer, not at the end. Templates: [templates/small-task/](../templates/small-task/SUMMARY.md). The Master keeps `projects/INDEX.md`. Doug may copy the folder into the repo at the end.
- Session status lives in `/workspaces/wt/_control/sessions/<id>/STATUS.md`.
- Out of context mid-task: write branch, worktree, port, PR and next step to STATUS.md, so another session can continue from that and the PR.
