#!/usr/bin/env python3
"""Worktree lease registry. Usage: wt.py up <issue> [slug] [--owner X] [--no-server] | down <issue>|--all [--force] | status [--set <issue> <status>] | project small <issue> <slug> [--owner S2] | project full <slug> | sync-kit <issue>|--all"""
import json, os, signal, socket, subprocess, sys, time, fcntl
from datetime import datetime, timedelta, timezone

# ---- config: agents/PROJECT_SETUP.md `env` block, overridden by environment variables ----
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # <repo>/agents
def _setup():
    p, out = os.path.join(KIT, "PROJECT_SETUP.md"), {}
    if os.path.exists(p):
        txt = open(p).read(); i = txt.find("```env")
        if i >= 0:
            for line in txt[i + 6: txt.find("```", i + 6)].splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.split("=", 1); out[k.strip()] = v.strip()
    return out
_S = _setup()
def cfg(k, d): return os.environ.get(k, _S.get(k, d))
WT_ROOT = cfg("WT_ROOT", "/workspaces/wt")          # worktrees live here: <WT_ROOT>/<issue>
CONTROL_DIR = cfg("CONTROL_DIR", os.path.join(WT_ROOT, "_control"))  # shared runtime channel: leases, board, sessions
BASE_PORT = int(cfg("WT_BASE_PORT", "8001"))
MAX_RUNNING = int(cfg("MAX_RUNNING", "3"))           # cap: running worktree servers
LEASE_HOURS = float(cfg("LEASE_HOURS", "4"))
RUN_CMD = cfg("WT_RUN_CMD", "uvicorn app.main:app --host 127.0.0.1 --port {port}")
INSTALL_CMD = cfg("WT_INSTALL_CMD", 'python -m venv .venv && . .venv/bin/activate && pip install -q -e ".[dev]"')
TEST_CMD = cfg("WT_TEST_CMD", "pytest -q")
BASE_BRANCH = cfg("WT_BASE_BRANCH", "")
DB_URL = cfg("WT_DATABASE_URL", "sqlite:///{db}")
REG = os.path.join(CONTROL_DIR, "leases.json")
PROJECTS_DIR = os.environ.get("PROJECTS_DIR", os.path.join(CONTROL_DIR, "projects"))  # task/project artefacts
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # <repo>/agents
STATUSES = {"leased", "running", "in review", "merged", "released"}

def now(): return datetime.now(timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def sh(cmd, cwd=None, check=True): return subprocess.run(cmd, shell=True, cwd=cwd, check=check, text=True, capture_output=True)
def alive(pid):
    if not pid: return False
    try: os.kill(pid, 0); return True
    except OSError: return False
def listening(port):
    with socket.socket() as s: return s.connect_ex(("127.0.0.1", port)) == 0

class Registry:
    def __enter__(self):
        os.makedirs(os.path.join(CONTROL_DIR, "sessions"), exist_ok=True)
        self.f = open(REG + ".lock", "w"); fcntl.flock(self.f, fcntl.LOCK_EX)
        self.rows = json.load(open(REG)) if os.path.exists(REG) else []
        return self
    def save(self): json.dump(self.rows, open(REG, "w"), indent=2)
    def __exit__(self, *a): fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()
    def active(self): return [r for r in self.rows if r["status"] != "released"]
    def get(self, issue): return next((r for r in self.active() if r["issue"] == str(issue)), None)

def repo_root(): return sh("git rev-parse --show-toplevel").stdout.strip()

def up(issue, slug, owner, server):
    with Registry() as reg:
        if reg.get(issue): sys.exit(f"issue {issue} already leased; see wt-status")
        if server and sum(1 for r in reg.active() if alive(r.get("pid"))) >= MAX_RUNNING:
            sys.exit(f"cap reached: {MAX_RUNNING} running servers. wt-down one first.")
        used = {r["port"] for r in reg.active()}
        port = BASE_PORT
        while port in used or listening(port): port += 1
        path = os.path.join(WT_ROOT, str(issue)); branch = f"fix/{issue}-{slug}"
        row = dict(issue=str(issue), branch=branch, path=path, port=port, db=os.path.join(path, ".wt", "dev.db"),
                   pid=None, owner=owner, status="leased", started=iso(now()), expires=iso(now() + timedelta(hours=LEASE_HOURS)))
        reg.rows.append(row); reg.save()
    root = repo_root()
    sh("git fetch -q origin", cwd=root)
    base = f"origin/{BASE_BRANCH}" if BASE_BRANCH else ("origin/main" if sh("git rev-parse -q --verify origin/main", cwd=root, check=False).returncode == 0 else "origin/master")
    sh(f"git worktree add -q {path} -b {branch} {base}", cwd=root)
    os.makedirs(os.path.join(path, ".wt"), exist_ok=True)
    # git-ignored/excluded files are not in a new worktree: copy env and the agent kit (kit stays hidden via info/exclude)
    if os.path.exists(os.path.join(root, ".env")): sh(f'cp "{root}/.env" "{path}/.env"')
    copy_kit(root, path)
    print("installing deps ..."); r = sh(INSTALL_CMD, cwd=path, check=False)
    if r.returncode: print("install failed; see output:\n" + r.stderr[-2000:])
    else: print(f"baseline tests ({TEST_CMD}) ..."); t = sh(". .venv/bin/activate 2>/dev/null; " + TEST_CMD, cwd=path, check=False); open(os.path.join(path, ".wt", "baseline.txt"), "w").write(t.stdout[-5000:] + t.stderr[-2000:]); print("baseline: " + (t.stdout.strip().splitlines() or ["(no output)"])[-1])
    if server: start(issue)
    project_small(issue, slug, owner)
    status()

KIT_FILES = ("AGENTS.md", "CLAUDE.md", "agents", ".github/copilot-instructions.md", ".github/prompts", ".claude/settings.json")
def tracked(root, f): return sh(f'git ls-files --error-unmatch "{f}"', cwd=root, check=False).returncode == 0
def copy_kit(root, path):
    for f in KIT_FILES:
        src, dst = os.path.join(root, f), os.path.join(path, f)
        if not os.path.exists(src) or tracked(root, f): continue   # tracked files come with git; never overwrite them
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src): sh(f'mkdir -p "{dst}" && cp -R "{src}/." "{dst}/"')
        else: sh(f'cp "{src}" "{dst}"')

def sync_kit(issue):
    root = repo_root()
    with Registry() as reg: rows = reg.active() if issue == "--all" else [reg.get(issue)]
    for r in filter(None, rows):
        if os.path.isdir(r["path"]): copy_kit(root, r["path"]); print(f"{r['issue']}: kit synced -> tell that session to re-read AGENTS.md and the changed file")

def index_line(line):
    os.makedirs(PROJECTS_DIR, exist_ok=True); p = os.path.join(PROJECTS_DIR, "INDEX.md")
    if not os.path.exists(p): open(p, "w").write("# Projects index (Master keeps it)\n\n| Item | Kind | Link | Status |\n|---|---|---|---|\n")
    open(p, "a").write(line + "\n")

def project_small(issue, slug, owner):
    sid = (owner.split("/")[0] + "-") if owner.startswith("S") else ""
    name = f"{sid}issue-{issue}-{slug}"; d = os.path.join(PROJECTS_DIR, "small", name)
    if os.path.exists(d): return d
    os.makedirs(d); tpl = os.path.join(KIT, "templates", "small-task")
    for f in ("SUMMARY.md", "FINDINGS.md", "TEST_PLAN.md", "REVIEW.md"):
        src = os.path.join(tpl, f)
        open(os.path.join(d, f), "w").write(open(src).read().replace("<S-id>", name) if os.path.exists(src) else f"# {f}\n")
    index_line(f"| {name} | small | small/{name}/SUMMARY.md | validating |"); print(f"project folder: {d}"); return d

def project_full(slug):
    name = datetime.now().strftime("%Y-%m-%d") + "-" + slug; d = os.path.join(PROJECTS_DIR, "full", name)
    for sub in ("specs", "research", "tests/runs", "review", "_work"): os.makedirs(os.path.join(d, sub), exist_ok=True)
    for f in ("README.md", "00_HANDOFF.md", "01_DISCOVERY.md", "02_DECISIONS.md", "03_SOURCES.md", "04_PLAN.md",
              "06_DESIGN_CONTRACT.md", "08_TEST_PLAN.md", "09_TRACKER.md", "10_AUDIT.md"):
        p = os.path.join(d, f)
        if not os.path.exists(p): open(p, "w").write(f"# {f[:-3]}: {slug}\nStatus: not started   Last updated: {iso(now())}\n")
    index_line(f"| {name} | full | full/{name}/README.md | discovery |"); print(f"project folder: {d}")

def start(issue):
    with Registry() as reg:
        row = reg.get(issue); path = row["path"]
        env = dict(os.environ, PORT=str(row["port"]), DATABASE_URL=DB_URL.format(db=row["db"], port=row["port"], path=path))
        log = open(os.path.join(path, ".wt", "server.log"), "a")
        cmd = ". .venv/bin/activate 2>/dev/null; exec " + RUN_CMD.format(port=row["port"], db=row["db"], path=path)
        p = subprocess.Popen(cmd, shell=True, cwd=path, env=env, stdout=log, stderr=log, start_new_session=True)
        row.update(pid=p.pid, status="running"); reg.save()
    print(f"server for {issue}: pid {p.pid}, http://127.0.0.1:{row['port']} (log: {path}/.wt/server.log)")

def stop(row):
    if alive(row.get("pid")):
        try: os.killpg(row["pid"], signal.SIGTERM)
        except OSError: os.kill(row["pid"], signal.SIGTERM)
    row["pid"] = None

def down(issue, force):
    root = repo_root()
    with Registry() as reg:
        rows = reg.active() if issue == "--all" else [reg.get(issue)]
        for row in filter(None, rows):
            stop(row)
            if os.path.isdir(row["path"]):
                dirty = sh("git status --porcelain", cwd=row["path"], check=False).stdout.strip()
                unpushed = sh("git log --oneline @{u}..", cwd=row["path"], check=False)
                if (dirty or unpushed.returncode or unpushed.stdout.strip()) and not force:
                    print(f"{row['issue']}: server stopped, but uncommitted/unpushed work: kept the worktree (use --force)"); continue
                sh(f"git worktree remove {'--force ' if force else ''}{row['path']}", cwd=root, check=False)
            if sh(f"git branch -d {row['branch']}", cwd=root, check=False).returncode == 0: print(f"deleted merged branch {row['branch']}")
            row["status"] = "released"; print(f"{row['issue']}: released port {row['port']}")
        reg.save()
    sh("git worktree prune", cwd=root, check=False)

def status(set_issue=None, new=None):
    with Registry() as reg:
        if set_issue:
            if new not in STATUSES: sys.exit(f"status must be one of {sorted(STATUSES)}")
            row = reg.get(set_issue); row["status"] = new
            row["expires"] = iso(now() + timedelta(hours=LEASE_HOURS)); reg.save()
        cols = ["issue", "branch", "port", "pid", "owner", "status", "started", "expires", "path"]
        print("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
        for r in reg.active():
            pid = f"{r['pid']}" + ("" if alive(r.get("pid")) else " (dead)") if r.get("pid") else "-"
            exp = r["expires"] + (" EXPIRED" if r["expires"] < iso(now()) else "")
            print("| " + " | ".join([r["issue"], r["branch"], str(r["port"]), pid, r["owner"], r["status"], r["started"], exp, r["path"]]) + " |")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    def opt(name, default=None):
        if name in a: i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
        return default
    cmd = a.pop(0)
    if cmd == "up":
        owner = opt("--owner", "unassigned"); server = "--no-server" not in a; a = [x for x in a if x != "--no-server"]
        if not a: sys.exit(__doc__)
        up(a[0], a[1] if len(a) > 1 else "task", owner, server)
    elif cmd == "down":
        force = "--force" in a; a = [x for x in a if x != "--force"]
        if not a: sys.exit(__doc__)
        down(a[0], force)
    elif cmd == "project":
        owner = opt("--owner", "")
        if len(a) >= 3 and a[0] == "small": project_small(a[1], a[2], owner)
        elif len(a) >= 2 and a[0] == "full": project_full(a[1])
        else: sys.exit(__doc__)
    elif cmd == "sync-kit":
        if not a: sys.exit(__doc__)
        sync_kit(a[0])
    elif cmd == "status":
        s = opt("--set")
        status(s, " ".join(a) if s else None)
    else: sys.exit(__doc__)
