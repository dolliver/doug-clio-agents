# Ready for review and Reviewer verdict: templates and examples

Back to [REVIEW_LOOP](../shared/REVIEW_LOOP.md). Full sentences. Explain each finding where you mention it; IDs (`E-…`, `R-…`) come after the explanation, never instead of it. If you use evidence IDs, end with the Evidence summary table from [PR_BODY](PR_BODY.md). The examples use the invented bug from [PR_BODY_GOOD](examples/PR_BODY_GOOD.md).

## Ready for review (Developer)
Say: what the PR does in one sentence, the commit, what was run with real results, known failures and proof they aren't ours, and where you are least sure.

```markdown
## Ready for review (round 1)

This PR fixes the contacts and matter parties CSV exports (#57), which put data in the wrong column when a name contained a comma. It is ready at commit `3f9c1ab27d40`, rebased on today's `main`.

- The six new tests pass. Four of them fail on the old code, so they do catch the bug.
- The full suite gives `1 failed, 88 passed`. The failure, `test_reminder_sends_on_weekday`, happens on `main` without this branch too.
- `ruff check .` is clean, and `pr-check` passes on the body and both comments.

Please look hardest at the line-ending setting in `rows_to_csv()`: if it is wrong, every line of every export changes.

— Claude Developer (AI)
```

## Review (Reviewer): one summary and one thread per finding
Write the findings as JSON outside the repo, then post everything with one command. Never type the verdict by hand.

```json
{
  "verdict": "CHANGES REQUESTED",
  "head_sha": "3f9c1ab27d40",
  "summary": "The approach is right: the fault is in the shared helper, and both exports now go through csv.writer. One gap must be closed first: nothing would notice if every line ending changed.",
  "api": [
    {"case": "Comma in a name", "request": "GET /contacts/export", "before": "4 values", "after": "3 values, name in quotes"}
  ],
  "checked": "Ran the six new tests at this commit (6 passed), then with the old helper (4 failed, 2 passed). Five variations besides the reported bug. Ratings match the diff.",
  "findings": [
    {"id": "R-58-1", "priority": "P2", "title": "A change of line endings would go unnoticed", "path": "tests/test_exports.py", "line": 41,
     "body": "The PR says rows without special characters are unchanged, but no test compares the raw text. Please add one exact-text test for a plain name."},
    {"id": "R-58-2", "priority": "P3", "title": "Missing return type", "path": "app/exports/csv_writer.py", "line": 12,
     "body": "The rest of the file has return types, this function doesn't.", "suggestion": "def rows_to_csv(rows: list[dict], headings: list[str]) -> str:"}
  ]
}
```
```bash
agents/scripts/wt.py review-post <pr> /tmp/review.json --dry-run   # shows where each thread lands
agents/scripts/wt.py review-post <pr> /tmp/review.json             # posts; safe to run again
agents/scripts/wt.py review-check <pr>                             # must PASS before handing over
```
- **Every finding gets a thread, P3s too.** Optional: `start_line` (several lines), `"side": "LEFT"` (a removed line), `suggestion` (replaces the commented lines), `anchor` `{"path", "line"}`.
- **Line not in the diff:** the thread goes on the whole file. **File not in the PR** (untouched code, a missing test) **or a finding about the PR text** (leave out `path`, set `"about": "the PR text"`): it goes on the closest changed line and names the real place.
- No API to check? `"no_api": "<reason>"` instead of `api`.
- The summary is 2–3 plain sentences and never repeats a finding; longer detail goes in `checked`. Findings must make sense alone: the problem, why it matters, the fix.

What GitHub then shows as the review body:

```markdown
## Claude Reviewer verdict: CHANGES REQUESTED (round 1)

The approach is right: the fault is in the shared helper, and both exports now go through csv.writer. One gap must be closed first: nothing would notice if every line ending changed.

Reviewed at commit `3f9c1ab27d40`. New findings: P1: 0 · P2: 1 · P3: 1.

**New findings** (details in each thread)
- [A change of line endings would go unnoticed](thread link) (P2, R-58-1)
- [Missing return type](thread link) (P3, R-58-2)

**Checked on the real API**
| Case | Request | Before | After |
…
— Claude Reviewer (AI)
```
GitHub labels it "commented": an account can't approve or reject its own PR, so the verdict is in the text.

## Answers in each thread
```bash
# Developer: answer, never close
agents/scripts/wt.py review-reply <pr> R-58-1 "Fixed in 7be20d1: added test_plain_row_text_unchanged; it fails if the line ending changes. 7 passed."
agents/scripts/wt.py review-reply <pr> R-58-2 "Not changing: types for this file are added in one go in #63."
# Reviewer, at the new head: check, answer, and close
agents/scripts/wt.py review-reply <pr> R-58-1 "Verified in 7be20d1: switched the line ending and the new test failed." --resolve
agents/scripts/wt.py review-reply <pr> R-58-2 "Accepted: it is tracked in #63." --resolve
agents/scripts/wt.py review-reply <pr> R-58-1 "Still open: the test only checks the heading row."
```
After the recheck the Reviewer posts round 2 with `review-post`. It adds a table of the earlier findings (fixed and closed / still open / accepted as is, and how verified). `APPROVED` is refused while any thread is open.

## Ready for re-review (Developer)
`## Ready for re-review (round n+1)`, same form as above. The answers are in the threads; don't repeat them. Say what else changed.

## An old review that is one long comment
Turn its findings into the JSON, then `review-post <pr> <file> --replaces <comment id>` (the number at the end of its link). The old comment stays, and a one-line reply links to the review.

## Without the script
The manual `gh api` commands are in [REVIEW_LOOP](../shared/REVIEW_LOOP.md#posting-inline-findings).
