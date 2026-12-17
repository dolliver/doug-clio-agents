# Latest code, worktrees, ports and leases

Back to [AGENTS.md](../../AGENTS.md). Scripts → [agents/scripts/](../scripts/README.md).

## Always read and build on latest `origin/main`
`git fetch origin` and read `origin/main`, or use a fresh worktree. Never trust a stale checkout. **Never work on `main`**: the main checkout is for the Master, pulls and reading.

## One worktree per issue, each with its own environment
| | main checkout | worktree 1 | worktree 2 |
|---|---|---|---|
| path | `/workspaces/<repo>` | `/workspaces/wt/<issue>` | `/workspaces/wt/<issue>` |
| branch | main | `fix/<issue>-<slug>` | `feat/<issue>-<slug>` |
| port | 8000 | 8001 | 8002 |
| DB | repo default | `/workspaces/wt/<issue>/.wt/dev.db` | own file |
| venv | `.venv` | own `.venv` | own `.venv` |

- Each worktree runs the app with the repo's own command ([PROJECT_SETUP §3](../PROJECT_SETUP.md)) plus its own `PORT` and `DATABASE_URL`. Tests use the same per-worktree DB settings, so parallel servers and tests never collide.
- Each worktree is set up, tested and validated on its own: own venv, own baseline (`pytest -q` before any change), own evidence.
- A new worktree doesn't contain git-ignored or excluded files: `wt-up` copies `.env` and the agent kit (`AGENTS.md`, `CLAUDE.md`, `agents/`, Copilot files) from the main checkout. Never commit or print `.env`.

## The lease registry: one file
**`/workspaces/wt/_control/leases.json`** (`CONTROL_DIR`), rendered as **`/workspaces/wt/_control/LEDGER.md`** on every change and printed by `wt-status`. Why there: it sits **outside every checkout**, so it can never be committed or pollute a diff, every session and worktree sees the same file, and it survives worktree removal. The same folder holds the Master board and session files ([SESSIONS](SESSIONS.md)). One row per worktree:
`issue · branch · path · port · db · pid · owner (e.g. S2 / Developer 1) · status (leased | running | in review | merged | released) · started · expires`
Rules:
1. **Take a lease before creating a worktree:** next free port (not leased and not listening), write the row. `wt-up` does it.
2. **Update the PID** whenever the server starts or stops.
3. **Never reuse a port that is still leased.** Leases expire after 4 h without renewal (`wt-up` again renews); an expired row is released only by `wt-down`, never by hand-editing.
4. **Clean-up:** kill the PID, `git worktree remove`, delete the branch if merged, release the row. `wt-down <issue>`; `wt-down --all` is the kill switch.
5. The Master reads the LEDGER (via `wt-status`) for the board. Status, PR and running subagents are set with `wt.py update <issue|S-id> status=… pr=… subagents=…` (or `wt-status --set <issue> <status>`). Session ids are added with `wt.py register-session` ([SESSIONS](SESSIONS.md)).
6. Never remove a worktree with uncommitted or unpushed work without asking Doug (`wt-down` refuses unless `--force`).

## Project folders (artefacts)
Each task's files (SUMMARY, FINDINGS, TEST_PLAN, REVIEW, EVIDENCE) live in the **main checkout** at `projects/small/<S-id>--wt-<dir>--<branch>/`, so all projects show in one place; `wt-up` creates it, and `wt.py evidence` writes to it from inside any worktree. `projects/` is in `.git/info/exclude`: **never `git add` it, never in a fix PR.** To keep them at the end: copy them out, or commit them on a separate `docs/` branch if the interviewer wants.

## Instruction changes reach running worktrees
The kit in each worktree is a copy. After editing any kit file in the main checkout: `agents/scripts/wt-sync-kit <issue>` (or `--all`) re-copies it into existing worktrees (never over files the repo tracks). Then tell each session: "instructions changed: re-read AGENTS.md and <file>".

## Commands
Install, run, test and API commands for this repo: [PROJECT_SETUP](../PROJECT_SETUP.md) (the only project-specific file).
