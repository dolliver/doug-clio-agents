# Status reply + Pending on Doug

Back to [ORCHESTRATION](../shared/ORCHESTRATION.md). Every status reply uses this, under ~12 lines.

```
Done: #12 → PR #41 (Claude Reviewer APPROVED r1, CI green; E5 suite) — waiting for your ack to merge
In progress: #15 fix in /workspaces/<repo>.worktrees/issue-15-<slug> :8002 (~5 min) · #18 reproducing (~3 min)

Pending on Doug (answer like "1a, 2b"):
1. #15 is real (E2): deadlines computed in UTC (E3); firms in UTC-8 see them a day early.
   Why now: fix ready to start. a) fix now (~10 min) b) fix + 2 siblings in billing c) park.
   Trade-off: b touches billing (more risk, E4). Recommend: a (E2, E3).
2. #20 doesn't reproduce on main (tried X, Y: E6, E7). a) comment on the issue b) dig 5 more min. Recommend: a (E6, E7).
```
