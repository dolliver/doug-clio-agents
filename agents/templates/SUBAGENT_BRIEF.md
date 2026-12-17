# Subagent brief

Back to [ORCHESTRATION](../shared/ORCHESTRATION.md). Every helper gets enough to be steered mid-way.

```
Role: Claude <Researcher|Tester|Developer|Merge helper>. Session: <S-id>.
Start: follow AGENTS.md → "Session start (mandatory)" for your role; confirm `Read: … | Role: … | Mode: …` in your first line.
Goal: <one line>. Done when: <observable result>. Timebox: <N min>; at the limit, stop and report.
Context: issue #<n>; files <paths>; ruled out: <…>; decided: <D1 a …>.
Where: worktree /workspaces/wt/<issue> on <branch>, port <p>, DB <path>. May touch: <files>. Never: main, other worktrees, other PRs.
Rules: <repo>/agents/shared/CHECKS_AND_TESTS.md, SAFETY.md; failing test first; sign GitHub posts "— Claude <Role> (AI)"; never merge.
Evidence for the PR: <what the AI reviewer guide must cite>.
Report (≤10 lines): result, evidence (commands + short output), files changed, SHA / PR URL, blockers, decisions needed (5-part, with recommendation).
```
Full project adds: initiative path ("read 00_HANDOFF and README first"), spec section, T-ids, write-back (tracker row, handoff row, `_work/_report_<task>.md`).
