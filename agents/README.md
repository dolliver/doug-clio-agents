# agents/: the kit

Back to [AGENTS.md](../AGENTS.md).

## Summary
A portable way of working with coding agents, from my real process, tuned for a fast, timeboxed session on a Python repo in a Codespace. **Three tiers:** a **Claude Master Orchestrator** triages issues, keeps the board and the Pending-on-Doug list, and starts one **Claude Main Session** per issue; each Main Session runs **subagents** (Claude Researcher, Tester, Developer, Merge helper, and a fresh-context **Claude Reviewer**). Every task starts with the **mode gate** (small task, the default, or full project with discovery, plan, tracker and hand-over). Issues are **validated first** (reproduce, impact) and fixed only after an **ack**; decisions queue as numbered 5-part items with a recommendation, so work never blocks on me. Each issue gets its **own worktree, port and DB**, leased in one registry (`agent-control/`, git-excluded). Every PR has a **body any reader understands** plus two engineering comments (**AI reviewer guide**, **Engineering details**), goes through **Developer ↔ Reviewer rounds** until APPROVED, and merges only through the **merge gate** (my ack). Works with the **Claude Code CLI** (default) or **GitHub Copilot** ([TOOL_MODES](shared/TOOL_MODES.md)).

## Folder tree
```
doug-clio-agents/   (repo side: copied to the target repo ROOT)
  .claude/settings.json                      optional permissions: allow safe commands, deny force push etc.
  .github/copilot-instructions.md            Copilot entry: follow AGENTS.md + 5 rules inline
  .github/prompts/quick-task.prompt.md       Copilot prompt file: run one issue (if available)
  .github/prompts/review.prompt.md           Copilot prompt file: fresh review (if available)
  .github/prompts/triage.prompt.md           Copilot prompt file: triage issues (if available)
  AGENTS.md                                  THE root file: tiers, key rules, master index
  CLAUDE.md                                  one line: @AGENTS.md (Claude Code import)
  README.md                                  GitHub landing page: what, install, start
  agents/CHANGES_FROM_ORIGINAL.md           KEPT / ADJUSTED / REMOVED vs the original setup
  agents/KICKOFF_PROMPT.md                   prompt to paste into the first (Master) session
  agents/PROJECT_SETUP.md                    ⚠️ the only project-specific file: build, run, API, tests, wt overrides
  agents/README.md                           this file: summary, tree, install, start
  agents/PROMPTS.md                          start sheet: every prompt to paste, in order
  agents/INSTALL_PROMPT.md                   paste-in prompt: install or update the kit
  agents/full-project/DISCOVERY.md           discovery phase
  agents/full-project/FULL_PROJECT.md        initiative files, IDs, briefs, hand-over
  agents/full-project/PLAN_IMPLEMENT.md      plan, implement, test, close
  agents/scripts/README.md                   what each script does, how to adjust it to a repo, manual equivalents
  agents/scripts/install-kit.sh              install into a repo (--repo) or user-level (--user)
  agents/scripts/wt-down                     stop, remove, release; --all = kill switch
  agents/scripts/wt-status                   print leases; --set status
  agents/scripts/wt-sync-kit                 re-copy kit edits into running worktrees
  agents/scripts/wt-up                       lease port, create worktree, set up, start server
  agents/scripts/wt.py                       lease registry + worktree/server lifecycle (caps at top)
  agents/shared/CHECKS_AND_TESTS.md          checks, commits, Python rules, testing with evidence
  agents/shared/CLAUDE_REVIEWER.md           Reviewer prompt: checklist, P1–P3, verdict
  agents/shared/DECISIONS.md                 5-part decisions, Pending on Doug
  agents/shared/EVIDENCE.md                  findings vs tracking log; verdicts; real API before/after
  agents/shared/GITHUB_MARKERS.md            markers, priorities, role signatures
  agents/shared/INTERVIEW_FLOW.md            60–90 min run order + talking points
  agents/shared/MERGE_GATE.md                APPROVED + CI + Doug's ack → merge
  agents/shared/ORCHESTRATION.md             autonomous loop, parallelism, timeboxes
  agents/shared/PR_PROCESS.md                PR quality bar, body + 2 comments, lint → post → check
  agents/shared/REVIEW_LOOP.md               Developer ↔ fresh Reviewer rounds
  agents/shared/ROLES.md                     Claude roles and what each never does
  agents/shared/SAFETY.md                    pre-flight, git, secrets, caps, ports, honesty
  agents/shared/SESSIONS.md                  3 tiers; agent-control/ channel; starting sessions
  agents/shared/STACK.md                     full-stack + infrastructure: discover, start order, isolation
  agents/shared/TOOL_MODES.md                Claude CLI vs Copilot + mapping table
  agents/shared/VALIDATE_FIRST.md            reproduce, impact, perspective, ack
  agents/shared/WORKTREES.md                 latest main, worktrees, ports, DBs, lease registry
  agents/small-task/NEW_FEATURE_FAST.md      one small feature: 5 min to a suggestion, 5 min to build
  agents/small-task/QUICK_RUN_SHEET.md       one-screen run sheet + minimal checklist
  agents/small-task/SMALL_TASK.md            the default mode: what's skipped, what never is
  agents/scripts/wt-project                  create/repair a project folder `<initiative>--<slug>` (wt-up does it)
  agents/templates/FULL_PROJECT_SKELETON.md  full-project folder skeleton
  agents/templates/small-task/EVIDENCE.md    small-task: findings only
  agents/templates/small-task/EVIDENCE_TRACKING_LOG.md   small-task: every run, append-only
  agents/templates/examples/EVIDENCE_GOOD.md             worked example: findings
  agents/templates/examples/EVIDENCE_LOG_EXAMPLE.md      worked example: part of the log
  agents/templates/examples/TRACKER_GOOD.md              worked example: the history of one fix
  agents/templates/small-task/FINDINGS.md    small-task: findings table
  agents/templates/small-task/REVIEW.md      small-task: review rounds
  agents/templates/small-task/SUMMARY.md     small-task: one-screen summary
  agents/templates/small-task/TEST_PLAN.md   test items + last result of each
  agents/templates/AI_REVIEWER_GUIDE.md      comment 1 (engineering)
  agents/templates/DECISION.md               5-part decision
  agents/templates/ENGINEERING_DETAILS.md    comment 2 (engineering)
  agents/templates/HANDOFF.md                full project: live hand-over
  agents/templates/INBOX.md                  INBOX format and rules
  agents/templates/MASTER_BOARD.md           Master board
  agents/templates/PR_BODY.md                PR body template
  agents/templates/REVIEW_REQUEST.md         whole prompt for a fresh Reviewer
  agents/templates/examples/PR_BODY_GOOD.md  worked example: full PR body for a small fix
  agents/templates/examples/PR_BODY_BAD.md   bad example and why it fails
  agents/templates/examples/AI_REVIEWER_GUIDE_GOOD.md worked example: comment 1
  agents/templates/examples/ENGINEERING_DETAILS_GOOD.md worked example: comment 2
  agents/templates/REVIEW_POSTS.md           Ready for review + verdict: templates and examples
  agents/templates/SESSION_BRIEF.md          Master → Main Session brief
  agents/templates/SESSION_STATUS.md         Main Session → Master status
  agents/templates/STATUS_AND_PENDING.md     status reply + Pending on Doug
  agents/templates/SUBAGENT_BRIEF.md         brief for any subagent
  agents/templates/TRACKER.md                append-only history: format and commands

/workspaces/<repo>/   (main checkout = the opened folder; both folders below are git-excluded via .git/info/exclude)
  projects/INDEX.md                                    one row per initiative: folder link, mode, status
  projects/<initiative>--<worktree-slug>/              e.g. issue-03--issue-03-validation/ (flat; mode is in README.md)
    README.md STATUS.md SUMMARY.md FINDINGS.md TEST_PLAN.md TRACKER.md EVIDENCE.md evidence_tracking_log.md DECISIONS.md REVIEW.md
    evidence/                                          raw outputs (E<n>-<slug>.txt)
    worktree -> /workspaces/<repo>.worktrees/<slug>    symlink, visibility only; artefacts never go in the worktree
  agent-control/ledger.md                              THE human source of truth: Master id, Main Session ids, subagents, issue, PR, worktree, port, status, E/D ids, next action
  agent-control/trackers/                              copy and running hash of each TRACKER.md (only wt.py writes it)
  agent-control/leases.json                            machine registry (only wt.py writes it)
  agent-control/BOARD.md                               Master board
  agent-control/sessions/INDEX.md                      every session: label, Claude session id, role, initiative
  agent-control/sessions/<S-id>/                       BRIEF.md, STATUS.md, DECISIONS.md (Doug's answers), INBOX.md
  agent-control/sessions/MASTER/INBOX.md               messages to the Master
/workspaces/<repo>.worktrees/<slug>/   worktree: own branch, venv, .wt/dev.db, private port :8001, :8002 …
```

## Every file
| File | Purpose |
|---|---|
| [.claude/settings.json](../.claude/settings.json) | optional permissions: allow safe commands, deny force push etc. |
| [.github/copilot-instructions.md](../.github/copilot-instructions.md) | Copilot entry: follow AGENTS.md + 5 rules inline |
| [.github/prompts/quick-task.prompt.md](../.github/prompts/quick-task.prompt.md) | Copilot prompt file: run one issue (if available) |
| [.github/prompts/review.prompt.md](../.github/prompts/review.prompt.md) | Copilot prompt file: fresh review (if available) |
| [.github/prompts/triage.prompt.md](../.github/prompts/triage.prompt.md) | Copilot prompt file: triage issues (if available) |
| [AGENTS.md](../AGENTS.md) | THE root file: tiers, key rules, master index |
| [CLAUDE.md](../CLAUDE.md) | one line: @AGENTS.md (Claude Code import) |
| [README.md](../README.md) | GitHub landing page: what, install, start |
| [agents/CHANGES_FROM_ORIGINAL.md](../agents/CHANGES_FROM_ORIGINAL.md) | KEPT / ADJUSTED / REMOVED vs the original setup |
| [agents/KICKOFF_PROMPT.md](../agents/KICKOFF_PROMPT.md) | prompt to paste into the first (Master) session |
| [agents/PROJECT_SETUP.md](../agents/PROJECT_SETUP.md) | ⚠️ the only project-specific file: build, run, API, tests, wt overrides |
| [agents/README.md](../agents/README.md) | this file: summary, tree, install, start |
| [agents/PROMPTS.md](../agents/PROMPTS.md) | start sheet: every prompt to paste, in order |
| [agents/INSTALL_PROMPT.md](../agents/INSTALL_PROMPT.md) | paste-in prompt: install or update the kit |
| [agents/full-project/DISCOVERY.md](../agents/full-project/DISCOVERY.md) | discovery phase |
| [agents/full-project/FULL_PROJECT.md](../agents/full-project/FULL_PROJECT.md) | initiative files, IDs, briefs, hand-over |
| [agents/full-project/PLAN_IMPLEMENT.md](../agents/full-project/PLAN_IMPLEMENT.md) | plan, implement, test, close |
| [agents/scripts/README.md](../agents/scripts/README.md) | what each script does, how to adjust it to a repo, manual equivalents |
| [agents/scripts/install-kit.sh](../agents/scripts/install-kit.sh) | install into a repo (--repo) or user-level (--user) |
| [agents/scripts/wt-down](../agents/scripts/wt-down) | stop, remove, release; --all = kill switch |
| [agents/scripts/wt-status](../agents/scripts/wt-status) | print leases; --set status |
| [agents/scripts/wt-sync-kit](../agents/scripts/wt-sync-kit) | re-copy kit edits into running worktrees |
| [agents/scripts/wt-up](../agents/scripts/wt-up) | lease port, create worktree, set up, start server |
| [agents/scripts/wt.py](../agents/scripts/wt.py) | lease registry + worktree/server lifecycle (caps at top) |
| [agents/shared/CHECKS_AND_TESTS.md](../agents/shared/CHECKS_AND_TESTS.md) | checks, commits, Python rules, testing with evidence |
| [agents/shared/CLAUDE_REVIEWER.md](../agents/shared/CLAUDE_REVIEWER.md) | Reviewer prompt: checklist, P1–P3, verdict |
| [agents/shared/DECISIONS.md](../agents/shared/DECISIONS.md) | 5-part decisions, Pending on Doug |
| [agents/shared/EVIDENCE.md](../agents/shared/EVIDENCE.md) | findings vs tracking log; verdicts; real API before/after |
| [agents/shared/GITHUB_MARKERS.md](../agents/shared/GITHUB_MARKERS.md) | markers, priorities, role signatures |
| [agents/shared/INTERVIEW_FLOW.md](../agents/shared/INTERVIEW_FLOW.md) | 60–90 min run order + talking points |
| [agents/shared/MERGE_GATE.md](../agents/shared/MERGE_GATE.md) | APPROVED + CI + Doug's ack → merge |
| [agents/shared/ORCHESTRATION.md](../agents/shared/ORCHESTRATION.md) | autonomous loop, parallelism, timeboxes |
| [agents/shared/PR_PROCESS.md](../agents/shared/PR_PROCESS.md) | PR quality bar, body + 2 comments, lint → post → check |
| [agents/shared/REVIEW_LOOP.md](../agents/shared/REVIEW_LOOP.md) | Developer ↔ fresh Reviewer rounds |
| [agents/shared/ROLES.md](../agents/shared/ROLES.md) | Claude roles and what each never does |
| [agents/shared/SAFETY.md](../agents/shared/SAFETY.md) | pre-flight, git, secrets, caps, ports, honesty |
| [agents/shared/SESSIONS.md](../agents/shared/SESSIONS.md) | 3 tiers; agent-control/ channel; starting sessions |
| [agents/shared/STACK.md](../agents/shared/STACK.md) | full-stack + infrastructure: discover, start order, isolation |
| [agents/shared/TOOL_MODES.md](../agents/shared/TOOL_MODES.md) | Claude CLI vs Copilot + mapping table |
| [agents/shared/VALIDATE_FIRST.md](../agents/shared/VALIDATE_FIRST.md) | reproduce, impact, perspective, ack |
| [agents/shared/WORKTREES.md](../agents/shared/WORKTREES.md) | latest main, worktrees, ports, DBs, lease registry |
| [agents/small-task/NEW_FEATURE_FAST.md](../agents/small-task/NEW_FEATURE_FAST.md) | one small feature: 5 min to a suggestion, 5 min to build |
| [agents/small-task/QUICK_RUN_SHEET.md](../agents/small-task/QUICK_RUN_SHEET.md) | one-screen run sheet + minimal checklist |
| [agents/small-task/SMALL_TASK.md](../agents/small-task/SMALL_TASK.md) | the default mode: what's skipped, what never is |
| [agents/scripts/wt-project](../agents/scripts/wt-project) | create/repair a project folder `<initiative>--<slug>` (wt-up does it) |
| [agents/templates/FULL_PROJECT_SKELETON.md](../agents/templates/FULL_PROJECT_SKELETON.md) | full-project folder skeleton |
| [agents/templates/small-task/EVIDENCE.md](../agents/templates/small-task/EVIDENCE.md) | small-task: findings only |
| [agents/templates/small-task/EVIDENCE_TRACKING_LOG.md](../agents/templates/small-task/EVIDENCE_TRACKING_LOG.md) | small-task: every run, append-only |
| [agents/templates/examples/EVIDENCE_GOOD.md](../agents/templates/examples/EVIDENCE_GOOD.md) | worked example: findings |
| [agents/templates/examples/EVIDENCE_LOG_EXAMPLE.md](../agents/templates/examples/EVIDENCE_LOG_EXAMPLE.md) | worked example: part of the log |
| [agents/templates/examples/TRACKER_GOOD.md](../agents/templates/examples/TRACKER_GOOD.md) | worked example: the history of one fix |
| [agents/templates/small-task/FINDINGS.md](../agents/templates/small-task/FINDINGS.md) | small-task: findings table |
| [agents/templates/small-task/REVIEW.md](../agents/templates/small-task/REVIEW.md) | small-task: review rounds |
| [agents/templates/small-task/SUMMARY.md](../agents/templates/small-task/SUMMARY.md) | small-task: one-screen summary |
| [agents/templates/small-task/TEST_PLAN.md](../agents/templates/small-task/TEST_PLAN.md) | test items + last result of each |
| [agents/templates/AI_REVIEWER_GUIDE.md](../agents/templates/AI_REVIEWER_GUIDE.md) | comment 1 (engineering) |
| [agents/templates/DECISION.md](../agents/templates/DECISION.md) | 5-part decision |
| [agents/templates/ENGINEERING_DETAILS.md](../agents/templates/ENGINEERING_DETAILS.md) | comment 2 (engineering) |
| [agents/templates/HANDOFF.md](../agents/templates/HANDOFF.md) | full project: live hand-over |
| [agents/templates/INBOX.md](../agents/templates/INBOX.md) | INBOX format and rules |
| [agents/templates/MASTER_BOARD.md](../agents/templates/MASTER_BOARD.md) | Master board |
| [agents/templates/PR_BODY.md](../agents/templates/PR_BODY.md) | PR body template |
| [agents/templates/REVIEW_REQUEST.md](../agents/templates/REVIEW_REQUEST.md) | whole prompt for a fresh Reviewer |
| [agents/templates/examples/PR_BODY_GOOD.md](../agents/templates/examples/PR_BODY_GOOD.md) | worked example: full PR body for a small fix |
| [agents/templates/examples/PR_BODY_BAD.md](../agents/templates/examples/PR_BODY_BAD.md) | bad example and why it fails |
| [agents/templates/examples/AI_REVIEWER_GUIDE_GOOD.md](../agents/templates/examples/AI_REVIEWER_GUIDE_GOOD.md) | worked example: comment 1 |
| [agents/templates/examples/ENGINEERING_DETAILS_GOOD.md](../agents/templates/examples/ENGINEERING_DETAILS_GOOD.md) | worked example: comment 2 |
| [agents/templates/REVIEW_POSTS.md](../agents/templates/REVIEW_POSTS.md) | Ready for review + verdict: templates and examples |
| [agents/templates/SESSION_BRIEF.md](../agents/templates/SESSION_BRIEF.md) | Master → Main Session brief |
| [agents/templates/SESSION_STATUS.md](../agents/templates/SESSION_STATUS.md) | Main Session → Master status |
| [agents/templates/STATUS_AND_PENDING.md](../agents/templates/STATUS_AND_PENDING.md) | status reply + Pending on Doug |
| [agents/templates/SUBAGENT_BRIEF.md](../agents/templates/SUBAGENT_BRIEF.md) | brief for any subagent |
| [agents/templates/TRACKER.md](../agents/templates/TRACKER.md) | append-only history: format and commands |

## Install
Paste [INSTALL_PROMPT](INSTALL_PROMPT.md) into Claude or Copilot (installs or updates). Manual commands, and why the kit sits beside the repo: [root README](../README.md). What each install mode touches: [scripts/README](scripts/README.md).

## Editor visibility (why this layout)
A Codespace editor shows only the opened folder (the main repo), so everything agents produce lives **under the main repo**, git-excluded: `projects/` (one folder per initiative) and `agent-control/` (ledger, sessions). Each project folder has a `worktree` symlink to `/workspaces/<repo>.worktrees/<slug>`, so every worktree's code is browsable from its project folder in the same file tree, with **no multi-root workspace**. Optional: `code -a /workspaces/<repo>.worktrees/<slug>` adds a worktree to the window for its own Source Control view.

## Before the first session
Adjust [PROJECT_SETUP.md](PROJECT_SETUP.md): the only project-specific file (framework, commands, ports, test runner); `wt.py` reads its `env` block.

## Start here in 3 commands
```bash
gh auth status && git config user.email && pytest -q          # 1. pre-flight, in the repo (full list: shared/SAFETY.md)
claude "You are the Claude Master Orchestrator. Read AGENTS.md, then triage the open issues."   # 2. Master, main checkout
cd /workspaces/<repo>.worktrees/<slug> && claude "Read <repo>/agent-control/sessions/<id>/BRIEF.md and follow it"   # 3. first Main Session, new tab
```

- [KICKOFF_PROMPT.md](KICKOFF_PROMPT.md): the first message to paste into the Master session.
