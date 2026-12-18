# Local checks, committing, pushing, testing (Python)

Back to [AGENTS.md](../../AGENTS.md). Roles: **Claude Developer** (checks before PR), **Claude Tester** (runs and evidences tests).

## Goal: CI green on the first push
1. **Failing test first** that captures the bug or new behaviour. Run it; show it fails for the right reason.
2. Smallest fix. That test passes.
3. Run what CI would run, scoped and in parallel where possible:

   Full suite, single test, coverage, lint, types, pre-commit: commands in [PROJECT_SETUP §5](../PROJECT_SETUP.md). Compare with the worktree baseline (`.wt/baseline.txt`): no new failures.

4. **Never bypass hooks** (`--no-verify`) on anything that gets pushed. If a check fails in code you didn't touch: re-run it alone; run it on a clean `origin/<default branch>` worktree; if it fails on main too, stop and report to Doug with the evidence.
5. Don't weaken or delete a test to get green. If a test is wrong, say why and put it on Pending.
6. Read `.github/workflows/` once per repo to know what CI runs; run locally whatever is cheap. If CI catches something this list missed, add it here.

## Commit and PR title
- Conventional commits: `type(scope): subject`, type in feat, fix, chore, ci, test, docs, refactor, perf, build, revert, style. Nothing before the type; ≤72 chars; lowercase subject, no trailing period. One logical change per commit, referencing the issue.
- Push as a background task when checks are slow; wait for its exit code; never kill a push mid-hook.

## Python house rules
- Type hints on new and changed functions. Small, readable diffs that follow the repo's style.
- **Money:** `Decimal`, never float; explicit rounding (`quantize`, the repo's rule); keep the currency with the amount.
- **Dates:** time-zone-aware `datetime` (`zoneinfo`), store UTC, convert at the edges. Deadlines: end of day, weekends/holidays, DST, the user's time zone.
- **Tenant scoping:** every query and endpoint filters by tenant/firm/account. A missing filter is a data leak: P1.
- **Security:** no secrets in code or logs; validate input; parameterised SQL; least privilege; no PII in errors.
- **Legal/audit:** keep history where the repo does; never silently drop or overwrite records.
- Errors fail loudly with a clear message; no bare `except`. New dependencies only with Doug's go.

## Testing: run it, don't just plan it
1. **Automate first.** Unit/integration tests via pytest; **and the real API, always**: `wt.py fresh` + `wt.py api`, before and after ([EVIDENCE](EVIDENCE.md#how)). Unit tests alone don't show that the running app is fixed. Data from fixtures or seed scripts, not by hand.
2. **Doug only where automation can't** (a login, a secret): stop at that step, say what's needed, continue right after.
3. **Report with evidence** ([EVIDENCE](EVIDENCE.md)): what ran, the verdict in words (BUG REPRODUCED, FIXED, UNCHANGED …), the lines that show it. No evidence = "not verified", never "passed".
4. **Coverage in the code, not only in the run:** each PR adds or extends the tests that keep covering the behaviour in CI.
5. Check for **regressions** in neighbouring use cases and list the risks.
6. Cover edge cases next to the fix, not the whole world: see below.

## Edge cases: pick 3-5 variations
A small task needs the **reproducing test plus at least 3–5 distinct variations**. Distinct means a different way to fail, not the same case with another value. Pick those that fit this bug:
- **Boundaries:** first, last, exactly full, one over (page, limit, date range)
- **Empty or `None`:** no rows, missing field, zero
- **Invalid input:** negative, wrong type, too long: a clear error, not a crash
- **Other tenant:** another firm's data stays invisible
- **Other callers** of the shared helper you changed (`grep` for them)
- **Time zone and DST:** behind and ahead of UTC, the day the clocks change, month end
- **Rounding and currency:** half cents, many small lines, a currency without cents
- **Repeat call:** the same request or job twice
- **Permissions:** a lower role, a blocked user

How:
1. Run every variation **before and after** the fix: on the real API (`wt.py api --phase before|after`; the old code runs in a temporary worktree, so no stashing) and as a test (`wt.py evidence --expect fail|pass`). Cover the reported flow end to end (create → act → read), another tenant and an invalid input. A case that already passed before is still useful; say that it guards existing behaviour.
2. Add them to the repo's tests where they have lasting value (usually all; parametrise). Note one-off checks as such in TEST_PLAN.md, which shows the last result per item; every run is a row in TRACKER.md.
3. Say why an obvious one was skipped, e.g. "other tenant: the helper runs no query".
4. **A variation that exposes another bug is not fixed silently.** Report it to Doug as a separate issue (title, example, evidence) and mention it in the PR under "Found on the way".
