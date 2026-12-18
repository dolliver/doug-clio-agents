<!-- Worked example, invented bug. Must pass: wt.py pr-lint details <this file> --issue 57 -->
## Engineering details

Issue: #57.

### Root cause

`app/exports/csv_writer.py`, `rows_to_csv()` built each line as `",".join(str(row[h] or "") for h in headings)`. CSV needs quotes around a value that contains a comma, a quote or a line break, and this code never added them. The same expression had a second, hidden fault: `row[h] or ""` turns a `0` into an empty cell. No column exported today is numeric, so no user has hit that.

### Design choices and trade-offs

- **`csv.writer` instead of adding quotes by hand.** The standard library already handles commas, quotes and line breaks together. Hand-written quoting is shorter but needs its own escaping rule for quotes, which is easy to get wrong.
- **Quote only when needed** (`QUOTE_MINIMAL`, the default) **instead of quoting everything.** Ordinary rows stay identical to the old output, so existing importers see no change. The cost is that a file can mix quoted and unquoted names, which is valid CSV.
- **Still builds the whole file in memory,** as before. Streaming would help very large firms but changes the endpoint, so it does not belong in this fix.

### Edge cases

- **Quotes in a name:** `"Quay" Trust` lost its quotes before. They are now doubled in the file and read back intact.
- **Line break in a name:** this produced two rows before. It is now one quoted value that spans two lines, which spreadsheets accept but line-by-line scripts do not.
- **Missing phone, and a firm with no contacts:** both were already correct and are now covered by tests.
- **Another firm's contacts:** not tested here, because filtering happens in the query before this helper runs and the query is unchanged.

### Test matrix

| Case | Before | After | Test |
|---|---|---|---|
| Comma in a name | 4 values | 3 values | `test_name_with_comma_stays_in_one_column` |
| Quotes in a name | quotes lost | preserved | `test_name_with_quotes_is_preserved` |
| Line break in a name | 2 rows | 1 row | `test_name_with_line_break_is_one_row` |
| Matter parties export | 4 values | 3 values | `test_parties_export_handles_comma` |
| Missing phone | empty cell | empty cell | `test_missing_phone_is_empty_cell` |
| No contacts | heading only | heading only | `test_empty_export_has_heading_only` |

On the old code the first four fail: `4 failed, 2 passed` (local evidence E-003). With the fix all six pass: `6 passed` (E-004).

### Follow-ups

- #61: decide what to do with names that start with `=`, `+`, `-` or `@`, which a spreadsheet may run as a formula.
- `test_reminder_sends_on_weekday` fails on `main` as well: it compares with today's date, so it breaks at weekends. It needs its own fix.

### Evidence summary

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E-003 | The six new tests on the old code | `4 failed, 2 passed` | The four bug cases fail for the right reason; the other two guard behaviour that already worked |
| E-004 | The same six tests with the fix | `6 passed` | All variations behave as the table says |

— Claude Developer (AI)
