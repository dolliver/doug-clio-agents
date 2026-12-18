# Status reply + Pending on Doug

Back to [ORCHESTRATION](../shared/ORCHESTRATION.md). Every status reply uses this, under ~12 lines.

```
Done: #12 → PR #41 (Claude Reviewer APPROVED r1, CI green; full suite `128 passed`, E-005) — waiting for your ack to merge
In progress: #15 fix in /workspaces/<repo>.worktrees/issue-15-<slug> :8002 (~5 min) · #18 reproducing (~3 min)

Pending on Doug (answer like "1a, 2b"):
1. #15 is real: the test got 31 March instead of 1 April (E-002), because deadlines are computed in UTC (E-003). Firms in UTC-8 see them a day early.
   Why now: fix ready to start. a) fix now (~10 min) b) fix + 2 siblings in billing c) park.
   Trade-off: b touches billing (more risk: 3 callers, E-004). Recommend: a, the bug is in one function (E-003).
2. #20 doesn't reproduce on main (tried X and Y, both correct: E-006, E-007). a) comment on the issue b) dig 5 more min. Recommend: a.
```
