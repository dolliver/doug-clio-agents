# <S-id> test plan and results   (Tester; filled as the cases run)

The reproduction first, then **at least 3–5 distinct variations** from the [picker list](../../shared/CHECKS_AND_TESTS.md#edge-cases-pick-3-5-variations). Run each one before AND after the fix and log both with `wt.py evidence`. These rows become the PR body's test table.

| T | Case | Input | Before the fix (output, E-id) | After the fix (output, E-id) | Test name | Kept in repo tests? |
|---|---|---|---|---|---|---|
| T1 | reported bug | `<value>` | <wrong result> (E-<nnn>) | <right result> (E-<nnn>) | `test_…` | yes |
| T2 | boundary: <first / last / exactly full / one over> | | | | | |
| T3 | <empty or None> | | | | | |
| T4 | <other caller of the shared helper> | | | | | |
| T5 | <time zone, rounding, repeat call, other tenant …> | | | | | |
| T6 | full suite + lint | `pytest -q`, `ruff check .` | <baseline> | <output> | all | yes |

**Skipped variations and why:** <e.g. other tenant: the helper runs no query>
**Other bugs found (raised as separate issues, not fixed here):** <#N and one sentence>
