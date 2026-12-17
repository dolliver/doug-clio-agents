# Local checks, committing, pushing, testing (Python)

Back to [AGENTS.md](../../AGENTS.md). Roles: **Claude Developer** (checks before PR), **Claude Tester** (runs and evidences tests).

## Goal: CI green on the first push
1. **Failing test first** that captures the bug or new behaviour. Run it; show it fails for the right reason.
2. Smallest fix. That test passes.
3. Run what CI would run, scoped and in parallel where possible:

   Full suite, single test, coverage, lint, types, pre-commit: commands in [PROJECT_SETUP §5](../PROJECT_SETUP.md). Compare with the worktree baseline (`.wt/baseline.txt`): no new failures.

4. **Never bypass hooks** (`--no-verify`) on anything that gets pushed. If a check fails in code you didn't touch: re-run it alone; run it on a clean `origin/main` worktree; if it fails on main too, stop and report to Doug with the evidence.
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
1. **Automate first.** Unit/integration tests via pytest; API cases from the shell against the worktree's port ([PROJECT_SETUP §4](../PROJECT_SETUP.md)); data from fixtures or seed scripts, not by hand.
2. **Doug only where automation can't** (a login, a secret): stop at that step, say what's needed, continue right after.
3. **Report with evidence** (E-ids via `wt.py evidence`, [EVIDENCE](EVIDENCE.md)): what ran (command), result (pass / fail / blocked), output snippet. No evidence = "not verified", never "passed".
4. **Coverage in the code, not only in the run:** each PR adds or extends the tests that keep covering the behaviour in CI.
5. Check for **regressions** in neighbouring use cases and list the risks.
6. Cover edge cases next to the fix (empty, None, boundary, other tenant, DST day), not the whole world.
