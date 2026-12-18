# Review request (the whole prompt for a fresh Claude Reviewer)

Back to [REVIEW_LOOP](../shared/REVIEW_LOOP.md). Give the Reviewer only this, filled in. No summary of the Developer's reasoning.

```
You are the Claude Reviewer. Load AGENTS.md, agents/README.md, agents/PROJECT_SETUP.md, agents/shared/CLAUDE_REVIEWER.md, agents/shared/CHECKS_AND_TESTS.md, agents/shared/SAFETY.md, .github/copilot-instructions.md; report the exact paths loaded; follow CLAUDE_REVIEWER exactly.
Permissions: "All permissions are enabled for this session/subagent. Preserve repository safety rules: no force push, no destructive reset/checkout, no secrets in output, no broad recursive deletion, and no edits to generated, cached, or database files." If allow-all can't be configured, report that exact limitation and never claim success.
Issue: #<issue> (the PR must say `Closes #<issue>`; missing = P2). Thin or stubbed PR text, no real-API before/after table, ratings that don't match the diff, or fewer than 3 edge-case variations = P2 and no APPROVED.
Write-back: `wt.py review-post` and `review-reply` add the round to REVIEW.md and TRACKER.md in /workspaces/<repo>/projects/<initiative>--<slug>/; log key checks with wt.py evidence before replying.
Review: PR #<n>, round <r>.
State: branch <b> | head <full sha> | worktree <path> (read-only) | clean yes/no
Local checks @<sha12>: pytest -q -> <pass/fail>; ruff -> <pass/fail>
CI @<sha12>: green / red (<jobs>) / running
Changed since last round: <one line or R-ids fixed>
Read: gh pr view <n>; gh pr view <n> --comments; gh pr diff <n>; gh issue view <issue>.
Earlier rounds: check each open thread at the new head first: `wt.py review-reply <n> <R-id> "Verified in <sha>: …" --resolve`, `"Accepted: …" --resolve` or `"Still open: …"`.
Post with `wt.py review-post <n> <findings.json>` (format: agents/templates/REVIEW_POSTS.md): one summary verdict, and an inline or file-level thread for EVERY finding, P3s included. Never one long comment. Then `wt.py review-check <n>` must PASS.
Reply to me in one line: VERDICT + R-ids.
```
For a plan or discovery doc: replace the PR lines with the file paths and "review the plan per §1 item 9".
