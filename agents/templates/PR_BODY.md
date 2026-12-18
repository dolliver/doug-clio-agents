# PR body template

Back to [PR_PROCESS](../shared/PR_PROCESS.md). Read [the worked example](examples/PR_BODY_GOOD.md) first and match its level; [the bad example](examples/PR_BODY_BAD.md) shows what gets rejected. Keep every heading. The line under `Closes` holds only the four ratings ([sizing guide](../shared/PR_PROCESS.md#quick-look-block)). Take the facts from the project folder's `EVIDENCE.md`, never from the tracking log (no L-ids). Before posting: `agents/scripts/wt.py pr-lint body <file> --issue <N>`.

```markdown
Closes #<issue>

**Complexity:** <XS/S/M/L/XL> · **Risk:** <XS/S/M/L/XL> · **Value:** <XS/S/M/L/XL> · **Reversible:** <Yes / No / Partially (why)>

## Human, read this

<Paragraph 1: what users saw, in plain words, with one concrete example (real values) and numbers: how many, how often, since when if known.>

<Paragraph 2: what this PR changes for them, what it deliberately leaves out, and anything they must do.>

## What changed

- `<file>`, `<function>()`: **before**, <behaviour>. **Now** <behaviour>.
- `<test file>`: <which tests, and what they compare>.

**Complexity <rating>:** <why this size>

## Why

<Root cause in plain words. Then how it went unnoticed: which test or check should have caught it, and why it didn't.>

**Value <rating>:** <who benefits, and how badly they were hit>

## Impact and risk

**Risk <rating>:** <why>

- **Who is affected:** <endpoints, screens, every caller of the changed code, and how you found them>
- **What could go wrong:** <wrongly changed cases and still-missed cases; who would be surprised>
- **How we would notice:** <error, log, test, report; say so if nothing would show it>
- **Data:** <stored data, migration, config; say what is not touched>

## How it was tested

### Real API, before and after

The same requests were sent to a running server: first the old code, then the fix, each on a freshly seeded database.

| Case | Request | Before the fix | After the fix |
|---|---|---|---|
| Reported bug: <what> | `POST /…` with `<value>`, then `GET /…` | <actual wrong answer> | <right answer> |
| <variation 1> | `GET /…` | <answer> | <answer> |
| <another tenant> | `GET /…` as <other tenant> | <answer> | <answer> |
| <invalid input> | `POST /…` with `<value>` | <answer> | <answer> |

<Say which were wrong and are now right, and which were already right (local evidence E<n>). No endpoint for this bug? Replace this part with one line: `No API: <why, and which real entry point (job, command) was run instead>`.>

### Automated tests

Every test was run on the old code and again with the fix.

| Case | Input | Before the fix | After the fix | Test |
|---|---|---|---|---|
| Reported bug: <what> | `<value>` | <actual wrong result> | <right result> | `<test name>` |
| <variation 1> | `<value>` | <result> | <result> | `<test name>` |
| <variation 2> | `<value>` | <result> | <result> | `<test name>` |
| <variation 3> | `<value>` | <result> | <result> | `<test name>` |

- New tests on the old code: `<real output>`. With the fix: `<real output>`.
- Full suite: `<real output>` (E<n>). <Each failure by name, and what the same test does on main.>
- Lint: `<real output>`.
- **Not tested:** <what, and why; which obvious variation was skipped and why>
- **Found on the way, not fixed here:** <other bug, with its issue number. Leave the line out if there is none.>

## Evidence summary

The IDs refer to our local test log. Everything needed to judge this PR is in the table.

| ID | What we ran or read | What it showed | What it means |
|---|---|---|---|
| E<n> | <in words> | `<key output, quoted>` | <so what> |

## Rollback

**Reversible: <Yes / No / Partially>.** <The exact undo, and what it leaves behind.>

— Claude Developer (AI)
```
