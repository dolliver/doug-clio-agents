# Subagent brief

Back to [ORCHESTRATION](../shared/ORCHESTRATION.md). Every helper gets enough to be steered mid-way.

```
Role: Claude <Researcher|Tester|Developer|Merge helper>. Session: <S-id>.
Start: load AGENTS.md, agents/README.md, agents/PROJECT_SETUP.md, <role/mode files>, agents/shared/CHECKS_AND_TESTS.md, agents/shared/SAFETY.md, .github/copilot-instructions.md; your first line reports the EXACT paths loaded: `Loaded: … | Role: … | Mode: … | Issue: #<n>`.
Permissions: "All permissions are enabled for this session/subagent. Preserve repository safety rules: no force push, no destructive reset/checkout, no secrets in output, no broad recursive deletion, and no edits to generated, cached, or database files." If allow-all can't be configured, report that exact limitation and never claim success.
Goal: <one line>. Done when: <observable result>. Timebox: <N min>; at the limit, stop and report.
Set WT_ROLE=<role> for wt.py, so the tracker says who did it.
Context: issue #<n>; files <paths>; ruled out: <…>; decided: <D1 a …>.
Where: worktree /workspaces/<repo>.worktrees/<slug> on <branch>, port <p>, DB <path>. May touch: <files>. Never: main, other worktrees, other PRs.
Rules: <repo>/agents/shared/CHECKS_AND_TESTS.md, SAFETY.md; failing test first; sign GitHub posts "— Claude <Role> (AI)"; never merge.
Write-back (before returning): findings into /workspaces/<repo>/projects/<initiative>--<slug>/ (FINDINGS and REVIEW rows; planned cases in TEST_PLAN); every run via `wt.py api` or `wt.py evidence --expect fail|pass`, with `--test T<n>` for a planned item; each change via `wt.py track <key> --type IMPL` after the commit (TRACKER.md is append-only, never edit a row); conclusions via `wt.py finding` (EVIDENCE.md = findings only; agents/shared/EVIDENCE.md); never write artefacts in the worktree.
Edge cases (Tester/Developer): reproduction + 3–5 distinct variations, before and after the fix, on the real API (create → act → read, another tenant, an invalid input) and as tests; other bugs found = separate issue, not fixed here.
PR text (Developer): read agents/templates/examples/*_GOOD.md first; pr-lint PASS before posting, pr-check PASS before Ready for review.
Evidence for the PR: <findings the three texts must explain>.
Report (≤10 lines): result, findings in words with their IDs (no unsupported claims), files changed, SHA / PR URL, blockers, decisions needed (5-part, with recommendation).
```
Full project adds: initiative path ("read 00_HANDOFF and README first"), spec section, T-ids, write-back (`wt.py track` row, handoff row, `_work/_report_<task>.md`).
