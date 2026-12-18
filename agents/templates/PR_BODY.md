# PR body template (engineering leader / project manager level)

Back to [PR_PROCESS](../shared/PR_PROCESS.md). Leave out any section that would say "None". No internal IDs or local paths.

```markdown
Closes #<issue>
<!-- partial work: Refs #<issue>; one line per issue -->

<1–3 plain sentences: the bigger goal, the problem users had, and what this PR changes (and what's left for other PRs).>

## What changed
- <behaviour change in user terms>

## Why
<Who was hit and how. E.g. "Firms outside UTC saw invoice due dates one day early at month end.">

## Impact and risk
- Impact: <who benefits; how many / how often>
- Risk: <low/med/high>: <what could go wrong, how we'd notice, how we'd undo it>

## How it was verified
- A new test reproduces the problem and now passes (E1 before: `1 failed`, E4 after: `1 passed`).
- Full suite and lint pass (E5: `128 passed in 3.2s`; E6: `All checks passed!`).
- Reviewed by an independent AI reviewer (fresh context): approved (E7).

## Rollout
<Ships with the next release; no migration or config change. / Steps, flag, order.>
Rollback: revert this PR.

— Claude Developer (AI)
```
