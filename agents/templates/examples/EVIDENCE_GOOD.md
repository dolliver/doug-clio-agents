<!-- Worked example, invented bug (not from any real repo). This is what EVIDENCE.md looks like after a SMALL fix. wt.py writes the parts between markers; here the markers are left out. Rules: ../../shared/EVIDENCE.md. The matching log: EVIDENCE_LOG_EXAMPLE.md -->
# Evidence: issue-57

For a person deciding two things: is the bug real, and does the fix work? Findings only. Every attempt, setup step, lint run and git command is in evidence_tracking_log.md (L-ids).

## At a glance

- **Is the bug real?** Yes. BUG REPRODUCED on the base code (`a41c0de`): the contacts export writes "Murphy, Walsh & Co" without quotes, so a CSV reader sees four values under three headings (E1).
- **Where:** `app/exports/csv_writer.py`, `rows_to_csv()`: it joins values with commas and never quotes them (E6).
- **Fixed?** Yes: the reported case is now right (`3f9c1ab`), and all 5 cases run before and after give the correct answer.
- **Still open:** 2 items, listed at the end.

## The bug on the real API

**Comma in a contact's name** (E1): sent to the running server.

Request:
```http
POST /contacts
X-Firm-Id: 1
Content-Type: application/json

{"name": "Murphy, Walsh & Co", "email": "office@mw.example", "phone": "01 555 0100"}
GET /contacts/export
X-Firm-Id: 1
```
Answer before the fix (HTTP 200, `a41c0de`, L4):
```csv
name,email,phone
Murphy, Walsh & Co,office@mw.example,01 555 0100
```
Answer after the fix (HTTP 200, `3f9c1ab`, L15):
```csv
name,email,phone
"Murphy, Walsh & Co",office@mw.example,01 555 0100
```
It should be: **`"Murphy, Walsh & Co",office@mw.example`**, because CSV needs quotes around a value that contains a comma; without them the email lands under "phone".

## The cause

- **E6** `app/exports/csv_writer.py`, `rows_to_csv()`: values are joined with commas and never quoted. Two endpoints call it, the contacts export and the matter parties export, so both are wrong (L4, L7)

  `app/exports/csv_writer.py:14-16`

```python
    for row in rows:
        lines.append(",".join(str(row[h] or "") for h in headings))
    return "\n".join(lines)
```

## Before and after, on the real API

| Case | Request or input | Before | After | Expected | Verdict | Evidence |
|---|---|---|---|---|---|---|
| Comma in a contact's name | `POST /contacts {"name": "Murphy, Walsh & Co", …}` then `GET /contacts/export` | HTTP 200, name without quotes: 4 values | HTTP 200, name in quotes: 3 values | `"Murphy, Walsh & Co",office@mw.example` | **FIXED** | E1 (L4, L15) |
| Quotes in a name | `POST /contacts {"name": "\"Quay\" Trust", …}` then `GET /contacts/export` | HTTP 200, `"Quay" Trust`, read back without quotes | HTTP 200, `"""Quay"" Trust"` | `"""Quay"" Trust"` | **FIXED** | E2 (L6, L17) |
| Other caller: matter parties | `GET /matters/3/parties/export` | HTTP 200, `Byrne, Aoife` without quotes | HTTP 200, `"Byrne, Aoife"` | `"Byrne, Aoife"` | **FIXED** | E3 (L7, L18) |
| Another firm's contacts | `GET /contacts/export` as firm 2 | HTTP 200, no "Murphy" | HTTP 200, no "Murphy" | not:Murphy | **UNCHANGED** | E4 (L8, L19) |
| Unknown matter | `GET /matters/999/parties/export` | HTTP 404 | HTTP 404 | status=404 | **UNCHANGED** | E5 (L9, L20) |

## Regressions

- **E7** Full suite with the fix (`3f9c1ab`): `1 failed, 88 passed`. Each failing test, run again on the base code:
  - `tests/test_reminders.py::test_reminder_sends_on_weekday`: also fails on the base branch, so this change did not cause it. (L21)

## Not verified, and other bugs found

- **E8** Not verified: opening the file in Excel itself. Only the server's answer and Python's CSV parser were checked.

- **E9** Another bug, raised as #61 and not fixed here: a name that starts with `=` is exported as it is, and a spreadsheet may run it as a formula.
