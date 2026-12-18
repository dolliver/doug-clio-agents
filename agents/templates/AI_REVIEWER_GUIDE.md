# Comment 1: AI reviewer guide (engineering level)

Back to [PR_PROCESS](../shared/PR_PROCESS.md). Posted right after the PR opens. It must stand on its own: a fresh reviewer with no project folder understands it. Fill **every** section with facts; match [the worked example](examples/AI_REVIEWER_GUIDE_GOOD.md). Before posting: `agents/scripts/wt.py pr-lint guide <file> --issue <N>`.

```markdown
## AI reviewer guide

Issue: #<issue>, "<title>".

### Intent

<What must be true after this PR, why the fix sits where it does, and what is deliberately out of scope and why.>

### Background and evidence

<The faulty code and what it did with a real input, output quoted. Who calls it. Why existing tests missed it. Each finding in words, then its ID.>

### Files touched

| File | Why |
|---|---|
| `<file>` | <change, and what stays the same> |

### Invariants that must hold

- <tenant scoping, Decimal money and rounding, time-zone-aware dates, ordering, response shape: those that apply, stated for this code>

### What to check

- <the riskiest line or branch, and what breaks if it is wrong>
- <other callers; how they were found>

### How to run

<commands in a code block, with the expected result of each, including known failures; how to see the new tests fail on the old code>

### Decisions and references

- <each decision in words: what was chosen, over what, and why>
- Checks were run at commit `<sha>`.

### Evidence summary

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E-<nnn> | <in words> | `<key output, quoted>` | <so what> |

— Claude Developer (AI)
```
