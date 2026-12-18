**Session start (mandatory, every chat):** load `AGENTS.md`, `agents/README.md`, `agents/PROJECT_SETUP.md` (flag TODOs), your role/mode files (list in `AGENTS.md` → Session start), `agents/shared/CHECKS_AND_TESTS.md`, `agents/shared/SAFETY.md` and this file; in a session also `agent-control/sessions/<S-id>/BRIEF.md`, `DECISIONS.md`, `INBOX.md` and the project folder `projects/<initiative>--<slug>/`. Report the exact paths loaded: `Loaded: … | Role: … | Mode: … | Issue: #N`. Artefacts go in the project folder, never the worktree. Every PR body starts with `Closes #N`. If Doug says instructions changed, re-read `AGENTS.md` and the changed file.

Before fixing anything, work out how the repo runs: one table per service (and infrastructure) with folder, install, start, port, depends on, health check, logs and stop, each citing its file, unknowns marked, no env values; save it in `agents/PROJECT_SETUP.md` §0; then start them one at a time in dependency order, check each is healthy, and name exactly which one fails. Never deploy or apply.

# Copilot instructions

Follow `AGENTS.md` (repo root) and `agents/README.md`. Copilot specifics: `agents/shared/TOOL_MODES.md` (one agent per chat; the Reviewer is a new chat with no history).

If links aren't followed, these five rules still apply:
1. Start every task with "Small task or full project?" and recommend small task.
2. Validate before fixing: reproduce, show impact, ask for an ack. Collect decisions as numbered 5-part items with a recommendation; keep working on what doesn't depend on them.
3. Never work on main: one worktree, port and DB per issue (`agents/scripts/wt-up <issue>`). Failing test first; `pytest -q` and `ruff` green with output shown.
4. PR body plus comments `## AI reviewer guide` and `## Engineering details`; sign every post `— Copilot <Role> (AI)`. Review in a new chat with `agents/templates/REVIEW_REQUEST.md`; no merge without Doug's ack.
5. Safety: no force push, never print secrets, ports private, report failures plainly.

**PR text and tests, in short (rules: [PR_PROCESS](../agents/shared/PR_PROCESS.md); example: [PR_BODY_GOOD](../agents/templates/examples/PR_BODY_GOOD.md)):**
- Right after `Closes #N`: `**Complexity:** S · **Risk:** XS · **Value:** L · **Reversible:** Yes` (XS–XL; Yes/No/Partially (why)). Values only; justify each one in its own section.
- The body starts with `Closes #N`, then that line, then: Human, read this · What changed · Why · Impact and risk · How it was tested · Evidence summary · Rollback. Body and both comments each make sense to someone who can't open our files; never "see the PR comment".
- Evidence IDs are never alone: say what was found, then `(local evidence E21)`, and end with a table: ID | What we ran or read | What it showed | What it means.
- Test the reported bug plus 3–5 different variations, before and after the fix, **on the real API** (`wt.py fresh` + `wt.py api`) and as tests, and show both tables. Tests alone are not enough. Another bug found = a separate issue.
- `EVIDENCE.md` = findings only, verdicts in words (BUG REPRODUCED, FIXED, UNCHANGED …). Attempts, setup, lint and git go to `evidence_tracking_log.md`; never cite its L-ids in a PR.
- **History:** `TEST_PLAN.md` holds only each test item's last result; `TRACKER.md` is append-only, one row per event (every test run, change, decision, PR, review, merge). `wt.py` adds most rows; add the issue, changes and decisions with `wt.py track`. Never edit a row ([how](../agents/templates/TRACKER.md)).
- **Reviews** (`wt.py review-post`, `review-reply`, `review-check`)**:** every finding gets its own inline thread, and every round ends with a summary verdict (`CHANGES REQUESTED` or `APPROVED`). The Developer replies and leaves threads open; a fresh Reviewer rechecks and closes them. APPROVED only with every thread closed ([how](../agents/shared/REVIEW_LOOP.md#posting-inline-findings)).
- Run `agents/scripts/wt.py pr-lint <body|guide|details> <file> --issue N` before posting, and `wt.py pr-check <key>` before `## Ready for review`. Both must PASS.
