# Session STATUS.md (written by each Main Session)

Back to [SESSIONS](../shared/SESSIONS.md). Path: `<repo>/agent-control/sessions/<id>/STATUS.md`. Overwrite after every meaningful step.

```markdown
Session: S<n>-issue-<nn> · Issue: #<nn> · PR: <url or none yet>   Updated: <HH:MM>   Phase: validating | fixing | in review (r<n>) | waiting ack | merged | parked
Lease: /workspaces/<repo>.worktrees/<slug> · :<port> · pid <pid|none>
PR: <url or none>   Head: <sha12>   Reviewer: <APPROVED|CHANGES REQUESTED r<n>|not yet>   CI: <state>

Done: <bullets>
In progress: <bullets, with ETA>
Pending on Doug:
1. <5-part compact decision with recommendation>
New topics for the Master: <e.g. sibling bug at file:line, suggest a new session>
Next step: <exact next action>
(Also: `wt.py update <S-id> status=… subagents=… pr=…` so the LEDGER matches; ping `MASTER` via `wt.py inbox` for anything it must act on.)
```
