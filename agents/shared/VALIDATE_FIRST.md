# Validate before fixing

Back to [AGENTS.md](../../AGENTS.md). Role: **Claude Tester** (or Researcher). Timebox: inside the 5-minute research box, in parallel with the Researcher.

An issue is a claim, not a fact. Before any code changes:
1. **Read** the issue and the code path it names, on latest `origin/<default branch>` ([WORKTREES](WORKTREES.md)). Note expected vs actual.
2. **Reproduce** on the real API, the way the user hits it: `wt.py fresh <S-id> --phase before`, then `wt.py api … --phase before` for the reported case and the variations. Then a failing test (`wt.py evidence … --expect fail`). Write the cause with `wt.py finding` ([EVIDENCE](EVIDENCE.md#how)).
3. **Confirm it's real:** not a misuse, not already fixed (`git log -S`), not a duplicate (`gh issue list --search`).
4. **Size the impact:** who is hit (all tenants, one role, an edge case), how bad (wrong money, data visible across tenants, missed legal deadline, crash, cosmetic), how often.
5. **Look for siblings:** the same pattern elsewhere (one `grep`). Mention them; don't fix them unasked.
6. **Give Doug the perspective as a Pending on Doug item** and keep going on other issues. No code for *this* issue until Doug acks:

```
#<issue> <title>: BUG REPRODUCED | NOT REPRODUCED | PARTLY
Evidence: <what it showed, in words> (E<n>: <request> → <answer>, should be <right answer>)
Impact: <who, how bad, how often>
Root cause: <file:line, one line>
Fix: <smallest change>   Risk: <low/med/high, why>
D<n>. Fix now? a) fix (~N min) b) fix + siblings c) park, comment on the issue. Recommend: a.
```
If it doesn't reproduce: say so, show what you tried, and recommend a comment on the issue. Don't "fix" what isn't broken.
