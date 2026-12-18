# Quick task run sheet (one screen)

Back to [SMALL_TASK](SMALL_TASK.md). Target: ~40–45 min per issue (much of it runs in parallel with the next one). If time is short, do fewer issues; don't thin the tests or the PR text. Main Session per issue unless Doug says "inline" ([SESSIONS](../shared/SESSIONS.md)).

| # | Step | Who | Box | Done when |
|---|---|---|---|---|
| 0 | Master: `wt-up <issue> <slug> --owner S<n>` (lease + worktree + server + project folder `projects/issue-<nn>--issue-<nn>-<slug>/`); write BRIEF.md; INDEX.md line; Doug opens the tab | Master | 2 min | lease row + session running |
| 0b | First task in this repo: fill [PROJECT_SETUP §0](../PROJECT_SETUP.md) and start each part once ([STACK](../shared/STACK.md)). Later tasks: start only the parts this issue needs | Master, Researchers | 5–10 min, once | tables filled, each part healthy or its failure named |
| 1 | Read issue + code path on `origin/<default branch>` | Researcher | 3 min | file:line of the suspect |
| 2 | Reproduce **on the real API** (`wt.py fresh --phase before`, `wt.py api`) and with a failing test (`wt.py evidence --expect fail`); impact; pick 3–5 variations ([list](../shared/CHECKS_AND_TESTS.md#edge-cases-pick-3-5-variations)) and run them on the old code; **Pending: D-1 fix now? (findings in words + IDs)** | Tester | 5–8 min | BUG REPRODUCED or NOT REPRODUCED in EVIDENCE.md, "before" column filled |
| 3 | (after ack) test → fix → same variations again (`wt.py fresh --phase after`, `wt.py api`) → add them to the repo's tests → `wt.py suite` + lint ([PROJECT_SETUP §5](../PROJECT_SETUP.md)) | Developer | 15 min | green, diff small, EVIDENCE.md: before/after table, cause, regressions, open points |
| 4 | Read EVIDENCE.md as Doug would: is the bug real, is it fixed, what is open? No noise | Main Session | 1 min | `wt.py check` PASS |
| 5 | `git fetch origin && git rebase $(agents/scripts/wt.py base)`, re-run tests + lint; write body, guide and details from the [worked examples](../templates/examples/PR_BODY_GOOD.md); `wt.py pr-lint` PASS on all three; push; post; `wt.py update <key> pr=<url>`; `wt.py pr-check <key>` PASS; only then `## Ready for review (round 1)` ([steps](../shared/PR_PROCESS.md)) | Developer | 8–10 min | pr-check PASS, PR URL |
| 6 | Fresh Claude Reviewer round 1 (round 2 only if CHANGES REQUESTED) | Reviewer | 3–5 min | `wt.py review-post` done: summary + a thread per finding; `review-check` PASS |
| 7 | Table for Doug → ack → merge; `wt-status --set <issue> merged` | Doug / Merge helper | 1 min | merged, main green |
| 8 | `wt-down <issue>` (LEDGER row released); final STATUS.md | Main Session | 1 min | lease released |

**Minimal ceremony checklist (never skip):**
- [ ] findings in EVIDENCE.md, everything else in evidence_tracking_log.md ([EVIDENCE](../shared/EVIDENCE.md)) · [ ] reported case + 3–5 variations on the real API, before and after · [ ] Mode gate asked · [ ] reproduced + impact + ack · [ ] own worktree, port, DB · [ ] failing test first · [ ] 3–5 distinct variations run before and after, skipped ones explained · [ ] other bugs found reported as separate issues
- [ ] rebased on `origin/<default branch>`, conflicts understood · [ ] full suite + ruff green, output kept · [ ] PR body, AI reviewer guide and Engineering details each make sense alone, IDs explained, Evidence summary table · [ ] issue linked (`Closes #N` in body, `#N` in both comments, `wt.py pr-check` PASS before Ready for review)
- [ ] project folder files updated after every step (STATUS, TRACKER, EVIDENCE, DECISIONS; SUMMARY, FINDINGS, TEST_PLAN, REVIEW as they fill) · [ ] `wt.py check` PASS at the end · [ ] every post signed `— Claude <Role> (AI)` · [ ] Developer answered every thread, a fresh Reviewer closed each one, `wt.py review-check` PASS · [ ] fresh Reviewer APPROVED · [ ] Doug's ack before merge · [ ] server stopped, lease released

**Parallel:** while steps 5–7 run for issue A, the Master starts issue B's session (step 0) and its Tester reproduces (step 2). **Every stage boundary:** `wt.py update <S-id> status=… subagents=…`, check your INBOX, ping `MASTER` if needed. Edited the kit mid-run? `wt-sync-kit --all`, then tell the sessions to re-read. After any merge, re-check our open PRs for conflicts ([PR_PROCESS](../shared/PR_PROCESS.md)). Caps: 3 running servers, ~4 subagents ([SAFETY](../shared/SAFETY.md)).
