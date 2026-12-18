# Merge gate

Back to [AGENTS.md](../../AGENTS.md). Small tasks too.

**Claude Reviewer APPROVED is necessary but not sufficient.** A PR merges only when ALL hold:
1. Claude Reviewer APPROVED the **exact head SHA**, verified on GitHub (nothing left open): `wt.py review-check <pr>` PASS, so every finding has a thread and the Reviewer has closed each one.
2. `wt.py pr-check` PASS on the live PR text; CI fully green; any skipped check explained by the diff.
3. The Orchestrator lists the PR(s) for Doug **as a table with clickable links**: PR · what · verdict · CI · notes. (The table is the list, not a decision; decisions use the 5-part format.)
4. Doug does his own review.
5. **Doug acks in the chat.**
6. Only then does the **Claude Merge helper** (or the Developer, in a small task, if Doug says so) merge: `gh pr merge <n> --squash` (or the repo's method). Rebase only if needed (conflict); a rebase-only change keeps Doug's ack, a content change needs him again.

Before step 5 the PR is not in any merge queue: it may be kept rebased and green, never merged or set to auto-merge.

## Rules
- **Never touch other people's PRs** (not opened in this session): read them as evidence only, unless Doug approves a specific action.
- **Merge at the reviewed head straight away** once the gate passes; don't wait on unrelated work.
- **Never explain the merge process in PRs** (method, queue, approvals); it stays in the chat.
- **After merge:** the Merge helper checks main CI, posts `Merged at <sha12>` (signed), runs `wt.py update <key> status=merged` (tracker row), cleans up the worktree, and reports one line. A red `main` after a merge is P0: tell Doug and raise a fix or revert PR first.
- **No production deploys** or production data changes without Doug's explicit go.
- **Interview default:** I may stop at "PR open, APPROVED, CI green" and merge only if the interviewer wants it.
