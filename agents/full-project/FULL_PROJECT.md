# Full project: initiative files, IDs, briefs, hand-over

Back to [AGENTS.md](../../AGENTS.md). Documented so the pipeline exists; **not the default today**. Phases: [DISCOVERY](DISCOVERY.md) → [PLAN_IMPLEMENT](PLAN_IMPLEMENT.md) (plan → implement → review → test → close). All [shared](../README.md) rules apply.

## Location and naming
`/workspaces/<repo>/projects/<initiative>--<worktree-slug>/` (in the main checkout, git-excluded so it never pollutes PRs), created by `agents/scripts/wt-up <issue> <slug> --mode full (or wt-project <initiative> <slug> --mode full)` ([skeleton](../templates/FULL_PROJECT_SKELETON.md)). To keep it at the end: copy it out, or commit it on a separate `docs/` branch if the interviewer wants; never in a fix PR. Created at the start of discovery; never renamed. Listed in `projects/INDEX.md`. **Kept for real projects; not expected in the interview.** Strict timeboxes still apply: short files, written as you go.

## Layout
```
<initiative>/
  README.md               index: status line, reading order, links to every file
  00_HANDOFF.md           LIVE state: phase, in-flight work, resume prompt (template: templates/HANDOFF.md)
  01_DISCOVERY.md         problem, users, requirements, scope, research, options
  DECISIONS.md            D-1… (format: shared/DECISIONS.md, full form)
  03_SOURCES.md           S-01…: URL / file:line / command, plus what it supports
  04_PLAN.md              phases, batches, PR index
  05_IMPLEMENTATION_GUIDE.md  pointer to agents/shared/* (the process), plus initiative specifics
  06_DESIGN_CONTRACT.md   binding shared names, interfaces, config keys
  TEST_PLAN.md            T-001…: the items and the last result of each
  TRACKER.md              append-only history, one line per event (format: templates/TRACKER.md)
  REVIEW.md               review rounds (+ review/<pr#>.md)
  STATUS.md SUMMARY.md FINDINGS.md EVIDENCE.md evidence_tracking_log.md   required in every project folder; evidence/ + worktree symlink
  specs/<phase>_<area>.md step-by-step spec per PR
  research/<topic>.md     code traces, data findings, vendor and competitor notes
  tests/runs/<date>-<batch>.md   test sessions: T-ids, results, evidence
  review/<pr#>.md         review log per PR: rounds, R-ids, verdicts
  _work/                  subagent reports (_report_<task>.md)
```
Small initiatives may merge files; keep the numbers and names for whatever exists and list merges in README.

## IDs (permanent, unique; never renumber, mark superseded)
decisions `D-01` · sources `S-01` · PRs `P<phase>-<batch><n>` (P1-A2) · tests `T-001` · bugs `B-001` · open questions `OQ-01` · findings `R-<pr#>-<n>`. Cross-link by ID: a bug names its T-id and fixing PR; a decision names its sources; a PR row names its spec, tests and review file. IDs never appear in PR bodies.

## Subagent briefs (nothing is lost between stages)
Subagents start with no memory: every brief carries everything, as paths and IDs ([templates/SUBAGENT_BRIEF.md](../templates/SUBAGENT_BRIEF.md)): task and done criteria · initiative path ("read 00_HANDOFF and README first") · process files · spec section, design contract, D-ids · T-ids · where to work (lease, worktree, port, branch, stack parent) · access (read/write) · evidence the AI reviewer guide must cite · write-back (tracker row, handoff row, test run file, `_work/` report) and what to return.

## What flows forward
| Produced in | Item | Used by |
|---|---|---|
| Discovery | requirements, D, S, research | plan, specs, PR text, Reviewer |
| Plan | PR index, specs, contract, T | Developers, Testers, Reviewer |
| Implementation | branch, worktree, PR URL, evidence | handoff, tracker, AI reviewer guide |
| Review | R, verdicts | Developer fixes, tracker |
| Testing | T results, B, evidence | tracker, bug-fix PRs, audit |

## Hand-over between sessions
- **00_HANDOFF.md is *now*** (overwritten as work moves: in flight, waiting on Doug, watchers, next step, resume prompt). **TRACKER.md is *the history*** (append-only, one row per test run, change, decision, PR, review, bug and merge: [format](../templates/TRACKER.md)). **TEST_PLAN.md** holds the last result per T-id; open bugs and questions are listed in the handoff, and the PR index in `04_PLAN.md`.
- Update the handoff after every meaningful step. Keep it tool-neutral (works for Claude CLI or Copilot: [TOOL_MODES](../shared/TOOL_MODES.md)).
- **Taking over:** read README → 00_HANDOFF → TRACKER → the phase file; verify real state (`git -C <wt> status`, `git log -1`, `gh pr view`, `wt-status`); the repo and GitHub win over the file; write `Taken over by <session> at <time>`; continue from "Next step". A Reviewer never reviews its own fixes.
- Before stopping: commit and push, or describe uncommitted work in the handoff.

## Where each phase writes
| Phase | Owner | Writes |
|---|---|---|
| Discovery | Main Session + Researchers | README, 01–03, research/, 00_HANDOFF |
| Plan | Main Session + Researchers | 04–09, specs/, 00_HANDOFF |
| Implement + test | Developers, Testers | TRACKER, tests/runs, _work |
| Review | Claude Reviewer | review/<pr#>.md, GitHub comments |
| Close | Main Session | REVIEW (audit), README status |
