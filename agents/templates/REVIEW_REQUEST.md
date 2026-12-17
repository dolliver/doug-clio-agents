# Review request (the whole prompt for a fresh Claude Reviewer)

Back to [REVIEW_LOOP](../shared/REVIEW_LOOP.md). Give the Reviewer only this, filled in. No summary of the Developer's reasoning.

```
You are the Claude Reviewer. Read <repo>/agents/shared/CLAUDE_REVIEWER.md and follow it exactly.
Review: PR #<n>, round <r>.
State: branch <b> | head <full sha> | worktree <path> (read-only) | clean yes/no
Local checks @<sha12>: pytest -q -> <pass/fail>; ruff -> <pass/fail>
CI @<sha12>: green / red (<jobs>) / running
Changed since last round: <one line or R-ids fixed>
Read: gh pr view <n>; gh pr view <n> --comments; gh pr diff <n>; gh issue view <issue>.
Post findings and the verdict on the PR, signed "— Claude Reviewer (AI)".
Reply to me in one line: VERDICT + R-ids.
```
For a plan or discovery doc: replace the PR lines with the file paths and "review the plan per §1 item 8".
