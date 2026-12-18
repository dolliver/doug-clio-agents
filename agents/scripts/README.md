# Worktree scripts

Back to [WORKTREES](../shared/WORKTREES.md). Plain bash + Python 3 standard library; no installs. Everything lands under the main checkout (found from any worktree via `git worktree list`), git-excluded: `agent-control/` (ledger.md, leases.json, sessions/) and `projects/<initiative>--<worktree-slug>/`. Worktrees: `WT_ROOT` (default `/workspaces/<repo>.worktrees`).

| Command | Does |
|---|---|
| `agents/scripts/wt-up <issue> <slug> [--owner S1/Main] [--initiative issue-03] [--mode small\|full] [--no-server]` | lease a unique private port, create `/workspaces/<repo>.worktrees/issue-<nn>-<slug>` on `fix/<issue>-<slug>` from `origin/main`, venv + install + baseline, project folder + `worktree` symlink + INDEX row, start the server with its own DB |
| `agents/scripts/wt-down <issue> [--force]` · `wt-down --all` | kill the server, remove the worktree, delete the branch if merged, release the lease. `--all` = kill switch |
| `agents/scripts/wt-project <initiative> <worktree-slug> [--mode full]` | create/repair a project folder (all required files, `evidence/`, INDEX row) without a worktree |
| `agents/scripts/wt-sync-kit <issue>` · `--all` | re-copy kit files from the main checkout into existing worktrees; then tell sessions to re-read |
| `agents/scripts/wt.py register-session <S-id>\|--master [--id <id>] [--tab <name>]` | record the Claude session id in the LEDGER (auto-detect from the newest transcript for the cwd: best-effort) |
| `agents/scripts/wt.py update <issue\|S-id> key=value …` | set mode, pr, subagents, status, owner, next; refreshes "last update" |
| `agents/scripts/wt.py inbox <S-id\|MASTER> "<msg>" --from <S-id>` | append a timestamped line to that session's INBOX (locked) |
| `agents/scripts/wt.py evidence <key> "<claim>" [--role R] [--source path:line] [--observation T] [--confidence high\|medium\|low] [--implication T] -- <command…>` · `--note "<ref>"` | run + log evidence (redacted) to the project folder's EVIDENCE.md and evidence/; prints the E-id |
| `agents/scripts/wt.py smoke <key> [/path]` | curl the worktree server; refuses unless its port is uniquely leased and the PID is alive |
| `agents/scripts/wt.py pr-lint <body\|guide\|details> <file> [--issue N]` | quality bar, run before posting; exit 1 on a missing issue link or section, stub phrase, leftover placeholder, ID missing from the Evidence summary (or a row with empty cells), fewer than 4 test-case rows (body), local path. Length is only a warning |
| `agents/scripts/wt.py pr-check <key>` | fetch the recorded PR's live body + both comments and run the same lint; must PASS before Ready for review |
| `agents/scripts/wt.py check` | acceptance check: INDEX complete, required files + `evidence/` + resolving symlink per folder, no placeholder-only files, no artefacts in worktrees, ledger fields, every PR links its issue and passes pr-lint, no active old control path |
| `agents/scripts/wt.py migrate [--from <old dir>]` | migrate the old `/workspaces/wt/_control` layout (leases, sessions, projects/small and full) into the canonical one, fill missing files, create symlinks, then run check |
| `agents/scripts/wt-status` · `wt-status --set <issue> <status>` | regenerate and print `ledger.md` (dead PIDs, expired leases, STALE >10 min) (marks dead PIDs and expired leases) · change a row's status |

Configuration (run/install/test commands, base branch, port base, DB URL, caps) comes from the `env` block in [PROJECT_SETUP.md §6](../PROJECT_SETUP.md); environment variables override it. The server gets `PORT` and `DATABASE_URL`; logs go to `<worktree>/.wt/server.log`; the baseline test run to `<worktree>/.wt/baseline.txt`.
