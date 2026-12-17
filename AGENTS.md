## Session start (mandatory)
Every new session, subagent and Copilot chat, before any work:
1. Read [agents/README.md](agents/README.md) (structure and summary).
2. Read [agents/PROJECT_SETUP.md](agents/PROJECT_SETUP.md) and flag any TODO or wrong-looking value (Pending on Doug).
3. Read the rule files for your role and mode:
   - **Master:** [SESSIONS](agents/shared/SESSIONS.md), [ORCHESTRATION](agents/shared/ORCHESTRATION.md), [DECISIONS](agents/shared/DECISIONS.md)
   - **Main Session:** [SMALL_TASK](agents/small-task/SMALL_TASK.md), [QUICK_RUN_SHEET](agents/small-task/QUICK_RUN_SHEET.md), [VALIDATE_FIRST](agents/shared/VALIDATE_FIRST.md), [WORKTREES](agents/shared/WORKTREES.md), [PR_PROCESS](agents/shared/PR_PROCESS.md)
   - **Reviewer:** [CLAUDE_REVIEWER](agents/shared/CLAUDE_REVIEWER.md) (the review checklist)
   - **Developer / Tester / Researcher:** your brief, plus [CHECKS_AND_TESTS](agents/shared/CHECKS_AND_TESTS.md) and [SAFETY](agents/shared/SAFETY.md)
4. In a session: read your `BRIEF.md`, `STATUS.md` and `DECISIONS.md` in `/workspaces/wt/_control/sessions/<id>/`.
5. Confirm in one line: `Read: … | Role: … | Mode: …`.
6. Register in the LEDGER and find your peers: `agents/scripts/wt.py register-session --master` or `register-session <S-id>`; read `/workspaces/wt/_control/LEDGER.md`. Check your INBOX (`sessions/<S-id>/INBOX.md`, Master: `sessions/MASTER/INBOX.md`) at every stage boundary ([SESSIONS](agents/shared/SESSIONS.md)).

**If Doug says the instructions changed:** re-read AGENTS.md and the changed file before continuing (in a worktree, after `agents/scripts/wt-sync-kit`).

# Agent instructions: root file (AGENTS.md)

The **single root file** for every coding agent: Claude Code reads it through `CLAUDE.md` (`@AGENTS.md`), Copilot through `.github/copilot-instructions.md`. Every rule lives in one file under [`agents/`](agents/README.md) and is linked from here; files link back, never copy.
`agents/` is optional context: how I (Doug) work with coding agents day to day, adapted to a GitHub Codespace, a Python repo and Claude Code in the terminal (or Copilot). I'll ask the interviewer whether adding it is OK before using it.

**Kickoff:** paste [agents/KICKOFF_PROMPT.md](agents/KICKOFF_PROMPT.md) into the first `claude` session (Master; 5-minute stages; all sessions load these instructions).

**Start here, step 1:** [agents/PROJECT_SETUP.md](agents/PROJECT_SETUP.md) — the only project-specific file (framework, install, run, API testing, tests, worktree overrides). ⚠️ Adjust it for this repo before the first session.

Lost? Reread this file, then [agents/README.md](agents/README.md) and [INTERVIEW_FLOW](agents/shared/INTERVIEW_FLOW.md).

## Three tiers ([SESSIONS](agents/shared/SESSIONS.md))
1. **Claude Master Orchestrator**: the first session, in the main checkout. Triages issues, keeps the board and the Pending-on-Doug list across sessions, starts one Main Session per topic. Never does task work.
2. **Claude Main Session**: one per issue, in its own worktree, port and DB. Owns the issue end to end, runs its own subagents, reports via STATUS.md. Never starts other sessions.
3. **Subagents**: Claude Researcher, Tester, Developer, Reviewer (fresh context), Merge helper ([ROLES](agents/shared/ROLES.md)).
Coordination is files in `/workspaces/wt/_control/` (outside the repo), led by **`LEDGER.md`** (Master and session ids, worktrees, ports, PIDs, subagents, status), plus INBOX files per session, leases, board, session briefs and status. Task artefacts live in the **main checkout's `projects/`** (git-excluded): one folder per task named after its S-id, worktree and branch (summary, findings, test plan, reviews, evidence), all visible in one place.

## The rules that matter most
1. **Mode gate first.** "Small task or full project?" plus a one-line trade-off. **Recommend small task** (the default). → [SMALL_TASK](agents/small-task/SMALL_TASK.md) · [QUICK_RUN_SHEET](agents/small-task/QUICK_RUN_SHEET.md) · [FULL_PROJECT](agents/full-project/FULL_PROJECT.md)
2. **Autonomous by default; never block on Doug.** Take every step with a sensible default yourself. Anything that needs Doug goes on a numbered **Pending on Doug** list in the 5-part format with the recommendation filled in, so he answers "2b". Keep working on everything else; unblock the dependent work the moment he answers. → [ORCHESTRATION](agents/shared/ORCHESTRATION.md) · [DECISIONS](agents/shared/DECISIONS.md)
3. **Orchestrators only orchestrate.** The Master and each Main Session never code, test, research or review themselves; subagents do, in parallel where independent. A new topic goes to the Master, which starts a session.
4. **Validate before fixing.** Reproduce, confirm it's real, size the impact, then ask for an ack (on the Pending list). → [VALIDATE_FIRST](agents/shared/VALIDATE_FIRST.md)
5. **One worktree per issue, its own port and DB, leased in one registry.** Never work on `main`. → [WORKTREES](agents/shared/WORKTREES.md) · [scripts](agents/scripts/README.md)
6. **Every PR gets the full cycle, small tasks too:** failing test → fix → checks → PR body (leaders/PMs) + `## AI reviewer guide` + `## Engineering details` → fresh **Claude Reviewer** until APPROVED → Doug's ack → merge. Every post signed `— Claude <Role> (AI)`. → [PR_PROCESS](agents/shared/PR_PROCESS.md) · [REVIEW_LOOP](agents/shared/REVIEW_LOOP.md) · [MERGE_GATE](agents/shared/MERGE_GATE.md) · [GITHUB_MARKERS](agents/shared/GITHUB_MARKERS.md)
7. **Evidence for everything.** Every claim, suggestion, decision, Pending item, status line, PR claim and finding cites E-ids from the task's `EVIDENCE.md` (`wt.py evidence`); no evidence = UNVERIFIED, never the basis of a recommendation. → [EVIDENCE](agents/shared/EVIDENCE.md)
8. **Safe by default:** no force push, no secrets in output, ports private, caps on servers and subagents, honest reporting. → [SAFETY](agents/shared/SAFETY.md)

**Status replies are short:** Done / In progress / Pending on Doug (with recommendations). → [STATUS_AND_PENDING](agents/templates/STATUS_AND_PENDING.md)

## Master index
| Need | File |
|---|---|
| **Project-specific commands (adjust first)** | [PROJECT_SETUP](agents/PROJECT_SETUP.md) |
| Kit overview, folder tree, install, start in 3 commands | [agents/README.md](agents/README.md) |
| What changed from my original full setup | [CHANGES_FROM_ORIGINAL](agents/CHANGES_FROM_ORIGINAL.md) |
| Interview run order and talking points | [shared/INTERVIEW_FLOW](agents/shared/INTERVIEW_FLOW.md) |
| Session tiers and the `_control/` channel | [shared/SESSIONS](agents/shared/SESSIONS.md) |
| Roles | [shared/ROLES](agents/shared/ROLES.md) |
| Orchestration loop, parallelism, timeboxes | [shared/ORCHESTRATION](agents/shared/ORCHESTRATION.md) |
| Decisions and the Pending list | [shared/DECISIONS](agents/shared/DECISIONS.md) |
| Validate before fixing | [shared/VALIDATE_FIRST](agents/shared/VALIDATE_FIRST.md) |
| Worktrees, ports, leases | [shared/WORKTREES](agents/shared/WORKTREES.md) · [scripts/README](agents/scripts/README.md) |
| Checks, commits, Python rules, testing | [shared/CHECKS_AND_TESTS](agents/shared/CHECKS_AND_TESTS.md) |
| Raising a PR | [shared/PR_PROCESS](agents/shared/PR_PROCESS.md) |
| Review loop and the Reviewer prompt | [shared/REVIEW_LOOP](agents/shared/REVIEW_LOOP.md) · [shared/CLAUDE_REVIEWER](agents/shared/CLAUDE_REVIEWER.md) |
| GitHub markers and signatures | [shared/GITHUB_MARKERS](agents/shared/GITHUB_MARKERS.md) |
| Merge gate | [shared/MERGE_GATE](agents/shared/MERGE_GATE.md) |
| Evidence log and E-ids | [shared/EVIDENCE](agents/shared/EVIDENCE.md) |
| Safety, pre-flight, caps | [shared/SAFETY](agents/shared/SAFETY.md) |
| Claude CLI vs Copilot | [shared/TOOL_MODES](agents/shared/TOOL_MODES.md) |
| Small task (default) | [small-task/SMALL_TASK](agents/small-task/SMALL_TASK.md) · [small-task/QUICK_RUN_SHEET](agents/small-task/QUICK_RUN_SHEET.md) |
| Full project | [FULL_PROJECT](agents/full-project/FULL_PROJECT.md) · [DISCOVERY](agents/full-project/DISCOVERY.md) · [PLAN_IMPLEMENT](agents/full-project/PLAN_IMPLEMENT.md) |
| Project artefacts | small: [SUMMARY](agents/templates/small-task/SUMMARY.md) · [FINDINGS](agents/templates/small-task/FINDINGS.md) · [TEST_PLAN](agents/templates/small-task/TEST_PLAN.md) · [REVIEW](agents/templates/small-task/REVIEW.md) · full: [FULL_PROJECT_SKELETON](agents/templates/FULL_PROJECT_SKELETON.md) |
| Templates | [INBOX](agents/templates/INBOX.md) · [PR_BODY](agents/templates/PR_BODY.md) · [AI_REVIEWER_GUIDE](agents/templates/AI_REVIEWER_GUIDE.md) · [ENGINEERING_DETAILS](agents/templates/ENGINEERING_DETAILS.md) · [REVIEW_REQUEST](agents/templates/REVIEW_REQUEST.md) · [SUBAGENT_BRIEF](agents/templates/SUBAGENT_BRIEF.md) · [DECISION](agents/templates/DECISION.md) · [STATUS_AND_PENDING](agents/templates/STATUS_AND_PENDING.md) · [SESSION_BRIEF](agents/templates/SESSION_BRIEF.md) · [SESSION_STATUS](agents/templates/SESSION_STATUS.md) · [MASTER_BOARD](agents/templates/MASTER_BOARD.md) · [HANDOFF](agents/templates/HANDOFF.md) · [TRACKER](agents/templates/TRACKER.md) |

## Precedence
The repo's own rules (`CONTRIBUTING.md`, PR template, lint and test config) win over this kit for that repo. Where this kit says "Doug", read "the human driving the session".
