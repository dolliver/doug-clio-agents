# Quick task run sheet (one screen)

Back to [SMALL_TASK](SMALL_TASK.md). Target: ~25 min per issue. Main Session per issue unless Doug says "inline" ([SESSIONS](../shared/SESSIONS.md)).

| # | Step | Who | Box | Done when |
|---|---|---|---|---|
| 0 | Master: `wt-up <issue> <slug> --owner S<n>` (lease + worktree + server + project folder `projects/issue-<nn>--issue-<nn>-<slug>/`); write BRIEF.md; INDEX.md line; Doug opens the tab | Master | 2 min | lease row + session running |
| 1 | Read issue + code path on `origin/main` | Researcher | 3 min | file:line of the suspect |
| 2 | Reproduce with a failing test (`wt.py evidence`); impact; **Pending: D1 fix now? (E-ids)** | Tester | 3–5 min | REAL/NOT + evidence |
| 3 | (after ack) test → fix → full suite + lint ([PROJECT_SETUP §5](../PROJECT_SETUP.md)) | Developer | 10 min | green, diff small |
| 4 | Smoke on the worktree's port ([PROJECT_SETUP §4](../PROJECT_SETUP.md)) if it's an API change | Tester | 2 min | response shown |
| 5 | `git fetch origin && git rebase origin/main`, re-run tests + lint; push; PR body + `## AI reviewer guide` + `## Engineering details` (all with `Closes #N`/`#N`); `wt.py update <key> pr=<url>` + `wt.py pr-check <key>`; `## Ready for review (round 1)` | Developer | 3 min | PR URL, signed posts |
| 6 | Fresh Claude Reviewer round 1 (round 2 only if CHANGES REQUESTED) | Reviewer | 3–5 min | verdict comment |
| 7 | Table for Doug → ack → merge; `wt-status --set <issue> merged` | Doug / Merge helper | 1 min | merged, main green |
| 8 | `wt-down <issue>` (LEDGER row released); final STATUS.md | Main Session | 1 min | lease released |

**Minimal ceremony checklist (never skip):**
- [ ] every claim logged with `wt.py evidence` and cited by E-id ([EVIDENCE](../shared/EVIDENCE.md)) · [ ] Mode gate asked · [ ] reproduced + impact + ack · [ ] own worktree, port, DB · [ ] failing test first
- [ ] rebased on `origin/main`, conflicts understood · [ ] full suite + ruff green, output kept · [ ] PR body (leader level) · [ ] AI reviewer guide · [ ] Engineering details · [ ] issue linked (`Closes #N` in body, `#N` in both comments, `wt.py pr-check` PASS)
- [ ] project folder files updated after every step (STATUS, TRACKER, EVIDENCE, DECISIONS; SUMMARY, FINDINGS, TEST_PLAN, REVIEW as they fill) · [ ] `wt.py check` PASS at the end · [ ] every post signed `— Claude <Role> (AI)` · [ ] fresh Reviewer APPROVED · [ ] Doug's ack before merge · [ ] server stopped, lease released

**Parallel:** while steps 5–7 run for issue A, the Master starts issue B's session (step 0) and its Tester reproduces (step 2). **Every stage boundary:** `wt.py update <S-id> status=… subagents=…`, check your INBOX, ping `MASTER` if needed. Edited the kit mid-run? `wt-sync-kit --all`, then tell the sessions to re-read. After any merge, re-check our open PRs for conflicts ([PR_PROCESS](../shared/PR_PROCESS.md)). Caps: 3 running servers, ~4 subagents ([SAFETY](../shared/SAFETY.md)).
