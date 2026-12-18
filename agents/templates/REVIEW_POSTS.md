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

## Re-review (Developer)
Same form, plus one line per finding: the problem in words, what changed, then `R-…` and the commit.

## Verdict (Reviewer)
Say: what you checked yourself, each finding in words, the edge cases you counted, the remaining risk.

```markdown
## Claude Reviewer verdict: CHANGES REQUESTED (round 1)

Reviewed at commit `3f9c1ab27d40` for #57. P1: 0 · P2: 1 · P3: 1.

The approach is right: the fault is in the shared helper, and both exports now go through `csv.writer`. I ran the new tests at this commit (`6 passed`), then restored the old helper and got `4 failed, 2 passed`, so they do catch the bug.

**Must be settled before approval**
- The body says rows without special characters are unchanged, but no test compares the raw text, so a change of line endings would go unnoticed. Please add one exact-text test for a plain name. (P2, R-58-1)

**Optional**
- `rows_to_csv()` has no return type hint; the rest of the file has them. (P3, R-58-2)

**Edge cases:** five variations besides the reported bug, all run before and after. Skipping the other-tenant case is justified, because the helper runs no query.
**PR text:** the body and both comments make sense without our project folder.
**Remaining risk:** scripts that split the file on commas will see quotes around some names. The body says so.

— Claude Reviewer (AI)
```
