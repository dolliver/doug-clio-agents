# PR body template

Back to [PR_PROCESS](../shared/PR_PROCESS.md). Read [the worked example](examples/PR_BODY_GOOD.md) first and match its level; [the bad example](examples/PR_BODY_BAD.md) shows what gets rejected. Keep every heading. Before posting: `agents/scripts/wt.py pr-lint body <file> --issue <N>`.

```markdown
Closes #<issue>

## Human, read this

<Paragraph 1: what users saw, in plain words, with one concrete example (real values) and numbers: how many, how often, since when if known.>

<Paragraph 2: what this PR changes for them, what it deliberately leaves out, and anything they must do.>

## What changed

- `<file>`, `<function>()`: **before**, <behaviour>. **Now** <behaviour>.
- `<test file>`: <which tests, and what they compare>.

## Why

<Root cause in plain words. Then how it went unnoticed: which test or check should have caught it, and why it didn't.>

## Impact and risk

- **Who is affected:** <endpoints, screens, every caller of the changed code, and how you found them>
- **What could go wrong:** <wrongly changed cases and still-missed cases; who would be surprised>
- **How we would notice:** <error, log, test, report; say so if nothing would show it>
- **Data:** <stored data, migration, config; say what is not touched>

## How it was tested

Every case was run on the old code and again with the fix.

| Case | Input | Before the fix | After the fix | Test |
|---|---|---|---|---|
| Reported bug: <what> | `<value>` | <actual wrong result> | <right result> | `<test name>` |
| <variation 1> | `<value>` | <result> | <result> | `<test name>` |
| <variation 2> | `<value>` | <result> | <result> | `<test name>` |
| <variation 3> | `<value>` | <result> | <result> | `<test name>` |

- New tests on the old code: `<real output>` (local evidence E-<nnn>). With the fix: `<real output>` (E-<nnn>).
- Full suite: `<real output>` (E-<nnn>). <Each failure by name, and what the same test does on main.>
- Lint: `<real output>` (E-<nnn>).
- **Not tested:** <what, and why; which obvious variation was skipped and why>
- **Found on the way, not fixed here:** <other bug, with its issue number. Leave the line out if there is none.>

## Evidence summary

The IDs refer to our local test log. Everything needed to judge this PR is in the table.

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E-<nnn> | <in words> | `<key output, quoted>` | <so what> |

## Rollback

<One line: the exact undo, and what it leaves behind.>

— Claude Developer (AI)
```
