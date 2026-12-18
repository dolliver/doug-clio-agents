# Session brief (written by the Master)

Back to [SESSIONS](../shared/SESSIONS.md). Path: `<repo>/agent-control/sessions/<id>/BRIEF.md`.

```markdown
Session label: S<n>-issue-<nn> · Initiative: issue-<nn> · Issue: #<nn> <title>
Master Orchestrator Session ID: <from agent-control/ledger.md>
You are a Claude Main Session (tier 2). Orchestrate only; subagents do the work. Never start other sessions; new topics go to MASTER via wt.py inbox.
Load first, then report the EXACT paths loaded (`Loaded: … | Role: Main Session | Mode: … | Issue: #<nn>`):
  AGENTS.md, agents/README.md, agents/PROJECT_SETUP.md, <role/mode files>, agents/shared/CHECKS_AND_TESTS.md, agents/shared/SAFETY.md, .github/copilot-instructions.md (Main Session: agents/small-task/SMALL_TASK.md, agents/small-task/QUICK_RUN_SHEET.md, agents/shared/VALIDATE_FIRST.md, agents/shared/WORKTREES.md, agents/shared/PR_PROCESS.md, agents/shared/EVIDENCE.md), this BRIEF, DECISIONS.md and INBOX.md here.
Permissions: "All permissions are enabled for this session/subagent. Preserve repository safety rules: no force push, no destructive reset/checkout, no secrets in output, no broad recursive deletion, and no edits to generated, cached, or database files."
  (If allow-all can't be configured, report that exact limitation and never claim success.)
Register: agents/scripts/wt.py register-session S<n>-issue-<nn>

Goal: <one line>          Done when: <PR APPROVED + CI green + Doug's ack + merged, or a parked recommendation>
Mode: small task (Doug chose) | full project
Worktree: /workspaces/<repo>.worktrees/issue-<nn>-<slug> · branch fix/<nn>-<slug> · private port <p> · DB <path>
Project folder: /workspaces/<repo>/projects/issue-<nn>--issue-<nn>-<slug>/ (update STATUS, EVIDENCE (findings only), DECISIONS after every meaningful step; TRACKER is append-only: `wt.py track` for ISSUE, IMPL, DECISION, the other commands add their own rows; never write artefacts in the worktree)
Known so far: <triage notes with E-ids, suspected file:line, siblings>
Decided: <D-n choices that apply>
Parallelism: ≤4 subagents, ≤3 running servers; stay available for steering.
Timeboxes: research 5 min · Doug's go · fix + 3–5 variations 5 min, 10 at most · PR and review in the background, quick, no fixed limit
Rules: validate first and put the ack on Pending; every PR body starts with `Closes #<nn>`; every finding is explained in words, then its ID; `wt.py pr-lint` before posting, `wt.py pr-check` PASS before Ready for review.
Report: agent-control/sessions/S<n>-issue-<nn>/STATUS.md after every step + `wt.py update issue-<nn> status=… subagents=… next=…`.
```
- Launch: `cd /workspaces/<repo>.worktrees/issue-<nn>-<slug> && claude --dangerously-skip-permissions "Read /workspaces/<repo>/agent-control/sessions/S<n>-issue-<nn>/BRIEF.md and follow it"`.
