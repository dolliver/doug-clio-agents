# GitHub markers, priorities and signatures

Back to [AGENTS.md](../../AGENTS.md). The single definition; every role uses exactly these.

| Marker | Posted by | Where |
|---|---|---|
| `## AI reviewer guide` | Claude Developer | PR comment, right after raising the PR |
| `## Engineering details` | Claude Developer | PR comment, right after the guide |
| `## Ready for review (round 1)` | Claude Developer | PR comment, only after `wt.py pr-check` PASS ([template](../templates/REVIEW_POSTS.md)) |
| `**[P1\|P2\|P3] R-<pr#>-<n>: <title>**` | Claude Reviewer | inline comment, one per finding |
| `## Claude Reviewer verdict: APPROVED \| CHANGES REQUESTED (round <n>)` | Claude Reviewer | comment ending each round, findings explained in words ([template](../templates/REVIEW_POSTS.md)) |
| `Fixed in <short-sha>: <what changed>` / `Not changing: <reason>` | Claude Developer | reply to each finding, then resolve the thread |
| `## Ready for re-review (round <n>)` | Claude Developer | comment: summary of fixes per R-id |
| `## Test evidence` | Claude Tester | optional comment with commands and results |
| `Merged at <sha12>: <checks summary>` | Claude Merge helper | comment after merge |

**Priorities:** **P1** must fix before merge · **P2** should fix, or defer with Doug's OK · **P3** optional.
**APPROVED** = no open P1s, every P2 fixed or deferred. Leftover P3s are still fixed or answered before the PR goes to Doug.

## Signatures
All posts go out through `gh` under Doug's GitHub account, so **the signature is the only way to tell who wrote what.** Every PR body, comment, reply, verdict and "Ready for …" post ends with exactly one line:
- `— Claude Developer (AI)` · `— Claude Reviewer (AI)` · `— Claude Tester (AI)` · `— Claude Merge helper (AI)` · `— Claude Orchestrator (AI)`
No signature = a broken post: edit it to add one.

## Two separate approvals
1. **AI approval:** the Claude Reviewer verdict comment `APPROVED`. A plain comment, never a formal GitHub review approve or request-changes.
2. **Human approval:** Doug reviews the PR himself and acks in the chat (and, if the repo wants it, approves or comments on GitHub). Agents **never** write the phrase `human approval` anywhere, so that phrase always means Doug.

**Auto-fix:** CI, build and merge-conflict failures may be fixed by a helper without a review round only if the fix doesn't change behaviour; review comments always go through the markers above. Auto-merge stays off.
