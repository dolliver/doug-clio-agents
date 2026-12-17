# Session brief (written by the Master)

Back to [SESSIONS](../shared/SESSIONS.md). Path: `/workspaces/wt/_control/sessions/<id>/BRIEF.md`.

```markdown
Session ID: S<n>-issue-<nn>-<slug>
You are a Claude Main Session (tier 2). **Session start:** follow AGENTS.md → "Session start (mandatory)" (README, PROJECT_SETUP, Main Session rule files, this BRIEF + STATUS + DECISIONS), then confirm `Read: … | Role: Main Session | Mode: …`. Orchestrate only; subagents do the work. Never start other sessions; new topics go in STATUS.md for the Master.

Goal: <one line>          Done when: <PR APPROVED + CI green + Doug's ack + merged, or a parked recommendation>
Issue: #<nn> <title>      Mode: small task (Doug chose) | full project
Lease: worktree /workspaces/wt/<nn> · branch fix/<nn>-<slug> · port <p> · DB <path> · owner S<n>
Known so far: <triage notes, suspected file:line, siblings>
Decided: <D-n choices that apply>
Timeboxes: validate 5 · fix 10 · review 5 · PR 3 (min)
Rules: agents/small-task/QUICK_RUN_SHEET.md; SAFETY.md; validate first and put the ack on Pending.
Report: update /workspaces/wt/_control/sessions/<id>/STATUS.md after every step (template: agents/templates/SESSION_STATUS.md). Read DECISIONS.md there when Doug says so.
```
- Launch: `claude --dangerously-skip-permissions` (allow all; rules in SAFETY still apply).
