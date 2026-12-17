# Evidence: <S-id>   (append-only; written by `agents/scripts/wt.py evidence`, never by hand)

Every claim cites an entry here (E1, E2 …). Full outputs live in `evidence/E<n>-<slug>.txt`. Secrets are redacted by the helper.

<!-- example entry
## E<n> · 2026-12-18T10:02:11Z · Tester · fix/12-tz@a1b2c3d
**Claim:** deadline is one day early for UTC-8 firms
**Command:** `pytest -q tests/test_deadlines.py::test_utc_minus_8`
**Result:** exit 1 (FAIL)
**Output (last lines; full: evidence/E1-deadline-is-one-day-early.txt):**
```
E   assert date(2026, 3, 31) == date(2026, 4, 1)
1 failed in 0.21s
```
-->
