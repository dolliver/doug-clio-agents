# Validate before fixing

Back to [AGENTS.md](../../AGENTS.md). Role: **Claude Tester** (or Researcher). Timebox: 3–5 min per issue.

An issue is a claim, not a fact. Before any code changes:
1. **Read** the issue and the code path it names, on latest `origin/<default branch>` ([WORKTREES](WORKTREES.md)). Note expected vs actual.
2. **Reproduce** with the smallest thing that shows it: ideally a failing pytest test; else a curl call against the worktree's port, then turned into a test ([PROJECT_SETUP §4](../PROJECT_SETUP.md)). Log it: `wt.py evidence <S-id> "<claim>" -- <command>`; impact and root cause get E-ids too ([EVIDENCE](EVIDENCE.md)).
3. **Confirm it's real:** not a misuse, not already fixed (`git log -S`), not a duplicate (`gh issue list --search`).
4. **Size the impact:** who is hit (all tenants, one role, an edge case), how bad (wrong money, data visible across tenants, missed legal deadline, crash, cosmetic), how often.
5. **Look for siblings:** the same pattern elsewhere (one `grep`). Mention them; don't fix them unasked.
6. **Give Doug the perspective as a Pending on Doug item** and keep going on other issues. No code for *this* issue until Doug acks:

```
#<issue> <title>: REAL | NOT REPRODUCED | PARTLY
Evidence: <what it showed, in words> (E-<nnn>: <test or command> → <key output>)   (logged with `wt.py evidence`, [EVIDENCE](EVIDENCE.md))
Impact: <who, how bad, how often>
Root cause: <file:line, one line>
Fix: <smallest change>   Risk: <low/med/high, why>
D<n>. Fix now? a) fix (~N min) b) fix + siblings c) park, comment on the issue. Recommend: a.
```
If it doesn't reproduce: say so, show what you tried, and recommend a comment on the issue. Don't "fix" what isn't broken.
