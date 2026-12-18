# PROJECT_SETUP: how to build, run and test THIS repo

> ⚠️ **ADJUST BEFORE STARTING** — this is the only project-specific file. Doug fills it in for the actual repo (framework, commands, ports, test runner) before the first session. Agents: if a value still says TODO or looks wrong for this repo, verify it (README, Makefile, pyproject, package files) and propose the fix in Pending on Doug before relying on it.

Back to [AGENTS.md](../AGENTS.md). Prefilled for a FastAPI shape (`uvicorn app.main:app`); every value is an example until confirmed.

## 0. How this repo runs (the Master fills this first)
Instruction: [AGENTS.md](../AGENTS.md#work-out-how-the-repo-runs-before-fixing-anything); where to look, start order and isolation: [STACK](shared/STACK.md). Cite `file:line` for each value. Unknown = "Evidence unavailable — reason — next action". Names of env variables only, never values.

**Services**, in start order (delete rows the repo doesn't have):

| Service | Folder | Install | Start | Port | Depends on | Health check | Env variable names | Logs | Stop | Source (file:line) |
|---|---|---|---|---|---|---|---|---|---|---|
| TODO: database | | | | | | | | | | |
| TODO: migrations + seed | | | | | | | | | | |
| TODO: backend | | | | | | | | | | |
| TODO: worker | | | | | | | | | | |
| TODO: frontend | | | | | | | | | | |

**Infrastructure** (cloud, containers, queues, caches, storage, search, third-party APIs, auth, deploy workflows):

| What it is | Defined where (file:line) | Needed to run locally? | Local substitute (compose, emulator, fake, none) | Env variable names | Services that depend on it |
|---|---|---|---|---|---|
| TODO | | | | | |

**Can't be tested locally:** TODO
**Frontend's API address is set by:** TODO (variable or proxy, file:line) · **Backend's allowed origins:** TODO

## 1. Project type and framework   (TODO: confirm)
Type: **FastAPI web API** (alternatives: Flask, Django, plain library, CLI).
Detection checklist (Claude Researcher, 2 min):
| Look for | Means |
|---|---|
| `from fastapi import` / `FastAPI()`; `app/main.py` | FastAPI → uvicorn, `/docs` |
| `Flask(__name__)`, `create_app()` | Flask → `flask run` |
| `manage.py`, `settings.py`, `urls.py` | Django → `manage.py runserver`, migrations |
| `[project.scripts]` / `console_scripts`, no server | CLI → run the entry point |
| only a package + tests | library → tests are the app |
| `pyproject.toml` (`[tool.poetry]` / `uv.lock` / `requirements*.txt`) | which install tool |
| `Makefile`, `.github/workflows/*.yml`, `.pre-commit-config.yaml`, `alembic.ini` | the repo's own commands; prefer them |

## 2. Install / build   (TODO: confirm)
```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"            # or: pip install -r requirements.txt -r requirements-dev.txt
# poetry install | uv sync | pip-sync requirements*.txt   ← follow the repo's lockfile tool; never add deps unasked
# Node (only if package.json): npm ci
```

## 3. Bring the app up   (TODO: confirm)
| Framework | Run (port from `$PORT`) |
|---|---|
| FastAPI | `uvicorn app.main:app --reload --host 127.0.0.1 --port $PORT` |
| Flask | `flask --app app run --port $PORT` |
| Django | `python manage.py migrate && python manage.py runserver 127.0.0.1:$PORT` |
| CLI | `python -m <pkg> --help` |
- Env: `PORT` (main checkout 8000; worktrees 8001+ from the lease), `DATABASE_URL` (per worktree SQLite, see §6), anything in `.env.example` (copy to `.env`, dev values only, never printed).
- Migrations: `alembic upgrade head` / `manage.py migrate` if present. Seed: `make seed` / `python -m app.seed` if present (TODO: confirm).
- Health check: `curl -s 127.0.0.1:$PORT/health` (or `/docs`). Port forwarding stays **private**.

## 4. Test an API by hand   (TODO: confirm headers and auth)
- **Find endpoints:** FastAPI `@router.get/post` and `app.include_router(...)` (`grep -rn "@router\.\|include_router" app/`), or open `http://127.0.0.1:$PORT/docs`; Flask `@app.route`/blueprints; Django `urls.py` (DRF: browsable API in the browser).
- **Call it** (tenant header shown as a generic example):
```bash
curl -s "127.0.0.1:$PORT/matters?limit=5" -H "X-Firm-Id: 1" -H "Authorization: Bearer $DEV_TOKEN" | python -m json.tool
curl -s -X POST "127.0.0.1:$PORT/invoices" -H "Content-Type: application/json" -H "X-Firm-Id: 1" \
     -d '{"matter_id": 3, "amount": "120.50"}' | python -m json.tool
# optional: http :$PORT/matters X-Firm-Id:1      (httpie, if installed)
```
- **Reproduce a bug: curl first, then a pytest test** that fails for the same reason:
```python
from fastapi.testclient import TestClient
from app.main import app
def test_other_firm_cannot_read_matter():
    c = TestClient(app)
    r = c.get("/matters/42", headers={"X-Firm-Id": "2"})   # matter 42 belongs to firm 1
    assert r.status_code == 404
```
  Django: `self.client.get(...)` in a `TestCase`; Flask: `app.test_client()`.

## 5. Tests and lint   (TODO: confirm; prefer `make test` / CI's commands)
```bash
pytest -q                                   # full suite (record the baseline on a fresh worktree)
pytest -q tests/test_x.py::test_y           # one test;  -k "keyword"  ·  -x stop at first failure
pytest -q --cov=app --cov-report=term-missing   # coverage, if pytest-cov is installed
ruff check . && ruff format --check .       # lint + format
mypy app                                    # if configured
pre-commit run --all-files                  # if .pre-commit-config.yaml exists
pytest -s -k name                           # with breakpoint() in the code to debug
```

## 6. Worktree overrides (read by `agents/scripts/wt.py`)
`wt.py` reads the `env` block below (KEY=VALUE, `{port}` / `{db}` / `{path}` are filled in). Environment variables of the same name win.
```env
WT_BASE_BRANCH=
WT_BASE_PORT=8001
WT_INSTALL_CMD=python -m venv .venv && . .venv/bin/activate && (pip install -q -e ".[dev]" || pip install -q -r requirements.txt)
WT_RUN_CMD=uvicorn app.main:app --host 127.0.0.1 --port {port}
WT_TEST_CMD=pytest -q
WT_DATABASE_URL=sqlite:///{db}
WT_MIGRATE_CMD=
WT_SEED_CMD=
WT_ENV=
MAX_RUNNING=3
LEASE_HOURS=4
```

⚠️ **Set `WT_MIGRATE_CMD` and `WT_SEED_CMD`** (e.g. `alembic upgrade head`, `python -m app.seed`): `wt.py fresh` runs them, so before and after start from the same data. App reads another variable than `DATABASE_URL`? `WT_ENV=MYAPP_DATABASE_URL={dburl}`.

**Full-stack repo (optional).** Fill §0 first, then add lines like these to the `env` block above (this example isn't read). Without `WT_SERVICES`, `wt.py` runs one server as before.
```text
WT_SERVICES=backend,worker,frontend
WT_START=backend
WT_DATABASE_URL=postgresql://app:app@127.0.0.1:5432/{dbname}
WT_DB_PREFIX=app
WT_DB_CHECK_CMD=pg_isready -h 127.0.0.1 -p 5432
WT_DB_CREATE_CMD=createdb -h 127.0.0.1 -U app {dbname}
WT_DB_DROP_CMD=dropdb -h 127.0.0.1 -U app {dbname}
WT_MIGRATE_CMD=alembic upgrade head
WT_SEED_CMD=python -m app.seed
SVC_BACKEND_CMD=uvicorn app.main:app --host 127.0.0.1 --port {port}
SVC_BACKEND_PORT_BASE=8001
SVC_BACKEND_HEALTH=/health
SVC_BACKEND_NEEDS=database
SVC_BACKEND_ENV=CORS_ORIGINS=http://127.0.0.1:{frontend_port}
SVC_WORKER_CMD=celery -A app.worker worker
SVC_WORKER_NEEDS=database
SVC_FRONTEND_DIR=frontend
SVC_FRONTEND_INSTALL=npm ci
SVC_FRONTEND_CMD=npm run dev -- --host 127.0.0.1 --port {port} --strictPort
SVC_FRONTEND_PORT_BASE=5174
SVC_FRONTEND_HEALTH=/
SVC_FRONTEND_NEEDS=backend
SVC_FRONTEND_ENV=VITE_API_URL=http://127.0.0.1:{backend_port}
```
- Per service: `SVC_<NAME>_CMD` (required), `_DIR`, `_INSTALL`, `_PORT_BASE` (leave out for no port), `_HEALTH` (a path, or a command; without it: the port answers, or still running after 2 s), `_NEEDS`, `_ENV` (space-separated `NAME=value`), `_TIMEOUT` (60 s). `WT_ENV` applies to every service and step. `WT_START` = what starts by default.
- Filled in: `{port}` (own), `{<service>_port}`, `{path}`, `{db}` (SQLite file), `{dbname}` (`app_issue_12`), `{dburl}`.
- SQLite: leave out the `WT_DB_CHECK/CREATE/DROP` lines; migrate and seed still run.
- **Start the shared database server yourself**, once, from the main checkout. `WT_DB_CREATE_CMD` must fail if the database exists, so `wt-down` only ever drops a database it created.
- Local development passwords only. A real one comes from the environment (e.g. `PGPASSWORD`), never from this file.
- The baseline tests get this worktree's `DATABASE_URL`. If they wipe tables, give them their own database in `WT_TEST_CMD`.

## 7. Known gotchas
- Codespace forwarded ports are **private**; keep them that way. Use `127.0.0.1:<port>` from the terminal.
- The default branch may be `main` or `master`: an empty `WT_BASE_BRANCH` detects it, and `agents/scripts/wt.py base` prints it (e.g. `origin/master`). Set it only to build on another branch.
- A new worktree lacks git-ignored files (`.env`, DB): `wt-up` copies `.env` and the kit; each worktree gets its own DB.
- If the app ignores `DATABASE_URL`, find its settings variable, update §3 and set `WT_ENV` in §6.
