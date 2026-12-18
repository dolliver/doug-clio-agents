# Full-stack repos: find every part, start each one separately

Back to [AGENTS.md](../../AGENTS.md). Expands "Work out how the repo runs". The Master does this once per repo and fills both tables in [PROJECT_SETUP §0](../PROJECT_SETUP.md); sessions read them.

## 1. Discover (read files first, run nothing)
| Look in | It tells you |
|---|---|
| `.github/workflows/*` (or other CI) | often the most reliable recipe: versions, services, install, migrate, test |
| `compose.yaml` / `docker-compose*.yml`, `.devcontainer/` | database, cache, queue; images, ports, health checks |
| `Makefile`, `Procfile`, `justfile`, `scripts/` | the start, seed and worker commands the team uses |
| `package.json` (root **and** each workspace), lockfile | frontend folder, dev script, package manager, dev port |
| `pyproject.toml`, `requirements*.txt` | backend install tool, entry points, worker library |
| `alembic.ini`, `manage.py`, `prisma/`, `migrations/` | migration tool; look for a seed script nearby |
| `.env.example`, settings modules | variable **names** (never open or print a real `.env`) |
| `*.tf`, `cdk.json`, `template.yaml`, `Pulumi.yaml`, `Dockerfile*`, `k8s/`, `helm/`, `serverless.yml`, deploy workflows | infrastructure and deployment |
| client code and settings (`boto3`, `redis`, `celery`, search, payment, e-mail, auth SDKs) | services the app needs that no compose file mentions |

Cite `file:line` for every value. If two files disagree, say so and prefer CI. Unknown = "Evidence unavailable — reason — next action"; never guess.

## 2. Start in this order, each one healthy before the next
1. **Local infrastructure the issue needs:** database server, cache, queue, storage emulator
2. **Create the database → migrate → seed**
3. **Backend** (health endpoint answers)
4. **Worker**, if the issue involves background jobs
5. **Frontend** (page loads **and** one API call from it succeeds)

**Start only what the issue needs.** A backend bug: database + backend. A frontend bug: add the frontend. An e-mail or report bug: add the worker.

When something fails, **name the part, the command, the exit code and the last log lines** (secrets removed): "migrate failed: `relation firm already exists`, log `.wt/migrate.log`". Never "the app doesn't start". Nothing after it is started.

## 3. Keep worktrees apart
- **Ports:** each worktree has its own backend port **and** its own frontend port. Bind to `127.0.0.1`. Make the dev server fail if its port is taken (Vite: `--host 127.0.0.1 --port <p> --strictPort`), or it silently moves to another worktree's port.
- **SQLite:** one file per worktree, `.wt/dev.db`.
- **Postgres / MySQL:** **one shared server, one database per worktree**, e.g. `app_issue_12`, created, migrated and seeded for that worktree. Not one container per worktree: slower and heavier. Start the shared server once, from the main checkout.
- **Drop only a database this worktree created,** under exactly that name. Never the default, the main checkout's or another worktree's.
- **Frontend → its own backend.** Find the API address: an env variable (`VITE_API_URL`, `NEXT_PUBLIC_API_URL` …) or the dev proxy (`vite.config.*`, `next.config.*`). Point it at this worktree's backend, then check in the backend's log that the request arrived **there**.
- **Backend CORS** must allow this worktree's frontend origin (`http://127.0.0.1:<frontend port>`; `localhost` is a different origin). With a dev proxy, CORS isn't needed.
- **Cache and queue on a shared server:** own Redis database number or key prefix, own queue name. Otherwise one worktree's worker takes another's jobs.
- **Tests that wipe tables** get their own database, e.g. `app_issue_12_test`, or they destroy the seed data.
- **Hard-coded port or URL?** Override it from outside, in this order: command-line flag, environment variable, a git-ignored local file (`.env.local`, `compose.override.yaml`). If none works, run one worktree at a time for that part and say so. Never put the override in the PR.

**With the scripts:** put the commands in [PROJECT_SETUP §6](../PROJECT_SETUP.md). Then `wt-up 12 slug --services backend` leases the ports, creates, migrates and seeds the database, and starts the backend once each step is healthy. Later: `wt.py start 12 frontend`, `wt.py stop 12 [service]`, `wt.py smoke 12 frontend /`. The ledger shows each service; `wt-down` stops only what it started and drops only the database it created. Redis numbers, queue names and test databases are yours to set (`WT_ENV`, `SVC_<NAME>_ENV`, `WT_TEST_CMD`).

## 4. Infrastructure
- One row per item in the infrastructure table of [PROJECT_SETUP §0](../PROJECT_SETUP.md): Terraform, CDK, CloudFormation, Pulumi, Docker, Kubernetes/Helm, queues, caches, object storage, search, third-party APIs, auth, deploy workflows.
- **Local substitutes:** a compose service, an emulator (LocalStack, MinIO), a fake or a stub that the repo already has. If there is none, say **what can't be tested locally** in the table and in the PR's "Not tested".
- **Never** run `apply`, `deploy`, `destroy`, `up` against a cloud, `kubectl`/`helm` changes, or a deploy workflow. Never touch real cloud resources or credentials.
- **Allowed:** read-only checks without credentials: `terraform fmt -check`, `terraform init -backend=false` + `terraform validate`, `helm template`, `docker compose config --quiet`. A `plan`, `diff` or `synth` that needs credentials: only with Doug's OK.
- `docker compose config` without `--quiet` prints environment values: don't.
- **A PR that changes infrastructure** says in "Impact and risk": which resources are created, changed, **replaced** or deleted; the order of rollout (infrastructure or app first, and whether the old app works with the new infrastructure); the data-loss risk; and in "Rollback" the exact undo, including what a revert does not restore.
