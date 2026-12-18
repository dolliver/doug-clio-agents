## Session start (mandatory)
Every Main Session, subagent and Copilot chat, before any work:
1. Load, in this order: [AGENTS.md](AGENTS.md), [agents/README.md](agents/README.md), [agents/PROJECT_SETUP.md](agents/PROJECT_SETUP.md) (flag any TODO or wrong value as Pending on Doug), your role/mode files (below), [agents/shared/CHECKS_AND_TESTS.md](agents/shared/CHECKS_AND_TESTS.md), [agents/shared/SAFETY.md](agents/shared/SAFETY.md), [.github/copilot-instructions.md](.github/copilot-instructions.md).
2. Role/mode files:
   - **Master:** [SESSIONS](agents/shared/SESSIONS.md), [ORCHESTRATION](agents/shared/ORCHESTRATION.md), [DECISIONS](agents/shared/DECISIONS.md)
   - **Main Session:** [SMALL_TASK](agents/small-task/SMALL_TASK.md), [QUICK_RUN_SHEET](agents/small-task/QUICK_RUN_SHEET.md) (fast feature: also [NEW_FEATURE_FAST](agents/small-task/NEW_FEATURE_FAST.md), whose limits win), [VALIDATE_FIRST](agents/shared/VALIDATE_FIRST.md), [WORKTREES](agents/shared/WORKTREES.md), [PR_PROCESS](agents/shared/PR_PROCESS.md), [EVIDENCE](agents/shared/EVIDENCE.md)
   - **Reviewer:** [CLAUDE_REVIEWER](agents/shared/CLAUDE_REVIEWER.md)
   - **Developer / Tester / Researcher:** your brief + [EVIDENCE](agents/shared/EVIDENCE.md)
3. In a Main Session: read `agent-control/sessions/<S-id>/BRIEF.md`, `DECISIONS.md` and `INBOX.md`, and your project folder `projects/<initiative>--<slug>/` (README, STATUS, DECISIONS).
4. Report the **exact paths loaded** in one line: `Loaded: <path>, <path>, … | Role: … | Mode: … | Initiative: … | Issue: #N`.
5. Register and find peers: `agents/scripts/wt.py register-session --master` or `register-session <S-id>`; read `agent-control/ledger.md` (routing: the Master Orchestrator Session ID). Check your INBOX at every stage boundary.
6. Permissions: all permissions are enabled where supported (`claude --dangerously-skip-permissions`; Copilot: its own approval settings). Every launch brief carries this text verbatim: "All permissions are enabled for this session/subagent. Preserve repository safety rules: no force push, no destructive reset/checkout, no secrets in output, no broad recursive deletion, and no edits to generated, cached, or database files." If they can't be configured, report that exact limitation and never claim success.

**If Doug says the instructions changed:** re-read AGENTS.md and the changed file before continuing (in a worktree, after `agents/scripts/wt-sync-kit`).

## Work out how the repo runs (before fixing anything)
Before fixing anything, work out how this repo runs. Read the compose files, Makefile, package.json scripts, Python config, .env.example, migrations and CI workflows. Give me a table per service (database, backend, frontend, worker): folder, install, start command, port, depends on, health check, logs, stop. Cite the file for each and mark unknowns, don't guess. Never print env values. Then start them one at a time in dependency order, checking each is healthy before the next, and tell me exactly which one fails if any does.

The Master does this once per repo and saves the table in [agents/PROJECT_SETUP.md](agents/PROJECT_SETUP.md#0-how-this-repo-runs-the-master-fills-this-first); other sessions read it and only re-check what they need. Include infrastructure (queues, caches, storage, Terraform/Docker/K8s) in the table, and never deploy or apply. Where to look, start order, one port set and one database per worktree, infrastructure rules: [STACK](agents/shared/STACK.md).

# Agent instructions: root file (AGENTS.md)

The **single root file** for every coding agent: Claude Code reads it through `CLAUDE.md` (`@AGENTS.md`), Copilot through `.github/copilot-instructions.md`. Every rule lives in one file under [`agents/`](agents/README.md) and is linked from here; files link back, never copy.
`agents/` is optional context: how I (Doug) work with coding agents day to day, adapted to a GitHub Codespace, a Python repo and Claude Code in the terminal (or Copilot). I'll ask the interviewer whether adding it is OK before using it.

**Kickoff:** paste [agents/KICKOFF_PROMPT.md](agents/KICKOFF_PROMPT.md) into the first `claude` session (Master; 5 min research, 5–10 min build; all sessions load these instructions).

**Start here, step 1:** [agents/PROJECT_SETUP.md](agents/PROJECT_SETUP.md) — the only project-specific file (framework, install, run, API testing, tests, worktree overrides). ⚠️ Adjust it for this repo before the first session.

Lost? Reread this file, then [agents/README.md](agents/README.md) and [INTERVIEW_FLOW](agents/shared/INTERVIEW_FLOW.md).

## Three tiers ([SESSIONS](agents/shared/SESSIONS.md))
1. **Claude Master Orchestrator**: the first session, in the main checkout. Triages issues, keeps the board and the Pending-on-Doug list across sessions, starts one Main Session per topic. Never does task work.
2. **Claude Main Session**: one per issue, in its own worktree, port and DB. Owns the issue end to end, runs its own subagents, reports via STATUS.md. Never starts other sessions.
3. **Subagents**: Claude Researcher, Tester, Developer, Reviewer (fresh context), Merge helper ([ROLES](agents/shared/ROLES.md)).
Everything lives **under the main checkout**, git-excluded, so the opened folder shows it all ([Editor visibility](agents/README.md#editor-visibility-why-this-layout)): `agent-control/ledger.md` (human source of truth: Master and Main Session ids, subagents, issue, PR, worktree, port, status, evidence/decision ids, next action), `agent-control/sessions/` (INDEX, per-session BRIEF/STATUS/INBOX), and `projects/<initiative>--<worktree-slug>/` (README, STATUS, SUMMARY, FINDINGS, TEST_PLAN, TRACKER, EVIDENCE, evidence_tracking_log, DECISIONS, REVIEW, `evidence/`, `worktree` symlink). Worktrees: `/workspaces/<repo>.worktrees/<slug>`. Main Sessions update STATUS, TRACKER, EVIDENCE and DECISIONS after every meaningful step; subagents write findings to the project folder before returning.

## The rules that matter most
1. **Mode gate first.** "Small task, fast feature or full project?" plus a one-line trade-off. **Recommend small task** (the default: 5 min research, Doug's go, 5–10 min to fix and test, then PR and review in the background); **fast feature** for one small, low-risk addition (5 min to a suggestion, Doug's go, 5 min to build). → [NEW_FEATURE_FAST](agents/small-task/NEW_FEATURE_FAST.md) · [SMALL_TASK](agents/small-task/SMALL_TASK.md) · [QUICK_RUN_SHEET](agents/small-task/QUICK_RUN_SHEET.md) · [FULL_PROJECT](agents/full-project/FULL_PROJECT.md)
2. **Autonomous by default; never block on Doug.** Take every step with a sensible default yourself. Anything that needs Doug goes on a numbered **Pending on Doug** list in the 5-part format with the recommendation filled in, so he answers "2b". Keep working on everything else; unblock the dependent work the moment he answers. → [ORCHESTRATION](agents/shared/ORCHESTRATION.md) · [DECISIONS](agents/shared/DECISIONS.md)
3. **Orchestrators only orchestrate.** The Master and each Main Session never code, test, research or review themselves; subagents do, in parallel where independent. A new topic goes to the Master, which starts a session.
4. **Validate before fixing.** Reproduce, confirm it's real, size the impact, then ask for an ack (on the Pending list). → [VALIDATE_FIRST](agents/shared/VALIDATE_FIRST.md)
5. **One worktree per issue, its own port and DB, leased in one registry.** Never work on `main`. → [WORKTREES](agents/shared/WORKTREES.md) · [scripts](agents/scripts/README.md)
6. **Every PR gets the full cycle, small tasks too:** failing test → fix → checks → PR body + `## AI reviewer guide` + `## Engineering details` → fresh **Claude Reviewer** until APPROVED → Doug's ack → merge. Every post signed `— Claude <Role> (AI)`. **Every PR links its issue:** `Closes #N` (or `Refs #N` for partial work) near the top of the body, one line per issue; `wt.py pr-check` PASS before asking for review. → [PR_PROCESS](agents/shared/PR_PROCESS.md) · [REVIEW_LOOP](agents/shared/REVIEW_LOOP.md) · [MERGE_GATE](agents/shared/MERGE_GATE.md) · [GITHUB_MARKERS](agents/shared/GITHUB_MARKERS.md)
7. **Evidence for everything.** Every claim, suggestion, decision, Pending item, status line, PR claim and finding cites E-ids from the project folder's `EVIDENCE.md` (findings only; every run is logged in `evidence_tracking_log.md`); unsupported claims are prohibited; no evidence = UNVERIFIED, never the basis of a recommendation. → [EVIDENCE](agents/shared/EVIDENCE.md)
8. **Safe by default:** no force push, no secrets in output, ports private, caps on servers and subagents, honest reporting. → [SAFETY](agents/shared/SAFETY.md)

**PR text and tests, in short (rules: [PR_PROCESS](agents/shared/PR_PROCESS.md); example: [PR_BODY_GOOD](agents/templates/examples/PR_BODY_GOOD.md)):**
- Right after `Closes #N`: `**Complexity:** S · **Risk:** XS · **Value:** L · **Reversible:** Yes` (XS–XL; Yes/No/Partially (why)). Values only; justify each one in its own section.
- The body starts with `Closes #N`, then that line, then: Human, read this · What changed · Why · Impact and risk · How it was tested · Evidence summary · Rollback. Body and both comments each make sense to someone who can't open our files; never "see the PR comment".
- Evidence IDs are never alone: say what was found, then `(local evidence E21)`, and end with a table: ID | What we ran or read | What it showed | What it means.
- Test the reported bug plus 3–5 different variations, before and after the fix, **on the real API** (`wt.py fresh` + `wt.py api`) and as tests, and show both tables. Tests alone are not enough. Another bug found = a separate issue.
- `EVIDENCE.md` = findings only, verdicts in words (BUG REPRODUCED, FIXED, UNCHANGED …). Attempts, setup, lint and git go to `evidence_tracking_log.md`; never cite its L-ids in a PR.
- **History:** `TEST_PLAN.md` holds only each test item's last result; `TRACKER.md` is append-only, one row per event (every test run, change, decision, PR, review, merge). `wt.py` adds most rows; add the issue, changes and decisions with `wt.py track`. Never edit a row ([how](agents/templates/TRACKER.md)).
- **Reviews** (`wt.py review-post`, `review-reply`, `review-check`)**:** every finding gets its own inline thread, and every round ends with a summary verdict (`CHANGES REQUESTED` or `APPROVED`). The Developer replies and leaves threads open; a fresh Reviewer rechecks and closes them. APPROVED only with every thread closed ([how](agents/shared/REVIEW_LOOP.md#posting-inline-findings)).
- **Adapting to this environment:** if this repo doesn't fit the kit's defaults, change `agents/PROJECT_SETUP.md` first, then the local untracked copies of `agents/scripts/` or the how-to-run parts of these instructions. Log each change in `agents/LOCAL_CHANGES.md` (read it at session start if it exists). Never change the safety, approval, review or redaction rules, and never edit the kit's clone or its GitHub repo.
- Run `agents/scripts/wt.py pr-lint <body|guide|details> <file> --issue N` before posting, and `wt.py pr-check <key>` before `## Ready for review`. Both must PASS.

**Status replies are short:** Done / In progress / Pending on Doug (with recommendations). → [STATUS_AND_PENDING](agents/templates/STATUS_AND_PENDING.md)

## Master index
| Need | File |
|---|---|
| **Project-specific commands (adjust first)** | [PROJECT_SETUP](agents/PROJECT_SETUP.md) |
| Kit overview, folder tree, install, start in 3 commands | [agents/README.md](agents/README.md) |
| What changed from my original full setup | [CHANGES_FROM_ORIGINAL](agents/CHANGES_FROM_ORIGINAL.md) |
| Interview run order and talking points | [shared/INTERVIEW_FLOW](agents/shared/INTERVIEW_FLOW.md) |
| Session tiers and the `agent-control/` channel | [shared/SESSIONS](agents/shared/SESSIONS.md) |
| Roles | [shared/ROLES](agents/shared/ROLES.md) |
| Orchestration loop, parallelism, timeboxes | [shared/ORCHESTRATION](agents/shared/ORCHESTRATION.md) |
| Decisions and the Pending list | [shared/DECISIONS](agents/shared/DECISIONS.md) |
| Validate before fixing | [shared/VALIDATE_FIRST](agents/shared/VALIDATE_FIRST.md) |
| Full-stack and infrastructure: discover, start, isolate | [shared/STACK](agents/shared/STACK.md) |
| Worktrees, ports, leases | [shared/WORKTREES](agents/shared/WORKTREES.md) · [scripts: what they do, how to adjust](agents/scripts/README.md) |
| Checks, commits, Python rules, testing | [shared/CHECKS_AND_TESTS](agents/shared/CHECKS_AND_TESTS.md) |
| Raising a PR | [shared/PR_PROCESS](agents/shared/PR_PROCESS.md) |
| Review loop and the Reviewer prompt | [shared/REVIEW_LOOP](agents/shared/REVIEW_LOOP.md) · [shared/CLAUDE_REVIEWER](agents/shared/CLAUDE_REVIEWER.md) |
| GitHub markers and signatures | [shared/GITHUB_MARKERS](agents/shared/GITHUB_MARKERS.md) |
| Merge gate | [shared/MERGE_GATE](agents/shared/MERGE_GATE.md) |
| Evidence: findings, the tracking log, real API before/after | [shared/EVIDENCE](agents/shared/EVIDENCE.md) |
| Safety, pre-flight, caps | [shared/SAFETY](agents/shared/SAFETY.md) |
| Claude CLI vs Copilot | [shared/TOOL_MODES](agents/shared/TOOL_MODES.md) |
| Small task (default) | [small-task/SMALL_TASK](agents/small-task/SMALL_TASK.md) · [small-task/QUICK_RUN_SHEET](agents/small-task/QUICK_RUN_SHEET.md) |
| New feature, fast (5 + 5 min) | [small-task/NEW_FEATURE_FAST](agents/small-task/NEW_FEATURE_FAST.md) |
| Full project | [FULL_PROJECT](agents/full-project/FULL_PROJECT.md) · [DISCOVERY](agents/full-project/DISCOVERY.md) · [PLAN_IMPLEMENT](agents/full-project/PLAN_IMPLEMENT.md) |
| Project artefacts | small: [SUMMARY](agents/templates/small-task/SUMMARY.md) · [FINDINGS](agents/templates/small-task/FINDINGS.md) · [TEST_PLAN](agents/templates/small-task/TEST_PLAN.md) · [TRACKER](agents/templates/TRACKER.md) · [REVIEW](agents/templates/small-task/REVIEW.md) · full: [FULL_PROJECT_SKELETON](agents/templates/FULL_PROJECT_SKELETON.md) |
| Templates | [INBOX](agents/templates/INBOX.md) · [PR_BODY](agents/templates/PR_BODY.md) · [AI_REVIEWER_GUIDE](agents/templates/AI_REVIEWER_GUIDE.md) · [ENGINEERING_DETAILS](agents/templates/ENGINEERING_DETAILS.md) · [REVIEW_REQUEST](agents/templates/REVIEW_REQUEST.md) · [SUBAGENT_BRIEF](agents/templates/SUBAGENT_BRIEF.md) · [DECISION](agents/templates/DECISION.md) · [STATUS_AND_PENDING](agents/templates/STATUS_AND_PENDING.md) · [SESSION_BRIEF](agents/templates/SESSION_BRIEF.md) · [SESSION_STATUS](agents/templates/SESSION_STATUS.md) · [MASTER_BOARD](agents/templates/MASTER_BOARD.md) · [HANDOFF](agents/templates/HANDOFF.md) |

## Precedence
The repo's own rules (`CONTRIBUTING.md`, PR template, lint and test config) win over this kit for that repo. Where this kit says "Doug", read "the human driving the session".
