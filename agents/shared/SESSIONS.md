# Sessions: three tiers

Back to [AGENTS.md](../../AGENTS.md). Roles inside a session → [ROLES](ROLES.md).

| Tier | Who | Owns | Never |
|---|---|---|---|
| **1. Claude Master Orchestrator** | the first `claude` session Doug opens, in the main checkout | issue triage; the **Master board** (issues → sessions, Pending on Doug across all sessions, leases view); which topics get a session; starting sessions | codes; runs a task's subagents; works in a worktree |
| **2. Claude Main Session** | one per topic/issue, in its own worktree and lease | one issue end to end: validate → fix → PR → review loop → merge after ack; runs its own subagents; reports to the Master | starts other Main Sessions; takes a new topic (it goes back to the Master) |
| **3. Subagents** | inside a Main Session | Researcher, Tester, Developer, Reviewer (fresh context), Merge helper | outlive their task |

## Files are the channel (outside the repo)
All runtime coordination lives in **one shared place outside every checkout**, `CONTROL_DIR` = `/workspaces/wt/_control/`. Why: each worktree is its own checkout, so files inside the repo would differ per session and pollute diffs. The repo holds only rules, templates and scripts.
```
/workspaces/wt/_control/
  leases.json              worktree leases (wt-up / wt-down / wt-status)
  projects/INDEX.md        one line per task/project (Master keeps it)
  projects/small/<S-id>-issue-<n>-<slug>/   SUMMARY, FINDINGS, TEST_PLAN, REVIEW (created by wt-up)
  projects/full/<date>-<slug>/              full initiative folder (wt-project full)
  BOARD.md                 Master board (template: templates/MASTER_BOARD.md); only the Master writes it
  sessions/<id>/BRIEF.md       written by the Master   (template: templates/SESSION_BRIEF.md)
  sessions/<id>/STATUS.md      written by the Main Session after every meaningful step (template: templates/SESSION_STATUS.md)
  sessions/<id>/DECISIONS.md   Doug's answers, written by the Master or the session
/workspaces/wt/<issue>/    the worktrees (own branch, port, DB, venv)
```
- **Session id:** `S<n>-issue-<nn>-<slug>`, e.g. `S1-issue-02-tenant-leak`. It's on the brief's first line, in the tab name and in every STATUS.md.
- No direct session-to-session chat. Main Sessions write STATUS.md; the Master reads all of them to build the board.

## Starting a Main Session (Master)
0. **Overlap check:** compare the files the new issue likely touches with the open leases' diffs (`git -C /workspaces/wt/<other> diff --name-only origin/main...`); flag overlap on the board and in the brief (sequence them, or accept and expect a rebase).
1. Lease a worktree: `agents/scripts/wt-up <issue>` (port, DB, branch; [WORKTREES](WORKTREES.md)).
2. Write `/workspaces/wt/_control/sessions/<id>/BRIEF.md`: goal, done criteria, issue, worktree path, port, DB, rules, report format.
3. Give Doug the exact command: open a new terminal tab (VS Code terminal panel → **+**), rename it to `<id>`, then run:
```bash
cd /workspaces/wt/<issue> && claude --dangerously-skip-permissions "Read /workspaces/wt/_control/sessions/<id>/BRIEF.md and follow it"
```
4. Optional, without Doug: `tmux new -d -s <id> "cd … && claude '…'"` if tmux exists, or a headless `claude -p "…" > /workspaces/wt/_control/sessions/<id>/run.log &`. **Limit:** a headless session can't ask Doug anything; use it only for work with no decisions (e.g. a test sweep, a review).
5. Add the row to BOARD.md.

## Talking back
- Main Session → Master: `STATUS.md` (done / in progress / pending on Doug with recommendations, PR link, lease). Updated after every step.
- Doug answers a decision by typing it in that session's tab ("D1 a"), or tells the Master, which writes it into `sessions/<id>/DECISIONS.md` and tells Doug to nudge the session ("read DECISIONS.md").
- Main Session finished → final STATUS.md, `wt-down <issue>`, the Master marks the row done.

## Quick tasks
The Master always starts a session for a task, unless **Doug says** "do it inline": then the Master acts as the Main Session for that one task (still via subagents) and goes back to Master duties right after.

## Permissions for new sessions and subagents
- Doug's default for this kit: **allow all**. Start every Main Session with `claude --dangerously-skip-permissions` (no approval prompts), so sessions never block on prompts.
- Subagents inherit their session's mode, so they also run without prompts.
- Headless runs: `claude -p --dangerously-skip-permissions "…"`.
- Safer fallback if Doug or the interviewer prefers it: `claude --permission-mode acceptEdits` (edits auto-approved, commands still prompt).
- Guardrails still apply by rule (see [SAFETY](SAFETY.md)): no push to main, no force push, no merge without Doug's ack, stay inside /workspaces. Allow-all removes the prompts, not the rules.
