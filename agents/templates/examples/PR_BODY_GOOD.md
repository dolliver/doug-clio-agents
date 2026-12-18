<!-- Worked example, invented bug (not from any real repo). The level to aim for on a SMALL fix. Rules: ../../shared/PR_PROCESS.md. Must pass: wt.py pr-lint body <this file> --issue 57 -->
Closes #57

**Complexity:** S · **Risk:** M · **Value:** M · **Reversible:** Yes

## Human, read this

When a firm exported its contacts to CSV, any contact with a comma in the name came out broken. "Murphy, Walsh & Co" was written as two columns, "Murphy" and "Walsh & Co", so that row had four values under three headings and the email address landed in the phone column. People only found out after importing the file into their mailing tool. In the seeded demo firm, 9 of 120 contacts are affected, mostly companies and "Surname, First name" entries.

This PR makes the export quote names properly, so each contact is one row with the right values in the right columns. It fixes the matter parties export too, because both use the same helper. It does not change which contacts are exported, the column order or the file name, and it does not repair files people have already downloaded: they need to export again.

## What changed

- `app/exports/csv_writer.py`, `rows_to_csv()`: **before**, it joined the values of a row with commas by hand. **Now** it uses Python's `csv.writer`, which puts quotes around a value that contains a comma, a quote or a line break. Missing values are still written as an empty cell.
- `tests/test_exports.py`: six new tests. Each one reads the exported file back with a CSV parser and compares values, so it checks what a spreadsheet would see rather than the exact text.

**Complexity S:** one function changes and its signature stays the same; most of the diff is tests.

## Why

The helper built each line with `",".join(values)`. That is only correct when no value contains a comma, and nothing checked for that. It went unnoticed because the one existing test used the name "Aoife Byrne" and compared the raw text, which is identical with and without proper quoting.

**Value M:** it hits every firm that mails from an export, and the wrong columns give no error. Only some rows are affected, and people can correct the file by hand.

## Impact and risk

**Risk M:** the change is small, but the helper is shared by two exports, so a mistake would reach both.

- **Who is affected:** everyone using `GET /contacts/export` and `GET /matters/{id}/parties/export`. These are the only two callers of the helper (checked by searching the code for `rows_to_csv`).
- **What could go wrong:** a script that splits our file on commas, instead of using a CSV parser, will now see quote characters around some names. Those rows were already wrong for such a script; rows without commas, quotes or line breaks are unchanged, character for character.
- **How we would notice:** a wrong export gives no error, so monitoring would not catch it. The new tests read the file back and fail if a value moves to another column.
- **Data:** read-only endpoints; nothing stored is changed and there is no migration.

## How it was tested

### Real API, before and after

The same requests were sent to a running server: first the old code, then the fix, each time on a freshly seeded database.

| Case | Request | Before the fix | After the fix |
|---|---|---|---|
| Reported bug: comma in a name | `POST /contacts` with `Murphy, Walsh & Co`, then `GET /contacts/export` | `Murphy, Walsh & Co,office@mw.example`: 4 values | `"Murphy, Walsh & Co",office@mw.example`: 3 values |
| Quotes in a name | `POST /contacts` with `"Quay" Trust`, then `GET /contacts/export` | quotes not escaped, read back as `Quay Trust` | `"""Quay"" Trust"`, read back intact |
| Other caller: matter parties | `GET /matters/3/parties/export` | `Byrne, Aoife` as 2 values | `"Byrne, Aoife"` as 1 value |
| Another firm's contacts | `GET /contacts/export` as firm 2 | none of firm 1's contacts (already correct) | none of firm 1's contacts |
| Unknown matter | `GET /matters/999/parties/export` | 404 (already correct) | 404 |

The first three were wrong and are now right (local evidence E1, E2, E3). The last two were right before and still are (E4, E5).

### Automated tests

Every test was run on the old code and again with the fix. "Before" and "after" show the row a CSV parser reads back.

| Case | Input | Before the fix | After the fix | Test |
|---|---|---|---|---|
| Reported bug: comma in a name | `Murphy, Walsh & Co` | 4 values: `Murphy`, ` Walsh & Co`, email, phone | 3 values, name intact | `test_name_with_comma_stays_in_one_column` |
| Quotes in a name | `"Quay" Trust` | name read back as `Quay Trust`, quotes lost | `"Quay" Trust` | `test_name_with_quotes_is_preserved` |
| Line break in a name | `Quay Trust⏎c/o Byrne` | split into 2 rows | 1 row, line break kept | `test_name_with_line_break_is_one_row` |
| Other caller: matter parties | party `Byrne, Aoife` | 4 values | 3 values | `test_parties_export_handles_comma` |
| Missing phone number | phone is `None` | empty cell (already correct) | empty cell | `test_missing_phone_is_empty_cell` |
| Firm with no contacts | no rows | heading row only (already correct) | heading row only | `test_empty_export_has_heading_only` |

The first four tests fail on the old code and pass with the fix. The last two pass on both: they are there so the rewrite cannot break what already worked.

- Old code with the new tests: `4 failed, 2 passed`. With the fix: `6 passed`.
- Full suite: `1 failed, 88 passed` (E7). The failure is `test_reminder_sends_on_weekday`. It is not caused by this change: it fails in the same way on `main` without this branch.
- `ruff check .`: `All checks passed!`
- **Not tested:** opening the file in Excel itself; only the server's answer and Python's CSV parser were checked.
- **Found on the way, not fixed here:** a name that starts with `=` is exported as it is, and a spreadsheet may run it as a formula. That is a separate security question, raised as #61.

## Evidence summary

The IDs refer to our local test log. Everything needed to judge this PR is in the table.

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E1 | Created a contact named `Murphy, Walsh & Co` through the API and exported it, on the old code and on the fix | Before: `Murphy, Walsh & Co,office@mw.example`. After: `"Murphy, Walsh & Co",office@mw.example` | The bug is real on the running app, and the fix removes it |
| E2, E3 | The same for a name with quotes, and for the matter parties export | Both unquoted before, both quoted after, e.g. `"Byrne, Aoife"` | The fix in the shared helper covers both exports |
| E4, E5 | Export as another firm, and for a matter that doesn't exist | No `Murphy` in the other firm's file; `404` both times | Firm separation and errors are unchanged |
| E7 | The full test suite with the fix; the failing test again on `main` | `1 failed, 88 passed`; the same test fails on `main` | Nothing that worked is broken |

## Rollback

Revert this one commit. **Reversible: Yes.** Exports go back to the old format straight away; no data or setting needs undoing.

— Claude Developer (AI)
