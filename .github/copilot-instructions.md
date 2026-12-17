**Session start (mandatory, every chat):** read `agents/README.md`, then `agents/PROJECT_SETUP.md` (flag TODOs), then the rule files for your role (list in `AGENTS.md` → Session start); in a session also its `BRIEF/STATUS/DECISIONS.md` in `/workspaces/wt/_control/sessions/<id>/`. Confirm: `Read: … | Role: … | Mode: …`. If Doug says instructions changed, re-read `AGENTS.md` and the changed file.

# Copilot instructions

Follow `AGENTS.md` (repo root) and `agents/README.md`. Copilot specifics: `agents/shared/TOOL_MODES.md` (one agent per chat; the Reviewer is a new chat with no history).

If links aren't followed, these five rules still apply:
1. Start every task with "Small task or full project?" and recommend small task.
2. Validate before fixing: reproduce, show impact, ask for an ack. Collect decisions as numbered 5-part items with a recommendation; keep working on what doesn't depend on them.
3. Never work on main: one worktree, port and DB per issue (`agents/scripts/wt-up <issue>`). Failing test first; `pytest -q` and `ruff` green with output shown.
4. PR body for leaders/PMs, plus comments `## AI reviewer guide` and `## Engineering details`; sign every post `— Copilot <Role> (AI)`. Review in a new chat with `agents/templates/REVIEW_REQUEST.md`; no merge without Doug's ack.
5. Safety: no force push, never print secrets, ports private, report failures plainly.
