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
  wt.py evidence <key> "<claim>" [--expect fail|pass] [--role R] [--source path:line] [--observation T] [--confidence C]
                 [--implication T] [--test T2] (-- <command...> | --note "<reference>")      log one run or note; --expect turns the result into a verdict
  wt.py fresh <key> --phase before|after         restart on a new, seeded database: the old code (before) or the fix (after)
  wt.py api <key> --phase before|after --case "<name>" --expect "<json.path=value | status=N | text | not:text>" [--expect ...]
            [--why "<why that is right>"] [--test T2] [--service backend] METHOD /path [-H "Name: value"]... [-d '<json>'|@file]
            --step = a set-up call of the case, not judged;  --no-api "<reason>" -- <command> = a job or CLI instead of a request
  wt.py finding <key> cause|regressions|open "<text>" [--log L3,L4] [--code path:first-last] [--replace E5]   write it into EVIDENCE.md
  wt.py suite <key> [-- <test command>]          full suite; each failing test is run again on the base code
  wt.py track <key> --type ISSUE|TEST|IMPL|DECISION|PR|REVIEW|FIX|MERGE|NOTE --result "<short result>" "<what happened, in plain words>"
            [--links "D-1, E3"] [--test T2] [--commit <sha>] [--corrects <row #>] [--who <role>]     one more row in TRACKER.md; rows are never edited
  wt.py smoke <key> [service] [url-path]         curl the worktree server, only if its port is uniquely leased
  wt.py pr-lint <body|guide|details> <file> [--issue N] [--docs-only]   quality bar for PR text; run BEFORE posting; exit 1 on any FAIL
  wt.py pr-check <key>                           fetch the live PR body + both comments and run the same lint
  wt.py review-post <pr> <findings.json> [--round N] [--dry-run] [--replaces <old comment id>]   Reviewer: one review = summary + a thread per finding
  wt.py review-reply <pr> <R-id> "<text>" [--resolve]   "Fixed in <sha>: …" / "Not changing: …" (Developer); "Verified in <sha>: …" / "Accepted: …" --resolve,
                 "Still open: …" (Reviewer)
  wt.py review-check <pr>                        every round has a summary, every finding a thread, APPROVED only with every thread closed
  wt.py sync-kit <key>|--all
  wt.py migrate [--from <old control dir>]       migrate the old /workspaces/wt/_control layout to the canonical one
  wt.py base                                     print the branch worktrees start from, e.g. origin/master
  wt.py check                                    verify the acceptance criteria
<key> = issue number, initiative id (issue-03), session label (S1-issue-03) or worktree slug."""
import calendar, fcntl, glob, hashlib, json, os, re, shlex, signal, socket, subprocess, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal

# ---- config: agents/PROJECT_SETUP.md `env` block, overridden by environment variables ----
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # <repo>/agents
def _setup():
    p, out = os.path.join(KIT, "PROJECT_SETUP.md"), {}
    if os.path.exists(p):
        txt = open(p).read(); i = txt.find("```env")
        if i >= 0:
            for line in txt[i + 6: txt.find("```", i + 6)].splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, v = (x.strip() for x in line.split("=", 1)); out[k] = v or out.get(k, "")   # a blank line never undoes a filled-in one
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
REQUIRED = ("README.md", "STATUS.md", "SUMMARY.md", "FINDINGS.md", "TEST_PLAN.md", "TRACKER.md", "EVIDENCE.md", "evidence_tracking_log.md", "DECISIONS.md", "REVIEW.md")
LEDGER_FIELDS = ("Master Orchestrator Session ID", "Main Session ID", "Subagent/agent IDs", "Initiative", "Worktree slug", "Worktree path",
                 "Issue", "PR", "Branch", "Port", "Status", "Project folder", "Evidence IDs", "Decision IDs", "Last activity", "Next action")
UNAVAILABLE = "Evidence unavailable — {reason} — {action}"
D_HEAD = re.compile(r"^## (D-?\d+)", re.M)

def ini_id(issue):
    n = str(issue).lstrip("#"); return f"issue-{int(n):02d}" if n.isdigit() else f"issue-{n}"
def norm(key):
    """3, 03, #3, issue-3 and issue-03 all mean issue-03; S1-issue-3 means S1-issue-03."""
    k = str(key).lstrip("#")
    if k.isdigit(): return ini_id(k)
    m = re.fullmatch(r"(?:S-?0*(\d+)-)?issue-(\d+)(-base)?", k)
    return (f"S{m.group(1)}-" if m.group(1) else "") + ini_id(m.group(2)) + (m.group(3) or "") if m else k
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
def evidence_ids(d):
    p = os.path.join(d, "evidence", "findings.json")
    if not os.path.exists(p): return ""
    s = json.load(open(p)); return ", ".join(sorted([x["id"] for x in s["cases"] + s["findings"] if x.get("id")], key=lambda x: int(x[1:])))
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
                 evidence_ids(proj) or "none yet", ids_in(os.path.join(proj, "DECISIONS.md"), D_HEAD) or "none yet",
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
    sid = row.get("sid") if row else na("session label:", "lease with wt.py up --owner S1/Main")
    iss = f"#{row['issue']}" if row else (f"#{initiative.split('-')[-1].lstrip('0') or '0'}" if initiative.startswith("issue-") else na("issue link:", "add the GitHub issue number"))
    return {
        "README.md": f"# {initiative}: {wt_slug}\n\n- Initiative: {initiative}\n- Issue: {iss} (every PR body says `Closes {iss}` or `Refs {iss}`)\n- Mode: {mode}\n- Session label: {sid}\n"
                     f"- Main Session ID: recorded in ../../agent-control/ledger.md (row {initiative}) by wt.py register-session\n"
                     f"- Master Orchestrator Session ID: ../../agent-control/ledger.md (Master row)\n- Worktree slug: {wt_slug}\n"
                     f"- Worktree: ./worktree (symlink, visibility only; artefacts stay here)\n- Branch: {br}\n- Port: {port} (private)\n"
                     f"- Status: STATUS.md\n- Evidence: EVIDENCE.md (findings) · evidence_tracking_log.md (every run) · evidence/ (raw output) · Decisions: DECISIONS.md · Tracker: TRACKER.md\n",
        "STATUS.md": f"# Status: {initiative} ({iss})\n\n- Issue: {iss} · PR: none yet (record it with wt.py update {initiative} pr=URL)\n- Last update: {iso(now())}\n- Phase: leased\n- Done: worktree and project folder created\n"
                     f"- In progress: {na('validation', 'Tester reproduces the issue on the real API with wt.py fresh + wt.py api --phase before')}\n- Pending on Doug: none yet\n- Next action: validate the issue\n",
        "SUMMARY.md": f"# Summary: {initiative} ({iss})\n\n- Issue: {iss}\n- What users saw (concrete example): {na('problem statement', 'Researcher reads the issue')}\n- Root cause in plain words: {na('root cause', 'Researcher traces the code path')}\n"
                      f"- What the evidence showed, in words (E-ids after each finding): {na('reproduction', 'copy it from EVIDENCE.md')}\n- Impact: {na('impact', 'size it after reproduction')}\n"
                      f"- Decision: {na('decision', 'record in DECISIONS.md')}\n- Fix / PR: {na('fix', 'after the ack')}\n",
        "FINDINGS.md": f"# Findings: {initiative}\n\n| # | Finding | Evidence IDs | Verified |\n|---|---|---|---|\n| F0 | {na('findings', 'Researcher/Tester append rows with E-ids')} | none | no |\n",
        "TEST_PLAN.md": plan_seed(initiative) + f"\nSkipped variations and why: {na('picker review', 'go through the list in agents/shared/CHECKS_AND_TESTS.md')}\n",
        "TRACKER.md": "",   # written by track(), so that its first row is recorded too
        "EVIDENCE.md": evidence_seed(initiative), LOGFILE: log_seed(initiative),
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
        if name == "TRACKER.md": continue
        old = open(p).read() if os.path.exists(p) else ""
        if not old.strip(): open(p, "w").write(txt)
        elif not [l for l in old.splitlines() if l.strip() and not l.startswith("#")]:   # headings only
            open(p, "a").write("\n" + UNAVAILABLE.format(reason=f"{name} had headings only", action="fill it from the PR and evidence/") + "\n")
    if not os.path.exists(os.path.join(d, "TRACKER.md")) and not os.path.exists(tracker_state(d)): track(d, "NOTE", "wt.py", "Project folder created" + (f" for issue #{row['issue']}, with its own worktree on branch {row['branch']}" if row else ""), "done")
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

# ---- evidence: evidence_tracking_log.md (L-ids, everything) and EVIDENCE.md (E-ids, findings only); rules: shared/EVIDENCE.md ----
_SECRET = re.compile(r"(?i)((?:[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD|CREDENTIAL)[A-Z0-9_]*)\s*[=:]\s*)(\S+)|(bearer\s+)(\S+)|((?:password|token|secret)\"?\s*[:=]\s*\"?)([^\"\s,]+)")
_URLPW = re.compile(r"(://[^:/\s@]*:)[^@\s/]+@")   # user:password@ in a URL
_SECRET_HEADER = re.compile(r"(?i)auth|key|token|secret|cookie|session|password|signature")
def redact(t): return _SECRET.sub(lambda m: (m.group(1) or m.group(3) or m.group(5)) + "[REDACTED]", _URLPW.sub(r"\1[REDACTED]@", t))

LOGFILE = "evidence_tracking_log.md"; V2 = "<!-- evidence format 2: the parts between wt markers are written by wt.py; text you add outside them is kept -->"
L_HEAD = re.compile(r"^## (L\d+)", re.M); OLD_ID = re.compile(r"^(#+ +)(E-?\d+)\b", re.M)
NOISE = re.compile(r"(?i)\b(?:ruff|flake8|mypy|lint(?:er|ing)?|git (?:log|diff|status|commit|show|add|push|rebase)|pip install|npm (?:ci|install)|uv sync|poetry install|diff ?stat|warnings summary|DeprecationWarning|typo|BLOCKED|exit (?:code )?\d+)\b")
SETUP_CMD = re.compile(r"(?:^|[;&|]\s*|\s-m\s+)(?:\S*/)?(?:ruff|flake8|mypy|black|isort|pre-commit|git|pip3?|uv|poetry install|npm (?:ci|install|run lint)|apt(?:-get)?|brew|venv|docker)\b")
SECT = {"glance": "At a glance", "bug": "The bug on the real API", "cause": "The cause", "cases": "Before and after, on the real API", "regressions": "Regressions", "open": "Not verified, and other bugs found"}

def evidence_seed(initiative, reason="not recorded yet", first=1):
    L = [f"# Evidence: {initiative}", V2, "", f"For a person deciding two things: is the bug real, and does the fix work? Findings only. Every attempt, setup step, lint run and git command is in [{LOGFILE}]({LOGFILE}) (L-ids).", ""]
    for k, title in SECT.items(): L += [f"## {title}", f"<!-- wt:{k} -->", missing(k, reason), f"<!-- /wt:{k} -->", ""]
    return "\n".join(L)
def missing(k, reason="not recorded yet"):
    what, act = {"glance": ("no case run yet", "reproduce the reported bug with wt.py api --phase before"), "bug": ("the reported request has not been run", "wt.py fresh <key> --phase before, then wt.py api <key> --phase before"),
                 "cause": ("cause", "wt.py finding <key> cause with --code file:lines"), "cases": ("no before/after case", "run the reported case and 3-5 edge cases with wt.py api"),
                 "regressions": ("the full suite has not been compared with the base branch", "wt.py suite <key>"), "open": ("nothing listed", "wt.py finding <key> open with what was not verified, and any other bug found")}[k]
    return UNAVAILABLE.format(reason=what if reason == "not recorded yet" else f"{what} ({reason})", action=act.replace("<key>", "KEY"))
def log_seed(initiative): return f"# Evidence tracking log: {initiative}\n\nEverything that was run, in order: attempts, retries, setup, lint, git. Append-only, written by wt.py. Raw output: evidence/. The findings are in [EVIDENCE.md](EVIDENCE.md); read that first.\n\n"

class Ev:
    """evidence/findings.json under a lock: cases, findings and log verdicts. save() re-renders the marked parts of EVIDENCE.md."""
    def __init__(self, d): self.d = d; self.p = os.path.join(d, "evidence", "findings.json")
    def __enter__(self):
        os.makedirs(os.path.dirname(self.p), exist_ok=True); self.f = open(os.path.join(self.d, "evidence", ".lock"), "w"); fcntl.flock(self.f, fcntl.LOCK_EX)
        self.s = json.load(open(self.p)) if os.path.exists(self.p) else {"next": 1, "logs": {}, "cases": [], "findings": []}
        return self
    def __exit__(self, *a): fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()
    def new_id(self): n = max(self.s["next"], highest(self.d, "E") + 1); self.s["next"] = n + 1; return f"E{n}"
    def save(self):
        json.dump(self.s, open(self.p, "w"), indent=1, ensure_ascii=False); p = os.path.join(self.d, "EVIDENCE.md")
        t = open(p).read() if os.path.exists(p) else ""
        if V2 not in t:
            if t.strip(): sys.exit(f"{p} is in the old format; run wt.py migrate first (nothing is lost: it moves the old text to {LOGFILE})")
            t = evidence_seed(os.path.basename(self.d).split("--")[0])
        for k, body in render(self.s).items():
            a, b = f"<!-- wt:{k} -->", f"<!-- /wt:{k} -->"
            if a in t and b in t: t = t[:t.index(a) + len(a)] + "\n" + body + "\n" + t[t.index(b):]
            else: t += f"\n## {SECT[k]}\n{a}\n{body}\n{b}\n"
        open(p, "w").write(t)
    def log(self, title, verdict, fields, excerpt, raw=None, setup=False):
        """Append one L-entry; raw = (slug, text) is saved in evidence/."""
        p = os.path.join(self.d, LOGFILE); old = open(p).read() if os.path.exists(p) else ""
        if not old.strip(): open(p, "w").write(log_seed(os.path.basename(self.d).split("--")[0]))
        lid = f"L{max([int(x[1:]) for x in L_HEAD.findall(old)] + [highest(self.d, 'L')]) + 1}"
        if raw:
            fn = f"{lid}-{re.sub(r'[^a-z0-9]+', '-', raw[0].lower())[:50].strip('-') or 'out'}.txt"; open(os.path.join(self.d, "evidence", fn), "w").write(raw[1]); fields = fields + [("Raw output", f"evidence/{fn}")]
        fence = "````" if "```" in excerpt else "```"
        open(p, "a").write("\n".join([f"## {lid} {title}", f"- Verdict: {verdict}"] + [f"- {k}: {v}" for k, v in fields if v] + ([fence, excerpt, fence] if excerpt else []) + ["", ""]))
        self.s["logs"][lid] = {"verdict": verdict, "setup": setup}; return lid

# ---- TRACKER.md (append-only history) and TEST_PLAN.md (test items, last result only); rules: shared/EVIDENCE.md ----
TYPES = ("ISSUE", "TEST", "IMPL", "DECISION", "PR", "REVIEW", "FIX", "MERGE", "NOTE")
T_HEAD = "| # | When (UTC) | Type | Who | What happened | Result | Links |"; P_HEAD = "| T | Case | Request or input, and the right answer | Test name (kept in the repo?) | Last result | When (UTC) | Commit | Evidence |"
NOT_RUN = "not run yet"; KEPT = "## Kept from the old format, word for word"
def tcell(t): return cell(redact(str(t))).replace("<", "&lt;")
def split_row(l): return [x.strip() for x in re.split(r"(?<!\\)\|", l.strip())[1:-1]]
def who(default="Main Session"): return os.environ.get("WT_ROLE") or default
def tracker_state(d): return os.path.join(CONTROL_DIR, "trackers", os.path.basename(d) + ".jsonl")
def tracker_head(ini):
    return (f"# Tracker: {ini}\n\nThe history of this initiative, oldest first. Append-only: `wt.py track` and the other commands add rows, nobody edits or reorders them; a correction is a new row that names the old one. "
            f"More detail: T = [TEST_PLAN.md](TEST_PLAN.md) · E = [EVIDENCE.md](EVIDENCE.md) · L = [{LOGFILE}]({LOGFILE}) · D = [DECISIONS.md](DECISIONS.md) · R = [REVIEW.md](REVIEW.md). What is true now: [STATUS.md](STATUS.md).\n\n{T_HEAD}\n|---|---|---|---|---|---|---|\n")
def tracker_rows(text):
    """Rows of the append-only table as lists of 7 cells; rows kept from an older format are not counted."""
    return [c for l in (text.split(T_HEAD, 1)[1].splitlines() if T_HEAD in text else []) if re.match(r"\| \d+ \|", l) for c in [split_row(l)] if len(c) == 7]
def test_rows(text):
    """(T-id, run, result, when, commit, evidence ids, what, type) for every row of every tracker table that has a Type column, hand-written ones too."""
    out, ls, head = [], text.splitlines(), []
    for i, l in enumerate(ls):
        if not l.lstrip().startswith("|"): continue
        c = split_row(l)
        if i + 1 < len(ls) and re.fullmatch(r"\s*\|[\s:|-]+", ls[i + 1]): head = [x.lower() for x in c]; continue
        col = lambda *w: next((k for k, h in enumerate(head) if h.startswith(w)), None); ty, what, res, when = col("type"), col("what"), col("result", "verdict", "status"), col("when")
        if ty is None or len(c) <= ty or re.fullmatch(r"[\s:|-]+", l): continue
        at = lambda k: "" if k is None else c[k - len(head)] if what is not None and k > what and len(c) >= len(head) else c[k] if k < len(c) else ""   # counted from the end, so a stray | in the text does no harm
        row = " | ".join(c); tids = re.findall(r"\bT-?\d+\b", c[-1]) or re.findall(r"\bT-?\d+\b", row)[:1]; run = re.search(r"\bRUN-\d+\b", c[-1]) or re.search(r"\bRUN-\d+\b", row); sha = re.search(r"\bcommit `?(\w+(?:\+uncommitted)?)", row) or re.search(r"\b(?=[0-9a-f]*\d)([0-9a-f]{7,40})\b", c[-1])
        for t in (tids if c[ty].upper().startswith("TEST") else []) or [""]: out.append((t, run.group(0) if run else "", at(res), at(when), sha.group(1) if sha else "", ", ".join(dict.fromkeys(re.findall(r"\b[EL]-?\d+\b", c[-1]))), at(what), c[ty].upper()))
    return out
def last_results(text): return {tnum(x[0]): x for x in test_rows(text) if x[0] and x[2] and x[2] != "-"}
def highest(d, kind):
    """The highest RUN, T, E or L number used in any table of TRACKER.md and TEST_PLAN.md, or in EVIDENCE.md: an id never gets a second meaning."""
    out = [0]
    for f in ("TRACKER.md", "TEST_PLAN.md", "EVIDENCE.md"):
        p = os.path.join(d, f); t = open(p).read() if os.path.exists(p) else ""
        t = re.sub(r"```.*?```", "", t, flags=re.S) if f == "EVIDENCE.md" else "\n".join(l for l in t.splitlines() if l.lstrip().startswith("|"))
        out += [int(x) for x in re.findall(rf"\b{kind}-?(\d{{1,4}})\b", re.sub(r"`[^`\n]*`", "", t))]
    return max(out)
def tracker_compare(d, text):
    """-> (recorded pieces, text added since, problem). agent-control/trackers/ keeps every appended piece with a running hash."""
    f = tracker_state(d); parts = [json.loads(l) for l in open(f)] if os.path.exists(f) else []; h = ""; at = 0
    for x in parts:
        h = hashlib.sha256((h + x["text"]).encode()).hexdigest()
        if h != x["hash"]: return parts, "", f"{os.path.relpath(f, MAIN)} itself was changed"
        if text[at:at + len(x["text"])] != x["text"]: return parts, "", f"changed or removed, first at: {x['text'].strip().splitlines()[-1][:110]}"
        at += len(x["text"])
    return parts, text[at:], ""
def track(d, typ, by, what, result, links="", once=()):
    """Add one row at the end of TRACKER.md, under a lock. once = texts; skip if a row already has all of them. Returns the row number (0 = skipped)."""
    p = os.path.join(d, "TRACKER.md"); f = tracker_state(d); os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        text = open(p).read() if os.path.exists(p) else ""; lost = not text.strip() and os.path.exists(f)
        if lost: text = "".join(json.loads(l)["text"] for l in open(f)); open(p, "w").write(text); print("TRACKER.md was missing or empty; its rows were put back from agent-control/trackers/")
        parts, tail, bad = tracker_compare(d, text); rows = tracker_rows(text)
        if once and any(all(o in " | ".join(r) for o in once) for r in rows): return 0
        new = "" if not text or text.endswith("\n") else "\n"
        if T_HEAD not in text: new += tracker_head(os.path.basename(d).split("--")[0]) if not text.strip() else f"\n## Append-only history from {iso(now())}\n\nThe rows above are from the old format, kept word for word.\n\n{T_HEAD}\n|---|---|---|---|---|---|---|\n"
        n = max([int(x) for x in re.findall(r"^\s*\|\s*(\d{1,6})\s*\|", text, re.M)] or [0]) + 1
        new += f"| {n} | {iso(now())} | {typ} | {tcell(by)} | {tcell(what)} | {tcell(result)} | {tcell(links) or '-'} |\n"
        with open(p, "a") as t: t.write(new)
        h = parts[-1]["hash"] if parts else ""; text = tail + new   # tail = rows somebody added by hand: they count from now on
        with open(f, "a") as t: t.write(json.dumps({"hash": hashlib.sha256((h + text).encode()).hexdigest(), "text": text}, ensure_ascii=False) + "\n")
        if bad: print(f"warning: earlier rows of TRACKER.md were {bad}. Put them back from {os.path.relpath(f, MAIN)}; wt.py check fails until then", file=sys.stderr)
        return n

def plan_seed(ini):
    return (f"# Test plan: {ini}\n\nThe test items and, for each, only its last result. Every earlier run is in [TRACKER.md](TRACKER.md). The reported bug is T1; then 3-5 variations, each run before AND after the fix on the real API (`wt.py api`) and as a test. "
            f"Plan an item by adding a row with the next T-id and `{NOT_RUN}`; the last four columns are written by wt.py.\n\n{P_HEAD}\n|---|---|---|---|---|---|---|---|\n")
def tnum(t): return int(re.sub(r"\D", "", t) or 0)
def plan_read(d):
    """-> (lines, header index or None, {line index: 8 cells})"""
    p = os.path.join(d, "TEST_PLAN.md"); ls = open(p).read().splitlines() if os.path.exists(p) else []; h = next((i for i, l in enumerate(ls) if l.strip() == P_HEAD), None); rows = {}
    for i in range(h + 2 if h is not None else len(ls), len(ls)):
        if not ls[i].startswith("|"): break
        c = split_row(ls[i])
        if re.fullmatch(r"T-?\d+", c[0] if c else ""): rows[i] = (c + [""] * 8)[:8]
    return ls, h, rows
def plan_write(d, ls): open(os.path.join(d, "TEST_PLAN.md"), "w").write("\n".join(ls) + "\n")
def plan_id(d, test):
    """The id as TEST_PLAN.md writes it, or stop: a run can only be linked to an item that exists. Call it with the Ev lock held."""
    convert_plan(d)
    hit = next((c[0] for c in plan_read(d)[2].values() if re.fullmatch(r"T-?\d+", test) and tnum(c[0]) == tnum(test)), None)
    return hit or sys.exit(f"{test} is not in TEST_PLAN.md. Add its row first, or leave --test out to get the next id")
def find_item(d, test):
    if not test: return None
    with Ev(d): return plan_id(d, test)
def plan_item(d, test, case, what="", name=""):
    """Find the item (by id, else by case name) or add it with the next id. Call it with the Ev lock held."""
    convert_plan(d); ls, h, rows = plan_read(d); case = tcell(case); i = next((i for i, c in rows.items() if (c[0] == test if test else c[1].casefold() == case.casefold())), None)
    if i is None:
        last = max([tnum(c[0]) for c in rows.values()] + [highest(d, "T")]) + 1
        c = [f"T-{last:03d}" if any("-" in x[0] for x in rows.values()) else f"T{last}", case, "", "", NOT_RUN, "", "", ""]; i = max(rows, default=h + 1) + 1; ls.insert(i, "")
    else: c = rows[i]
    for k, v in ((2, what), (3, name)):
        if v and c[k] in ("", "-"): c[k] = tcell(v)
    ls[i] = "| " + " | ".join(c) + " |"; plan_write(d, ls); return c[0]
def convert_plan(d):
    """Any older or hand-written table -> the new table with the same ids; the old text stays below, word for word. True if there was one."""
    ls, h, _ = plan_read(d)
    if h is not None: return False
    old = "\n".join(ls).strip(); items, head = {}, []
    for i, l in enumerate(ls):
        c = split_row(l) if l.lstrip().startswith("|") else []
        if c and i + 1 < len(ls) and re.fullmatch(r"\s*\|[\s:|-]+", ls[i + 1]): head = [x.lower() for x in c]
        elif c and re.fullmatch(r"T-?0*[1-9]\d*", c[0]):
            get = lambda *w: next((c[k] for k, x in enumerate(head) if k and k < len(c) and x.startswith(w)), "")
            items.setdefault(tnum(c[0]), [c[0], get("case", "what", "test item", "item") or (c[1] if len(c) > 1 else ""), get("input", "request"), get("test name"), NOT_RUN + " in this format", "", "", ""])
    with open(os.path.join(d, "TEST_PLAN.md"), "w") as f: f.write(plan_seed(os.path.basename(d).split("--")[0]) + "".join("| " + " | ".join(c) + " |\n" for c in items.values()) + (f"\n{KEPT}\n\n{old}\n" if old else ""))
    import_results(d); return bool(old)
def plan_matches(c, seen):
    run = re.search(r"\bRUN-\d+\b", c[4]); return (run.group(0) if run else "") == seen[1] and c[4].startswith(seen[2] + " (")
def import_results(d):
    """Items and last results that only TRACKER.md has (hand-written rows) -> TEST_PLAN.md, marked as such. Only what the row says is copied."""
    p = os.path.join(d, "TRACKER.md"); text = open(p).read() if os.path.exists(p) else ""; ls, h, rows = plan_read(d); n = 0; first = {}
    if h is None: return 0
    for x in test_rows(text):
        if x[0]: first.setdefault(tnum(x[0]), x)
    seen = last_results(text); have = {tnum(c[0]): i for i, c in rows.items()}; end = max(rows, default=h + 1) + 1
    for t in sorted(first):
        x = seen.get(t)
        if t in have: i = have[t]; c = rows[i]
        else: c = [first[t][0], re.split(r", (?:before|after) the fix:", first[t][6])[0] or "no name in the notes", "", "", NOT_RUN, "", "", ""]; i = None
        if x and not plan_matches(c, x): c[4:] = [f"{x[2]} (from earlier notes{', ' + x[1] if x[1] else ''})", x[3], x[4], x[5]]
        elif i is not None: continue
        line = "| " + " | ".join(c) + " |"; n += 1
        if i is None: ls.insert(end, line); end += 1
        else: ls[i] = line
    if n: ls[h + 2:end] = sorted(ls[h + 2:end], key=lambda l: tnum((split_row(l) or [''])[0])); plan_write(d, ls)
    return n
def test_result(ev, tid, case, phase, verdict, detail, by, sha, ids, run=None):
    """One executed test item: a new TRACKER row, and the last result in TEST_PLAN.md. Returns the run id."""
    d, ran = ev.d, ev.s.setdefault("ran", {})
    if not run or tid in ran.get(run, []): run = f"RUN-{max([int(x[4:]) for x in ran] + [highest(d, 'RUN')]) + 1}"
    ran.setdefault(run, []).append(tid); short = verdict.split(" (")[0]
    track(d, "TEST", by, f"{case}, {phase}: {detail}", short, ", ".join([run, tid] + ids + [f"commit {sha}"]))
    ls, _, rows = plan_read(d); i, c = next((i, c) for i, c in rows.items() if c[0] == tid)
    c[4:] = [tcell(f"{short} ({phase}, {run})"), iso(now()), tcell(sha), ", ".join(ids)]; ls[i] = "| " + " | ".join(c) + " |"; plan_write(d, ls); return run
PHASE = {"before": "before the fix", "after": "after the fix", "fail": "before the fix", "pass": "after the fix"}
def tracker_problems(d, judged):
    p = os.path.join(d, "TRACKER.md"); text = open(p).read() if os.path.exists(p) else ""; out = []
    if T_HEAD not in text: return ["TRACKER.md is in the old format: wt.py migrate"]
    parts, _, bad = tracker_compare(d, text if text.endswith("\n") else text + "\n")
    if not parts: out.append("TRACKER.md has no recorded hash in agent-control/trackers/: wt.py migrate")
    elif bad: out.append(f"TRACKER.md rows were {bad}; the original is in {os.path.relpath(tracker_state(d), MAIN)}")
    _, h, plan = plan_read(d)
    if h is None: return out + ["TEST_PLAN.md is in the old format: wt.py migrate"]
    last = last_results(text)
    for c in plan.values():
        seen = last.pop(tnum(c[0]), None); shown = f"{seen[1] or 'no RUN id'} ({seen[2]})" if seen else ""
        if c[4].startswith(NOT_RUN) or not c[4]:
            if seen: out.append(f"TEST_PLAN.md says {c[0]} was not run, but TRACKER.md has {shown}")
        elif not seen: out.append(f"TEST_PLAN.md shows a result for {c[0]} ({c[4]}) that has no TRACKER.md row")
        elif not plan_matches(c, seen): out.append(f"TEST_PLAN.md shows {c[4]} for {c[0]}, but its last TRACKER.md row is {shown}")
    if last: out.append(f"tested items missing from TEST_PLAN.md: {', '.join(x[0] for x in last.values())} (rows added by hand? wt.py migrate copies them over)")
    if judged and text.split(T_HEAD, 1)[0].count("\n| ") == 0:
        for t, w in (("ISSUE", "a summary of the issue"), ("IMPL", "what was changed")):
            if not any(x[7].startswith(t) for x in test_rows(text)): out.append(f"no {t} row: add {w} with wt.py track")
    return out
def track_cmd(key, typ, result, text, links, test, commit, corrects, by):
    """A row written by a person or agent: plain words first, ids only as links, and nothing that cannot be looked up."""
    d = task_dir(key); typ = (typ or "").upper(); links = links or ""; ids = re.findall(r"\b[EL]\d+\b", links)
    if typ not in TYPES: sys.exit(f"--type must be one of {', '.join(TYPES)}")
    if not (result or "").strip(): sys.exit("--result is missing: a few words, e.g. \"done\", \"waiting for Doug\", \"option B\"")
    if len(re.findall(r"[^\W\d_]{2,}", re.sub(r"\b(?:RUN|[TELDR])-?\d[\d-]*\b", "", text))) < 4: sys.exit("say what happened in plain words (at least 4); ids alone mean nothing to a reader")
    if typ == "DECISION" and not re.search(r"\bD-?\d+\b", links): sys.exit("name the decision: --links D-1 (its options and reason are in DECISIONS.md)")
    if typ == "TEST" and not (test and ids): sys.exit("a TEST row needs --test T2 and --links E3 or L4 (the recorded run). wt.py api, evidence --expect and suite write theirs themselves")
    if corrects:
        p = os.path.join(d, "TRACKER.md")
        if not os.path.exists(p) or not re.search(rf"^\s*\|\s*{re.escape(corrects.lstrip('#'))}\s*\|", open(p).read(), re.M): sys.exit(f"there is no row {corrects} to correct")
        text = f"Corrects row {corrects.lstrip('#')}: {text}"
    if typ in ("IMPL", "FIX") or commit:
        with Registry() as reg: r = reg.get(key)
        path = r["path"] if r and os.path.isdir(r["path"]) else MAIN; g = sh(f"git show --name-only --format=%h {shlex.quote(commit or 'HEAD')}", cwd=path, check=False).stdout.split()
        if commit and not g: sys.exit(f"{commit} is not a commit in {path}")
        if commit or r and sh("git rev-parse HEAD", cwd=path, check=False).stdout.strip() != merge_base(path): text = text.rstrip(". ") + f". Files: {', '.join(g[1:9])}" + (f" and {len(g) - 9} more" if len(g) > 9 else ""); links = ", ".join(filter(None, [links, f"commit {g[0]}"]))
        else: links = ", ".join(filter(None, [links, "not committed yet"]))
    if typ == "TEST":
        with Ev(d) as ev:
            known = set(ev.s["logs"]) | {x["id"] for x in ev.s["cases"] + ev.s["findings"] if x.get("id")}
            if set(ids) - known: sys.exit(f"{', '.join(sorted(set(ids) - known))}: no such recorded run")
            convert_plan(d); test = plan_id(d, test); run = test_result(ev, test, next(c[1] for c in plan_read(d)[2].values() if c[0] == test), "recorded by hand", result, text, by, head_of("."), ids); ev.save()
        print(f"{run} {test}: {result}")
    else: print(f"row {track(d, typ, by, text, result, links)} added to {os.path.join(d, 'TRACKER.md')}")
    touch(key)

# what a command's result means
_WARN = re.compile(r"=+ warnings summary.*?(?=\n=+ |\n(?:FAILED|ERROR) |\n\d+ (?:passed|failed)|\Z)", re.S)
def denoise(out):
    out = re.sub(r"\x1b\[[0-9;]*m", "", out); out = _WARN.sub("", out)
    return "\n".join(l for l in out.splitlines() if l.strip() and not re.search(r"DeprecationWarning|PytestUnraisable|-- Docs: https://docs.pytest|^\s*warnings\.warn|^[.FEsx]+\s+\[\s*\d+%\]$", l))
def relevant(out, n=14):
    """The lines that decide the result: assertion lines, failed tests and the summary; otherwise the last lines."""
    ls = denoise(out).splitlines(); keep = [l for l in ls if re.match(r"(>|E)\s", l) or re.match(r"(FAILED|ERROR)\b", l) or re.search(r"\b\d+ (passed|failed|errors?)\b|^\S+\.py:\d+: \w+", l)]
    ls = keep or ls; return "\n".join(l[:300] for l in (ls if len(ls) <= n else ls[:n - 4] + ["…"] + ls[-3:]))
SETUP_ERR = r"(?:ImportError|ModuleNotFoundError|SyntaxError|IndentationError|NameError|fixture '[^']+' not found)"
def classify(cmd, rc, out):
    """-> (pass|assert|blocked, why). Only a failed assertion, or a crash inside the app, counts as the test failing for a real reason."""
    if rc in (126, 127) or rc < 0: return "blocked", "the command could not run"
    py = "pytest" in cmd or "short test summary" in out or re.search(r"\b\d+ (?:passed|failed|deselected)\b.* in [\d.]+s", out)
    if py:
        n = lambda w: int((re.findall(rf"\b(\d+) {w}", out) or ["0"])[-1])
        if rc == 0: return ("pass", "") if n("passed") or re.search(r"^[.sxX]*\.[.sxX]*(?:\s+\[|$)", out, re.M) else ("blocked", "no test ran to a result (skipped, deselected or none found)")
        why = {2: "pytest stopped before the tests (collection error or interrupted)", 3: "pytest internal error", 4: "wrong pytest arguments or path", 5: "no test matched"}.get(rc)
        if why: return "blocked", why
        if re.search(r"^E\s+(?:assert\b|AssertionError|Failed:|Failed\b)|^\S+\.py:\d+: (?:AssertionError|Failed)\b|^FAILED .* - (?:assert\b|AssertionError|Failed:)", out, re.M): return "assert", ""
        if not n("failed") and not re.search(r"^FAILED ", out, re.M): return "blocked", "the test errored during setup, before it checked anything"
        if re.search(r"^(?:E\s+|FAILED .* - )" + SETUP_ERR, out, re.M): return "blocked", "import, name or syntax error, not a failed check"
        crash = [f for f, e in re.findall(r"^(\S+\.py):\d+: (\w+)", out, re.M) if not is_test(f)]
        return ("assert", f"the app crashed in {crash[-1]}") if crash else ("blocked", "the test failed, but not on an assertion")
    if rc == 0: return "pass", ""
    if re.search(SETUP_ERR + r"|command not found|No such file|[Uu]sage:|Cannot find module", out): return "blocked", "setup or command error"
    if re.search(r"AssertionError|FAILED \(|Tests?:?\s+.*\bfail|\d+ fail(?:ed|ing)", out): return "assert", ""
    return "blocked", "it failed, but not as a test; for a job or CLI use wt.py api … -- <command>"

def evidence(key, claim, cmd, note, role, source, observation, confidence, implication, expect, test=None):
    d = task_dir(key); test = find_item(d, test); sha = head_of("."); br = sh("git rev-parse --abbrev-ref HEAD", check=False).stdout.strip() or "n/a"; raw = None; setup = False; out = ""
    if note is not None: verdict, excerpt, cmd_txt = "NOTE (read, not run)", redact(note), ""
    else:
        r = subprocess.run(cmd, shell=True, text=True, capture_output=True); out = redact(r.stdout + r.stderr); cmd_txt = f"`{redact(cmd)}`"; setup = bool(SETUP_CMD.search(cmd)) and "pytest" not in cmd
        kind, why = classify(cmd, r.returncode, out); raw = (claim, f"$ {redact(cmd)}\n# {br}@{sha} exit={r.returncode}\n{out}"); excerpt = relevant(out)
        if not expect: verdict = f"{'OK' if r.returncode == 0 else 'DID NOT SUCCEED'} (setup or exploration: no --expect given, so this proves nothing about the bug)"
        elif kind == "blocked" or setup: verdict = f"BLOCKED ({why or 'a setup, lint or git command cannot show the bug'}); nothing is proved"
        elif expect == "fail": verdict = f"BUG REPRODUCED (the test fails, as it should on the old code{'; ' + why if why else ''})" if kind == "assert" else "NOT REPRODUCED (the test passes on this code)"
        else: verdict = None
    with Ev(d) as ev:
        if verdict is None:
            before = ev.s.setdefault("reproduced", {}).get(cmd)
            verdict = (f"FIXED (failed before in {before}, passes now)" if before else "PASSED (as expected; no earlier failing run of this command)") if kind == "pass" else \
                      (f"STILL BROKEN (failed in {before} and still fails)" if before else "FAILED UNEXPECTEDLY (is it a REGRESSION? `wt.py suite` runs the same tests on the base branch)")
        lid = ev.log(redact(claim), verdict, [("When", f"{iso(now())} · {role} · {br}@{sha}"), ("Command", cmd_txt), ("Source", source), ("Observation", redact(observation or "")), ("Confidence", confidence), ("Implication", implication)], excerpt, raw, setup)
        if verdict.startswith("BUG REPRODUCED"): ev.s.setdefault("reproduced", {})[cmd] = lid
        if expect and note is None:
            m = re.search(r"::(\w+)|-k[ =]['\"]?(\w+)", cmd); items = ev.s.setdefault("commands", {}); tid = items[cmd] = plan_item(d, test or items.get(cmd), claim, code_span(redact(cmd)), f"`{m.group(1) or m.group(2)}`" if m else "")
            name = next(c[1] for c in plan_read(d)[2].values() if c[0] == tid); last = re.sub(r"^=+ | =+$", "", (excerpt.splitlines() or [""])[-1])[:160]
            run = test_result(ev, tid, name, PHASE[expect], verdict, (f"could not run: {verdict[9:].split('); nothing')[0]}" if verdict.startswith("BLOCKED") else ("the test passes" if kind == "pass" else "the test fails") + (f", {last}" if last else "")), role, sha, [lid]); print(f"{run} {tid}")
        ev.save()
    touch(key); print(f"{lid} {verdict}")
    if excerpt and note is None: print(excerpt)

# which code is being served
def is_test(f): return bool(re.search(r"(^|/)(tests?|__tests__|spec|e2e)/|(^|/)(test_[^/]*|conftest)\.py$|_test\.\w+$|\.(test|spec)\.\w+$", f))
def merge_base(path):
    b = sh(f'git merge-base HEAD "{base_ref()}"', cwd=path, check=False).stdout.strip()
    return b or sys.exit(f"no common commit between {path} and {base_ref()}")
def changed_code(path):
    """Files that differ from the base commit (committed or not), without tests, docs and the kit."""
    z = lambda c: [x for x in sh(c, cwd=path).stdout.split("\0") if x]
    files = z(f"git diff --name-only -z {merge_base(path)}") + z("git ls-files -z -o --exclude-standard")
    return sorted({f for f in files if not is_doc(f) and not is_test(f) and not f.startswith(("agents/", ".github/", ".claude/", ".vscode/"))})
def fingerprint(path):
    h = hashlib.sha1(); files = changed_code(path)
    for f in files:
        p = os.path.join(path, f); h.update(f.encode() + b"\0"); h.update(open(p, "rb").read() if os.path.isfile(p) else b"(deleted)")
    return h.hexdigest()[:12] if files else ""
def head_of(path):
    s = sh("git rev-parse --short HEAD", cwd=path, check=False).stdout.strip() or "n/a"
    return s + ("+uncommitted" if sh("git status --porcelain -uno", cwd=path, check=False).stdout.strip() else "")

def base_worktree(key):
    """A temporary detached worktree on the commit this branch started from: own lease, port and database. Removed by wt-down."""
    with Registry() as reg:
        r = reg.get(key); ini = r["initiative"] + "-base"; b = reg.get(ini); want = merge_base(r["path"])
        if b and sh("git rev-parse HEAD", cwd=b["path"], check=False).stdout.strip() == want: return b
        if b: stop(b); reg.save()
        else:
            b = dict(r, initiative=ini, wt_slug=r["wt_slug"] + "-base", sid=f"{r['sid']}-base", branch="(detached, base code)", path=os.path.join(WT_ROOT, r["wt_slug"] + "-base"), base_of=r["initiative"],
                     port=next_port(reg), pid=None, pr="", next="temporary: the old code, for before results", status="leased", started=iso(now()), updated=iso(now()))
            for k in ("database", "served", "services", "pstart"): b.pop(k, None)
            b["db"] = os.path.join(b["path"], ".wt", "dev.db")
            if SERVICES: lease_services(reg, b)
            g = sh(f'git worktree add -q --detach "{b["path"]}" {want}', cwd=MAIN, check=False)
            if g.returncode: sys.exit(f"git worktree add for the base code failed:\n{g.stderr.strip()}")
            reg.rows.append(b)
        reg.save()
    g = sh(f"git checkout -q --detach {want}", cwd=b["path"], check=False)
    if g.returncode: sys.exit(f"{b['path']}: cannot move to the new base commit:\n{g.stderr.strip()}")
    os.makedirs(os.path.join(b["path"], ".wt"), exist_ok=True)
    if os.path.exists(os.path.join(MAIN, ".env")): sh(f'cp "{MAIN}/.env" "{b["path"]}/.env"')
    print(f"base code {want[:7]} in {b['path']}; installing ..."); x = sh(INSTALL_CMD, cwd=b["path"], check=False)
    for n in [n for n in (needs(pick(None)) if SERVICES else []) if n != "database" and svc(n, "INSTALL")]:
        if not x.returncode: x = sh(f"cd {shlex.quote(svc(n, 'DIR', '.'))} && {svc(n, 'INSTALL')}", cwd=b["path"], check=False)
    if x.returncode: sys.exit(f"BLOCKED: install failed for the base code: {redact((x.stdout + x.stderr)[-1500:])}\nwt.py down {ini} --force, fix the cause, then run fresh again")
    return b

def fresh(key, phase):
    """Restart a server on a newly created and seeded database: the base code for `before`, the fixed code for `after`."""
    with Registry() as reg: r = reg.get(key)
    if not r or r.get("base_of"): sys.exit(f"no active lease for {key} (use the issue's own key)")
    key = r["initiative"]; diff = changed_code(r["path"])
    if phase == "after" and not diff: sys.exit(f"{key}: no server code differs from the base commit yet, so there is no `after`")
    if "{db}" not in DB_URL and not ("{dbname}" in DB_URL and DB_CREATE and DB_DROP):
        sys.exit("cannot promise a fresh database: WT_DATABASE_URL needs {db}, or {dbname} with WT_DB_CREATE_CMD and WT_DB_DROP_CMD (PROJECT_SETUP section 6)")
    t = base_worktree(key) if phase == "before" and diff else r; tk = t["initiative"]
    with Registry() as reg:
        for x in (reg.get(tk), reg.get(key + "-base")):
            if x: stop(x); x["status"] = "leased"; x.pop("served", None)
        t = reg.get(tk)
        if (t.get("database") or {}).get("created"):
            drop_db(reg, t)
            if t["database"].get("created"): reg.save(); sys.exit(f"{tk}: the old database could not be dropped; no fresh start")
        t.pop("database", None); reg.save()
    for f in [t["db"] + s for s in ("", "-wal", "-shm", "-journal")]:
        if os.path.isfile(f): os.remove(f)
    seeds = [c for c in ("WT_MIGRATE_CMD", "WT_SEED_CMD") if cfg(c, "")]
    if not SERVICES or "database" not in needs(pick(None)): prepare_db(tk)
    if not SERVICES and seeds and "{db}" in DB_URL and not os.path.exists(t["db"]):
        sys.exit(f"BLOCKED: migrate/seed ran, but {t['db']} does not exist: the app ignores DATABASE_URL. Set WT_ENV=<its variable>={{dburl}} in PROJECT_SETUP section 6")
    if SERVICES: start_services(tk, pick(None))
    else: start(tk); wait_up(tk)
    with Registry() as reg: reg.get(tk)["served"] = {"phase": phase, "code": fingerprint(t["path"]), "sha": head_of(t["path"]), "at": iso(now()), "calls": 0, "seeded": bool(seeds)}; reg.save()
    print(f"{phase}: {tk} serves {'the fix' if phase == 'after' else 'the base code'} ({head_of(t['path'])}) on a fresh database" + ("" if seeds else " (EMPTY: set WT_SEED_CMD, or create the data with --step calls)"))
def wait_up(key):
    with Registry() as reg: r = reg.get(key)
    t0 = time.time()
    while not listening(r["port"]):
        try: os.waitpid(r["pid"], os.WNOHANG)
        except OSError: pass
        if not ours(r) or time.time() - t0 > 60:
            last = redact("\n".join(open(os.path.join(r["path"], ".wt", "server.log"), errors="replace").read().strip().splitlines()[-8:])); sys.exit(f"BLOCKED: {key}: the server did not come up\n{last}")
        time.sleep(0.2)

# one request (or command) as a before/after case
def dig(j, path):
    for k in re.findall(r"[^.\[\]]+", path):
        if k == "length" and isinstance(j, (list, dict, str)) and not (isinstance(j, dict) and k in j): j = len(j)
        elif isinstance(j, list) and re.fullmatch(r"-?\d+", k) and -len(j) <= int(k) < len(j): j = j[int(k)]
        elif isinstance(j, dict) and k in j: j = j[k]
        else: raise KeyError(k)
    return j
def same(v, want):
    if isinstance(v, (Decimal, int)) and not isinstance(v, bool):
        try: return Decimal(v) == Decimal(want)
        except ArithmeticError: return False
    return v == want if isinstance(v, str) and v == want else json.dumps(v, default=str, ensure_ascii=False).strip('"') == want.strip('"')
def judge(expects, status, body):
    """-> (all correct?, what we got, in short)"""
    try: j = json.loads(body, parse_float=Decimal)
    except ValueError: j = None
    good, got = True, []
    for e in expects:
        m = re.fullmatch(r"([\w.\[\]-]+)=(.*)", e, re.S)
        if m and m.group(1) in ("status", "exit"): good &= str(status) == m.group(2); continue
        if m and j is not None:
            try: v = dig(j, m.group(1)); good &= same(v, m.group(2)); got.append(f"{m.group(1)} = {json.dumps(v, default=str, ensure_ascii=False)[:120]}" if not isinstance(v, Decimal) else f"{m.group(1)} = {v}")
            except KeyError: good = False; got.append(f"{m.group(1)} is missing")
            continue
        neg = e.startswith("not:"); t = e[4:] if neg else e; hit = t in body; good &= hit != neg; got.append(f"{'contains' if hit else 'does not contain'} \"{t[:80]}\"")
    if not got: b = re.sub(r"\s+", " ", body); got.append(b if len(b) <= 70 else b[:70] + "…")
    return good, "; ".join(got)
def call(method, url, headers, data):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a): return None
    rq = urllib.request.Request(url, method=method, headers=headers, data=data.encode() if data is not None else None)
    try: x = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect).open(rq, timeout=30)
    except urllib.error.HTTPError as e: x = e
    return x.code if isinstance(x, urllib.error.HTTPError) else x.status, x.read().decode("utf-8", "replace")

def api(key, phase, case, expects, why, step_only, service, role, method, path, headers, data, command, no_api, test=None):
    with Registry() as reg:
        reconcile_ports(reg); reg.save(); own = reg.get(key)
        if not own or own.get("base_of"): sys.exit(f"no active lease for {key}")
        base = reg.get(own["initiative"] + "-base")
    d = os.path.join(PROJECTS_DIR, own["project"]); key = own["initiative"]; diff = changed_code(own["path"]); hint = f"run: wt.py fresh {key} --phase {phase}"; test = find_item(d, test)
    r = base if phase == "before" and base and (base.get("served") or {}).get("phase") == "before" else own; s = r.get("served")
    if phase == "before" and r is own and diff: sys.exit(f"refused: the worktree's server code already differs from the base commit ({', '.join(diff[:4])}), so this would not be a `before`. {hint} (it starts the old code in a temporary worktree)")
    if not s or s["phase"] != phase: sys.exit(f"refused: no fresh `{phase}` server. {hint}")
    if fingerprint(r["path"]) != s["code"]: sys.exit(f"refused: the code changed after the `{phase}` server started, so it may serve old code. {hint}")
    if not running(r): sys.exit(f"refused: the `{phase}` server is not running. {hint}")
    sent = {}
    if command is None:
        n = service or next((n for n, v in r.get("services", {}).items() if v.get("port")), None); v = r["services"].get(n) or {} if r.get("services") else r
        if not v.get("port") or not ours(v): sys.exit(f"refused: service {n} has no live port. {hint}")
        for h in headers: k, _, x = h.partition(":"); sent[k.strip()] = x.strip()
        if data and data.startswith("@"): data = open(data[1:]).read()
        if data is not None and not any(k.lower() == "content-type" for k in sent): sent["Content-Type"] = "application/json"
        shown = [f"{k}: {'[REDACTED]' if _SECRET_HEADER.search(k) else redact(x)}" for k, x in sent.items()]
        req = f"{method} {redact(path)}"; full = req + "".join("\n" + h for h in shown) + (f"\n\n{redact(data)}" if data is not None else "")
        try: status, body = call(method, f"http://127.0.0.1:{v['port']}{path}", sent, data); blocked = ""
        except Exception as e: status, body, blocked = 0, str(e), f"no HTTP response: {e}"
        if not blocked and status in (400, 401, 403, 404, 405, 415, 422) and not any(e.startswith("status=") for e in expects): blocked = f"HTTP {status}: the request was refused, so the case did not run. If the refusal is the result you are testing, add --expect status=<code>"
        if not blocked and status >= 500 and not s.get("seeded"): blocked = f"HTTP {status} on a database that was never migrated or seeded: set WT_MIGRATE_CMD / WT_SEED_CMD in PROJECT_SETUP section 6, then run fresh again"
    else:
        req = full = redact(command); x = subprocess.run(activate(r) + command, shell=True, cwd=r["path"], env=svc_env(r), text=True, capture_output=True, stdin=subprocess.DEVNULL); status, body = x.returncode, x.stdout + x.stderr
        blocked = "the command could not run" if status in (2, 126, 127) or re.search(SETUP_ERR, body) else ""
    with Ev(d) as ev:
        c = next((c for c in ev.s["cases"] if c["name"] == case), None)
        steps = list((c or {}).get("pending", {}).get(phase, []))
        if test and (c or {}).get("t", test) != test: sys.exit(f"refused: the case \"{case}\" is already {c['t']}; use another --case or leave --test out")
        if not step_only:
            expects = expects or (c or {}).get("expect") or []
            if not expects: sys.exit("say what the correct answer is: --expect \"json.path=value\", \"status=422\", \"some text\" or \"not:some text\" (or --step for a set-up call)")
            other = (c or {}).get("after" if phase == "before" else "before") or {}
            if other.get("got") and expects != c["expect"]: sys.exit(f"refused: the expected answer differs from the other phase ({' and '.join(c['expect'])}). One case has one correct answer; use a new --case")
            if other.get("got") and re.sub(r"\d+", "N", other["req"]) != re.sub(r"\d+", "N", req): sys.exit(f"refused: the other phase sent `{other['req']}`. Before and after must be the same request; use a new --case")
        good, got = judge(expects, status, body) if not step_only else (True, "")
        shown_status = f"HTTP {status}" if command is None else "finished normally" if status == 0 else f"failed (code {status})"
        verdict = f"BLOCKED ({blocked}); nothing is proved" if blocked else "STEP (sets up the case, not judged)" if step_only else phase_verdict(phase, good, p=(c or {}).get("before"))
        lid = ev.log(f"{phase}: {case}", verdict, [("When", f"{iso(now())} · {role} · {s['sha']}, {'base code' if phase == 'before' else 'fix'} · call {s['calls'] + 1} since the fresh database"), ("Request", f"`{req}`"), ("Result", shown_status + (f", {redact(got)}" if got else "")), ("Expected", " and ".join(expects))],
                     redact(body)[:1500], (f"{phase}-{case}", f"{full}\n\n--- {shown_status}, {s['sha']}, {phase} ---\n{redact(body)[:200000]}"))
        if not blocked:
            if not c: c = {"name": case, "expect": [], "kind": "command" if command else "api"}; ev.s["cases"].append(c)
            if why: c["why"] = why
            if no_api: ev.s["no_api"] = no_api
            entry = {"log": lid, "req": req, "full": full, "status": shown_status, "write": command is None and method in ("POST", "PUT", "PATCH", "DELETE") and status < 400}
            if step_only: c.setdefault("pending", {})[phase] = steps + [entry]
            else:
                c.setdefault("id", None); c["id"] = c["id"] or ev.new_id(); c["expect"] = expects; c.get("pending", {}).pop(phase, None)
                c[phase] = dict(entry, steps=steps, got=redact(got), good=good, sha=s["sha"], code=s["code"], body=redact(body)[:3000])
                verdict = f"{case_verdict(c)} [{c['id']}]"
        run = s.get("run")
        if not step_only:
            tid = plan_item(d, test or (c or {}).get("t"), case, f"{code_span(req + (' ' + redact(data)[:160] if data else ''))}; right answer: {' and '.join(expects)}"); result = verdict if blocked else phase_verdict(phase, good, (c.get("before") if phase == "after" else None))
            if not blocked: c["t"] = tid
            run = test_result(ev, tid, case, PHASE[phase], result, f"could not run, {blocked}" if blocked else f"{'the API' if command is None else 'the command'} answered {shown_status}, {redact(got)}; right is {' and '.join(expects)}", role, s["sha"], ([c["id"]] if not blocked else []) + [lid], run); verdict += f" ({run}, {tid})"
        ev.save()
    with Registry() as reg: x = reg.get(r["initiative"]); x["served"]["calls"] += 1; x["served"]["run"] = run; x["updated"] = iso(now()); reg.save()
    print(f"{lid} {phase} {req} -> {shown_status}\n{verdict}"); print(redact(body)[:1200])
    if command is None and not step_only and method in ("POST", "PUT", "PATCH", "DELETE") and not blocked and status < 400: print("note: this only shows what the write returned. Send it with --step, then read the record back with a GET in the same --case.")
    if blocked: sys.exit(2)
def phase_verdict(phase, good, p=None):
    if phase == "before": return "NOT REPRODUCED (already correct on the base code)" if good else "BUG REPRODUCED"
    if not (p or {}).get("got"): return ("CORRECT" if good else "WRONG") + " on the fix, but there is no `before` to compare with"
    return ("UNCHANGED (correct before and after)" if p["good"] else "FIXED") if good else ("REGRESSION" if p["good"] else "STILL BROKEN")
def case_verdict(c): return phase_verdict("after", c["after"]["good"], c.get("before")) if (c.get("after") or {}).get("got") else phase_verdict("before", c["before"]["good"])
def no_readback(c):
    """A case whose last write was never read back with a GET."""
    out = []
    for ph in ("before", "after"):
        p = c.get(ph) or {}; calls = p.get("steps", []) + ([p] if p.get("got") else []) + c.get("pending", {}).get(ph, [])
        if calls and any(x["write"] for x in calls) and not calls[-1]["req"].startswith("GET "): out.append(ph)
    return out

# EVIDENCE.md
def cell(t): return re.sub(r"\s+", " ", str(t)).replace("|", "\\|").strip()
def code_span(t): t = cell(t); return f"`` {t} ``" if "`" in t else f"`{t}`"
def links(logs): return ", ".join(f"[{x}]({LOGFILE})" for x in logs)
def render(st):
    done = [c for c in st["cases"] if c.get("id")]; by = lambda k: [f for f in st["findings"] if f["section"] == k]; out = {}; plain = lambda c: case_verdict(c).split(" (")[0]
    if done:
        c = done[0]; b, a = c.get("before") or {}, c.get("after") or {}; both = [x for x in done if (x.get("before") or {}).get("got") and (x.get("after") or {}).get("got")]; G = []
        if b.get("got"): G.append(f"- **Is the bug real?** {'Yes. BUG REPRODUCED' if not b['good'] else 'NOT REPRODUCED'} on the base code (`{b['sha']}`): {c['name']} gives {b['status']}, {b['got']}; correct is {' and '.join(c['expect'])} ({c['id']}).")
        else: G.append(f"- **Is the bug real?** Not shown yet: the reported case has no result on the old code ({c['id']}).")
        G.append(f"- **Where:** {by('cause')[0]['text'].splitlines()[0]} ({by('cause')[0]['id']})." if by("cause") else "- **Where:** the cause is not recorded yet.")
        bad = [x for x in both if not x["after"]["good"]]
        if not a.get("got"): G.append("- **Fixed?** Not yet: no result on the fixed code.")
        elif not b.get("got"): G.append("- **Fixed?** Cannot be said: there is no `before` result.")
        elif bad: G.append(f"- **Fixed?** No: {len(bad)} of {len(both)} cases are wrong after the change ({', '.join(x['id'] + ' ' + plain(x) for x in bad)}).")
        else: G.append(f"- **Fixed?** {'Yes: the reported case is now right' if not b['good'] else 'The reported case was already right'} (`{a['sha']}`), and all {len(both)} cases run before and after give the correct answer.")
        G.append(f"- **Still open:** {len(by('open'))} item(s), listed at the end." if by("open") else "- **Still open:** not recorded yet; list what was not verified.")
        out["glance"] = "\n".join(G)
        one = lambda p: "\n".join(x["full"] for x in p.get("steps", []) + [p]) if p.get("got") else ""
        B = [f"**{c['name']}** ({c['id']}): {'sent to the running server' if c['kind'] == 'api' else 'run through the real entry point. No API: ' + st.get('no_api', '')}.", "", "Request:", "```http" if c["kind"] == "api" else "```bash", one(b) or one(a), "```"]
        for title, p in (("Answer before the fix", b), ("Answer after the fix", a)):
            if p.get("got"): B += [f"{title} ({p['status']}, `{p['sha']}`, {links([p['log']])}):", "```json" if p["body"].lstrip()[:1] in ("{", "[") else "```", pretty(p["body"]), "```"]
        B += [f"It should be: **{' and '.join(c['expect'])}**" + (f", because {c['why']}" if c.get("why") else f". {UNAVAILABLE.format(reason='why this is the right answer is not recorded', action='repeat the call with --why')}")]
        out["bug"] = "\n".join(B)
        R = (["No API: " + st["no_api"], ""] if st.get("no_api") else []) + ["| Case | Request or input | Before | After | Expected | Verdict | Evidence |", "|---|---|---|---|---|---|---|"]
        for x in done:
            b, a = x.get("before") or {}, x.get("after") or {}; f = lambda p: cell(f"{p['status']}, {p['got']}") if p.get("got") else "not run"; p = b if b.get("got") else a
            rq = " then ".join(code_span(q["req"] + (" " + q["full"].split("\n\n", 1)[1][:160] if "\n\n" in q["full"] else "")) for q in p.get("steps", []) + [p])
            R.append(f"| {cell(x['name'])} | {rq} | {f(b)} | {f(a)} | {cell(' and '.join(x['expect']))} | **{plain(x)}** | {x['id']} ({links([q['log'] for q in (b, a) if q.get('got')])}) |")
        out["cases"] = "\n".join(R)
    for k in ("cause", "regressions", "open"):
        if by(k): out[k] = "\n\n".join(f"- **{f['id']}** {f['text']}" + (f" ({links(f['logs'])})" if f["logs"] else "") + (f"\n\n  `{f['code'][0]}`\n\n```{f['code'][2]}\n{f['code'][1]}\n```" if f.get("code") else "") for f in by(k))
    return out
def pretty(b, n=30):
    try: b = json.dumps(json.loads(b), indent=2, ensure_ascii=False) if len(b) > 100 else b
    except ValueError: pass
    ls = b.strip().replace("```", "'''").splitlines(); return "\n".join(ls[:n] + (["… (full answer in the log)"] if len(ls) > n else []))

def finding(key, section, text, logs, code, replace):
    """Put a conclusion into EVIDENCE.md. Refuses noise and anything a blocked or set-up run would have to prove."""
    d = task_dir(key); logs = words(logs or "")
    if section not in ("cause", "regressions", "open"): sys.exit("section must be cause, regressions or open (the other parts are filled by wt.py api)")
    m = NOISE.search(re.sub(r"`[^`]*`", "", text))
    if m and section != "open": sys.exit(f"refused: \"{m.group(0)}\" belongs in {LOGFILE}, not in EVIDENCE.md. Say what you found out.")
    if section != "open" and not logs: sys.exit("say what proves it: --log L3[,L4]")
    block = None
    if section == "cause":
        cm = re.fullmatch(r"(.+?):(\d+)-(\d+)", code or "")
        if not cm or not 1 <= int(cm.group(3)) - int(cm.group(2)) + 1 <= 12: sys.exit("show the wrong code: --code path:first-last (up to 12 lines, numbered as on the base branch)")
        with Registry() as reg: r = reg.get(key)
        path = r["path"] if r else MAIN; f, a, b = cm.group(1), int(cm.group(2)), int(cm.group(3))
        g = sh(f"git show {merge_base(path)}:{shlex.quote(f)}", cwd=path, check=False)
        if g.returncode or len(g.stdout.splitlines()) < b: sys.exit(f"{f}:{a}-{b} does not exist on the base commit")
        block = [f"{f}:{a}-{b}", redact("\n".join(g.stdout.splitlines()[a - 1:b])), {"py": "python", "ts": "ts", "js": "js", "go": "go", "sql": "sql"}.get(f.rsplit(".", 1)[-1], "")]
    with Ev(d) as ev:
        for x in logs:
            l = ev.s["logs"].get(x)
            if not l: sys.exit(f"{x} is not in {LOGFILE}")
            if l["verdict"].startswith("BLOCKED") or l["setup"]: sys.exit(f"refused: {x} is \"{l['verdict']}\", so it proves nothing")
        new = {"id": replace or ev.new_id(), "section": section, "text": redact(text.strip()), "logs": logs, "code": block}; old = [i for i, f in enumerate(ev.s["findings"]) if f["id"] == replace]
        if replace and not old: sys.exit(f"{replace} is not a finding written with wt.py finding")
        if old: ev.s["findings"][old[0]] = new
        else: ev.s["findings"].append(new)
        ev.save()
    track(d, "ISSUE" if section == "cause" else "NOTE", who(), {"cause": "Cause: ", "regressions": "Regressions: ", "open": "Open item: "}[section] + new["text"], f"replaces the earlier text of {replace}" if replace else {"cause": "cause found", "regressions": "checked", "open": "open"}[section], ", ".join([new["id"]] + logs + ([block[0]] if block else [])))
    touch(key); print(f"{new['id']} written to {os.path.join(d, 'EVIDENCE.md')}")

def suite(key, cmd):
    """Full suite on the branch; every failing test is then run on the base code, so `it failed before too` is proved."""
    with Registry() as reg: r = reg.get(key)
    if not r or r.get("base_of"): sys.exit(f"no active lease for {key}")
    run = lambda row, c: subprocess.run(activate(row) + c, shell=True, cwd=row["path"], env=svc_env(row), text=True, capture_output=True, stdin=subprocess.DEVNULL)
    if "pytest" in cmd: cmd += " -v"   # undoes one -q, so the summary line is printed
    x = run(r, cmd); out = redact(x.stdout + x.stderr); kind, why = classify(cmd, x.returncode, out); summary = next((l.strip("= ") for l in reversed(denoise(out).splitlines()) if re.search(r"\d+ (passed|failed|error)", l)), "")
    failed = list(dict.fromkeys(re.findall(r"^(?:FAILED|ERROR) (\S+::.*?)(?= - |$)", re.sub(r"\x1b\[[0-9;]*m", "", out), re.M))); res = []
    if not summary or (x.returncode and not failed): kind, why = "blocked", why or "no list of failing tests in the output; compare with the base branch by hand"
    if failed and kind != "blocked" or failed and x.returncode == 1:
        kind = "assert"; b = base_worktree(key)
        for t in failed:
            y = run(b, f"{cmd} {shlex.quote(t)}"); yo = redact(y.stdout + y.stderr)
            res.append((t, {0: "REGRESSION: passes on the base branch", 1: "also fails on the base branch, so this change did not cause it"}.get(y.returncode, "new test: it does not exist or cannot run on the base branch"), relevant(yo, 6)))
    summary = re.sub(r"(, \d+ warnings?)? in [\d.]+s.*$", "", summary)
    with Registry() as reg:   # the tests may have used the same database, so it is no longer fresh
        for x in (reg.get(r["initiative"]), reg.get(r["initiative"] + "-base")):
            if x: x.pop("served", None)
        reg.save()
    d = task_dir(key)
    with Ev(d) as ev:
        bad = [t for t in res if not t[1].startswith("also")]
        verdict = f"BLOCKED ({why}); nothing is proved" if kind == "blocked" else "REGRESSION" if any(t[1].startswith("REG") for t in res) else "NEW TEST FAILS" if bad else "UNCHANGED (nothing that worked is broken)"
        text = "\n".join([f"{t}: {w}" for t, w, _ in res]); lid = ev.log("full suite, compared with the base branch", verdict, [("When", f"{iso(now())} · {head_of(r['path'])}"), ("Command", f"`{redact(cmd)}`")], relevant(out) + ("\n\nOn the base branch:\n" + text if res else ""), ("full-suite", out + "".join(f"\n\n# base branch: {t}\n{o}" for t, _, o in res)))
        if kind != "blocked":
            prev = next((f for f in ev.s["findings"] if f.get("auto") == "suite"), None); f = prev or {"id": ev.new_id(), "section": "regressions", "auto": "suite"}
            f.update(text=f"Full suite with the fix (`{head_of(r['path'])}`): `{summary}`. " + ("No test fails." if not res else "Each failing test, run again on the base code:") + "".join(f"\n  - `{t}`: {w}." for t, w, _ in res), logs=[lid])
            if not prev: ev.s["findings"].append(f)
        sid = [f["id"]] if kind != "blocked" else []; name = "Full test suite, compared with the base branch"
        run = test_result(ev, plan_item(d, ev.s.get("suite_t"), name, code_span(redact(cmd)), "all"), name, "after the fix" if changed_code(r["path"]) else "before the fix", verdict, f"could not run: {why}" if kind == "blocked" else summary + (("; every failing test fails on the base branch too" if not bad else f"; {len(bad)} test(s) fail only with this change") if res else "; nothing fails"), who("Tester"), head_of(r["path"]), sid + [lid])
        ev.s["suite_t"] = ev.s["ran"][run][-1]
        ev.save()
    touch(key); print(f"{lid} {verdict}\n{summary}\n{text}".strip())
    if kind == "blocked" or bad: sys.exit(1)

def evidence_problems(d, judged):
    """What is wrong with this folder's two evidence files. judged = work is under review, so cases must be complete."""
    p = os.path.join(d, "EVIDENCE.md"); t = open(p).read() if os.path.exists(p) else ""; sp = os.path.join(d, "evidence", "findings.json"); st = json.load(open(sp)) if os.path.exists(sp) else {"cases": [], "findings": []}
    if V2 not in t: return ["EVIDENCE.md is in the old format: wt.py migrate"]
    body = re.sub(r"```.*?```|<!--.*?-->|`[^`\n]*`", "", t, flags=re.S); out = []; opened = body.find("## " + SECT["open"]); body = body[:opened] if opened > 0 else body
    m = NOISE.search(re.sub(r"(?m)^(?:For a person deciding|Evidence unavailable).*$", "", body))
    if m: out.append(f"EVIDENCE.md contains log noise (\"{m.group(0)}\"): move it to {LOGFILE}")
    full = [c for c in st["cases"] if (c.get("before") or {}).get("got") and (c.get("after") or {}).get("got")]
    rb = [f"{c.get('id') or c['name']} ({', '.join(no_readback(c))})" for c in st["cases"] if no_readback(c)]
    if rb: out.append(f"write not read back with a GET: {', '.join(rb)}")
    if any(c["kind"] == "command" for c in st["cases"]) and not st.get("no_api"): out.append("a command was used instead of the API without --no-api \"<reason>\"")
    if judged:
        if len(full) < 4: out.append(f"{len(full)} case(s) run before and after on the real API; need the reported case and at least 3 variations")
        for k in ("cause", "regressions", "open"):
            if not any(f["section"] == k for f in st["findings"]): out.append(f"nothing under \"{SECT[k]}\"")
    return out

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
        old = dict(r)
        for kv in pairs:
            k, v = kv.split("=", 1)
            if k not in allowed: sys.exit(f"field must be one of {sorted(allowed)}")
            if k == "status" and v not in STATUSES: sys.exit(f"status must be one of {sorted(STATUSES)}")
            r[k] = v
        r["updated"] = iso(now()); r["expires"] = iso(now() + timedelta(hours=LEASE_HOURS)); reg.save(); new = dict(r); keys = [kv.split("=", 1)[0] for kv in pairs]
    if new.get("base_of"): return
    d = os.path.join(PROJECTS_DIR, new["project"])
    if "pr" in keys and new["pr"]: same_pr = old.get("pr") == new["pr"]; track(d, "PR", who(), f"Pull request {'updated' if same_pr else 'opened'} for issue #{new['issue']}", "updated" if same_pr else "opened", f"{new['pr']}, commit {head_of(new['path']) if os.path.isdir(new['path']) else 'n/a'}")
    if "status" in keys and new["status"] != old["status"]:
        again = old["status"] in ("merged", "parked") and new["status"] not in ("merged", "parked", "released"); st = new["status"]
        track(d, "MERGE" if st == "merged" else "NOTE", who(), f"Work reopened after it was {old['status']}" if again else {"merged": "The pull request was merged", "parked": "Work parked; nobody is working on it now"}.get(st, f"Status changed from {old['status']} to {st}"), "reopened" if again else st, new.get("pr") or "")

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
        if not SERVICES and (cfg("WT_MIGRATE_CMD", "") or cfg("WT_SEED_CMD", "")): prepare_db(initiative)
        t = subprocess.run("[ -f .venv/bin/activate ] && . .venv/bin/activate; " + TEST_CMD, shell=True, cwd=path, text=True, capture_output=True, env=svc_env(row) if SERVICES or cfg("WT_ENV", "") else None)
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
        env = svc_env(r)
        log = open(os.path.join(path, ".wt", "server.log"), "a")
        p = subprocess.Popen("[ -f .venv/bin/activate ] && . .venv/bin/activate; exec " + RUN_CMD.format(port=r["port"], db=r["db"], path=path),
                             shell=True, cwd=path, env=env, stdout=log, stderr=log, start_new_session=True)
        r.update(pid=p.pid, pstart=pstart(p.pid), status="running", updated=iso(now())); r.pop("served", None); reg.save()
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
    v.update({f"{n}_port": x["port"] for n, x in r.get("services", {}).items() if x.get("port")})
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
            v.update(pid=p.pid, pstart=pstart(p.pid), status="starting"); r.update(status="running", updated=iso(now())); r.pop("served", None); reg.save()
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
LID = re.compile(r"(?<![\w#/.-])L-?\d{1,4}\b|evidence_tracking_log")   # log ids are for us only
METHOD_PATH = re.compile(r"\b(?:GET|POST|PUT|PATCH|DELETE)\s+/")
NO_API = re.compile(r"^[-*\s]*\**No API:\**\s*(.+)$", re.M | re.I)
SIZE = r"(?:XS|S|M|L|XL)"
QUICK = re.compile(rf"\*\*Complexity:\*\* ({SIZE}) · \*\*Risk:\*\* ({SIZE}) · \*\*Value:\*\* ({SIZE}) · \*\*Reversible:\*\* (Yes|No|Partially(?: \([^()]*\w[^()]*\))?)")
QUICK_HOW = "`**Complexity:** S · **Risk:** XS · **Value:** L · **Reversible:** Yes`"
JUSTIFY = (("Complexity", "What changed"), ("Risk", "Impact and risk"), ("Value", "Why"), ("Reversible", "Rollback"))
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
    if kind == "body":
        ls = [l.strip() for l in prose.splitlines() if l.strip()]; at = next((i for i, l in enumerate(ls) if re.match(r"\W*Complexity\W*:", l)), None)
        if at is None: bad.append(f"missing quick-look block: put {QUICK_HOW} right after the issue link")
        else:
            q = QUICK.fullmatch(ls[at])
            if not all(re.match(r"(?i)[-*\s]*(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?) #\d+", l) for l in ls[:at]) or not at: bad.append("misplaced quick-look block: it goes right after the issue link, before `Human, read this`")
            if not q: bad.append(f"quick-look block: use exactly {QUICK_HOW}, sizes XS, S, M, L or XL, Reversible Yes, No or `Partially (<why>)`, and nothing else on the line: \"{ls[at][:120]}\"")
            elif q.group(4) == "Partially": bad.append("quick-look block: `Partially` needs a short reason, e.g. `Partially (emails already sent stay sent)`")
            for (n, where), v in zip(JUSTIFY, q.groups() if q else ()):
                v = v.split(" ")[0]
                if not re.search(rf"\b{n}\W+{v}\b\W+\w+\W+\w+", sec(where) or ""): bad.append(f"{where}: justify the rating, starting with `**{n}{':' if n == 'Reversible' else ''} {v}**` and the reason")
    for m in STUB.finditer(prose): bad.append(f"stub phrase (say it here instead): \"{m.group(0)}\"")
    for m in list(PLACE.finditer(prose)) + list(PLACE_CODE.finditer(text)):
        if f"leftover placeholder: {m.group(0)}" not in bad: bad.append(f"leftover placeholder: {m.group(0)}")
    for m in LID.finditer(prose): bad.append(f"log reference: {m.group(0)} (say what was found; quote EVIDENCE.md, never the log)")
    for m in LOCAL.finditer(text): bad.append(f"local path: {m.group(0)}")
    rows = table_rows(sec("Evidence summary") or ""); known = set()
    for r in rows:
        known |= eids(r[0]) if r else set(); label = (r[0] if r else "") or "(no ID)"
        if not r or not eids(r[0]): bad.append(f"Evidence summary row without an evidence ID: {label}")
        if len(r) != 4 or any(blank(c) for c in r): bad.append(f"Evidence summary row {label}: needs 4 filled cells (ID, what we ran or read, what it showed, what it means); escape a literal | as \\|")
        elif not re.search(r"[`\"“]", r[2]): warn.append(f"Evidence summary row {label}: quote the key output")
    if sec("Evidence summary") is not None and not rows: bad.append("Evidence summary has no table rows")
    for n in sorted(eids(nofence) - known): bad.append(f"E{n} is used but not explained in the Evidence summary table")
    for l in nofence.splitlines():
        if EID.search(l) and not re.search(r"[A-Za-z]{2,}", re.sub(r"(?i)local evidence|evidence|see|and", "", EID.sub("", l))): bad.append(f"line with only evidence IDs: {l.strip()[:60]}")
    if kind == "body" and docs_only:
        m = DOCS_ONLY.search(sec("How it was tested") or "")
        if not m or len(re.findall(r"\w+", m.group(1))) < 5: bad.append("docs-only: `How it was tested` needs one line `Docs only: ` + why no behaviour can change and what you checked")
    elif kind == "body":
        tested = sec("How it was tested") or ""; live = next((v for k, v in secs.items() if k.startswith("real api")), None); none = NO_API.search(tested)
        if live is None and not (none and len(re.findall(r"\w+", none.group(1))) >= 5): bad.append("How it was tested: missing `### Real API, before and after` (a table: case, request, before, after), or one line `No API: ` + why there is no endpoint and what real entry point was run instead")
        if live is not None:
            ok = {tuple(x.lower() for x in r[:2]) for r in table_rows(live) if len(r) >= 4 and not any(blank(c) for c in r[:4]) and METHOD_PATH.search(" ".join(r[:2]))}
            if len(ok) < MIN_CASES: bad.append(f"Real API, before and after: {len(ok)} complete rows; need at least {MIN_CASES} (reported case + 3 variations) with case, request (`GET /path`), before, after")
            if live in tested: tested = tested.replace(live, "")
            elif "real api" not in tested.lower(): warn.append("put the real API table inside `How it was tested`")
        cases = table_rows(tested); full = {tuple(x.lower() for x in r[:2]) for r in cases if len(r) >= 5 and not any(blank(c) for c in r[:5])}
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

# ---- review: one summary per round, one thread per finding (rules: shared/CLAUDE_REVIEWER.md, shared/REVIEW_LOOP.md) ----
RID = re.compile(r"\bR-\d+-\d+\b")
VERDICT = re.compile(r"^##\s+\w+ Reviewer verdict:\s*(APPROVED|CHANGES REQUESTED)\b[^\n]*?\(round (\d+)\)", re.M | re.I)
THREAD_ID = re.compile(r"\A\s*\*\*\[(P[123])\] (R-\d+-\d+):\s*(.*?)\*\*")
CLOSING = re.compile(r"\A\s*(?:Verified in [0-9a-f]{7,40}: \S|Accepted: \S)"); REPLY = re.compile(r"\A(?:(Fixed) in ([0-9a-f]{7,40}): \S|(Not changing): \S|(Verified) in ([0-9a-f]{7,40}): \S|(Accepted): \S|(Still open): \S)")
SIGN_R = "\n\n— Claude Reviewer (AI)"; SIGN_D = "\n\n— Claude Developer (AI)"
def public(t): return LOCAL.sub("[local path]", redact(str(t)))   # everything that goes to GitHub
class GhError(Exception): pass
def gh(args, data=None):
    r = subprocess.run(["gh"] + args, cwd=MAIN, text=True, capture_output=True, input=json.dumps(data) if data is not None else None)
    if r.returncode: raise GhError(f"gh {' '.join(args[:4])} failed: " + redact((r.stderr.strip() or r.stdout.strip() or "unknown error")[-400:]))
    try: return json.loads(r.stdout) if r.stdout.strip() else {}
    except ValueError: raise GhError(f"gh {' '.join(args[:4])}: the answer is not JSON")
def gh_pages(path):
    out, n = [], 1
    while True:
        got = gh(["api", f"{path}?per_page=100&page={n}"])
        if not isinstance(got, list): raise GhError(f"{path}: expected a list")
        out += got; n += 1
        if len(got) < 100: return out
def gql(query, **v):
    j = gh(["api", "graphql", "--input", "-"], {"query": query, "variables": v})
    if j.get("errors") or not j.get("data"): raise GhError(f"GraphQL: {j.get('errors') or 'no data'}")
    return j["data"]
def load_pr(pr):
    j = gh(["pr", "view", str(pr), "--json", "number,url,headRefOid,commits"]); m = re.match(r"https://[^/]+/([^/]+)/([^/]+)/pull/(\d+)", j.get("url") or "")
    if not m or not j.get("headRefOid"): raise GhError(f"{pr}: gh gave no PR url and head commit")
    o, r, n = m.groups(); p = {"owner": o, "repo": r, "n": int(n), "url": j["url"], "head": j["headRefOid"], "api": f"repos/{o}/{r}", "shas": [c["oid"] for c in j.get("commits") or []]}
    p["threads"], cur = [], None
    while True:
        d = gql("query($o:String!,$r:String!,$n:Int!,$c:String){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100,after:$c){pageInfo{hasNextPage endCursor} nodes{id isResolved path line comments(first:100){nodes{databaseId url body}}}}}}}", o=o, r=r, n=int(n), c=cur)["repository"]["pullRequest"]["reviewThreads"]
        for t in d["nodes"]:
            cs = t["comments"]["nodes"]; m = THREAD_ID.match(cs[0]["body"]) if cs else None
            p["threads"].append({"id": t["id"], "closed": t["isResolved"], "where": f"{t['path']}" + (f":{t['line']}" if t.get("line") else ""), "first": cs[0]["databaseId"] if cs else None, "url": cs[0]["url"] if cs else "", "rid": m.group(2) if m else None, "prio": m.group(1) if m else "", "title": m.group(3) if m else "", "replies": [c["body"] for c in cs[1:]]})
        if not d["pageInfo"]["hasNextPage"]: break
        cur = d["pageInfo"]["endCursor"]
    p["reviews"] = gh_pages(f"{p['api']}/pulls/{n}/reviews"); p["comments"] = gh_pages(f"{p['api']}/issues/{n}/comments"); p["rounds"] = []
    for c in p["reviews"] + p["comments"]:
        m = VERDICT.search(c.get("body") or "")
        if m:
            k = re.search(r"<!-- wt-review key=(\w+) head=(\w+) -->", c["body"]); h = k.group(2) if k else c.get("commit_id") or (re.search(r"at commit `?([0-9a-f]{7,40})", c["body"]) or [None, ""])[1]
            p["rounds"].append({"n": int(m.group(2)), "verdict": m.group(1).upper(), "body": c["body"], "id": c["id"], "url": c.get("html_url", ""), "key": k.group(1) if k else "", "head": h})
    p["rounds"].sort(key=lambda x: x["n"]); return p
def found(p): return {t["rid"]: t for t in p["threads"] if t["rid"]}

def diff_lines(files):
    """path -> {RIGHT: {line: hunk}, LEFT: {line: hunk}, added: [lines]}. Only these lines can carry an inline comment."""
    out = {}
    for f in files:
        d = out[f["filename"]] = {"RIGHT": {}, "LEFT": {}, "added": []}; a = b = h = 0
        for l in (f.get("patch") or "").split("\n"):
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", l)
            if m: a, b, h = int(m.group(1)), int(m.group(2)), h + 1
            elif not h or l.startswith("\\"): continue
            elif l.startswith("+"): d["RIGHT"][b] = h; d["added"].append(b); b += 1
            elif l.startswith("-"): d["LEFT"][a] = h; a += 1
            elif l.startswith(" "): d["RIGHT"][b] = h; d["LEFT"][a] = h; a += 1; b += 1
    return out
def nearest(diff, path):
    """The changed line closest to a place that is not in the PR: same name (test and code), same folder, then code before tests and docs."""
    stem = lambda x: re.sub(r"^test_|_test$", "", os.path.splitext(os.path.basename(x))[0]); rank = lambda f: (bool(path) and stem(f) != stem(path), bool(path) and os.path.dirname(f) != os.path.dirname(path), is_test(f), is_doc(f), f)
    return next(((f, diff[f]["added"][0]) for f in sorted(diff, key=rank) if diff[f]["added"]), (min(diff, key=rank), None))
def place_finding(f, diff):
    """-> (kind inline|file, comment fields, note shown in the text when the thread is not on the real line)"""
    path, line, side = f.get("path"), f.get("line"), f.get("side", "RIGHT"); at = f"`{path}" + (f":{line}`" if line else "`") if path else ""
    if path in diff:
        ok = diff[path][side]; s = f.get("start_line")
        if line in ok:
            c = {"path": path, "line": line, "side": side}
            if s and s < line and ok.get(s) == ok[line]: c.update(start_line=s, start_side=side)
            return "inline", c, ""
        return "file", {"path": path}, f"About {at}" + (", a line this PR does not change." if line else ".")
    note = f"About {at}, a file this PR does not change. Attached here as the closest changed line." if path else f"About {f.get('about') or 'the PR as a whole'}. Attached here so that it can be tracked and closed."
    an = f.get("anchor") or {}
    if an:
        if an.get("line") not in diff.get(an.get("path"), {"RIGHT": {}})["RIGHT"]: sys.exit(f"{f['id']}: anchor {an.get('path')}:{an.get('line')} is not a line of this PR's diff")
        return "inline", {"path": an["path"], "line": an["line"], "side": "RIGHT"}, note
    p, l = nearest(diff, path)
    return ("inline", {"path": p, "line": l, "side": "RIGHT"}, note) if l else ("file", {"path": p}, note)
def finding_text(f, note):
    t = f"**[{f['priority']}] {f['id']}: {f['title']}**\n\n" + (note + "\n\n" if note else "") + f["body"].strip()
    if f.get("suggestion") is not None:
        fence = "````" if "```" in f["suggestion"] else "```"; t += f"\n\n{'Suggested code:' + chr(10) if note or f.get('side') == 'LEFT' else ''}{fence}{'' if note or f.get('side') == 'LEFT' else 'suggestion'}\n{f['suggestion'].rstrip(chr(10))}\n{fence}"
    return public(t) + SIGN_R
def validate_review(j, p):
    bad = []; fs = j.get("findings", []); v = j.get("verdict"); n = p["n"]
    if v not in ("APPROVED", "CHANGES REQUESTED"): bad.append("verdict must be APPROVED or CHANGES REQUESTED")
    if not (j.get("summary") or "").strip() or len(j["summary"]) > 700: bad.append("summary: 2-3 plain sentences (at most 700 characters); longer detail goes in `checked`")
    if not j.get("api") and not j.get("no_api"): bad.append("api: rows {case, request, before, after} you checked on the real API (re-run at least one), or no_api: \"<reason>\"")
    for r in j.get("api") or []:
        if any(not str(r.get(k, "")).strip() for k in ("case", "request", "before", "after")): bad.append("every api row needs case, request, before, after")
    ids = [f.get("id") for f in fs]
    if len(set(ids)) != len(ids): bad.append("finding ids must be unique")
    for f in fs:
        i = f.get("id") or "(no id)"
        if not re.fullmatch(rf"R-{n}-\d+", str(f.get("id"))): bad.append(f"{i}: the id must look like R-{n}-1")
        if f.get("priority") not in ("P1", "P2", "P3"): bad.append(f"{i}: priority must be P1, P2 or P3")
        if not (f.get("title") or "").strip() or len((f.get("body") or "").split()) < 5: bad.append(f"{i}: needs a title and a body (the problem, why it matters, the fix)")
        if f.get("side", "RIGHT") not in ("RIGHT", "LEFT"): bad.append(f"{i}: side must be RIGHT or LEFT")
        if f.get("line") and not f.get("path"): bad.append(f"{i}: a line needs a path")
    if LID.search(" ".join([j.get("summary") or "", j.get("checked") or ""] + [str(f.get("title")) + " " + str(f.get("body")) for f in fs])): bad.append("log ids (L12) mean nothing on GitHub: say what was found")
    return bad
def earlier_rows(p, new):
    """Findings of earlier rounds -> (rows for the table, ids nobody has rechecked since the last summary)."""
    rows, todo = [], []
    for rid, t in found(p).items():
        if rid in new: continue
        last = next((r for r in reversed(t["replies"]) if re.match(r"\s*(Verified in|Accepted:|Still open:)", r)), ""); said = [r for r in t["replies"] if re.match(r"\s*(Verified in|Accepted:|Still open:|Fixed in|Not changing:)", r)]
        if not last or re.match(r"\s*(Fixed in|Not changing:)", said[-1]) or t["closed"] != bool(CLOSING.match(last)): todo.append(rid); continue
        how = re.sub(r"\s+", " ", last.split("\n\n—")[0]).replace("|", "\\|").strip()
        rows.append((rid, f"| [{t['title']}]({t['url']}) ({t['prio']}, {rid}) | {'still open' if not t['closed'] else 'accepted as is' if how.startswith('Accepted') else 'fixed and closed'} | {how} |"))
    return rows, todo
def summary_text(j, p, rnd, key, old):
    th = found(p); fs = j.get("findings", []); c = lambda s: public(re.sub(r"\s+", " ", str(s))).replace("|", "\\|"); open_old = sum(1 for _, r in old if "| still open |" in r)
    L = [f"## Claude Reviewer verdict: {j['verdict']} (round {rnd})", "", public(j["summary"].strip()), "", f"Reviewed at commit `{p['head'][:12]}`. New findings: " + " · ".join(f"{x}: {sum(f['priority'] == x for f in fs)}" for x in ("P1", "P2", "P3")) + (f". Earlier findings: {len(old)}, still open: {open_old}" if old else "") + "."]
    if fs: L += ["", "**New findings** (details in each thread)"] + [f"- " + (f"[{c(f['title'])}]({th[f['id']]['url']})" if f["id"] in th else c(f["title"])) + f" ({f['priority']}, {f['id']})" for f in sorted(fs, key=lambda f: f["priority"])]
    if old: L += ["", "**Earlier findings**", "", "| Finding | Status | How verified |", "|---|---|---|"] + [r for _, r in old]
    if j.get("api"): L += ["", "**Checked on the real API**", "", "| Case | Request | Before | After |", "|---|---|---|---|"] + [f"| {c(r['case'])} | {c(r['request'])} | {c(r['before'])} | {c(r['after'])} |" for r in j["api"]]
    else: L += ["", "No API: " + public(j["no_api"])]
    if j.get("checked"): L += ["", "<details><summary>What I checked</summary>", "", public(j["checked"].strip()), "", "</details>"]
    return "\n".join(L) + SIGN_R + f"\n\n<!-- wt-review key={key} head={p['head']} -->"

def review_post(pr, file, rnd, dry, replaces):
    raw = open(file).read(); j = json.loads(raw); key = hashlib.sha1(json.dumps(j, sort_keys=True).encode()).hexdigest()[:12]; p = load_pr(pr); n = p["n"]; fs = j.get("findings", [])
    bad = validate_review(j, p); sha = str(j.get("head_sha", ""))
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha) or not p["head"].startswith(sha): bad.append(f"the PR head is {p['head'][:12]}, the review is for {sha[:12] or '(no head_sha)'}: the head moved, review the new commit")
    if bad: sys.exit("nothing posted:\n- " + "\n- ".join(bad))
    mine = next((r for r in p["rounds"] if r["key"] == key), None); top = max([r["n"] for r in p["rounds"]] or [0]); rnd = mine["n"] if mine else int(rnd or top + 1)
    if not mine and any(r["n"] == rnd and r["key"] for r in p["rounds"]): sys.exit(f"nothing posted: round {rnd} already has a summary ({p['rounds'][-1]['url']}); a new review is round {top + 1}")
    new = {f["id"] for f in fs}; th = found(p); clash = [f["id"] for f in fs if f["id"] in th and f["title"].strip() not in (th[f["id"]]["title"], public(th[f["id"]]["title"])) and public(f["title"].strip()) != th[f["id"]]["title"]]
    if clash: sys.exit(f"nothing posted: {', '.join(clash)} already name other findings on this PR; use the next free numbers")
    old, todo = earlier_rows(p, new)
    if todo: sys.exit(f"nothing posted: recheck the earlier findings first, each in its thread: {', '.join(todo)} (wt.py review-reply {n} <R-id> \"Verified in <sha>: …\" | \"Accepted: …\" | \"Still open: …\")")
    still = [t["rid"] or t["where"] for t in p["threads"] if not t["closed"] and t["rid"] not in new]
    if j["verdict"] == "APPROVED" and (fs or still): sys.exit(f"nothing posted: APPROVED needs every thread closed; open: {', '.join([f['id'] for f in fs] + still)}")
    if j["verdict"] == "CHANGES REQUESTED" and not (fs or still): sys.exit("nothing posted: CHANGES REQUESTED needs at least one finding or open thread")
    diff = diff_lines(gh_pages(f"{p['api']}/pulls/{n}/files"))
    if fs and not diff: sys.exit("nothing posted: the PR has no changed files")
    inline, whole = [], []
    for f in fs:
        kind, c, note = place_finding(f, diff); c["body"] = finding_text(f, note)
        print(f"{f['id']} {f['priority']}: {'already posted' if f['id'] in th else kind + ' at ' + c['path'] + (':' + str(c['line']) if 'line' in c else ' (whole file)')}")
        if f["id"] not in th: (inline if kind == "inline" else whole).append(c)
    if dry: print(json.dumps({"commit_id": p["head"], "event": "COMMENT", "body": summary_text(j, p, rnd, key, old), "comments": inline, "file_level": whole}, indent=1, ensure_ascii=False)); print("dry run: nothing posted"); return
    if load_pr(pr)["head"] != p["head"]: sys.exit("nothing posted: the PR head moved during the review")
    if not mine: rv = gh(["api", f"{p['api']}/pulls/{n}/reviews", "--method", "POST", "--input", "-"], {"commit_id": p["head"], "event": "COMMENT", "body": summary_text(j, p, rnd, key, old), "comments": inline}); rid, url = rv["id"], rv.get("html_url", "")
    else: rid, url = mine["id"], mine["url"]; whole = inline + whole   # the summary is there; add only what is missing
    for c in whole: gh(["api", f"{p['api']}/pulls/{n}/comments", "--method", "POST", "--input", "-"], dict(c, commit_id=p["head"], **({} if "line" in c else {"subject_type": "file"})))
    p2 = load_pr(pr); missing_ = sorted(new - set(found(p2)))
    text = summary_text(j, dict(p2, head=p["head"]), rnd, key, old)
    if not (mine and mine["body"].replace("\r\n", "\n").strip() == text): gh(["api", f"{p['api']}/pulls/{n}/reviews/{rid}", "--method", "PUT", "--input", "-"], {"body": text})   # now with links to the threads
    if replaces:
        src = next((c for c in p2["comments"] if str(c["id"]) == replaces.split("-")[-1]), None)
        if not src: sys.exit(f"review posted, but comment {replaces} is not on this PR; no link comment added")
        if not any(url and url in (c["body"] or "") and src["html_url"] in (c["body"] or "") for c in p2["comments"]): gh(["api", f"{p['api']}/issues/{n}/comments", "--method", "POST", "--input", "-"], {"body": f"The findings in [this earlier review comment]({src['html_url']}) now have their own threads: [round {rnd} review]({url})." + SIGN_R})
    if missing_: sys.exit(f"posted, but GitHub shows no thread for {', '.join(missing_)}; run the same command again")
    d = pr_project(p); rv_md = os.path.join(d, "REVIEW.md") if d else ""; th = found(p2)
    if d:
        cnt = ", ".join(f"{sum(f['priority'] == x for f in fs)} {x}" for x in ("P1", "P2", "P3")); opened = sum(not t["closed"] for t in th.values())
        track(d, "REVIEW", "Claude Reviewer", f"Review round {rnd}: {j['summary'].strip()} New findings: {cnt}; threads open now: {opened}", j["verdict"], f"{url}, commit {p['head'][:12]}", once=(f"Review round {rnd}:", url) if mine else ())
        for f in fs: track(d, "REVIEW", "Claude Reviewer", f"Finding ({f['priority']}): {f['title']}", "open", f"{f['id']}, {th[f['id']]['url']}", once=("Finding (", f"{f['id']}, "))
    if rv_md and os.path.exists(rv_md) and url not in open(rv_md).read(): open(rv_md, "a").write(f"| {rnd} | {p['head'][:12]} | {j['verdict']} | {'; '.join(public(f['title']).replace('|', '/') + ' (' + f['priority'] + ', ' + f['id'] + ')' for f in fs) or 'no new findings'} | see the threads: {url} |\n")
    print(f"round {rnd} {j['verdict']}: {url or p['url']} ({len(fs)} finding(s), each with a thread)" + (" [was already posted; completed]" if mine else ""))

def pr_project(p):
    """Project folder of the lease that has this PR, or None (then nothing local is updated)."""
    with Registry() as reg: row = next((r for r in reg.active() if str(r.get("pr", "")).rstrip("/").endswith(f"/{p['owner']}/{p['repo']}/pull/{p['n']}")), None)
    if not row: print(f"note: no lease has this PR, so no TRACKER.md was updated. wt.py update <key> pr={p['url']}"); return None
    return os.path.join(PROJECTS_DIR, row["project"])

def review_reply(pr, rid, text, resolve):
    m = REPLY.match(text.strip())
    if not m: sys.exit('start with one of: Developer "Fixed in <sha>: <what changed + proof>" or "Not changing: <reason>"; Reviewer "Verified in <sha>: <what I checked>", "Accepted: <reason>" or "Still open: <why>"')
    dev = bool(m.group(1) or m.group(3)); closing = bool(m.group(4) or m.group(6)); sha = m.group(2) or m.group(5)
    if dev and resolve: sys.exit("the Developer never resolves a thread: the Reviewer closes it after checking the fix")
    if m.group(7) and resolve: sys.exit("a finding that is still open can't be resolved")
    if closing and not resolve: sys.exit("add --resolve: a verified or accepted finding is closed in the same step")
    if LID.search(text): sys.exit("log ids (L12) mean nothing on GitHub: say what was found")
    p = load_pr(pr); t = found(p).get(rid)
    if not t: sys.exit(f"no thread for {rid} on {p['url']}; threads: {', '.join(found(p)) or 'none'}")
    if m.group(4) and not p["head"].startswith(sha): sys.exit(f"the PR head is {p['head'][:12]}, not {sha}: verify the current commit")
    if m.group(1) and not any(x.startswith(sha) for x in p["shas"] + [p["head"]]): sys.exit(f"{sha} is not a commit of this PR: push the fix first")
    if m.group(6) and not any(re.match(r"\s*Not changing:", r) for r in t["replies"]): sys.exit("Accepted answers a Developer's `Not changing: <reason>`; there is none in this thread")
    if dev and t["closed"]: sys.exit(f"{rid} is already closed")
    body = public(text.strip()) + (SIGN_D if dev else SIGN_R)
    fresh_reply = not (t["replies"] and t["replies"][-1].replace("\r\n", "\n").strip() == body)
    if fresh_reply: gh(["api", f"{p['api']}/pulls/{p['n']}/comments/{t['first']}/replies", "--method", "POST", "--input", "-"], {"body": body})
    want = True if closing else False if m.group(7) else t["closed"]
    if want != t["closed"]:
        name = "resolveReviewThread" if want else "unresolveReviewThread"; got = gql(f"mutation($id:ID!){{{name}(input:{{threadId:$id}}){{thread{{isResolved}}}}}}", id=t["id"])[name]["thread"]["isResolved"]
        if got != want: sys.exit(f"replied, but GitHub did not {'close' if want else 'reopen'} the thread")
    d = pr_project(p); said = re.sub(r"\s+", " ", public(text.strip())); state = "fixed, waiting for the recheck" if m.group(1) else "not changing, waiting for the Reviewer" if m.group(3) else "verified, thread closed" if m.group(4) else "accepted as is, thread closed" if m.group(6) else "still open"
    if d: track(d, "FIX" if m.group(1) else "REVIEW", "Claude Developer" if dev else "Claude Reviewer", f"{t['title']}: {said}", state, f"{rid}, {t['url']}" + (f", commit {sha}" if sha else ""), once=() if fresh_reply else (tcell(said), state))
    print(f"{rid}: replied{', closed' if closing else ', stays open' if not dev else '; the Reviewer closes it after checking'}: {t['url']}")

def review_problems(p):
    """What is missing between the summaries and the threads of a PR."""
    out, th, rs = [], found(p), p["rounds"]
    if not rs: return ["no summary: every round ends with `## Claude Reviewer verdict: … (round N)`"]
    said = {x for r in rs for x in RID.findall(r["body"]) if x.startswith(f"R-{p['n']}-")}; last = rs[-1]; opened = [t for t in p["threads"] if not t["closed"]]
    if said - set(th): out.append(f"no inline or file-level thread for {', '.join(sorted(said - set(th)))}")
    if set(th) - said: out.append(f"no round summary lists {', '.join(sorted(set(th) - said))}")
    if last["verdict"] == "CHANGES REQUESTED" and not th: out.append("CHANGES REQUESTED, but no finding has a thread in the Files changed tab")
    gaps = [str(i) for i in range(1, last["n"]) if i not in [r["n"] for r in rs]]
    if gaps: out.append(f"round {', '.join(gaps)} has no summary")
    quiet = [k for k, t in th.items() if t["closed"] and not CLOSING.match(next((r for r in reversed(t["replies"]) if re.match(r"\s*(Verified in|Accepted:|Still open:)", r)), ""))]
    if quiet: out.append(f"closed without the Reviewer's `Verified in <sha>: …` or `Accepted: …`: {', '.join(sorted(quiet))}")
    if last["verdict"] == "APPROVED":
        if opened: out.append(f"APPROVED, but these threads are open: {', '.join(t['rid'] or t['where'] for t in opened)}")
        if not last["head"] or not p["head"].startswith(last["head"]): out.append(f"APPROVED was given for {last['head'][:12] or 'an unnamed commit'}, the head is now {p['head'][:12]}")
    return out
def review_check(pr):
    p = load_pr(pr); bad = review_problems(p); th = found(p).values()
    for b in bad: print(f"FAIL {b}")
    if p["rounds"]: r = p["rounds"][-1]; print(f"round {r['n']}: {r['verdict']}; threads: {len(th)}, open: {sum(not t['closed'] for t in th)}")
    print(f"review-check {'FAIL' if bad else 'PASS'}: {p['url']}"); return not bad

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
        rows = list(filter(None, reg.active() if key == "--all" else [reg.get(key)]))
        for r in sorted(rows + [b for b in reg.active() if b not in rows and b.get("base_of") in [x["initiative"] for x in rows]], key=lambda x: not x.get("base_of")):
            stop(r)
            if os.path.isdir(r["path"]):
                dirty = sh("git status --porcelain", cwd=r["path"], check=False).stdout.strip()
                ahead = sh("git log --oneline @{u}..", cwd=r["path"], check=False)
                if (dirty or not r.get("base_of") and (ahead.returncode or ahead.stdout.strip())) and not force:
                    print(f"{r['initiative']}: server stopped; uncommitted/unpushed work, worktree kept (use --force)"); continue
                sh(f'git worktree remove {"--force " if force else ""}"{r["path"]}"', cwd=MAIN, check=False)
                if os.path.isdir(r["path"]): print(f"{r['initiative']}: git could not remove {r['path']}; lease kept"); continue
            drop_db(reg, r)
            if r.get("base_of"): r["status"] = "released"; r["updated"] = iso(now()); print(f"{r['initiative']}: temporary base worktree removed"); continue
            link = os.path.join(PROJECTS_DIR, r["project"], "worktree")
            if os.path.islink(link) and not os.path.exists(link): os.remove(link)
            if os.path.isdir(os.path.join(PROJECTS_DIR, r["project"])): track(os.path.join(PROJECTS_DIR, r["project"]), "NOTE", "wt.py", "Worktree removed and its port released; the project folder stays", "released", r.get("pr") or "")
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
            reg.master = reg.master or data.get("master", {}); short = lambda k: (lambda m: norm(m.group(0)) if m else k)(re.match(r"S-?\d+-issue-\d+", k))
            reg.sessions.update({short(k): v for k, v in data.get("sessions", {}).items()})
            for r in data.get("leases", []):
                if r.get("status") == "released" or reg.get(r["issue"]): continue
                ini = ini_id(r["issue"]); base = os.path.basename(r["path"]); tail = re.sub(r"^\d+-", "", r["branch"].split("/")[-1])
                r["issue"] = ini[6:].lstrip("0") or ini[6:]; slug = base if base.startswith("issue-") else f"{ini}-{tail}"
                r.update(initiative=ini, wt_slug=slug, project=f"{ini}--{slug}", sid=norm(re.match(r"(?:S-?\d+-)?issue-\d+", r.get("sid") or "").group(0)) if re.match(r"(?:S-?\d+-)?issue-\d+", r.get("sid") or "") else f"S0-{ini}", next=r.get("next") or "re-check after migration")
                r.setdefault("mode", "small"); reg.rows.append(r)
                moved.append(f"lease {ini}: worktree stays at {r['path']} (move it with `git worktree move` when idle)")
        reg.save()
    if os.path.isdir(os.path.join(old, "sessions")):
        for s in os.listdir(os.path.join(old, "sessions")):
            m = re.match(r"S-?\d+-issue-\d+", s); dst = os.path.join(SESS, norm(m.group(0)) if m else s); os.makedirs(dst, exist_ok=True); sh(f'cp -Rn "{os.path.join(old, "sessions", s)}/." "{dst}/"', check=False); moved.append(f"sessions/{s}")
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
    moved += rename_old_folders()
    with Registry() as reg: rows = [r for r in reg.active() if not r.get("base_of")]
    for r in rows: make_project(r["initiative"], r["wt_slug"], r.get("mode", "small"), r, reason="missing in the old layout (migrated)")
    for f in sorted(os.listdir(PROJECTS_DIR)):
        if os.path.isdir(os.path.join(PROJECTS_DIR, f)) and "--" in f and f not in [r["project"] for r in rows]:
            make_project(f.split("--")[0], f.split("--", 1)[1], "full" if os.path.exists(os.path.join(PROJECTS_DIR, f, "01_DISCOVERY.md")) else "small", None, reason="missing in the old layout (migrated)")
        if os.path.isdir(os.path.join(PROJECTS_DIR, f)): moved += split_evidence(os.path.join(PROJECTS_DIR, f)) + split_tracker(os.path.join(PROJECTS_DIR, f))
    with Registry() as reg: reg.save()
    idx = os.path.join(PROJECTS_DIR, "INDEX.md")
    if os.path.exists(idx) and "| Kind |" in open(idx).read(): os.rename(idx, idx + ".old"); rebuild_index()
    print("migrated:\n  " + ("\n  ".join(moved) or f"nothing found at {old}"))
    print(f"old control dir left in place for review: {old} (remove it yourself once check passes)")
    return check()

def rename_old_folders():
    """projects/S-01-issue-01-some-title -> projects/issue-01--issue-01-some-title. Nothing is overwritten."""
    out = []
    for name in sorted(os.listdir(PROJECTS_DIR)):
        src = os.path.join(PROJECTS_DIR, name); m = re.match(r"(?:S-?\d+-)?issue-(\d+)(.*)$", name)
        if "--" in name or name in ("small", "full") or not m or not os.path.isdir(src): continue
        ini = ini_id(m.group(1))
        with Registry() as reg: r = reg.get(ini)
        slug = r["wt_slug"] if r else re.sub(r"[^a-z0-9-]+", "-", (ini + m.group(2)).lower()).strip("-"); folder = f"{ini}--{slug}"; dst = os.path.join(PROJECTS_DIR, folder)
        if os.path.exists(dst):   # both exist: keep the old folder whole inside the new one, and put its evidence in the log
            keep = os.path.join(dst, "old-" + name); os.rename(src, keep); split_evidence(dst); split_evidence(keep, dst); out.append(f"projects/{name} -> projects/{folder}/old-{name}/ (both existed)")
        else: os.rename(src, dst); out.append(f"projects/{name} -> projects/{folder}")
        idx = os.path.join(PROJECTS_DIR, "INDEX.md")
        if os.path.exists(idx): t = open(idx).read(); t = "".join(l for l in t.splitlines(True) if f"]({name}/" not in l); open(idx, "w").write(t)
        make_project(ini, slug, "full" if os.path.exists(os.path.join(dst, "01_DISCOVERY.md")) else "small", r, reason="missing in the old layout (migrated)")
    return out

def split_evidence(d, into=None):
    """Old one-file EVIDENCE.md -> its text, word for word, in the tracking log (ids marked `old E1`), and a new EVIDENCE.md that says what is missing."""
    into = into or d; p = os.path.join(d, "EVIDENCE.md"); old = open(p).read() if os.path.exists(p) else ""; log = os.path.join(into, LOGFILE); ini = os.path.basename(into).split("--")[0]
    if not old.strip() or V2 in old: return []
    ids = OLD_ID.findall(old); nums = [int(re.sub(r"\D", "", i)) for _, i in ids]; seeded = not ids and "written by `wt.py evidence`" in old and len(old.strip().splitlines()) <= 3
    if not seeded:
        with open(log, "a") as f:
            if not f.tell(): f.write(log_seed(ini))
            f.write(f"# Moved from the old EVIDENCE.md on {iso(now())}\n\nWord for word; only the ids got the word `old`. An E-id in a file written before this date means the old one. `exit 1 (FAIL)` here is the raw result of a command, not a verdict on the bug.\n\n" + OLD_ID.sub(r"\1old \2", old).rstrip() + "\n\n# New entries\n\n")
    if into == d: open(p, "w").write(evidence_seed(ini, "not recorded yet" if seeded else "only old log entries exist, judged by nobody"))
    with Ev(into) as ev: ev.s["next"] = max([ev.s["next"], *[n + 1 for n in nums]]); ev.save()
    return [f"{os.path.relpath(p, MAIN)}: " + ("new format" if seeded else f"{len(ids)} old entries moved to {LOGFILE}; the new EVIDENCE.md lists what is missing")]

def split_tracker(d):
    """Old TRACKER.md and TEST_PLAN.md -> the append-only format. Old text is kept word for word; no result or event is made up."""
    out = []; p = os.path.join(d, "TRACKER.md"); text = open(p).read() if os.path.exists(p) else ""; rel = os.path.relpath(d, MAIN)
    with Ev(d): plan = convert_plan(d); more = import_results(d)
    if plan: out.append(f"{rel}/TEST_PLAN.md: new table with the same ids; the old one is kept below it")
    if more: out.append(f"{rel}/TEST_PLAN.md: {more} item(s) taken from TRACKER.md, marked `from earlier notes`")
    if T_HEAD not in text: track(d, "NOTE", "wt.py", "Tracker and test plan moved to the append-only format; older events were not added", "migrated"); out.append(f"{rel}/TRACKER.md: old rows kept at the top, new rows go below")
    elif not os.path.exists(tracker_state(d)): track(d, "NOTE", "wt.py", "Started recording the hash of this file; changes to the rows above before now cannot be detected", "recorded"); out.append(f"{rel}/TRACKER.md: hash recorded from now on")
    return out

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
    with Registry() as reg: rows = [r for r in reg.active() if not r.get("base_of")]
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
            body = re.sub(r"```.*?```|`[^`\n]*`", "", open(p).read(), flags=re.S)
            if "Pending registration" in body or PLACEHOLDER.search(body) or not [l for l in body.splitlines() if l.strip() and not l.startswith("#")]: bad.append(f"{f}/{x}")
    res("no placeholder-only files", not bad, ", ".join(bad[:8]))
    for f in folders:
        row = next((r for r in rows if r["project"] == f), None); judged = bool(row and (row.get("pr") or row["status"] in ("in review", "merged"))); pr = evidence_problems(os.path.join(PROJECTS_DIR, f), judged)
        if row and judged and os.path.isdir(row["path"]):
            sp = os.path.join(PROJECTS_DIR, f, "evidence", "findings.json"); cs = json.load(open(sp))["cases"] if os.path.exists(sp) else []; fp = fingerprint(row["path"])
            old = [c["id"] for c in cs if (c.get("after") or {}).get("got") and c["after"]["code"] != fp]
            if old: pr.append(f"the code changed after the `after` result of {', '.join(old)}: run wt.py fresh + wt.py api --phase after again")
        res(f"evidence {f.split('--')[0]}: findings only, real API cases before and after", not pr, "; ".join(pr))
        pr = tracker_problems(os.path.join(PROJECTS_DIR, f), judged)
        res(f"tracker {f.split('--')[0]}: append-only history intact, test plan matches it", not pr, "; ".join(pr))
    art = [r["path"] for r in rows if any(os.path.exists(os.path.join(r["path"], x)) for x in ("projects", "agent-control", "EVIDENCE.md", "evidence_tracking_log.md", "STATUS.md"))]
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
    loose = []
    for r in rows:
        if not r.get("pr"): continue
        try: pv = load_pr(r["pr"]); began = pv["rounds"] or found(pv) or r["status"] == "merged"; b = review_problems(pv) if began else []
        except GhError as e: b = [f"Evidence unavailable — {e} — run gh auth status"]
        if b: loose.append(f"{r['pr']}: {'; '.join(b)}")
    res("every review round has a summary and every finding its own thread", not loose, " | ".join(loose))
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
    def many(name):
        out = []
        while name in a: out.append(opt(name))
        return out
    def joined(w): return w[0] if len(w) == 1 else shlex.join(w)   # keeps quoted words such as -k "a and b" together
    cmd = a.pop(0)
    if cmd == "evidence":
        command = None
        if "--" in a: i = a.index("--"); command = joined(a[i + 1:]); del a[i:]
        kw = dict(role=opt("--role", os.environ.get("WT_ROLE", "unknown")), note=opt("--note"), source=opt("--source"),
                  observation=opt("--observation"), confidence=opt("--confidence"), implication=opt("--implication"), expect=opt("--expect"), test=opt("--test"))
        if kw["test"] and not kw["expect"]: sys.exit("--test needs --expect fail|pass: without it the run has no verdict")
        if kw["expect"] not in (None, "fail", "pass"): sys.exit("--expect is fail (the test should show the bug) or pass")
        if len(a) < 2 or (command is None and kw["note"] is None): sys.exit(__doc__)
        evidence(a[0], " ".join(a[1:]), command, **kw)
    elif cmd == "api":
        command = None
        if "--" in a: i = a.index("--"); command = joined(a[i + 1:]); del a[i:]
        kw = dict(phase=opt("--phase"), case=opt("--case"), expects=many("--expect"), why=opt("--why"), step_only=flag("--step"), service=opt("--service"), role=opt("--role", os.environ.get("WT_ROLE", "Tester")), headers=many("-H"), data=opt("-d"), no_api=opt("--no-api"), test=opt("--test"))
        if kw["phase"] not in ("before", "after") or not kw["case"] or len(a) != (1 if command else 3): sys.exit(__doc__)
        if command and not kw["no_api"]: sys.exit("a command instead of a request needs --no-api \"<why there is no endpoint for this>\"")
        if not command and not (re.fullmatch(r"[A-Z]+", a[1]) and a[2].startswith("/")): sys.exit("give METHOD /path, e.g. GET /contacts/1")
        api(a[0], method=None if command else a[1], path=None if command else a[2], command=command, **kw)
    elif cmd == "fresh":
        phase = opt("--phase")
        if len(a) != 1 or phase not in ("before", "after"): sys.exit(__doc__)
        fresh(a[0], phase)
    elif cmd == "track":
        kw = dict(typ=opt("--type"), result=opt("--result"), links=opt("--links"), test=opt("--test"), commit=opt("--commit"), corrects=opt("--corrects"), by=opt("--who", who()))
        if len(a) < 2: sys.exit(__doc__)
        track_cmd(a[0], text=" ".join(a[1:]), **kw)
    elif cmd == "finding":
        kw = dict(logs=opt("--log"), code=opt("--code"), replace=opt("--replace"))
        if len(a) != 3: sys.exit(__doc__)
        finding(a[0], a[1], a[2], **kw)
    elif cmd == "suite":
        command = TEST_CMD
        if "--" in a: i = a.index("--"); command = joined(a[i + 1:]); del a[i:]
        if len(a) != 1: sys.exit(__doc__)
        suite(a[0], command)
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
    elif cmd in ("review-post", "review-reply", "review-check"):
        rnd = opt("--round"); dry = flag("--dry-run"); rep = opt("--replaces"); rsl = flag("--resolve")
        if len(a) != {"review-post": 2, "review-reply": 3, "review-check": 1}[cmd]: sys.exit(__doc__)
        try:
            if cmd == "review-post": review_post(a[0], a[1], rnd, dry, rep)
            elif cmd == "review-reply": review_reply(a[0], a[1], a[2], rsl)
            elif not review_check(a[0]): sys.exit(1)
        except GhError as e: sys.exit(f"{e}\nRun the same command again after fixing it: nothing is posted twice.")
    elif cmd == "sync-kit":
        if not a: sys.exit(__doc__)
        sync_kit(a[0])
    elif cmd == "migrate": sys.exit(0 if migrate(opt("--from")) else 1)
    elif cmd == "base": print(base_ref())
    elif cmd == "check": sys.exit(0 if check() else 1)
    else: sys.exit(__doc__)
