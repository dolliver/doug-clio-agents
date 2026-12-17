#!/usr/bin/env python3
"""Worktree lease registry. Usage: wt.py up <issue> [slug] [--owner X] [--no-server] | down <issue>|--all [--force] | status [--set <issue> <status>] | project small <issue> <slug> [--owner S2] | project full <slug> [--branch feat/x] | sync-kit <issue>|--all
| register-session <S-id>|--master [--id <claude-session-id>] [--tab <name>] | inbox <S-id|MASTER> "<msg>" [--from <S-id>]
| update <issue|S-id> key=value ... (mode, pr, subagents, status, owner)
| evidence <S-id|slug> "<claim>" [--role R] -- <command...> | evidence <S-id|slug> "<claim>" --note "<link or file:line>" [--role R]"""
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
def main_root():
    """The MAIN checkout (first entry of `git worktree list`), even when called from inside a worktree."""
    r = subprocess.run("git worktree list --porcelain", shell=True, text=True, capture_output=True)
    first = next((l[9:] for l in r.stdout.splitlines() if l.startswith("worktree ")), "")
    return first or None
def projects_dir():
    """Project/initiative artefacts live in the main checkout: <main>/projects/ (git-excluded, never committed)."""
    if os.environ.get("PROJECTS_DIR"): return os.environ["PROJECTS_DIR"]
    root = main_root()
    if not root: sys.exit("not inside the repo: run from the main checkout or a worktree (or set PROJECTS_DIR)")
    exclude(root, "projects/")
    return os.path.join(root, "projects")
def exclude(root, pattern):
    p = subprocess.run("git rev-parse --git-common-dir", shell=True, cwd=root, text=True, capture_output=True).stdout.strip()
    if not p: return
    f = os.path.join(p if os.path.isabs(p) else os.path.join(root, p), "info", "exclude"); os.makedirs(os.path.dirname(f), exist_ok=True)
    lines = open(f).read().splitlines() if os.path.exists(f) else []
    if pattern not in lines: open(f, "a").write(pattern + "\n")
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
        data = json.load(open(REG)) if os.path.exists(REG) else {}
        if isinstance(data, list): data = {"leases": data}          # old format
        self.rows = data.get("leases", []); self.master = data.get("master", {}); self.sessions = data.get("sessions", {})
        return self
    def save(self):
        json.dump({"master": self.master, "sessions": self.sessions, "leases": self.rows}, open(REG, "w"), indent=2)
        write_ledger(self)
    def __exit__(self, *a): fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()
    def active(self): return [r for r in self.rows if r["status"] != "released"]
    def get(self, key):  # issue number or S-id
        return next((r for r in self.active() if r["issue"] == str(key) or r.get("sid") == key), None)

LEDGER = os.path.join(CONTROL_DIR, "LEDGER.md")
STALE_MIN = int(cfg("STALE_MIN", "10"))

def stale(ts):
    try: return (now() - datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)).total_seconds() > STALE_MIN * 60
    except Exception: return False

def write_ledger(reg):
    """Human-readable LEDGER.md, regenerated from leases.json on every change. The single coordination file."""
    m = reg.master; L = [f"# LEDGER (generated by agents/scripts/wt.py from leases.json; do not edit by hand)  Updated: {iso(now())}", "",
         "## Master Orchestrator", "| Claude session id | Tab | Started | Updated | Status |", "|---|---|---|---|---|",
         f"| {m.get('session_id','-')} | {m.get('tab','-')} | {m.get('started','-')} | {m.get('updated','-')} | "
         f"{'stale' if m and stale(m.get('updated','')) else m.get('status','not registered')} |", "",
         "## Initiatives / tasks", "| S-id | Issue | Mode | Branch | Worktree | Port | DB | PID | Main Session id | Owner | Subagents | Status | PR | Lease | Updated |",
         "|" + "---|" * 15]
    for r in reg.active():
        se = reg.sessions.get(r.get("sid", ""), {}); upd = max(r.get("updated", r["started"]), se.get("updated", ""))
        pid = (str(r["pid"]) + ("" if alive(r.get("pid")) else " (dead)")) if r.get("pid") else "-"
        st = r["status"] + (" · EXPIRED" if r["expires"] < iso(now()) else "") + (" · STALE" if stale(upd) else "")
        L.append("| " + " | ".join([r.get("sid", "-"), r["issue"], r.get("mode", "small"), r["branch"], r["path"], str(r["port"]), r["db"], pid,
                 se.get("session_id", "-"), r["owner"], r.get("subagents", "-") or "-", st, r.get("pr", "-"), f"{r['started']} → {r['expires']}", upd]) + " |")
    other = [k for k in reg.sessions if not reg.get(k)]
    if other:
        L += ["", "## Other registered sessions", "| S-id | Claude session id | Updated |", "|---|---|---|"]
        L += [f"| {k} | {reg.sessions[k].get('session_id','-')} | {reg.sessions[k].get('updated','-')} |" for k in other]
    L += ["", "Channels: append to `sessions/<S-id>/INBOX.md` (Master: `sessions/MASTER/INBOX.md`) with `wt.py inbox`; status in `sessions/<S-id>/STATUS.md`."]
    open(LEDGER, "w").write("\n".join(L) + "\n")

def detect_session_id(cwd=None):
    """Best-effort: newest transcript ~/.claude/projects/<encoded cwd>/<id>.jsonl. Verify with /status."""
    import re, glob
    files = []
    for c in {cwd or os.environ.get("PWD", ""), os.getcwd(), os.path.realpath(os.getcwd())} - {""}:
        files += glob.glob(os.path.join(os.path.expanduser("~/.claude/projects"), re.sub(r"[^A-Za-z0-9]", "-", c), "*.jsonl"))
    files.sort(key=os.path.getmtime)
    return os.path.basename(files[-1])[:-6] if files else None

def register_session(sid, master, sid_id, tab):
    sid_id = sid_id or detect_session_id()
    if not sid_id: sys.exit("could not detect the Claude session id; run /status and pass --id <id>")
    with Registry() as reg:
        if master: reg.master.update(session_id=sid_id, tab=tab or "MASTER", started=reg.master.get("started", iso(now())), updated=iso(now()), status="active")
        else:
            e = reg.sessions.setdefault(sid, {"started": iso(now())}); e.update(session_id=sid_id, tab=tab or sid, updated=iso(now()))
        reg.save()
    os.makedirs(os.path.join(CONTROL_DIR, "sessions", "MASTER" if master else sid), exist_ok=True)
    print(f"registered {'MASTER' if master else sid}: {sid_id} (best-effort detection; check with /status)")

def inbox(target, msg, frm):
    d = os.path.join(CONTROL_DIR, "sessions", target); os.makedirs(d, exist_ok=True); p = os.path.join(d, "INBOX.md")
    with open(p, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write(f"- {iso(now())} from {frm}: {msg}\n"); fcntl.flock(f, fcntl.LOCK_UN)
    print(f"appended to {p}")

def update(key, pairs):
    allowed = {"mode", "pr", "subagents", "status", "owner", "sid"}
    with Registry() as reg:
        row = reg.get(key)
        if not row:
            if key in reg.sessions or key == "MASTER":
                e = reg.master if key == "MASTER" else reg.sessions[key]; e["updated"] = iso(now()); reg.save(); return
            sys.exit(f"no active lease or session for {key}")
        for kv in pairs:
            k, v = kv.split("=", 1)
            if k not in allowed: sys.exit(f"key must be one of {sorted(allowed)}")
            if k == "status" and v not in STATUSES: sys.exit(f"status must be one of {sorted(STATUSES)}")
            row[k] = v
        row["updated"] = iso(now()); row["expires"] = iso(now() + timedelta(hours=LEASE_HOURS)); reg.save()

import re as _re
_SECRET = _re.compile(r"(?i)((?:[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|CREDENTIAL)[A-Z0-9_]*)\s*[=:]\s*)(\S+)|(bearer\s+)(\S+)|((?:password|token|secret)\"?\s*[:=]\s*\"?)([^\"\s,]+)")
def redact(t):
    return _SECRET.sub(lambda m: (m.group(1) or m.group(3) or m.group(5)) + "[REDACTED]", t)

def task_dir(key):
    pd = projects_dir()
    for kind in ("small", "full"):
        base = os.path.join(pd, kind)
        if os.path.isdir(base):
            hits = sorted(x for x in os.listdir(base) if x == key or x.startswith(key + "-") or x.split("--")[0].endswith("-" + key))
            if hits: return os.path.join(base, hits[0])
    sys.exit(f"no project folder for {key} under {pd}; run wt-project first")

def evidence(key, claim, cmd, note, role):
    d = task_dir(key); ev = os.path.join(d, "evidence"); os.makedirs(ev, exist_ok=True); log = os.path.join(d, "EVIDENCE.md")
    if not os.path.exists(log): open(log, "w").write(f"# Evidence: {os.path.basename(d)}\n\n")
    n = len(_re.findall(r"^## E\d+", open(log).read(), _re.M)) + 1; eid = f"E{n}"
    sha = sh("git rev-parse --short HEAD", check=False).stdout.strip() or "n/a"
    br = sh("git rev-parse --abbrev-ref HEAD", check=False).stdout.strip() or "n/a"
    entry = [f"## {eid} · {iso(now())} · {role} · {br}@{sha}", f"**Claim:** {redact(claim)}"]
    if note is not None:
        entry += [f"**Reference:** {redact(note)}", "**Result:** note (not a command)"]
    else:
        r = subprocess.run(cmd, shell=True, text=True, capture_output=True)
        out = redact(r.stdout + r.stderr); slug = _re.sub(r"[^a-z0-9]+", "-", claim.lower())[:40].strip("-") or "out"
        f = os.path.join(ev, f"{eid}-{slug}.txt"); open(f, "w").write(f"$ {redact(cmd)}\n# {br}@{sha} exit={r.returncode}\n{out}")
        tail = "\n".join(out.strip().splitlines()[-8:])
        entry += [f"**Command:** `{redact(cmd)}`", f"**Result:** exit {r.returncode} ({'PASS' if r.returncode == 0 else 'FAIL'})",
                  f"**Output (last lines; full: evidence/{os.path.basename(f)}):**", "```", tail, "```"]
    with open(log, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX); fh.write("\n".join(entry) + "\n\n"); fcntl.flock(fh, fcntl.LOCK_UN)
    print(eid)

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
                   pid=None, owner=owner, sid="", mode="small", subagents="", pr="", updated=iso(now()), status="leased", started=iso(now()), expires=iso(now() + timedelta(hours=LEASE_HOURS)))
        reg.rows.append(row); reg.save()
    root = repo_root()
    sh("git fetch -q origin", cwd=root)
    base = f"origin/{BASE_BRANCH}" if BASE_BRANCH else ("origin/main" if sh("git rev-parse -q --verify origin/main", cwd=root, check=False).returncode == 0 else "origin/master")
    sh(f"git worktree add -q {path} -b {branch} {base}", cwd=root)
    os.makedirs(os.path.join(path, ".wt"), exist_ok=True)
    for pat in (".wt/", ".venv/", "projects/"): exclude(root, pat)
    # git-ignored/excluded files are not in a new worktree: copy env and the agent kit (kit stays hidden via info/exclude)
    if os.path.exists(os.path.join(root, ".env")): sh(f'cp "{root}/.env" "{path}/.env"')
    copy_kit(root, path)
    print("installing deps ..."); r = sh(INSTALL_CMD, cwd=path, check=False)
    if r.returncode: print("install failed; see output:\n" + r.stderr[-2000:])
    else: print(f"baseline tests ({TEST_CMD}) ..."); t = sh("[ -f .venv/bin/activate ] && . .venv/bin/activate; " + TEST_CMD, cwd=path, check=False); open(os.path.join(path, ".wt", "baseline.txt"), "w").write(t.stdout[-5000:] + t.stderr[-2000:]); print("baseline: " + (t.stdout.strip().splitlines() or ["(no output)"])[-1])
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
    pd = projects_dir(); os.makedirs(pd, exist_ok=True); p = os.path.join(pd, "INDEX.md")
    if not os.path.exists(p): open(p, "w").write(f"# Projects index (Master keeps it; git-excluded)\n\nLEDGER: {LEDGER}\n\n| Item | Kind | Folder | LEDGER row | Status |\n|---|---|---|---|---|\n")
    open(p, "a").write(line + "\n")

def project_small(issue, slug, owner):
    pre = (owner.split("/")[0] + "-") if owner.startswith("S") else ""
    sid = f"{pre}issue-{issue}-{slug}"
    with Registry() as reg:
        row = reg.get(issue)
        if row and not row.get("sid"): row["sid"] = sid; reg.save()
        sess = reg.sessions.get(sid, {}).get("session_id", "-"); master = reg.master.get("session_id", "-")
    wt = os.path.basename(row["path"]) if row else str(issue); branch = row["branch"] if row else f"fix/{issue}-{slug}"
    name = f"{sid}--wt-{wt}--{branch.replace('/', '-')}"
    d = os.path.join(projects_dir(), "small", name)
    if os.path.exists(d): return d
    os.makedirs(d); tpl = os.path.join(KIT, "templates", "small-task")
    os.makedirs(os.path.join(d, "evidence"), exist_ok=True)
    for f in ("SUMMARY.md", "FINDINGS.md", "TEST_PLAN.md", "REVIEW.md", "EVIDENCE.md"):
        src = os.path.join(tpl, f)
        txt = open(src).read().replace("<S-id>", sid) if os.path.exists(src) else f"# {f}\n"
        if f == "SUMMARY.md":
            txt = (f"S-id: {sid} · Issue: #{issue} · Worktree: {row['path'] if row else '-'} · Branch: {branch} · "
                   f"Port: {row['port'] if row else '-'} · Main Session id: {sess} · Master id: {master} · PR: - · LEDGER: {LEDGER}\n\n") + txt
        open(os.path.join(d, f), "w").write(txt)
    index_line(f"| {sid} | small | [small/{name}/](small/{name}/SUMMARY.md) | LEDGER row `{sid}` | validating |"); print(f"project folder: {d}"); return d

def project_full(slug, branch=None):
    branch = branch or f"feat/{slug}"
    name = datetime.now().strftime("%Y-%m-%d") + "-" + slug + "--" + branch.replace("/", "-"); d = os.path.join(projects_dir(), "full", name)
    for sub in ("specs", "research", "tests/runs", "review", "_work", "evidence"): os.makedirs(os.path.join(d, sub), exist_ok=True)
    for f in ("README.md", "00_HANDOFF.md", "01_DISCOVERY.md", "02_DECISIONS.md", "03_SOURCES.md", "04_PLAN.md",
              "06_DESIGN_CONTRACT.md", "08_TEST_PLAN.md", "09_TRACKER.md", "10_AUDIT.md", "EVIDENCE.md"):
        p = os.path.join(d, f)
        if not os.path.exists(p): open(p, "w").write(f"# {f[:-3]}: {slug}\nStatus: not started   Last updated: {iso(now())}\n")
    index_line(f"| {name} | full | [full/{name}/](full/{name}/README.md) | LEDGER rows for its S-ids | discovery |"); print(f"project folder: {d}")

def start(issue):
    with Registry() as reg:
        row = reg.get(issue); path = row["path"]
        env = dict(os.environ, PORT=str(row["port"]), DATABASE_URL=DB_URL.format(db=row["db"], port=row["port"], path=path))
        log = open(os.path.join(path, ".wt", "server.log"), "a")
        cmd = "[ -f .venv/bin/activate ] && . .venv/bin/activate; exec " + RUN_CMD.format(port=row["port"], db=row["db"], path=path)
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
    if set_issue: update(set_issue, [f"status={new}"])
    with Registry() as reg: reg.save()   # regenerates LEDGER.md (dead PIDs, expired, stale)
    print(open(LEDGER).read())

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
        elif len(a) >= 2 and a[0] == "full": project_full(a[1], opt("--branch"))
        else: sys.exit(__doc__)
    elif cmd == "register-session":
        master = "--master" in a; a = [x for x in a if x != "--master"]; sid_id = opt("--id"); tab = opt("--tab")
        if not master and not a: sys.exit(__doc__)
        register_session(a[0] if a else "MASTER", master, sid_id, tab)
    elif cmd == "inbox":
        frm = opt("--from", os.environ.get("WT_SESSION", "unknown"))
        if len(a) < 2: sys.exit(__doc__)
        inbox(a[0], " ".join(a[1:]), frm)
    elif cmd == "update":
        if len(a) < 2: sys.exit(__doc__)
        update(a[0], a[1:])
    elif cmd == "evidence":
        command = None
        if "--" in a: i = a.index("--"); command = " ".join(a[i + 1:]); del a[i:]
        role = opt("--role", os.environ.get("WT_ROLE", "unknown")); note = opt("--note")
        if len(a) < 2 or (command is None and note is None): sys.exit(__doc__)
        evidence(a[0], " ".join(a[1:]), command, note, role)
    elif cmd == "sync-kit":
        if not a: sys.exit(__doc__)
        sync_kit(a[0])
    elif cmd == "status":
        s = opt("--set")
        status(s, " ".join(a) if s else None)
    else: sys.exit(__doc__)
