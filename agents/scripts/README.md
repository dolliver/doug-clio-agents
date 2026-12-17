# Worktree scripts

Back to [WORKTREES](../shared/WORKTREES.md). Plain bash + Python 3 standard library; no installs. Registry: `/workspaces/wt/_control/leases.json`. Locations are two variables: `WT_ROOT` (worktrees, default `/workspaces/wt`) and `CONTROL_DIR` (runtime channel, default `$WT_ROOT/_control`), `PROJECTS_DIR` (artefacts, default `<main checkout>/projects/`, detected from `git worktree list` and added to `.git/info/exclude`).

| Command | Does |
|---|---|
| `agents/scripts/wt-up <issue> [slug] [--owner S2/Developer1] [--no-server]` | lease next free port, create `/workspaces/wt/<issue>` on `fix/<issue>-<slug>` from `origin/main`, venv + install, start the server on its port with its own DB, record the PID |
| `agents/scripts/wt-down <issue> [--force]` · `wt-down --all` | kill the server, remove the worktree, delete the branch if merged, release the lease. `--all` = kill switch |
| `agents/scripts/wt-project small <issue> <slug> [--owner S2]` · `wt-project full <slug>` | create a small-task folder (wt-up does it automatically) or a full-project skeleton under `<main checkout>/projects/` (works from any worktree), and add a line to `INDEX.md` |
| `agents/scripts/wt-sync-kit <issue>` · `--all` | re-copy kit files from the main checkout into existing worktrees; then tell sessions to re-read |
| `agents/scripts/wt.py register-session <S-id>\|--master [--id <id>] [--tab <name>]` | record the Claude session id in the LEDGER (auto-detect from the newest transcript for the cwd: best-effort) |
| `agents/scripts/wt.py update <issue\|S-id> key=value …` | set mode, pr, subagents, status, owner; refreshes "last update" |
| `agents/scripts/wt.py inbox <S-id\|MASTER> "<msg>" --from <S-id>` | append a timestamped line to that session's INBOX (locked) |
| `agents/scripts/wt.py evidence <S-id> "<claim>" [--role R] -- <command…>` · `--note "<ref>"` | run + log evidence (redacted) to the task's EVIDENCE.md and evidence/; prints the E-id |
| `agents/scripts/wt-status` · `wt-status --set <issue> <status>` | regenerate and print `LEDGER.md` (dead PIDs, expired leases, STALE >10 min) (marks dead PIDs and expired leases) · change a row's status |

Configuration (run/install/test commands, base branch, port base, DB URL, caps) comes from the `env` block in [PROJECT_SETUP.md §6](../PROJECT_SETUP.md); environment variables override it. The server gets `PORT` and `DATABASE_URL`; logs go to `<worktree>/.wt/server.log`; the baseline test run to `<worktree>/.wt/baseline.txt`.
