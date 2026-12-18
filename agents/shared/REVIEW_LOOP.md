# Review loop: Claude Developer ↔ Claude Reviewer

Back to [AGENTS.md](../../AGENTS.md). Mandatory for every PR, small tasks too. Also used to scrutinise discovery docs and plans in full-project mode.

## Why a fresh session
The **Claude Reviewer** runs with **clean context**: it has not seen the Developer's conversation, so it can't share its blind spots. It gets only the PR (body, AI reviewer guide, diff) and the review prompt [CLAUDE_REVIEWER](CLAUDE_REVIEWER.md). It treats the guide as guidance, not truth.

## How to start a round (the Orchestrator does this)
- **Subagent:** a new Task/Agent subagent whose whole prompt is [templates/REVIEW_REQUEST.md](../templates/REVIEW_REQUEST.md) filled in. No summary of our reasoning, no "we think it's fine".
- **Or a separate session:**
```bash
claude -p "Read agents/shared/CLAUDE_REVIEWER.md and follow it. Review PR #<n> (round <r>): gh pr view <n>; gh pr view <n> --comments; gh pr diff <n>. Head SHA <sha>." 
```
- Review **in the Developer's worktree at the exact head SHA**, read-only (no edits, commits or installs), or in a detached worktree: `git worktree add --detach ../wt/review-<n>-<sha12> <sha>`, removed after the verdict. Never a clone or copy.
- While a review runs, the Developer makes no changes in that worktree.

## Rounds
1. After `wt.py pr-check` PASS, the Developer posts `## Ready for review (round 1)` ([templates and examples](../templates/REVIEW_POSTS.md)); Orchestrator starts the Reviewer with the request (round, head SHA, what changed, local checks, CI state).
2. Reviewer posts each finding (inline where possible) and one verdict comment: `## Claude Reviewer verdict: APPROVED | CHANGES REQUESTED (round n)`.
3. **CHANGES REQUESTED:** a Developer fixes each finding (or answers `Not changing: <reason>`), replies on each thread with `Fixed in <sha>: …`, resolves it, re-runs checks, rebases if behind, then posts `## Ready for re-review (round n+1)` (before CI finishes; keep fixing CI after). Orchestrator starts a **new** fresh Reviewer. Repeat.
4. **APPROVED with leftovers** (P3s, nits): fix or answer them first, then one more round. Only an APPROVED with nothing open goes to Doug.
5. **APPROVED, nothing open:** tell Doug right away (PR link + one line) and add it to the merge list ([MERGE_GATE](MERGE_GATE.md)).
6. When a fix round changes what the PR does, update the body, the guide and the engineering details, and run `wt.py pr-check` again.

**Small tasks:** one round by default; a second only after CHANGES REQUESTED. After 2 rounds with open P1/P2s, put a decision on Pending (keep going / narrow / park).

- A finding only Doug can settle (direction, scope, product) becomes a numbered decision on Pending. The Reviewer can't overturn a decision Doug made, only ask him to reconsider, through the Orchestrator.
- Small agreeable fixes that don't change direction: apply them with a short non-blocking notice to Doug.
- The Reviewer may end its verdict with a short "Process:" line suggesting improvements to these instructions; the Orchestrator applies or escalates it.
