<!-- Worked example, invented bug: part of evidence_tracking_log.md for the same task as EVIDENCE_GOOD.md. Written by wt.py, never by hand. Nothing here is quoted in a PR. -->
# Evidence tracking log: issue-57

## L2 the export shifts columns
- Verdict: BLOCKED (no test matched); nothing is proved
- When: 2026-12-18T10:01:40Z · Tester · fix/57-csv-commas at a41c0de
- Command: `pytest -q -k comma_nam`
- Raw output: evidence/L2-the-export-shifts-columns.txt

## L3 before: Comma in a contact's name
- Verdict: STEP (sets up the case, not judged)
- When: 2026-12-18T10:02:05Z · Tester · a41c0de, base code · call 1 since the fresh database
- Request: `POST /contacts`
- Result: HTTP 201
- Raw output: evidence/L3-before-comma-in-a-contact-s-name.txt

## L4 before: Comma in a contact's name
- Verdict: BUG REPRODUCED
- When: 2026-12-18T10:02:11Z · Tester · a41c0de, base code · call 2 since the fresh database
- Request: `GET /contacts/export`
- Result: HTTP 200, does not contain the name in quotes
- Expected: `"Murphy, Walsh & Co"`
- Raw output: evidence/L4-before-comma-in-a-contact-s-name.txt

## L12 lint
- Verdict: OK (setup or exploration: no --expect given, so this proves nothing about the bug)
- When: 2026-12-18T10:20:31Z · Developer · fix/57-csv-commas at 3f9c1ab
- Command: `ruff check .`
- Raw output: evidence/L12-lint.txt
