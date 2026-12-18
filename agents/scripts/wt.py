#!/usr/bin/env python3
"""Worktree, project, ledger and evidence helper. Run from the main checkout or any worktree.
Usage:
  wt.py up <issue> <slug> [--owner S1/Developer1] [--initiative issue-03] [--mode small|full] [--no-server]
        [--services backend,frontend|all]        full-stack setup: start only what the issue needs (default WT_START, else all)
  wt.py start|stop <key> [service ...]           start (with what it needs, health-checked in order) or stop; no service = default / everything
  wt.py down <key>|--all [--force]
  wt.py status [--set <key> <status>]            reconcile + print agent-control/ledger.md (ports, PIDs, stale)
  wt.py update <key> field=value ...             mode, pr, subagents, status, owner, next
  wt.py project <initiative> <worktree-slug> [--mode small|full]   create/repair a project folder (no worktree)
  wt.py register-session <S-id>|--master [--id <claude-session-id>] [--tab <name>]
  wt.py inbox <S-id|MASTER> "<msg>" [--from <S-id>]
  wt.py evidence <key> "<claim>" [--role R] [--source path:line] [--observation T] [--confidence high|medium|low]
                 [--implication T] (-- <command...> | --note "<reference>")
  wt.py smoke <key> [service] [url-path]         curl the worktree server, only if its port is uniquely leased
  wt.py pr-lint <body|guide|details> <file> [--issue N] [--docs-only]   quality bar for PR text; run BEFORE posting; exit 1 on any FAIL
  wt.py pr-check <key>                           fetch the live PR body + both comments and run the same lint
  wt.py sync-kit <key>|--all
  wt.py migrate [--from <old control dir>]       migrate the old /workspaces/wt/_control layout to the canonical one
  wt.py base                                     print the branch worktrees start from, e.g. origin/master
  wt.py check                                    verify the acceptance criteria
<key> = issue number, initiative id (issue-03), session label (S1-issue-03) or worktree slug."""
import calendar, fcntl, glob, json, os, re, shlex, signal, socket, subprocess, sys, time, urllib.request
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

def sh(cmd, cwd=None, check=True): return subprocess.run(cmd, shell=True, cwd=cwd, check=check, text=True, capture_output=True)
def main_root():
    """The MAIN checkout = first entry of `git worktree list`, also when called from inside a worktree."""
    r = sh("git worktree list --porcelain", check=False)
    first = next((l[9:] for l in r.stdout.splitlines() if l.startswith("worktree ")), "")
    if not first: sys.exit("run inside the repo (main checkout or a worktree)")
    return first

MAIN = main_root()
CONTROL_DIR = os.path.join(MAIN, "agent-control")                          # ledger, sessions, machine state
PROJECTS_DIR = os.path.join(MAIN, "projects")                              # one folder per initiative (canonical artefacts)
WT_ROOT = cfg("WT_ROOT", os.path.join(os.path.dirname(MAIN), os.path.basename(MAIN) + ".worktrees"))
REG = os.path.join(CONTROL_DIR, "leases.json"); LEDGER = os.path.join(CONTROL_DIR, "ledger.md"); SESS = os.path.join(CONTROL_DIR, "sessions")
BASE_PORT = int(cfg("WT_BASE_PORT", "8001")); MAX_RUNNING = int(cfg("MAX_RUNNING", "3")); LEASE_HOURS = float(cfg("LEASE_HOURS", "4"))
STALE_MIN = int(cfg("STALE_MIN", "10"))
RUN_CMD = cfg("WT_RUN_CMD", "uvicorn app.main:app --host 127.0.0.1 --port {port}")
INSTALL_CMD = cfg("WT_INSTALL_CMD", 'python -m venv .venv && . .venv/bin/activate && pip install -q -e ".[dev]"')
TEST_CMD = cfg("WT_TEST_CMD", "pytest -q"); BASE_BRANCH = cfg("WT_BASE_BRANCH", ""); DB_URL = cfg("WT_DATABASE_URL", "sqlite:///{db}")
# optional full-stack config (PROJECT_SETUP section 6); without WT_SERVICES there is one server, as before
SERVICES = [x.strip() for x in cfg("WT_SERVICES", "").split(",") if x.strip()]   # start order
def svc(name, k, d=""): return cfg(f"SVC_{name.upper()}_{k}", d)
def words(v): return [x for x in re.split(r"[,\s]+", v) if x]
for _n in SERVICES:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", _n) or _n == "database": sys.exit(f"WT_SERVICES: bad service name {_n!r} (use a-z, 0-9, _; `database` is reserved)")
    if not svc(_n, "CMD"): sys.exit(f"WT_SERVICES names {_n}, but SVC_{_n.upper()}_CMD is missing")
DB_PREFIX = cfg("WT_DB_PREFIX", "app"); DB_CREATE = cfg("WT_DB_CREATE_CMD", ""); DB_DROP = cfg("WT_DB_DROP_CMD", "")
STATUSES = {"leased", "running", "in review", "merged", "released", "parked", "CONFLICTED"}
REQUIRED = ("README.md", "STATUS.md", "SUMMARY.md", "FINDINGS.md", "TEST_PLAN.md", "TRACKER.md", "EVIDENCE.md", "DECISIONS.md", "REVIEW.md")
LEDGER_FIELDS = ("Master Orchestrator Session ID", "Main Session ID", "Subagent/agent IDs", "Initiative", "Worktree slug", "Worktree path",
                 "Issue", "PR", "Branch", "Port", "Status", "Project folder", "Evidence IDs", "Decision IDs", "Last activity", "Next action")
UNAVAILABLE = "Evidence unavailable — {reason} — {action}"
E_HEAD = re.compile(r"^## (E-?\d+)", re.M); D_HEAD = re.compile(r"^## (D-?\d+)", re.M)

def ini_id(issue):
    n = str(issue).lstrip("#"); return f"issue-{int(n):02d}" if n.isdigit() else f"issue-{n}"
def norm(key):
    """3, 03, #3, issue-3 and issue-03 all mean issue-03; S1-issue-3 means S1-issue-03."""
    k = str(key).lstrip("#")
    if k.isdigit(): return ini_id(k)
    m = re.fullmatch(r"((?:S\d+-)?)issue-(\d+)", k)
    return f"{m.group(1)}{ini_id(m.group(2))}" if m else k
def now(): return datetime.now(timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def alive(pid):
    if not pid: return False
    try: os.kill(pid, 0); return True
    except OSError: return False
def pstart(pid):
    """Start time of a process (epoch seconds), or None: tells our process from a later one that got the same PID."""
    out = sh(f"LC_ALL=C TZ=UTC ps -o lstart= -p {int(pid)}", check=False).stdout.strip()
    try: return calendar.timegm(time.strptime(out, "%a %b %d %H:%M:%S %Y"))
    except ValueError: return None
def ours(x):
    """x = lease row or service entry: is the process WE started still running?"""
    if not alive(x.get("pid")): return False
    t = pstart(x["pid"]) if x.get("pstart") else None
    return t is None or abs(t - x["pstart"]) <= 2
def running(r): return ours(r) or any(ours(v) for v in r.get("services", {}).values())
def ports_of(r): return [v["port"] for v in r["services"].values() if v.get("port")] if r.get("services") else [r["port"]]
def listening(port):
    with socket.socket() as s: return s.connect_ex(("127.0.0.1", port)) == 0
def stale(ts):
    try: return (now() - datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)).total_seconds() > STALE_MIN * 60
    except Exception: return False
def exclude(pattern):
    p = sh("git rev-parse --git-common-dir", cwd=MAIN).stdout.strip()
    f = os.path.join(p if os.path.isabs(p) else os.path.join(MAIN, p), "info", "exclude"); os.makedirs(os.path.dirname(f), exist_ok=True)
    lines = open(f).read().splitlines() if os.path.exists(f) else []
    if pattern not in lines: open(f, "a").write(pattern + "\n")
def ensure_layout():
    for d in (CONTROL_DIR, SESS, PROJECTS_DIR, os.path.join(SESS, "MASTER")): os.makedirs(d, exist_ok=True)
    for pat in ("projects/", "agent-control/", ".wt/", ".venv/"): exclude(pat)

# ---- registry (machine state) -> ledger.md (human source of truth) ----
class Registry:
    def __enter__(self):
        ensure_layout()
        self.f = open(REG + ".lock", "w"); fcntl.flock(self.f, fcntl.LOCK_EX)
        data = json.load(open(REG)) if os.path.exists(REG) else {}
        self.rows = data.get("leases", []); self.master = data.get("master", {}); self.sessions = data.get("sessions", {})
        return self
    def save(self):
        json.dump({"master": self.master, "sessions": self.sessions, "leases": self.rows}, open(REG, "w"), indent=2)
        write_ledger(self); write_session_index(self)
    def __exit__(self, *a): fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()
    def active(self): return [r for r in self.rows if r["status"] != "released"]
    def get(self, key):
        key = norm(key)
        return next((r for r in self.active() if key in (r["initiative"], r.get("sid"), r["wt_slug"])), None)

def ids_in(path, pat): return ", ".join(pat.findall(open(path).read())) if os.path.exists(path) else ""
def svc_summary(r):
    out = []
    for n, v in r["services"].items():
        st = v.get("status", "stopped")
        if v.get("pid") and not ours(v): st = f"dead, see .wt/{n}.log"
        out.append(f"{n} {v.get('port') or '(no port)'} {st}" + (f" pid {v['pid']}" if v.get("pid") else ""))
    d = r.get("database") or {}
    if d: out.append(f"database {d['name']} {d['state']}")
    return "; ".join(out) + "; all private"
def write_ledger(reg):
    m = reg.master
    mid = m.get("session_id") or UNAVAILABLE.format(reason="Master not registered", action="run wt.py register-session --master")
    L = [f"# Ledger (generated by agents/scripts/wt.py from leases.json; do not hand-edit)  Updated: {iso(now())}", "",
         "## Master Orchestrator (routing ID for cross-session communication)",
         "| Master Orchestrator Session ID | Tab | Started | Last activity | Status |", "|---|---|---|---|---|",
         f"| {mid} | {m.get('tab', '-')} | {m.get('started', '-')} | {m.get('updated', '-')} | {'STALE' if m and stale(m.get('updated', '')) else m.get('status', 'not registered')} |", "",
         "## Initiatives", "| " + " | ".join(LEDGER_FIELDS[1:]) + " |", "|" + "---|" * (len(LEDGER_FIELDS) - 1)]
    for r in reg.active():
        se = reg.sessions.get(r.get("sid", ""), {}); upd = max(r.get("updated", ""), se.get("updated", ""))
        proj = os.path.join(PROJECTS_DIR, r["project"])
        pid = (str(r["pid"]) + ("" if alive(r.get("pid")) else " dead")) if r.get("pid") else "no server"
        st = r["status"] + (" · EXPIRED" if r["expires"] < iso(now()) else "") + (" · STALE" if stale(upd) else "")
        main_id = se.get("session_id") or UNAVAILABLE.format(reason="Main Session not registered", action=f"run wt.py register-session {r.get('sid')}")
        L.append("| " + " | ".join([main_id, r.get("subagents") or "none running", f"{r['initiative']} ({r.get('sid')})", r["wt_slug"], r["path"], f"#{r['issue']}", r.get("pr") or "no PR yet", r["branch"],
                 svc_summary(r) if r.get("services") else f"{r['port']} private, pid {pid}", st, os.path.relpath(proj, MAIN) + "/",
                 ids_in(os.path.join(proj, "EVIDENCE.md"), E_HEAD) or "none yet", ids_in(os.path.join(proj, "DECISIONS.md"), D_HEAD) or "none yet",
                 upd or "-", r.get("next") or "set with wt.py update <key> next=…"]) + " |")
    L += ["", "Routing: `wt.py inbox MASTER \"…\"` reaches the Master; `wt.py inbox <S-id> \"…\"` reaches a Main Session. Lease start/expiry: leases.json."]
    open(LEDGER, "w").write("\n".join(L) + "\n")
def write_session_index(reg):
    L = ["# Sessions index (generated by wt.py)", "", "| Session label | Claude session ID | Role | Initiative | Folder | Last activity |", "|---|---|---|---|---|---|"]
    if reg.master: L.append(f"| MASTER | {reg.master.get('session_id', '-')} | Master Orchestrator | all | sessions/MASTER/ | {reg.master.get('updated', '-')} |")
    for k, v in reg.sessions.items():
        r = reg.get(k)
        L.append(f"| {k} | {v.get('session_id', '-')} | Main Session | {r['initiative'] if r else '-'} | sessions/{k}/ | {v.get('updated', '-')} |")
    open(os.path.join(SESS, "INDEX.md"), "w").write("\n".join(L) + "\n")

# ---- project folders (canonical artefacts in the main checkout) ----
def project_files(initiative, wt_slug, mode, row, reason):
    na = lambda what, act: UNAVAILABLE.format(reason=f"{what} {reason}", action=act)
    br = row["branch"] if row else na("branch:", "run wt.py up")
    port = row["port"] if row else na("port:", "run wt.py up")
    sid = row.get("sid") if row else na("session label:", "lease with wt.py up --owner S<n>/Role")
    iss = f"#{row['issue']}" if row else (f"#{initiative.split('-')[-1].lstrip('0') or '0'}" if initiative.startswith("issue-") else na("issue link:", "add the GitHub issue number"))
    return {
        "README.md": f"# {initiative}: {wt_slug}\n\n- Initiative: {initiative}\n- Issue: {iss} (every PR body says `Closes {iss}` or `Refs {iss}`)\n- Mode: {mode}\n- Session label: {sid}\n"
                     f"- Main Session ID: recorded in ../../agent-control/ledger.md (row {initiative}) by wt.py register-session\n"
                     f"- Master Orchestrator Session ID: ../../agent-control/ledger.md (Master row)\n- Worktree slug: {wt_slug}\n"
                     f"- Worktree: ./worktree (symlink, visibility only; artefacts stay here)\n- Branch: {br}\n- Port: {port} (private)\n"
                     f"- Status: STATUS.md\n- Evidence: EVIDENCE.md + evidence/ · Decisions: DECISIONS.md · Tracker: TRACKER.md\n",
        "STATUS.md": f"# Status: {initiative} ({iss})\n\n- Issue: {iss} · PR: none yet (record it with wt.py update {initiative} pr=URL)\n- Last update: {iso(now())}\n- Phase: leased\n- Done: worktree and project folder created\n"
                     f"- In progress: {na('validation', 'Tester reproduces the issue and logs it with wt.py evidence')}\n- Pending on Doug: none yet\n- Next action: validate the issue\n",
        "SUMMARY.md": f"# Summary: {initiative} ({iss})\n\n- Issue: {iss}\n- What users saw (concrete example): {na('problem statement', 'Researcher reads the issue')}\n- Root cause in plain words: {na('root cause', 'Researcher traces the code path')}\n"
                      f"- What the evidence showed, in words (E-ids after each finding): {na('reproduction', 'log with wt.py evidence')}\n- Impact: {na('impact', 'size it after reproduction')}\n"
                      f"- Decision: {na('decision', 'record in DECISIONS.md')}\n- Fix / PR: {na('fix', 'after the ack')}\n",
        "FINDINGS.md": f"# Findings: {initiative}\n\n| # | Finding | Evidence IDs | Verified |\n|---|---|---|---|\n| F0 | {na('findings', 'Researcher/Tester append rows with E-ids')} | none | no |\n",
        "TEST_PLAN.md": f"# Test plan: {initiative}\n\nReproduction first, then at least 3-5 variations, each run before AND after the fix.\n\n| T | Case | Input | Before the fix (output, E-id) | After the fix (output, E-id) | Test name | Kept in repo tests? |\n|---|---|---|---|---|---|---|\n"
                        f"| T0 | {na('test cases', 'Tester adds the reproducing test as T1')} | - | - | - | - | - |\n\nSkipped variations and why: {na('picker review', 'go through the list in agents/shared/CHECKS_AND_TESTS.md')}\n",
        "TRACKER.md": f"# Tracker: {initiative}\n\n| When | What | Who | Evidence IDs | Status |\n|---|---|---|---|---|\n| {iso(now())} | project folder created | wt.py | none | done |\n",
        "EVIDENCE.md": f"# Evidence: {initiative}\n\nAppend-only, written by `wt.py evidence` (fields: Evidence ID, timestamp, source, command/test, output excerpt, observation, confidence, implication). Raw outputs in evidence/.\n\n",
        "DECISIONS.md": f"# Decisions: {initiative}\n\nFields per decision: Decision ID · Problem · Options · Trade-offs · Recommendation · Evidence IDs · User choice · Reason.\n\n"
                        f"No decisions yet: {na('decisions', 'add D-1 when Doug must choose')}\n",
        "REVIEW.md": f"# Review: {initiative}\n\n| Round | Head | Verdict | Findings (E-ids) | Resolution (E-ids) |\n|---|---|---|---|---|\n"
                     f"| 0 | - | {na('review', 'Reviewer runs after the PR opens')} | - | - |\n",
    }
FULL_EXTRA = ("00_HANDOFF.md", "01_DISCOVERY.md", "03_SOURCES.md", "04_PLAN.md")

def index_add(initiative, folder, mode, status):
    p = os.path.join(PROJECTS_DIR, "INDEX.md")
    with open(p, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); txt = f.read()
        if not txt: f.write("# Projects index (Master keeps it; git-excluded)\n\nLedger: [../agent-control/ledger.md](../agent-control/ledger.md)\n\n| Initiative | Mode | Folder | Status |\n|---|---|---|---|\n")
        if f"]({folder}/README.md)" not in txt: f.write(f"| {initiative} | {mode} | [{folder}/]({folder}/README.md) | {status} |\n")
        fcntl.flock(f, fcntl.LOCK_UN)

def make_project(initiative, wt_slug, mode="small", row=None, reason="not started yet"):
    ensure_layout(); folder = f"{initiative}--{wt_slug}"; d = os.path.join(PROJECTS_DIR, folder)
    os.makedirs(os.path.join(d, "evidence"), exist_ok=True)
    for name, txt in project_files(initiative, wt_slug, mode, row, reason).items():
        p = os.path.join(d, name)
        old = open(p).read() if os.path.exists(p) else ""
        if not old.strip(): open(p, "w").write(txt)
        elif not [l for l in old.splitlines() if l.strip() and not l.startswith("#")]:   # headings only
            open(p, "a").write("\n" + UNAVAILABLE.format(reason=f"{name} had headings only", action="fill it from the PR and evidence/") + "\n")
    if mode == "full":
        for name in FULL_EXTRA:
            p = os.path.join(d, name)
            if not os.path.exists(p): open(p, "w").write(f"# {name[:-3]}: {initiative}\n\n{UNAVAILABLE.format(reason='full-project phase not started', action='fill during that phase')}\n")
    if row:
        link = os.path.join(d, "worktree")
        if os.path.islink(link) and os.readlink(link) != row["path"]: os.remove(link)
        if not os.path.lexists(link): os.symlink(row["path"], link)
    index_add(initiative, folder, mode, row["status"] if row else "no worktree")
    return d

def task_dir(key):
    key = norm(key)
    with Registry() as reg: r = reg.get(key)
    if r: return os.path.join(PROJECTS_DIR, r["project"])
    hits = sorted(x for x in os.listdir(PROJECTS_DIR) if os.path.isdir(os.path.join(PROJECTS_DIR, x)) and x.split("--")[0] == key) if os.path.isdir(PROJECTS_DIR) else []
    if hits: return os.path.join(PROJECTS_DIR, hits[0])
    sys.exit(f"no project folder for {key}; run wt.py up or wt.py project")

# ---- evidence ----
_SECRET = re.compile(r"(?i)((?:[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|CREDENTIAL)[A-Z0-9_]*)\s*[=:]\s*)(\S+)|(bearer\s+)(\S+)|((?:password|token|secret)\"?\s*[:=]\s*\"?)([^\"\s,]+)")
_URLPW = re.compile(r"(://[^:/\s@]*:)[^@\s/]+@")   # user:password@ in a URL
def redact(t): return _SECRET.sub(lambda m: (m.group(1) or m.group(3) or m.group(5)) + "[REDACTED]", _URLPW.sub(r"\1[REDACTED]@", t))

def evidence(key, claim, cmd, note, role, source, observation, confidence, implication):
    d = task_dir(key); log = os.path.join(d, "EVIDENCE.md"); os.makedirs(os.path.join(d, "evidence"), exist_ok=True)
    sha = sh("git rev-parse --short HEAD", check=False).stdout.strip() or "n/a"; br = sh("git rev-parse --abbrev-ref HEAD", check=False).stdout.strip() or "n/a"
    miss = lambda what: UNAVAILABLE.format(reason=f"{what} not given", action=f"re-log with --{what}")
    with open(log, "a+") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX); fh.seek(0)
        eid = f"E-{max([int(re.sub(r'[^0-9]', '', x)) for x in E_HEAD.findall(fh.read())] or [0]) + 1:03d}"   # also reads old E1 / E22 ids
        if note is not None: cmd_txt, excerpt, result = "none (reference)", redact(note), "reference"
        else:
            r = subprocess.run(cmd, shell=True, text=True, capture_output=True); out = redact(r.stdout + r.stderr)
            slug = re.sub(r"[^a-z0-9]+", "-", claim.lower())[:40].strip("-") or "out"; f = os.path.join(d, "evidence", f"{eid}-{slug}.txt")
            open(f, "w").write(f"$ {redact(cmd)}\n# {br}@{sha} exit={r.returncode}\n{out}")
            cmd_txt = f"`{redact(cmd)}`"; excerpt = "\n".join(out.strip().splitlines()[-8:])
            result = f"exit {r.returncode} ({'PASS' if r.returncode == 0 else 'FAIL'}); raw output: evidence/{os.path.basename(f)}"
        fh.write("\n".join([f"## {eid}", f"- Timestamp: {iso(now())} · Role: {role} · Ran on: {br}@{sha}", f"- Claim: {redact(claim)}",
                            f"- Source: {source or miss('source')}", f"- Command/test: {cmd_txt}", f"- Result: {result}",
                            "- Output excerpt:", "```", excerpt or "(empty)", "```", f"- Observation: {redact(observation or claim)}",
                            f"- Confidence: {confidence or miss('confidence')}", f"- Implication: {implication or miss('implication')}", "", ""]))
        fcntl.flock(fh, fcntl.LOCK_UN)
    touch(key); print(eid)

# ---- sessions, inbox, update ----
def detect_session_id():
    files = []
    for c in {os.environ.get("PWD", ""), os.getcwd(), os.path.realpath(os.getcwd())} - {""}:
        files += glob.glob(os.path.join(os.path.expanduser("~/.claude/projects"), re.sub(r"[^A-Za-z0-9]", "-", c), "*.jsonl"))
    files.sort(key=os.path.getmtime)
    return os.path.basename(files[-1])[:-6] if files else None
def register_session(label, master, sid_id, tab):
    label = norm(label)
    sid_id = sid_id or detect_session_id()
    if not sid_id: sys.exit("could not detect the Claude session id (best-effort); run /status and pass --id <id>")
    with Registry() as reg:
        if master: reg.master.update(session_id=sid_id, tab=tab or "MASTER", started=reg.master.get("started", iso(now())), updated=iso(now()), status="active")
        else: e = reg.sessions.setdefault(label, {"started": iso(now())}); e.update(session_id=sid_id, tab=tab or label, updated=iso(now()))
        reg.save()
    os.makedirs(os.path.join(SESS, "MASTER" if master else label), exist_ok=True)
    print(f"registered {'MASTER' if master else label}: {sid_id} (best-effort; check with /status)")
def inbox(target, msg, frm):
    target = norm(target); ensure_layout(); d = os.path.join(SESS, target); os.makedirs(d, exist_ok=True); p = os.path.join(d, "INBOX.md")
    with open(p, "a") as f: fcntl.flock(f, fcntl.LOCK_EX); f.write(f"- {iso(now())} from {frm}: {msg}\n"); fcntl.flock(f, fcntl.LOCK_UN)
    print(f"appended to {p}")
def touch(key):
    with Registry() as reg:
        r = reg.get(key)
        if r: r["updated"] = iso(now()); reg.save()
def update(key, pairs):
    allowed = {"mode", "pr", "subagents", "status", "owner", "next"}
    with Registry() as reg:
        r = reg.get(key)
        if not r:
            e = reg.master if key == "MASTER" else reg.sessions.get(norm(key))
            if e is None: sys.exit(f"no active lease or session for {key}")
            e["updated"] = iso(now()); reg.save(); return
        for kv in pairs:
            k, v = kv.split("=", 1)
            if k not in allowed: sys.exit(f"field must be one of {sorted(allowed)}")
            if k == "status" and v not in STATUSES: sys.exit(f"status must be one of {sorted(STATUSES)}")
            r[k] = v
        r["updated"] = iso(now()); r["expires"] = iso(now() + timedelta(hours=LEASE_HOURS)); reg.save()

# ---- ports ----
def next_port(reg, base=None, extra=()):
    used = {p for r in reg.active() for p in ports_of(r)} | set(extra)
    p = int(base or BASE_PORT)
    while p in used or listening(p): p += 1
    return p
def lease_services(reg, r):
    """One unique private port per service that needs one; the first of them is also the row's main port."""
    services, taken = {}, []
    for n in SERVICES:
        port = next_port(reg, svc(n, "PORT_BASE"), taken) if svc(n, "PORT_BASE") else None
        if port: taken.append(port)
        services[n] = {"port": port, "pid": None, "status": "stopped"}
    r["services"] = services; r["port"] = taken[0] if taken else 0
def reconcile_ports(reg):
    """Two active leases on one port: the later one becomes CONFLICTED, its server is stopped and it gets a new unique port."""
    seen = {}
    for r in sorted(reg.active(), key=lambda x: x["started"]):
        if r.get("services"):
            for n, v in r["services"].items():
                if v.get("port") and v["port"] in seen:
                    stop(r); old = v["port"]; v["port"] = None; v["port"] = next_port(reg, svc(n, "PORT_BASE")); r["status"] = "CONFLICTED"
                    r["next"] = f"{n} port {old} was also leased by {seen[old]}; reassigned {v['port']}; wt.py update {r['initiative']} status=leased, then wt.py start {r['initiative']}"
                if v.get("port"): seen[v["port"]] = r["initiative"]
            r["port"] = next(iter(ports_of(r)), 0); continue
        if r["port"] in seen:
            stop(r); old = r["port"]; r["port"] = -1; r["port"] = next_port(reg); r["status"] = "CONFLICTED"
            r["next"] = f"port {old} was also leased by {seen[old]}; reassigned {r['port']}; restart the server, then wt.py update {r['initiative']} status=leased"
        seen[r["port"]] = r["initiative"]

# ---- worktree lifecycle ----
def base_ref():
    """Branch new worktrees start from: WT_BASE_BRANCH if it exists, else origin/HEAD, origin/main, origin/master, else the main checkout's branch."""
    ok = lambda ref: ref and sh(f'git rev-parse -q --verify "{ref}^{{commit}}"', cwd=MAIN, check=False).returncode == 0
    out = lambda cmd: sh(cmd, cwd=MAIN, check=False).stdout.strip()
    want = BASE_BRANCH[7:] if BASE_BRANCH.startswith("origin/") else BASE_BRANCH
    if want:
        for ref in (f"origin/{want}", want):
            if ok(ref): return ref
    found = next((ref for ref in (out("git symbolic-ref -q --short refs/remotes/origin/HEAD"), "origin/main", "origin/master", out("git symbolic-ref -q --short HEAD"), "HEAD") if ok(ref)), None)
    if not found: sys.exit("no commit to start a worktree from (empty repo?)")
    if want: print(f"WT_BASE_BRANCH={want} does not exist in this repo; using {found}. Clear it in agents/PROJECT_SETUP.md section 6 to detect the branch.", file=sys.stderr)
    return found
KIT_FILES = ("AGENTS.md", "CLAUDE.md", "agents", ".github/copilot-instructions.md", ".github/prompts", ".claude/settings.json")
def tracked(f): return sh(f'git ls-files --error-unmatch "{f}"', cwd=MAIN, check=False).returncode == 0
def copy_kit(path):
    for f in KIT_FILES:
        src, dst = os.path.join(MAIN, f), os.path.join(path, f)
        if not os.path.exists(src) or tracked(f): continue   # tracked files come with git; never overwrite them
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        sh(f'mkdir -p "{dst}" && cp -R "{src}/." "{dst}/"' if os.path.isdir(src) else f'cp "{src}" "{dst}"')

def up(issue, slug, owner, initiative, mode, server, only=None):
    names = pick(only)
    issue = str(int(issue.lstrip("#"))) if issue.lstrip("#").isdigit() else issue
    initiative = norm(initiative) if initiative else ini_id(issue); wt_slug = f"{initiative}-{slug}"
    pre = owner.split("/")[0] if owner.startswith("S") else "S0"
    with Registry() as reg:
        if reg.get(initiative): sys.exit(f"{initiative} already leased; see wt.py status")
        if server and sum(1 for r in reg.active() if running(r)) >= MAX_RUNNING: sys.exit(f"cap reached: {MAX_RUNNING} running servers; wt.py down one first")
        path = os.path.join(WT_ROOT, wt_slug)
        row = dict(issue=str(issue), initiative=initiative, wt_slug=wt_slug, sid=f"{pre}-{initiative}", branch=f"fix/{issue}-{slug}", path=path,
                   port=next_port(reg), db=os.path.join(path, ".wt", "dev.db"), pid=None, owner=owner, mode=mode, subagents="", pr="", next="validate the issue",
                   project=f"{initiative}--{wt_slug}", status="leased", started=iso(now()), updated=iso(now()), expires=iso(now() + timedelta(hours=LEASE_HOURS)))
        if SERVICES: lease_services(reg, row)
        reg.rows.append(row); reg.save()
    os.makedirs(WT_ROOT, exist_ok=True)
    if sh("git fetch -q origin", cwd=MAIN, check=False).returncode: print("warning: git fetch origin failed; building on the last fetched state", file=sys.stderr)
    try:
        g = sh(f'git worktree add -q "{path}" -b "{row["branch"]}" --no-track "{base_ref()}"', cwd=MAIN, check=False)
        if g.returncode: sys.exit(f"git worktree add failed, nothing was leased or created:\n{g.stderr.strip()}")
    except SystemExit:
        with Registry() as reg: reg.rows = [x for x in reg.rows if not (x["initiative"] == initiative and x["started"] == row["started"])]; reg.save()
        raise
    os.makedirs(os.path.join(path, ".wt"), exist_ok=True)
    if os.path.exists(os.path.join(MAIN, ".env")): sh(f'cp "{MAIN}/.env" "{path}/.env"')
    copy_kit(path)
    d = make_project(initiative, wt_slug, mode, row); print(f"project folder: {d}")
    print("installing deps ..."); r = sh(INSTALL_CMD, cwd=path, check=False)
    if SERVICES:
        for n in [n for n in needs(names) if n != "database" and svc(n, "INSTALL")]:
            if not r.returncode: r = sh(f"cd {shlex.quote(svc(n, 'DIR', '.'))} && {svc(n, 'INSTALL')}", cwd=path, check=False); print(f"install {n}: {'FAILED' if r.returncode else 'ok'}")
        if r.returncode: sys.exit(f"install failed; nothing was started. Fix it, then wt.py start {initiative}\n{redact((r.stdout + r.stderr)[-2000:])}")
        if "database" in needs(names): prepare_db(initiative)
    if r.returncode: print("install failed:\n" + r.stderr[-2000:])
    else:
        t = subprocess.run("[ -f .venv/bin/activate ] && . .venv/bin/activate; " + TEST_CMD, shell=True, cwd=path, text=True, capture_output=True, env=svc_env(row) if SERVICES else None)
        open(os.path.join(path, ".wt", "baseline.txt"), "w").write(t.stdout[-5000:] + t.stderr[-2000:])
        print("baseline: " + (t.stdout.strip().splitlines() or ["(no output)"])[-1])
    if server and SERVICES: start_services(initiative, names)
    elif server: start(initiative)
    status()

def start(key):
    with Registry() as reg:
        reconcile_ports(reg); r = reg.get(key)
        if not r: sys.exit(f"no active lease for {key}")
        path = r["path"]
        if r["status"] == "CONFLICTED": reg.save(); sys.exit(f"{key}: port conflict; resolve (wt.py update {key} status=leased) before starting")
        if listening(r["port"]): reg.save(); sys.exit(f"{key}: port {r['port']} is already in use by another process; not starting")
        env = dict(os.environ, PORT=str(r["port"]), DATABASE_URL=DB_URL.format(db=r["db"], port=r["port"], path=path))
        log = open(os.path.join(path, ".wt", "server.log"), "a")
        p = subprocess.Popen("[ -f .venv/bin/activate ] && . .venv/bin/activate; exec " + RUN_CMD.format(port=r["port"], db=r["db"], path=path),
                             shell=True, cwd=path, env=env, stdout=log, stderr=log, start_new_session=True)
        r.update(pid=p.pid, pstart=pstart(p.pid), status="running", updated=iso(now())); reg.save()
    print(f"server for {key}: pid {p.pid}, http://127.0.0.1:{r['port']} (private; log {path}/.wt/server.log)")

# ---- full-stack: database step, then each service health-checked before the next (shared/STACK.md) ----
ACT = "[ -f {v} ] && . {v}; "
def activate(r): return ACT.replace("{v}", shlex.quote(os.path.join(r["path"], ".venv/bin/activate")))
def pick(only):
    names = words(only or cfg("WT_START", "") or "all")
    if names == ["all"]: return list(SERVICES)
    for n in names:
        if n not in SERVICES + ["database"]: sys.exit(f"unknown service {n}; configured: {', '.join(['database'] + SERVICES) if SERVICES else 'none (single-server setup)'}")
    return (["database"] if "database" in names else []) + [n for n in SERVICES if n in names]
def needs(names):
    """names plus everything they need (SVC_x_NEEDS), dependencies first."""
    out = []
    def add(n, path=()):
        if n in path: sys.exit(f"SVC_*_NEEDS has a loop: {' -> '.join(path + (n,))}")
        if n != "database" and n not in SERVICES: sys.exit(f"SVC_{path[-1].upper()}_NEEDS names an unknown service: {n}")
        for d in (words(svc(n, "NEEDS")) if n != "database" else []): add(d, path + (n,))
        if n not in out: out.append(n)
    for n in names: add(n)
    return out
def db_name(r): return re.sub(r"[^a-z0-9]+", "_", f"{DB_PREFIX}_{r['initiative']}".lower()).strip("_")[:60]
def fill(t, r, own=None):
    v = {"path": r["path"], "db": r["db"], "dbname": db_name(r), "port": own or r["port"]}
    v.update({f"{n}_port": x["port"] for n, x in r["services"].items() if x.get("port")})
    if "{dburl}" in t: t = t.replace("{dburl}", fill(DB_URL, r))
    def one(m):
        if m.group(1) in v: return str(v[m.group(1)])
        if m.group(1).endswith("_port"): sys.exit(f"PROJECT_SETUP section 6: {m.group(0)} has no service with a port")
        return m.group(0)
    return re.sub(r"\{(\w+)\}", one, t)
def svc_env(r, n=None):
    """Environment for a step or service. Values go to the process only and are never printed."""
    own = r["services"][n].get("port") if n else r["port"]
    env = dict(os.environ, DATABASE_URL=fill(DB_URL, r)); env.pop("PORT", None)
    if own: env["PORT"] = str(own)
    for kv in shlex.split(cfg("WT_ENV", "")) + (shlex.split(svc(n, "ENV")) if n else []):
        k, _, v = kv.partition("="); env[k] = fill(v, r, own)
    return env
def fail(r, what, log):
    last = redact("\n".join(open(log, errors="replace").read().strip().splitlines()[-8:])) or "(log is empty)"
    sys.exit(f"{r['initiative']}: {what} FAILED; nothing after it was started. Log: {log}\n{last}")
def step(r, what, cmd):
    log = os.path.join(r["path"], ".wt", what + ".log")
    with open(log, "w") as f: rc = subprocess.run(activate(r) + fill(cmd, r), shell=True, cwd=r["path"], env=svc_env(r), stdout=f, stderr=f, stdin=subprocess.DEVNULL).returncode
    if rc: fail(r, f"database step `{what}` (exit {rc})", log)
    print(f"{r['initiative']}: {what} ok")
def prepare_db(key):
    """Server answers -> create this worktree's own database -> migrate -> seed. Create, migrate and seed run once per worktree."""
    with Registry() as reg: r = reg.get(key)
    d = r.get("database") or {"name": db_name(r) if DB_CREATE else os.path.basename(r["db"]), "state": "new", "created": False, "done": []}
    def save(state):
        d["state"] = state
        with Registry() as reg: reg.get(key).update(database=d, updated=iso(now())); reg.save()
    if cfg("WT_DB_CHECK_CMD", ""): step(r, "db-check", cfg("WT_DB_CHECK_CMD", ""))
    if DB_CREATE and not d["created"]:
        if "{dbname}" not in DB_CREATE or re.search(r"(?i)if\s+not\s+exists", DB_CREATE): sys.exit("WT_DB_CREATE_CMD must use {dbname} and must fail if the database exists (no IF NOT EXISTS): wt-down drops only what we created")
        step(r, "db-create", DB_CREATE); d["created"] = True; save("created")
    for what, cmd in (("migrate", cfg("WT_MIGRATE_CMD", "")), ("seed", cfg("WT_SEED_CMD", ""))):
        if cmd and what not in d["done"]: step(r, what, cmd); d["done"].append(what); save(what + " done")
    save("ready")
def drop_db(reg, r):
    """Only a database this lease created, only under the exact name this lease would get, and not while another lease uses it."""
    d = r.get("database") or {}
    if not d.get("created"): return
    shared = [x["initiative"] for x in reg.active() if x is not r and (x.get("database") or {}).get("name") == d["name"]]
    if d["name"] != db_name(r) or d["name"] == DB_PREFIX or not re.fullmatch(r"[a-z0-9_]+", d["name"]) or shared or "{dbname}" not in DB_DROP:
        print(f"{r['initiative']}: database {d['name']} NOT dropped (name check, or WT_DB_DROP_CMD is missing or lacks {{dbname}}); check it and drop it yourself"); return
    x = subprocess.run(fill(DB_DROP, r), shell=True, cwd=MAIN, env=svc_env(r), text=True, capture_output=True, stdin=subprocess.DEVNULL)
    if x.returncode: print(f"{r['initiative']}: dropping {d['name']} failed, drop it yourself: {redact(x.stderr.strip()[-300:])}")
    else: d.update(created=False, state="dropped"); print(f"{r['initiative']}: dropped its own database {d['name']}")
def healthy(r, n):
    """True / False, or None when there is nothing to check (no SVC_x_HEALTH and no port)."""
    h, port = svc(n, "HEALTH"), r["services"][n].get("port")
    if h.startswith("/"):
        try: return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}{h}", timeout=2).status < 400
        except Exception: return False
    if h: return subprocess.run(activate(r) + fill(h, r, port), shell=True, cwd=r["path"], env=svc_env(r, n), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    return listening(port) if port else None
def start_services(key, names):
    with Registry() as reg:
        reconcile_ports(reg); r = reg.get(key)
        if not r: reg.save(); sys.exit(f"no active lease for {key}")
        if not r.get("services"):
            if ours(r): sys.exit(f"{key}: runs as a single server from before WT_SERVICES was set; wt.py stop {key} first")
            lease_services(reg, r)
        reg.save()
        if r["status"] == "CONFLICTED": sys.exit(f"{key}: port conflict; resolve (wt.py update {key} status=leased) before starting")
        if not running(r) and sum(1 for x in reg.active() if running(x)) >= MAX_RUNNING: sys.exit(f"cap reached: {MAX_RUNNING} worktrees with running servers; wt.py stop one first")
    key = r["initiative"]
    for n in needs(names):
        if n == "database": prepare_db(key); continue
        log = os.path.join(r["path"], ".wt", n + ".log")
        with Registry() as reg:
            r = reg.get(key); v = r["services"].get(n)
            if v is None: sys.exit(f"{key}: {n} was added to WT_SERVICES after this lease was taken; take a new lease (wt-down, wt-up)")
            if ours(v): print(f"{key}: {n} already running (pid {v['pid']})"); continue
            if v.get("port") and listening(v["port"]): sys.exit(f"{key}: {n} NOT started: port {v['port']} is in use by a process we did not start")
            with open(log, "w") as f:
                p = subprocess.Popen(activate(r) + "exec " + fill(svc(n, "CMD"), r, v.get("port")), shell=True, cwd=os.path.join(r["path"], svc(n, "DIR", ".")),
                                     env=svc_env(r, n), stdout=f, stderr=f, stdin=subprocess.DEVNULL, start_new_session=True)
            v.update(pid=p.pid, pstart=pstart(p.pid), status="starting"); r.update(status="running", updated=iso(now())); reg.save()
        t0, limit, ok, h = time.time(), float(svc(n, "TIMEOUT", "60")), False, None
        while p.poll() is None and time.time() - t0 < limit:
            h = healthy(r, n)
            if h or (h is None and time.time() - t0 > 2): ok = p.poll() is None; break
            time.sleep(0.3)
        why = f"exited with code {p.returncode}" if p.poll() is not None else f"not healthy after {limit:.0f} s"
        with Registry() as reg:
            r = reg.get(key); v = r["services"][n]
            if ok: v["status"] = "healthy" if h else "running (no health check)"
            else:
                stop_one(v); v["status"] = "failed"
                if not running(r): r["status"] = "leased"
            reg.save()
        if not ok: fail(r, f"service {n} ({why})", log)
        print(f"{key}: {n} {v['status']}" + (f", http://127.0.0.1:{v['port']}" if v.get("port") else "") + f", pid {v['pid']}, log .wt/{n}.log")

# ---- PR text quality bar (rules: shared/PR_PROCESS.md) ----
SECTIONS = {
    "body": ("Human, read this", "What changed", "Why", "Impact and risk", "How it was tested", "Evidence summary", "Rollback"),
    "guide": ("AI reviewer guide", "Intent", "Background and evidence", "Files touched", "Invariants that must hold", "What to check", "How to run", "Decisions and references", "Evidence summary"),
    "details": ("Engineering details", "Root cause", "Design choices and trade-offs", "Edge cases", "Test matrix", "Follow-ups", "Evidence summary"),
}
MIN_CASES = 4; MIN_WORDS = {"body": 300, "guide": 250, "details": 250}
EID = re.compile(r"\bE(?:-(\d+)|(\d{1,2}|0\d+))\b")   # E-022, E22, E022; not lint codes such as E501
STUB = re.compile(r"(?i)\b(?:see|refer to|as (?:described|explained|noted|listed) in) (?:the |this |my )?(?:PR |pull request |engineering |reviewer |AI reviewer )?(?:comments?|body|description|guide|details)\b"
                  r"|posted (?:separately|with this exact heading)|\b(?:recorded|captured|logged|documented) in (?:local evidence )?E-?\d+|\bsee E-?\d+|\b(?:TBD|TODO)\b|\bto be (?:filled|added|completed)\b|\blorem ipsum\b")
HTML = r"/?(?:details|summary|br|hr|img|a|p|b|i|em|strong|sub|sup|kbd|code|pre|table|thead|tbody|tr|td|th|ul|ol|li|div|span|picture|source)\b"
PLACE = re.compile(rf"<(?!{HTML}|https?:)[A-Za-z][^<>\n]*>")
PLACE_CODE = re.compile(r"<(?:n|N|nn|issue|key|url|sha\d*|port|slug|path|endpoint|name|file|id|command|N passed[^>]*)>")
LOCAL = re.compile(r"(?<![\w.:/])(?:/(?:Users|home|workspaces|tmp|private)/[\w.<-]+|~/[\w.-]+)|\bagent-control/|\bprojects/issue-|\bevidence/E-?\d|[A-Z]:\\Users")
def eids(t): return {int(a or b) for a, b in EID.findall(t)}
def section_map(t):
    """heading (lower case) -> its text, including deeper sub-headings. Headings inside code fences don't count."""
    lines, heads, fence = t.splitlines(), [], False
    for i, l in enumerate(lines):
        if l.lstrip().startswith("```"): fence = not fence; continue
        m = None if fence else re.match(r"(#{1,6})\s+(.*?)\s*#*$", l)
        if m: heads.append((i, len(m.group(1)), m.group(2).strip(" *:").lower()))
    out = {}
    for j, (i, lvl, name) in enumerate(heads):
        end = next((k for k, l2, _ in heads[j + 1:] if l2 <= lvl), len(lines)); out.setdefault(name, "\n".join(lines[i + 1:end]).strip())
    return out
def table_rows(t):
    """Data rows of every markdown table in t (rows after a |---| line)."""
    rows, data = [], False
    for l in t.splitlines():
        l = l.strip()
        if not l.startswith("|"): data = False; continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", l)[1:]]
        if cells and not cells[-1] and l.endswith("|"): cells.pop()
        if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in cells): data = True; continue
        if data: rows.append(cells)
    return rows
def blank(c): return c.strip(" `*_.…-–—?").lower() in ("", "n/a", "na", "same", "tbd")

DOCS_ONLY = re.compile(r"^[-*\s]*\**Docs only:\**\s*(.+)$", re.M | re.I)
def is_doc(f):
    f = f.lower(); name = os.path.basename(f)
    return f.endswith((".md", ".rst", ".adoc")) or name in ("license", "license.txt") or (f.startswith("docs/") and f.endswith((".txt", ".png", ".jpg", ".jpeg", ".gif", ".svg")))
def lint(kind, text, issue=None, docs_only=False):
    """-> (problems, warnings). Length is only a warning: facts matter, not padding."""
    bad, warn = [], []; text = re.sub(r"<!--.*?-->", "", text.replace("\r\n", "\n"), flags=re.S)
    nofence = re.sub(r"^[ \t]*```.*?^[ \t]*```[ \t]*$", "", text, flags=re.S | re.M); prose = re.sub(r"`[^`\n]*`", "`code`", nofence)
    num = re.escape(str(issue).lstrip("#")) if issue else r"\d+"; show = f"#{str(issue).lstrip('#')}" if issue else "#N"
    if kind == "body":
        link = re.search(rf"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?) #{num}\b", prose)
        if not link: bad.append(f"missing issue link: put `Closes {show}` (or `Refs {show}`) on the first line")
        elif prose[:link.start()].count("\n") > 8: warn.append("the issue link should be near the top")
    elif not re.search(rf"#{num}\b", prose): bad.append(f"missing issue reference {show}")
    secs = section_map(text)
    def sec(name): return next((v for k, v in secs.items() if k == name.lower() or re.match(re.escape(name.lower()) + r"(?=$|[ :(,])", k)), None)
    for name in SECTIONS[kind]:
        body = sec(name)
        if body is None: bad.append(f"missing section: {name}")
        elif not re.search(r"\w", body): bad.append(f"empty section: {name}")
    for m in STUB.finditer(prose): bad.append(f"stub phrase (say it here instead): \"{m.group(0)}\"")
    for m in list(PLACE.finditer(prose)) + list(PLACE_CODE.finditer(text)):
        if f"leftover placeholder: {m.group(0)}" not in bad: bad.append(f"leftover placeholder: {m.group(0)}")
    for m in LOCAL.finditer(text): bad.append(f"local path: {m.group(0)}")
    rows = table_rows(sec("Evidence summary") or ""); known = set()
    for r in rows:
        known |= eids(r[0]) if r else set(); label = (r[0] if r else "") or "(no ID)"
        if not r or not eids(r[0]): bad.append(f"Evidence summary row without an evidence ID: {label}")
        if len(r) != 4 or any(blank(c) for c in r): bad.append(f"Evidence summary row {label}: needs 4 filled cells (ID, what we ran or read, what it showed, what it means); escape a literal | as \\|")
        elif not re.search(r"[`\"“]", r[2]): warn.append(f"Evidence summary row {label}: quote the key output")
    if sec("Evidence summary") is not None and not rows: bad.append("Evidence summary has no table rows")
    for n in sorted(eids(nofence) - known): bad.append(f"E-{n:03d} is used but not explained in the Evidence summary table")
    for l in nofence.splitlines():
        if EID.search(l) and not re.search(r"[A-Za-z]{2,}", re.sub(r"(?i)local evidence|evidence|see|and", "", EID.sub("", l))): bad.append(f"line with only evidence IDs: {l.strip()[:60]}")
    if kind == "body" and docs_only:
        m = DOCS_ONLY.search(sec("How it was tested") or "")
        if not m or len(re.findall(r"\w+", m.group(1))) < 5: bad.append("docs-only: `How it was tested` needs one line `Docs only: ` + why no behaviour can change and what you checked")
    elif kind == "body":
        cases = table_rows(sec("How it was tested") or ""); full = {tuple(x.lower() for x in r[:2]) for r in cases if len(r) >= 5 and not any(blank(c) for c in r[:5])}
        if len(full) < MIN_CASES: bad.append(f"How it was tested: {len(full)} complete, distinct test-case rows; need at least {MIN_CASES} (reproduction + 3 variations) with case, input, before, after, test name")
        for m in re.finditer(r"\b(?:D-\d+|R-\d+-\d+)\b", prose): warn.append(f"internal ID in the body: {m.group(0)} (say it in words)")
    words = len(re.findall(r"\w+", text))
    if words < MIN_WORDS[kind]: warn.append(f"only {words} words: check that a reader with no context understands it (add facts, not padding)")
    if not re.search(r"^— \w+ [\w ]+ \(AI\)\s*$", text, re.M): warn.append("no signature line, e.g. `— Claude Developer (AI)`")
    return bad, warn
def report(name, bad, warn):
    for b in bad: print(f"FAIL {name}: {b}")
    for w in warn: print(f"WARN {name}: {w}")
    print(f"{'FAIL' if bad else 'PASS'} {name}: {len(bad)} problem(s), {len(warn)} warning(s)"); return not bad
def pr_texts(pr):
    """Live PR -> (error, {kind: text or None}). The newest comment that starts with the marker heading counts."""
    g = sh(f'gh pr view "{pr}" --json body,comments,files,changedFiles', cwd=MAIN, check=False)
    if g.returncode: return "gh pr view failed: Evidence unavailable — " + (g.stderr.strip().splitlines() or ["unknown error"])[-1] + " — run gh auth status", {}
    j = json.loads(g.stdout); out = {"docs_only": False, "body": j.get("body") or "", "guide": None, "details": None}
    files = [f["path"] for f in j.get("files") or []]   # gh lists at most 100; an incomplete list never counts as docs-only
    out["docs_only"] = bool(DOCS_ONLY.search(out["body"])) and bool(files) and len(files) == j.get("changedFiles", len(files)) and all(map(is_doc, files))
    for c in j.get("comments", []):
        for k, h in (("guide", "AI reviewer guide"), ("details", "Engineering details")):
            if re.match(rf"\s*(?:<!--.*?-->\s*)?##\s+{h}\b", c["body"], re.S | re.I): out[k] = c["body"]
    return "", out
def pr_problems(r, verbose=False):
    err, texts = pr_texts(r["pr"])
    if err:
        if verbose: print(f"FAIL {err}")
        return [err]
    allbad, docs = [], texts.pop("docs_only")
    if DOCS_ONLY.search(texts["body"]) and not docs: allbad.append("body: says `Docs only`, but the PR changes other files (or the file list is incomplete); test rows are required")
    if verbose and allbad: print("FAIL " + allbad[0])
    for k, t in texts.items():
        bad, warn = ([f"comment `## {SECTIONS[k][0]}` not posted"], []) if t is None else lint(k, t, r["issue"], docs)
        if verbose: report(k, bad, warn)
        allbad += [f"{k}: {b}" for b in bad]
    return allbad
def pr_check(key):
    with Registry() as reg: r = reg.get(key)
    if not r or not r.get("pr"): sys.exit(f"{key}: no PR recorded; wt.py update {key} pr=URL")
    bad = pr_problems(r, True)
    if bad: sys.exit(f"pr-check FAIL: {r['pr']} (#{r['issue']}): {len(bad)} problem(s). Fix the text (gh pr edit / edit the comment) before `Ready for review`.")
    print(f"pr-check PASS: {r['pr']} links #{r['issue']}; body and both comments meet the bar")

def smoke(key, urlpath, service=None):
    with Registry() as reg:
        reconcile_ports(reg); reg.save(); r = reg.get(key)
        if not r: sys.exit(f"no active lease for {key}")
        if r.get("services"):
            n = service or next((n for n, v in r["services"].items() if v.get("port")), None)
            if not (r["services"].get(n) or {}).get("port"): sys.exit(f"{key}: no service {n} with a port")
            r = dict(r, **{k: r["services"][n].get(k) for k in ("port", "pid", "pstart")}); key = f"{key} {n}"
        same = [p for x in reg.active() for p in ports_of(x) if p == r["port"]]
        if r["status"] == "CONFLICTED" or len(same) != 1: sys.exit(f"{key}: port {r['port']} is not uniquely leased; no smoke test")
        if not ours(r): sys.exit(f"{key}: no live server (pid {r.get('pid')}); start it first")
    out = sh(f'curl -s -o /dev/null -w "%{{http_code}}" "http://127.0.0.1:{r["port"]}{urlpath}"', check=False).stdout
    print(f"{key} :{r['port']}{urlpath} -> HTTP {out}")

def stop_one(x):
    """Stop the process group we started and wait for it. A PID that now belongs to another process is left alone."""
    pid = x.get("pid")
    if pid and alive(pid) and not ours(x): print(f"pid {pid} now belongs to another process; not touched"); pid = None
    def gone():
        try: os.waitpid(pid, os.WNOHANG)   # reap it if it is our own child
        except OSError: pass
        try: os.killpg(pid, 0); return False
        except OSError: return True
    for sig, wait in ((signal.SIGTERM, 5), (signal.SIGKILL, 2)) if pid else ():
        try: os.killpg(pid, sig)
        except OSError: break
        end = time.time() + wait
        while not gone() and time.time() < end: time.sleep(0.1)
        if gone(): break
    x["pid"] = None; x.pop("pstart", None)
def stop(r, only=()):
    for n, v in reversed(list(r.get("services", {}).items())):
        if not only or n in only: stop_one(v); v["status"] = "stopped"
    if not only: stop_one(r)
def stop_cmd(key, only):
    with Registry() as reg:
        r = reg.get(key)
        if not r: sys.exit(f"no active lease for {key}")
        for n in only:
            if n not in r.get("services", {}): sys.exit(f"unknown service {n}; this lease has: {', '.join(r.get('services', {})) or 'one server, no named services'}")
        stop(r, only)
        if r["status"] == "running" and not running(r): r["status"] = "leased"
        r["updated"] = iso(now()); reg.save()
    print(f"{r['initiative']}: stopped {', '.join(only) or 'everything it started'} (the database stays until wt-down)" if r.get("services") else f"{r['initiative']}: server stopped")

def down(key, force):
    with Registry() as reg:
        for r in filter(None, reg.active() if key == "--all" else [reg.get(key)]):
            stop(r)
            if os.path.isdir(r["path"]):
                dirty = sh("git status --porcelain", cwd=r["path"], check=False).stdout.strip()
                ahead = sh("git log --oneline @{u}..", cwd=r["path"], check=False)
                if (dirty or ahead.returncode or ahead.stdout.strip()) and not force:
                    print(f"{r['initiative']}: server stopped; uncommitted/unpushed work, worktree kept (use --force)"); continue
                sh(f'git worktree remove {"--force " if force else ""}"{r["path"]}"', cwd=MAIN, check=False)
                if os.path.isdir(r["path"]): print(f"{r['initiative']}: git could not remove {r['path']}; lease kept"); continue
            drop_db(reg, r)
            link = os.path.join(PROJECTS_DIR, r["project"], "worktree")
            if os.path.islink(link) and not os.path.exists(link): os.remove(link)
            st = os.path.join(PROJECTS_DIR, r["project"], "TRACKER.md")
            if os.path.exists(st): open(st, "a").write(f"| {iso(now())} | worktree removed, lease released (no worktree link any more) | wt.py | none | done |\n")
            if sh(f"git branch -d {r['branch']}", cwd=MAIN, check=False).returncode == 0: print(f"deleted merged branch {r['branch']}")
            r["status"] = "released"; r["updated"] = iso(now()); print(f"{r['initiative']}: released port {', '.join(map(str, ports_of(r)))} (project folder kept: projects/{r['project']})")
        reg.save()
    sh("git worktree prune", cwd=MAIN, check=False)

def status(set_key=None, new=None):
    if set_key: update(set_key, [f"status={new}"])
    with Registry() as reg: reconcile_ports(reg); reg.save()
    print(open(LEDGER).read())

def sync_kit(key):
    with Registry() as reg: rows = reg.active() if key == "--all" else [reg.get(key)]
    for r in filter(None, rows):
        if os.path.isdir(r["path"]): copy_kit(r["path"]); print(f"{r['initiative']}: kit synced -> tell that session to re-read AGENTS.md and the changed file")

# ---- migration from the old layout, and the acceptance check ----
def migrate(old):
    old = old or "/workspaces/wt/_control"; moved = []   # migration source only
    with Registry() as reg:
        if os.path.exists(os.path.join(old, "leases.json")):
            data = json.load(open(os.path.join(old, "leases.json"))); data = {"leases": data} if isinstance(data, list) else data
            reg.master = reg.master or data.get("master", {}); short = lambda k: (lambda m: norm(m.group(0)) if m else k)(re.match(r"S\d+-issue-\d+", k))
            reg.sessions.update({short(k): v for k, v in data.get("sessions", {}).items()})
            for r in data.get("leases", []):
                if r.get("status") == "released" or reg.get(r["issue"]): continue
                ini = ini_id(r["issue"]); base = os.path.basename(r["path"]); tail = re.sub(r"^\d+-", "", r["branch"].split("/")[-1])
                r["issue"] = ini[6:].lstrip("0") or ini[6:]; slug = base if base.startswith("issue-") else f"{ini}-{tail}"
                r.update(initiative=ini, wt_slug=slug, project=f"{ini}--{slug}", sid=norm(re.match(r"(?:S\d+-)?issue-\d+", r.get("sid") or "").group(0)) if re.match(r"(?:S\d+-)?issue-\d+", r.get("sid") or "") else f"S0-{ini}", next=r.get("next") or "re-check after migration")
                r.setdefault("mode", "small"); reg.rows.append(r)
                moved.append(f"lease {ini}: worktree stays at {r['path']} (move it with `git worktree move` when idle)")
        reg.save()
    if os.path.isdir(os.path.join(old, "sessions")):
        for s in os.listdir(os.path.join(old, "sessions")):
            m = re.match(r"S\d+-issue-\d+", s); dst = os.path.join(SESS, norm(m.group(0)) if m else s); os.makedirs(dst, exist_ok=True); sh(f'cp -Rn "{os.path.join(old, "sessions", s)}/." "{dst}/"', check=False); moved.append(f"sessions/{s}")
    if os.path.exists(os.path.join(old, "BOARD.md")): sh(f'cp -n "{old}/BOARD.md" "{CONTROL_DIR}/BOARD.md"', check=False); moved.append("BOARD.md")
    for base in [os.path.join(old, "projects", k) for k in ("small", "full")] + [os.path.join(PROJECTS_DIR, k) for k in ("small", "full")]:
        if not os.path.isdir(base): continue
        for name in os.listdir(base):
            m = re.search(r"issue-(\d+)", name); ini = ini_id(m.group(1)) if m else name.split("--")[0]
            with Registry() as reg: r = reg.get(ini)
            slug = r["wt_slug"] if r else re.sub(r"[^a-z0-9-]+", "-", name.lower())
            dst = os.path.join(PROJECTS_DIR, f"{ini}--{slug}"); os.makedirs(dst, exist_ok=True)
            sh(f'cp -Rn "{os.path.join(base, name)}/." "{dst}/"', check=False); moved.append(f"{base}/{name} -> projects/{ini}--{slug}")
            make_project(ini, slug, "full" if base.endswith("full") else "small", r, reason="missing in the old layout (migrated)")
        if base.startswith(PROJECTS_DIR): sh(f'rm -r "{base}"', check=False)   # old small/ or full/ subfolder, now flattened
    with Registry() as reg: rows = reg.active()
    for r in rows: make_project(r["initiative"], r["wt_slug"], r.get("mode", "small"), r, reason="missing in the old layout (migrated)")
    idx = os.path.join(PROJECTS_DIR, "INDEX.md")
    if os.path.exists(idx) and "| Kind |" in open(idx).read(): os.rename(idx, idx + ".old"); rebuild_index()
    print("migrated:\n  " + ("\n  ".join(moved) or f"nothing found at {old}"))
    print(f"old control dir left in place for review: {old} (remove it yourself once check passes)")
    return check()

def rebuild_index():
    for name in sorted(os.listdir(PROJECTS_DIR)):
        d = os.path.join(PROJECTS_DIR, name)
        if os.path.isdir(d) and "--" in name:
            index_add(name.split("--")[0], name, "full" if os.path.exists(os.path.join(d, "01_DISCOVERY.md")) else "small", "see STATUS.md")

PLACEHOLDER = re.compile(r"<[A-Za-z][A-Za-z0-9 _/.-]{0,30}>")
def check():
    ok = True
    def res(name, good, detail=""):
        nonlocal ok; ok = ok and good; print(f"[{'PASS' if good else 'FAIL'}] {name}" + (f": {detail}" if detail and not good else ""))
    folders = sorted(x for x in os.listdir(PROJECTS_DIR) if os.path.isdir(os.path.join(PROJECTS_DIR, x))) if os.path.isdir(PROJECTS_DIR) else []
    ip = os.path.join(PROJECTS_DIR, "INDEX.md"); idx = open(ip).read() if os.path.exists(ip) else ""
    with Registry() as reg: rows = reg.active()
    missing_idx = [f for f in folders if f"]({f}/README.md)" not in idx] + [r["project"] for r in rows if f"]({r['project']}/README.md)" not in idx]
    res("INDEX lists every initiative", not missing_idx, ", ".join(sorted(set(missing_idx))))
    res("flat layout (no small/ or full/)", not any(f in ("small", "full") for f in folders))
    miss, links, live = [], [], {r["project"] for r in rows}
    for f in folders:
        d = os.path.join(PROJECTS_DIR, f); miss += [f"{f}/{x}" for x in REQUIRED if not os.path.exists(os.path.join(d, x))]
        if not os.path.isdir(os.path.join(d, "evidence")): miss.append(f"{f}/evidence/")
        lk = os.path.join(d, "worktree")
        if (f in live or os.path.lexists(lk)) and not (os.path.islink(lk) and os.path.isdir(lk)): links.append(f)
    res("every folder has all required files + evidence/", not miss, ", ".join(miss[:8]))
    res("every leased folder has a resolving worktree symlink (released ones have none)", not links, ", ".join(links))
    bad = []
    for f in folders:
        for x in REQUIRED:
            p = os.path.join(PROJECTS_DIR, f, x)
            if not os.path.exists(p): continue
            body = re.sub(r"```.*?```", "", open(p).read(), flags=re.S)
            if "Pending registration" in body or PLACEHOLDER.search(body) or not [l for l in body.splitlines() if l.strip() and not l.startswith("#")]: bad.append(f"{f}/{x}")
    res("no placeholder-only files", not bad, ", ".join(bad[:8]))
    art = [r["path"] for r in rows if any(os.path.exists(os.path.join(r["path"], x)) for x in ("projects", "agent-control", "EVIDENCE.md", "STATUS.md"))]
    res("no artefacts inside worktrees", not art, ", ".join(art))
    led = open(LEDGER).read() if os.path.exists(LEDGER) else ""
    res("ledger has the required fields", all(x in led for x in LEDGER_FIELDS), ", ".join(x for x in LEDGER_FIELDS if x not in led))
    hits = []
    for base in [os.path.join(MAIN, "AGENTS.md"), os.path.join(MAIN, "README.md"), os.path.join(MAIN, "agents"), os.path.join(MAIN, ".github"), CONTROL_DIR, PROJECTS_DIR]:
        for p in ([base] if os.path.isfile(base) else glob.glob(os.path.join(base, "**", "*.md"), recursive=True)):
            for i, l in enumerate(open(p, errors="ignore"), 1):
                if "/workspaces/wt/_control" in l and "igrat" not in l: hits.append(f"{os.path.relpath(p, MAIN)}:{i}")
    unlinked = []
    for r in rows:
        if not r.get("pr"): continue
        g = sh(f'gh pr view "{r["pr"]}" --json closingIssuesReferences,body', cwd=MAIN, check=False)
        if g.returncode: unlinked.append(f"{r['pr']} (gh failed: evidence unavailable, re-run with gh auth)"); continue
        j = json.loads(g.stdout); nums = {str(x.get("number")) for x in j.get("closingIssuesReferences", [])}
        if r["issue"] not in nums and not re.search(rf"#{r['issue']}\b", j.get("body", "")): unlinked.append(f"{r['pr']} -> #{r['issue']}")
    res("every PR in the ledger links its issue", not unlinked, ", ".join(unlinked))
    thin = [f"{r['pr']}: {len(b)} problem(s), first: {b[0]}" for r in rows if r.get("pr") for b in [pr_problems(r)] if b]
    res("every PR body and comment passes pr-lint", not thin, "; ".join(thin))
    res("no active /workspaces/wt/_control path", not hits, ", ".join(hits[:8]))
    print("ACCEPTANCE: " + ("PASS" if ok else "FAIL")); return ok

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    def opt(name, default=None):
        if name in a: i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
        return default
    def flag(name):
        if name in a: a.remove(name); return True
        return False
    cmd = a.pop(0)
    if cmd == "evidence":
        command = None
        if "--" in a: i = a.index("--"); command = " ".join(a[i + 1:]); del a[i:]
        kw = dict(role=opt("--role", os.environ.get("WT_ROLE", "unknown")), note=opt("--note"), source=opt("--source"),
                  observation=opt("--observation"), confidence=opt("--confidence"), implication=opt("--implication"))
        if len(a) < 2 or (command is None and kw["note"] is None): sys.exit(__doc__)
        evidence(a[0], " ".join(a[1:]), command, **kw)
    elif cmd == "up":
        owner = opt("--owner", "unassigned"); ini = opt("--initiative"); mode = opt("--mode", "small"); server = not flag("--no-server"); only = opt("--services")
        if len(a) < 2: sys.exit(__doc__)
        if only and not SERVICES: sys.exit("--services needs WT_SERVICES in agents/PROJECT_SETUP.md section 6")
        up(a[0], a[1], owner, ini, mode, server, only)
    elif cmd in ("start", "stop"):
        if not a: sys.exit(__doc__)
        if cmd == "stop": stop_cmd(a[0], a[1:])
        elif SERVICES: start_services(a[0], pick(",".join(a[1:])))
        elif a[1:]: sys.exit("no named services: single-server setup (WT_SERVICES is not set)")
        else: start(a[0])
    elif cmd == "down":
        force = flag("--force")
        if not a: sys.exit(__doc__)
        down(a[0], force)
    elif cmd == "status":
        s = opt("--set"); status(s, " ".join(a) if s else None)
    elif cmd == "update":
        if len(a) < 2: sys.exit(__doc__)
        update(a[0], a[1:])
    elif cmd == "project":
        mode = opt("--mode", "small")
        if len(a) < 2: sys.exit(__doc__)
        print(make_project(a[0], a[1], mode, None, reason="no worktree leased yet"))
    elif cmd == "register-session":
        master = flag("--master"); sid_id = opt("--id"); tab = opt("--tab")
        if not master and not a: sys.exit(__doc__)
        register_session(a[0] if a else "MASTER", master, sid_id, tab)
    elif cmd == "inbox":
        frm = opt("--from", os.environ.get("WT_SESSION", "unknown"))
        if len(a) < 2: sys.exit(__doc__)
        inbox(a[0], " ".join(a[1:]), frm)
    elif cmd == "smoke":
        if not a: sys.exit(__doc__)
        smoke(a[0], next((x for x in a[1:] if x.startswith("/")), "/"), next((x for x in a[1:] if not x.startswith("/")), None))
    elif cmd == "pr-lint":
        issue = opt("--issue"); docs = flag("--docs-only")
        if len(a) != 2 or a[0] not in SECTIONS: sys.exit(__doc__)
        sys.exit(0 if report(f"{a[0]} {a[1]}", *lint(a[0], open(a[1]).read(), issue, docs)) else 1)
    elif cmd == "pr-check":
        if not a: sys.exit(__doc__)
        pr_check(a[0])
    elif cmd == "sync-kit":
        if not a: sys.exit(__doc__)
        sync_kit(a[0])
    elif cmd == "migrate": sys.exit(0 if migrate(opt("--from")) else 1)
    elif cmd == "base": print(base_ref())
    elif cmd == "check": sys.exit(0 if check() else 1)
    else: sys.exit(__doc__)
