# Comment 2: Engineering details (engineering level)

Back to [PR_PROCESS](../shared/PR_PROCESS.md). For human engineers.

```markdown
## Engineering details

**Issue:** #<issue>

**Root cause:** <file:line, what the code did, why it was wrong, how it was introduced if known>

**Design choices and trade-offs:** chose <A> over <B> because <…>; cost: <…>

**Edge cases:** <case> → <behaviour> (`test_…`)

**Test matrix**
| Case | Before | After | Test |
|---|---|---|---|
| normal | ok | ok | `test_…` |
| bug case | wrong | ok | `test_…` |
| other tenant | n/a | blocked | `test_…` |

**Evidence** (E-ids from the task evidence log; key output quoted)
```
$ pytest -q
<N passed in Xs>
$ ruff check .
All checks passed!
```

**Follow-ups (not in this PR):** <sibling at file:line → issue / suggested>

— Claude Developer (AI)
```
