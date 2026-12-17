# <S-id> test plan and results   (box: 2 min; Tester fills results)
| T | Case | Command | Before (E-id) | After (E-id) |
|---|---|---|---|---|
| T1 | reproduces the bug | `pytest -q tests/…::test_…` | fail | pass |
| T2 | edge: <other tenant / DST / empty> | | | |
| T3 | full suite + lint | `pytest -q && ruff check .` | <baseline> | pass |
