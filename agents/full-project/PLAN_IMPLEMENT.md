# Plan, implement, test, close

Back to [FULL_PROJECT](FULL_PROJECT.md). **When:** discovery is settled and Doug says "plan" or "start implementing". Part B is the same process small tasks use, via [shared/](../README.md).

## Part A: write the plan
- **A1 Before writing:** re-read 01–03; re-check against latest `origin/<default branch>`; investigate what's still open, read-only.
- **A2 `04_PLAN.md`:** PRs by phase and batch (a **batch** = PRs merged and tested together; a **phase** = a delivery milestone). PR index `P<phase>-<batch><n>`: title, depends on / stacked on, spec, tests, flag, rollout. Stack where needed, keep separate where possible, mark what runs in parallel. User-visible unfinished UI goes behind a feature flag. Rollout: dev/staging first; list every step that needs a production action or Doug.
- **A3 Specs `specs/<phase>_<area>.md`:** all reasoning and step-by-step instructions (files, functions, signatures, migrations, config keys, edge cases) so a Developer with no context can execute; acceptance criteria per PR; shared names in `06_DESIGN_CONTRACT.md`, never redefined.
- **A4 Test plan `TEST_PLAN.md`:** numbered `T-001…` for happy paths, edge cases, failure modes, grouped per PR/batch/phase; each with steps, expected result, API or UI, auto vs needs Doug. Order it so agents get as far as possible alone and Doug's steps come at the end. Also list the unit/integration tests and evals each PR must add.
- **A5 Tracker `TRACKER.md`:** append-only history from day one: issue, decisions, then every test run, change, PR, review and merge ([format](../templates/TRACKER.md)). Current state stays out of it: last results in TEST_PLAN, open bugs `B-…` and questions in 00_HANDOFF.
- **A6 Audit (run at the end) `REVIEW.md` (audit section):** security, tenant isolation, performance, concurrency, data design and indexes, money/date handling. Don't over-provision.
- **A7 Finish:** every file links to every other; IDs unique. **Fresh Claude Reviewer scrutiny of the full plan** until no open findings (small agreeable fixes applied with a notice; direction changes go to Doug). Give Doug the file list and open questions. Once he accepts, write `00_HANDOFF.md` with the resume prompt.

## Part B: implementation process
- **B0 Hand-over live:** after every meaningful step update 00_HANDOFF and add the TRACKER row (`wt.py track`; most commands add their own).
- **B1 Orchestration:** the Main Session orchestrates; subagents build, test, review, watch ([ORCHESTRATION](../shared/ORCHESTRATION.md)). **Debate first:** new work starts after Doug's go. **Final solution over interim patches** for non-urgent work: design the end state, have it reviewed, then implement. Decisions → [DECISIONS](../shared/DECISIONS.md), considering park/drop. Every subagent gets a full brief.
- **B2 Latest code, worktrees, leases** → [WORKTREES](../shared/WORKTREES.md). One Developer per worktree; parallel within a batch where independent.
- **B3 Local checks, commit, push** → [CHECKS_AND_TESTS](../shared/CHECKS_AND_TESTS.md).
- **B4 Raising a PR** → [PR_PROCESS](../shared/PR_PROCESS.md). The AI reviewer guide may cite D/S/T/R ids and initiative files; the body never does. Record it with `wt.py update <key> pr=<url>`, which adds the tracker row. Raise PRs as soon as each is ready.
- **B5 Batch ready:** tell Doug "Batch <id> ready for review"; continue with the next batch.
- **B6 Review cycle** → [REVIEW_LOOP](../shared/REVIEW_LOOP.md): Developer ↔ fresh Reviewer, rounds until APPROVED with nothing open; log rounds in `review/<pr#>.md`.
- **B7 Merge gate and merge queue** → [MERGE_GATE](../shared/MERGE_GATE.md). One background Claude Merge helper owns the queue, in the order agreed with Doug; fix helpers never merge.
- **B8 Bugs from a test session:** group related bugs into PRs meaningfully; never everything in one PR.

## Part C: testing as we go
Testers get briefs with T-ids, worktree/port, PRs under test and where to write. Run per PR, batch and phase; automate first; Doug only where automation can't; evidence per T-id in `tests/runs/`; failures → `B-…` as a NOTE row in the tracker and in 00_HANDOFF → B8; check regressions ([CHECKS_AND_TESTS](../shared/CHECKS_AND_TESTS.md)).

## Part D: close
Run the audit (A6) and raise PRs for what Doug accepts; final README status; `wt-down` every worktree; remind Doug to rotate any credential shared outside the secret store.
