# <S-id> test plan   (the items, and the last result of each)

Back to [SMALL_TASK](../../small-task/SMALL_TASK.md). Every earlier run is in [TRACKER](../TRACKER.md); the before/after table is in EVIDENCE.md.

The reproduction first, then **at least 3–5 distinct variations** from the [picker list](../../shared/CHECKS_AND_TESTS.md#edge-cases-pick-3-5-variations), with another tenant and an invalid input among them. Run each one before AND after the fix: on the real API (`wt.py fresh` + `wt.py api`) and as a test (`wt.py evidence --expect fail|pass --test T2`).

| T | Case | Request or input, and the right answer | Test name (kept in the repo?) | Last result | When (UTC) | Commit | Evidence |
|---|---|---|---|---|---|---|---|
| T1 | reported bug | `<request>`; right answer: <value> | `test_…` (yes) | FIXED (after the fix, RUN-3) | <time> | <sha> | E1, L9 |
| T2 | boundary: <first / last / exactly full / one over> | | | not run yet | | | |

- **You write** the first four columns: add a planned item with the next T-id and `not run yet`. Ids are permanent.
- **`wt.py` writes** the last four and overwrites them on each run. It finds the item by `--test T2`, else by the same `--case` name (a test: the same command), else it adds a new one with the next free id. To re-run an item under another name, pass `--test`. Never type a result: `wt.py check` fails if it has no row in TRACKER.md.

**Skipped variations and why:** <e.g. other tenant: the helper runs no query>
**Other bugs found (raised as separate issues, not fixed here):** <#N and one sentence>
