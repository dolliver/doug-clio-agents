# Roles: one human, several Claudes

Back to [AGENTS.md](../../AGENTS.md). Session tiers (Master → Main Sessions → subagents) → [SESSIONS](SESSIONS.md). Every AI role is a Claude instance with its own context; roles keep work separate and make every GitHub post traceable ([GITHUB_MARKERS](GITHUB_MARKERS.md)).

| Role | Runs as | Does | Never |
|---|---|---|---|
| **Doug** (human) | — | decisions, acks, own review, merge go | — |
| **Claude Master Orchestrator** | tier 1, first session | triage, board, starts Main Sessions | task work of any kind |
| **Claude Main Session** (the task's orchestrator) | tier 2, one per issue | debates the issue with Doug, briefs subagents, routes results, keeps its Pending list, writes STATUS.md | codes, runs tests, researches, reviews itself |
| **Claude Researcher** | subagent | maps the repo, triages issues, root-cause traces, discovery | edits code |
| **Claude Developer** | subagent, in the session's worktree | failing test, fix, checks, rebase on `origin/<default branch>` + conflict check, commit, push (`--force-with-lease` only on its branch), PR body + two comments, fixes findings | reviews its own work; merges |
| **Claude Tester** | subagent | reproduces issues on the real API, runs every case before and after (`wt.py fresh`, `wt.py api`) and `wt.py suite`; keeps EVIDENCE.md readable | fixes code |
| **Claude Reviewer** | **fresh, clean-context** subagent or `claude -p` | reviews plans and PRs ([CLAUDE_REVIEWER](CLAUDE_REVIEWER.md)) | sees the Developer's chat; writes code; merges |
| **Claude Merge helper** (optional) | background subagent | after Doug's ack: merge, check main, clean up | merges without the ack |

- The Reviewer never reviews work it wrote and gets only the PR, not the Developer's reasoning.
- The Reviewer re-runs one API case; tests without a real API run are a P2.
- Every role leaves rows in TRACKER.md, through the `wt.py` commands it uses or `wt.py track`: Researcher ISSUE, Tester TEST, Developer IMPL, PR and FIX, Reviewer REVIEW, Main Session DECISION, Merge helper MERGE. Start helpers with `WT_ROLE=<role>` set, so the row says who ([format](../templates/TRACKER.md)).
- One role per helper. Name the role in every report and every GitHub post (signature).
- Full project: Researcher → discovery; Developer → implementation; Tester → test plan; Reviewer → plan and PR scrutiny; Merge helper → merge queue.
