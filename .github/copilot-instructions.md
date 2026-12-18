**Session start (mandatory, every chat):** load `AGENTS.md`, `agents/README.md`, `agents/PROJECT_SETUP.md` (flag TODOs), your role/mode files (list in `AGENTS.md` → Session start), `agents/shared/CHECKS_AND_TESTS.md`, `agents/shared/SAFETY.md` and this file; in a session also `agent-control/sessions/<S-id>/BRIEF.md`, `DECISIONS.md`, `INBOX.md` and the project folder `projects/<initiative>--<slug>/`. Report the exact paths loaded: `Loaded: … | Role: … | Mode: … | Issue: #N`. Artefacts go in the project folder, never the worktree. Every PR body starts with `Closes #N`. If Doug says instructions changed, re-read `AGENTS.md` and the changed file.

# Copilot instructions

Follow `AGENTS.md` (repo root) and `agents/README.md`. Copilot specifics: `agents/shared/TOOL_MODES.md` (one agent per chat; the Reviewer is a new chat with no history).

If links aren't followed, these five rules still apply:
1. Start every task with "Small task or full project?" and recommend small task.
2. Validate before fixing: reproduce, show impact, ask for an ack. Collect decisions as numbered 5-part items with a recommendation; keep working on what doesn't depend on them.
3. Never work on main: one worktree, port and DB per issue (`agents/scripts/wt-up <issue>`). Failing test first; `pytest -q` and `ruff` green with output shown.
4. PR body for leaders/PMs, plus comments `## AI reviewer guide` and `## Engineering details`; sign every post `— Copilot <Role> (AI)`. Review in a new chat with `agents/templates/REVIEW_REQUEST.md`; no merge without Doug's ack.
5. Safety: no force push, never print secrets, ports private, report failures plainly.
