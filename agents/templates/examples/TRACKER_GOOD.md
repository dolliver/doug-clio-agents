<!-- Worked example, invented bug (not from any real repo): the history of one SMALL fix. Format: ../TRACKER.md. The findings: EVIDENCE_GOOD.md. Look at T2: STILL BROKEN in RUN-3 and FIXED in RUN-4 both stay. -->
# Tracker: issue-57

The history of this initiative, oldest first. Append-only: nobody edits or reorders rows; a correction is a new row that names the old one.

| # | When (UTC) | Type | Who | What happened | Result | Links |
|---|---|---|---|---|---|---|
| 1 | 2026-12-18T09:58:10Z | NOTE | wt.py | Project folder created for issue #57, with its own worktree on branch fix/57-csv-commas | done | - |
| 2 | 2026-12-18T09:59:30Z | ISSUE | Main Session | A contact whose name has a comma lands in the wrong columns of the CSV export | accepted | #57 |
| 3 | 2026-12-18T10:01:40Z | TEST | Tester | Comma in a contact's name, before the fix: could not run, no test matched the name | BLOCKED | RUN-1, T1, L2, commit a41c0de |
| 4 | 2026-12-18T10:02:11Z | TEST | Tester | Comma in a contact's name, before the fix: the API answered HTTP 200, the name has no quotes, so 4 values under 3 headings | BUG REPRODUCED | RUN-2, T1, E1, L4, commit a41c0de |
| 5 | 2026-12-18T10:03:02Z | TEST | Tester | Quotes in a name, before the fix: the API answered HTTP 200, "Quay" Trust is read back without its quotes | BUG REPRODUCED | RUN-2, T2, E2, L6, commit a41c0de |
| 6 | 2026-12-18T10:03:20Z | TEST | Tester | Other caller: matter parties, before the fix: the API answered HTTP 200, Byrne, Aoife has no quotes | BUG REPRODUCED | RUN-2, T3, E3, L7, commit a41c0de |
| 7 | 2026-12-18T10:03:41Z | TEST | Tester | Another firm's contacts, before the fix: the API answered HTTP 200 without the other firm's contact, as it should | NOT REPRODUCED | RUN-2, T4, E4, L8, commit a41c0de |
| 8 | 2026-12-18T10:03:55Z | TEST | Tester | Unknown matter, before the fix: the API answered HTTP 404, as it should | NOT REPRODUCED | RUN-2, T5, E5, L9, commit a41c0de |
| 9 | 2026-12-18T10:05:12Z | ISSUE | Tester | Cause: the shared helper rows_to_csv() joins values with commas and never quotes them, so the matter parties export is wrong too | cause found | E6, L4, L7, app/exports/csv_writer.py:14-16 |
| 10 | 2026-12-18T10:06:00Z | DECISION | Main Session | Asked Doug: fix the shared helper, fix only the contacts export, or park. Recommended the helper | waiting for Doug | D-1 |
| 11 | 2026-12-18T10:08:45Z | DECISION | Main Session | Doug chose to fix the shared helper, because both exports use it | option A | D-1 |
| 12 | 2026-12-18T10:13:20Z | IMPL | Developer | Values that contain a comma are now put in quotes. Files: app/exports/csv_writer.py, tests/test_exports.py | done | commit 2b8e6d4 |
| 13 | 2026-12-18T10:14:31Z | TEST | Tester | Comma in a contact's name, after the fix: the API answered HTTP 200, the name is in quotes | FIXED | RUN-3, T1, E1, L10, commit 2b8e6d4 |
| 14 | 2026-12-18T10:14:50Z | TEST | Tester | Quotes in a name, after the fix: the API answered HTTP 200, quotes inside the name are still lost | STILL BROKEN | RUN-3, T2, E2, L11, commit 2b8e6d4 |
| 15 | 2026-12-18T10:19:40Z | IMPL | Developer | The helper now uses Python's csv module, which also handles quotes and line breaks. Files: app/exports/csv_writer.py | done | commit 3f9c1ab |
| 16 | 2026-12-18T10:22:03Z | TEST | Tester | Comma in a contact's name, after the fix: the API answered HTTP 200, the name is in quotes, 3 values | FIXED | RUN-4, T1, E1, L15, commit 3f9c1ab |
| 17 | 2026-12-18T10:22:25Z | TEST | Tester | Quotes in a name, after the fix: the API answered HTTP 200, the quotes are doubled, as CSV requires | FIXED | RUN-4, T2, E2, L17, commit 3f9c1ab |
| 18 | 2026-12-18T10:22:40Z | TEST | Tester | Other caller: matter parties, after the fix: the API answered HTTP 200, Byrne, Aoife is in quotes | FIXED | RUN-4, T3, E3, L18, commit 3f9c1ab |
| 19 | 2026-12-18T10:22:52Z | TEST | Tester | Another firm's contacts, after the fix: the API answered HTTP 200 without the other firm's contact | UNCHANGED | RUN-4, T4, E4, L19, commit 3f9c1ab |
| 20 | 2026-12-18T10:23:05Z | TEST | Tester | Unknown matter, after the fix: the API answered HTTP 404 | UNCHANGED | RUN-4, T5, E5, L20, commit 3f9c1ab |
| 21 | 2026-12-18T10:24:10Z | TEST | Tester | Full test suite, compared with the base branch, after the fix: 1 failed, 88 passed; every failing test fails on the base branch too | UNCHANGED | RUN-5, T6, E7, L21, commit 3f9c1ab |
| 22 | 2026-12-18T10:25:00Z | NOTE | Main Session | Open item: a name that starts with = may run as a formula in a spreadsheet; raised as #61, not fixed here | open | E9 |
| 23 | 2026-12-18T10:33:15Z | PR | Developer | Pull request opened for issue #57 | opened | https://github.com/acme/contacts/pull/58, commit 3f9c1ab |
| 24 | 2026-12-18T10:39:48Z | REVIEW | Claude Reviewer | Review round 1: The approach is right. One gap must be closed first. New findings: 0 P1, 1 P2, 1 P3; threads open now: 2 | CHANGES REQUESTED | https://github.com/acme/contacts/pull/58#pullrequestreview-901, commit 3f9c1ab27d40 |
| 25 | 2026-12-18T10:39:48Z | REVIEW | Claude Reviewer | Finding (P2): A change of line endings would go unnoticed | open | R-58-1, https://github.com/acme/contacts/pull/58#discussion_r911 |
| 26 | 2026-12-18T10:39:48Z | REVIEW | Claude Reviewer | Finding (P3): Missing return type | open | R-58-2, https://github.com/acme/contacts/pull/58#discussion_r912 |
| 27 | 2026-12-18T10:44:20Z | IMPL | Developer | Added a test that fails when the line ending changes. Files: tests/test_exports.py | done | commit 7be20d1 |
| 28 | 2026-12-18T10:45:02Z | FIX | Claude Developer | A change of line endings would go unnoticed: Fixed in 7be20d1: added a test for it; 7 passed | fixed, waiting for the recheck | R-58-1, https://github.com/acme/contacts/pull/58#discussion_r911, commit 7be20d1 |
| 29 | 2026-12-18T10:45:30Z | REVIEW | Claude Developer | Missing return type: Not changing: types for this file are added in one go in #63 | not changing, waiting for the Reviewer | R-58-2, https://github.com/acme/contacts/pull/58#discussion_r912 |
| 30 | 2026-12-18T10:49:11Z | REVIEW | Claude Reviewer | A change of line endings would go unnoticed: Verified in 7be20d1: switched the line ending and the new test failed | verified, thread closed | R-58-1, https://github.com/acme/contacts/pull/58#discussion_r911, commit 7be20d1 |
| 31 | 2026-12-18T10:49:30Z | REVIEW | Claude Reviewer | Missing return type: Accepted: it is tracked in #63 | accepted as is, thread closed | R-58-2, https://github.com/acme/contacts/pull/58#discussion_r912 |
| 32 | 2026-12-18T10:50:05Z | REVIEW | Claude Reviewer | Review round 2: Both findings are settled. New findings: 0 P1, 0 P2, 0 P3; threads open now: 0 | APPROVED | https://github.com/acme/contacts/pull/58#pullrequestreview-902, commit 7be20d1 |
| 33 | 2026-12-18T10:51:00Z | NOTE | Main Session | Corrects row 2: the matter parties export was affected too, not only contacts | corrected | E3 |
| 34 | 2026-12-18T10:58:37Z | MERGE | Merge helper | The pull request was merged | merged | https://github.com/acme/contacts/pull/58 |

The matching `TEST_PLAN.md` shows only the last result of each item:

| T | Case | Request or input, and the right answer | Test name (kept in the repo?) | Last result | When (UTC) | Commit | Evidence |
|---|---|---|---|---|---|---|---|
| T1 | Comma in a contact's name | `GET /contacts/export`; right answer: the name in quotes | `test_comma_in_name` (yes) | FIXED (after the fix, RUN-4) | 2026-12-18T10:22:03Z | 3f9c1ab | E1, L15 |
| T2 | Quotes in a name | `GET /contacts/export`; right answer: quotes doubled | `test_quotes_in_name` (yes) | FIXED (after the fix, RUN-4) | 2026-12-18T10:22:25Z | 3f9c1ab | E2, L17 |
