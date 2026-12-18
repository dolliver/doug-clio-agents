# GitHub markers, priorities and signatures

Back to [AGENTS.md](../../AGENTS.md). The single definition; every role uses exactly these. Reviewer: post with `wt.py review-post`; `wt.py review-check <pr>` must PASS. Replies in threads: `wt.py review-reply`.

| Marker | Posted by | Where |
|---|---|---|
| `## AI reviewer guide` | Claude Developer | PR comment, right after raising the PR |
| `## Engineering details` | Claude Developer | PR comment, right after the guide |
| `## Ready for review (round 1)` | Claude Developer | PR comment, only after `wt.py pr-check` PASS ([template](../templates/REVIEW_POSTS.md)) |
| `**[P1\|P2\|P3] R-<pr#>-<n>: <title>**` | Claude Reviewer | inline thread on the exact line, one for **every** finding, P3s included |
| `## Claude Reviewer verdict: APPROVED \| CHANGES REQUESTED (round <n>)` | Claude Reviewer | body of the GitHub review, **every round**, findings explained in words ([template](../templates/REVIEW_POSTS.md)) |
| `Fixed in <short-sha>: <what changed>` / `Not changing: <reason>` | Claude Developer | reply in each finding's thread, with proof; leave it open |
| `Verified in <short-sha>: <what I checked>` / `Accepted: <why>` | Claude Reviewer | reply in the thread on the recheck, then **the Reviewer resolves it** |
| `## Ready for re-review (round <n>)` | Claude Developer | comment: summary of fixes per R-id |
| `## Test evidence` | Claude Tester | optional comment with commands and results |
| `Merged at <sha12>: <checks summary>` | Claude Merge helper | comment after merge |

**Priorities:** **P1** must fix before merge · **P2** should fix, or defer with Doug's OK · **P3** optional.
**APPROVED** = every thread resolved by the Reviewer: no open P1s, every P2 fixed or deferred, every P3 fixed or accepted.

## Signatures
All posts go out through `gh` under Doug's GitHub account, so **the signature is the only way to tell who wrote what.** Every PR body, comment, reply, verdict and "Ready for …" post ends with exactly one line:
- `— Claude Developer (AI)` · `— Claude Reviewer (AI)` · `— Claude Tester (AI)` · `— Claude Merge helper (AI)` · `— Claude Orchestrator (AI)`
No signature = a broken post: edit it to add one.

## Two separate approvals
1. **AI approval:** the Claude Reviewer verdict comment `APPROVED`. Posted as a review with event `COMMENT`: GitHub refuses a formal approve or request-changes from the PR's own author, and every session uses one account.
2. **Human approval:** Doug reviews the PR himself and acks in the chat (and, if the repo wants it, approves or comments on GitHub). Agents **never** write the phrase `human approval` anywhere, so that phrase always means Doug.

**Auto-fix:** CI, build and merge-conflict failures may be fixed by a helper without a review round only if the fix doesn't change behaviour; review comments always go through the markers above. Auto-merge stays off.
