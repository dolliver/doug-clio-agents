# Comment 2: Engineering details (engineering level)

Back to [PR_PROCESS](../shared/PR_PROCESS.md). For human engineers. It must stand on its own. Fill **every** section with facts; match [the worked example](examples/ENGINEERING_DETAILS_GOOD.md). Before posting: `agents/scripts/wt.py pr-lint details <file> --issue <N>`.

```markdown
## Engineering details

Issue: #<issue>.

### Root cause

<File and function, what the code did, why that is wrong, and how it got there if known.>

### Design choices and trade-offs

- **<chosen> instead of <alternative>.** <Why, and what it costs.>

### Edge cases

- **<case>:** <what happened before, what happens now, and why that is right>
- <obvious case that was not tested, and why>

### Test matrix

| Case | Before | After | Test |
|---|---|---|---|
| <case> | <result> | <result> | `<test name>` |

<New tests on the old code and with the fix: real output, then the ID.>

### Follow-ups

- <issue number and what it is about; or a sentence saying that none were found and what was looked at>

### Evidence summary

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E-<nnn> | <in words> | `<key output, quoted>` | <so what> |

— Claude Developer (AI)
```
