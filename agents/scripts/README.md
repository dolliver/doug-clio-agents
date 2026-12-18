# Scripts: what they do and how to adjust them

Back to [AGENTS.md](../../AGENTS.md) · [WORKTREES](../shared/WORKTREES.md). Bash + Python 3 standard library, nothing to install. All logic is in **`wt.py`**; the `wt-*` files are 3-line shortcuts to it, and `install-kit.sh` only copies files. `<key>` = issue number (`12`), `issue-12` or the session label (`S1-issue-12`).

## Scripts
| Command | What it does | When | Changes on disk |
|---|---|---|---|
| `install-kit.sh <repo> [--repo\|--update\|--user]` | copies the kit, never overwrites (`--repo`); refreshes an earlier install but keeps `PROJECT_SETUP.md` (`--update`) | once per repo; after a new kit version | repo root files + `.git/info/exclude`; `--update`: old copies in `.kit-backup/`; `--user`: `~/doug-kit`, `~/.claude/CLAUDE.md` |
| `wt-up <issue> <slug> [--owner S1/Main] [--initiative issue-03] [--mode small\|full] [--no-server] [--services a,b\|all]` | worktree from the default branch, unique port, own DB path, install, baseline tests, project folder, server | start of a task | `<repo>.worktrees/<slug>`, branch `fix/<issue>-<slug>`, `projects/`, `agent-control/` |
| `wt-down <key> [--force]` · `--all` | stops the server, removes the worktree, deletes the branch if merged, releases the lease | end of a task; `--all` = kill switch | removes the worktree and the database it created; keeps the project folder |
| `wt.py start <key> [service …]` · `stop <key> [service …]` | starts the server, or the named services with what they need, each health-checked; stops only processes it started | any time | `.wt/*.log` in the worktree, ledger |
| `wt-status [--set <key> <status>]` | reconciles ports and rewrites the ledger | any time | `agent-control/ledger.md` |
| `wt-project <initiative> <slug> [--mode full]` | creates or repairs a project folder without a worktree | planning only | `projects/` |
| `wt-sync-kit <key>` · `--all` | copies changed kit files into existing worktrees | after editing the kit | untracked kit files in the worktrees |
| `wt.py register-session <S-id>\|--master [--id <id>]` · `inbox <S-id\|MASTER> "<msg>"` · `update <key> field=value` | session ids, messages, ledger fields (mode, pr, subagents, status, owner, next) | every stage | `agent-control/` |
| `wt.py evidence <key> "<claim>" [--role R] [--source path:line] [--observation T] [--confidence C] [--implication T] -- <command>` · `--note "<ref>"` | runs and logs a check, secrets redacted, prints the ID | every finding | project folder: `EVIDENCE.md`, `evidence/` |
| `wt.py pr-lint <body\|guide\|details> <file> [--issue N] [--docs-only]` | PR text quality bar; exit 1 on a problem. `--docs-only`: a `Docs only: <reason>` line replaces the test rows | before posting | nothing |
| `wt.py pr-check <key>` | the same lint on the live PR body and both comments; docs-only accepted only if no code file changed | before Ready for review | nothing |
| `wt.py smoke <key> [service] [/path]` · `base` | calls the worktree's server, if its port is uniquely leased · prints the detected default branch | after start · any time | ledger · nothing |
| `wt.py check` · `migrate [--from <dir>]` | checks the whole layout · migrates the old layout (`/workspaces/wt/_control`) into this one | end of a task · once | check: nothing; migrate: `projects/`, `agent-control/` |

## Adjust for this repo
**First change the `env` block in [PROJECT_SETUP §6](../PROJECT_SETUP.md).** Environment variables of the same name win. Built-in defaults:

| Variable | Default | Meaning |
|---|---|---|
| `WT_ROOT` | `<repo>.worktrees` next to the repo | where worktrees go |
| `WT_BASE_BRANCH` | empty = detect (`origin/HEAD`, `origin/main`, `origin/master`, current branch) | branch to start from |
| `WT_BASE_PORT` | `8001` | first port to lease |
| `WT_INSTALL_CMD` | venv + `pip install -e ".[dev]"` | runs once in the new worktree; add migrate and seed here with `&&` |
| `WT_RUN_CMD` | `uvicorn app.main:app --host 127.0.0.1 --port {port}` | server; `{port}`, `{db}`, `{path}` are filled in; it also gets `PORT` and `DATABASE_URL` |
| `WT_TEST_CMD` | `pytest -q` | baseline, saved in `.wt/baseline.txt` |
| `WT_DATABASE_URL` | `sqlite:///{db}` | `{db}` = `<worktree>/.wt/dev.db` |
| `MAX_RUNNING` · `LEASE_HOURS` · `STALE_MIN` | `3` · `4` · `10` | running servers · lease length · minutes before STALE |

**Database, backend and frontend separately:** set `WT_SERVICES` and the `SVC_*` / `WT_DB_*` lines, listed with an example in [PROJECT_SETUP §6](../PROJECT_SETUP.md). Without `WT_SERVICES` nothing changes.

In the single-server setup the install command doesn't get `DATABASE_URL`, so a seed step names it: `… && DATABASE_URL=sqlite:///.wt/dev.db python -m app.seed`.

**Edit `wt.py` only if the config can't express it.** Who owns what: worktree creation `up()`, `base_ref()`, removal `down()` · ports `next_port()`, `reconcile_ports()` · single server `start()`, `stop()` · services `start_services()`, `needs()`, `healthy()`, `stop_one()` · database path `up()`, URL `DB_URL`, create/migrate/seed `prepare_db()`, drop `drop_db()` · kit copy `copy_kit()` · ledger `write_ledger()` · project files `project_files()` · evidence `evidence()`, `redact()` · PR text `lint()`, `SECTIONS`, `pr_problems()` · acceptance `check()`.

## After any edit
1. `python3 agents/scripts/wt.py` prints the usage (so the file still loads).
2. Try it on a throwaway: `wt-up 999 kit-test`, `wt.py smoke 999 /`, `wt.py check`, then `wt-down 999 --force` (its branch was never pushed, so a plain `wt-down` refuses). Delete `projects/issue-999--issue-999-kit-test/` and its line in `projects/INDEX.md`.
3. `wt-sync-kit --all`, then tell running sessions to re-read the changed file.
4. Record the change and the reason in the project folder's `DECISIONS.md`.

## Don't weaken
Secret redaction · refusing to remove a worktree with uncommitted or unpushed work · stopping only PIDs it started (checked by start time) · dropping only a database it created, by exact name · one port per lease · `pr-lint` failures: fix the PR text, not the lint.

## Without the scripts
```bash
git fetch origin && git worktree add ../<repo>.worktrees/<slug> -b fix/<issue>-<slug> origin/<default branch>
cp -R AGENTS.md CLAUDE.md agents .github ../<repo>.worktrees/<slug>/        # only if the kit isn't tracked by git
python3 -c "import socket; s=socket.socket(); s.bind(('127.0.0.1',0)); print(s.getsockname()[1])"   # a free port
cd ../<repo>.worktrees/<slug> && mkdir -p .wt && DATABASE_URL=sqlite:///.wt/dev.db PORT=<port> <start command>
```
Keep `.wt/`, `projects/` and `agent-control/` in `.git/info/exclude`. Write port, PID and branch in `agent-control/ledger.md` by hand. Log evidence by hand in the project folder's `EVIDENCE.md`: ID, time, commit, command, exit code, key output, what it means; no secrets. When done: stop your own PID, then `git worktree remove`.
