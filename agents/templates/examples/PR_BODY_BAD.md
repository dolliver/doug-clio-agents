# Bad PR body: don't post this

Back to [PR_PROCESS](../../shared/PR_PROCESS.md). Same invented bug as [PR_BODY_GOOD](PR_BODY_GOOD.md). `wt.py pr-lint body` rejects it.

```markdown
## Summary
- Correct the CSV quoting in the shared helper (E-004).
- Regression test added (E-003).

## Validation
- Focused test passed, exit code 0 (E-004).
- One unrelated failure recorded in E-005.

## Engineering details
See the PR comment.
```

Why it fails:
- **No `Closes #57`:** merging leaves the issue open, and nobody can find the original report.
- **IDs instead of facts:** a reader on GitHub can't open E-004. They learn that something is recorded, not what it showed.
- **No user and no example:** it never says who was hit, what they saw, or how often.
- **No "before":** "test passed" doesn't show that the test failed without the fix.
- **One case:** nothing about quotes, line breaks, empty values or the second caller of the helper.
- **"Unrelated" is only a claim:** the failing test isn't named, and nobody ran it on `main`.
- **A stub:** "See the PR comment" sends the reader elsewhere and tells them nothing.
- **No risk and no rollback:** the reviewer has to work out both.
