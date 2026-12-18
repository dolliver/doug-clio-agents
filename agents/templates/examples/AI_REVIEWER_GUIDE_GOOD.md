<!-- Worked example, invented bug. Must pass: wt.py pr-lint guide <this file> --issue 57 -->
## AI reviewer guide

Issue: #57, "Contacts export puts data in the wrong columns".

### Intent

Make both CSV exports write a file that any CSV parser reads back with the same values. The fix is in the shared helper rather than in the two endpoints, because the fault is in how a row is written. Left out on purpose: names that start with `=` (a possible spreadsheet formula, raised as #61), and streaming large exports.

### Background and evidence

`rows_to_csv()` joined values with commas. On the old code, a contact named `Murphy, Walsh & Co` was read back as four values instead of three, so the email appeared under "phone" (local evidence E1). Reading the callers showed two endpoints that use the helper, contacts and matter parties, so both were wrong (E6). The old test could not catch this: its only name had no comma.

### Files touched

| File | Why |
|---|---|
| `app/exports/csv_writer.py` | `rows_to_csv()` now uses `csv.writer`; the signature and return type are the same |
| `tests/test_exports.py` | six new tests that parse the exported text and compare values |

### Invariants that must hold

- The columns and their order stay `name, email, phone`; importers depend on them.
- `None` is written as an empty cell, never as the text "None".
- Rows arrive already filtered by firm. The helper must not query anything itself.
- Line endings stay `\n`. `csv.writer` defaults to `\r\n`, so the code sets `lineterminator` explicitly.

### What to check

- The `lineterminator="\n"` argument: without it, every line of every export changes.
- The `None` handling: `csv.writer` already writes `None` as empty, but `0` must stay `0`. The old `value or ""` would have turned `0` into an empty cell.
- Whether any other code builds CSV by hand. A search for `",".join` in `app/` found only this helper (E6).

### How to run

```bash
pytest -q tests/test_exports.py      # expect: 6 passed, plus the 1 existing test
# on the running server, after creating a contact named "Murphy, Walsh & Co" with POST /contacts:
curl -s -H 'X-Firm-Id: 1' localhost:8000/contacts/export   # expect: the name in double quotes
pytest -q && ruff check .            # expect: 1 failure, test_reminder_sends_on_weekday, which also fails on main
```

To see the tests catch the bug, restore the old helper with `git checkout origin/main -- app/exports/csv_writer.py`, run the first command (4 failures), then restore the fix with `git checkout HEAD -- app/exports/csv_writer.py`.

### Decisions and references

- Doug chose to fix the shared helper and not only the contacts endpoint, because the parties export had the same fault and the change is the same size.
- The formula question became its own issue, #61, because it needs a product decision: escaping `=` changes the exported name.
- Checks were run at commit `3f9c1ab27d40`.

### Evidence summary

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E1 | Created a contact named `Murphy, Walsh & Co` through the API on the old code, exported it and parsed the row | `['Murphy', ' Walsh & Co', email, phone]` | The bug is real: four values under three headings |
| E6 | Searched `app/` for callers of `rows_to_csv` and for `",".join` | 2 callers, `contacts.py` and `matters.py`; no other hand-built CSV | One fix in the helper covers every export |

— Claude Developer (AI)
