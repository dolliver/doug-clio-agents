# Review loop: Claude Developer ↔ Claude Reviewer

Back to [AGENTS.md](../../AGENTS.md). Mandatory for every PR, small tasks too. Also used to scrutinise discovery docs and plans in full-project mode.

## Why a fresh session
The **Claude Reviewer** runs with **clean context**: it has not seen the Developer's conversation, so it can't share its blind spots. It gets only the PR (body, AI reviewer guide, diff) and the review prompt [CLAUDE_REVIEWER](CLAUDE_REVIEWER.md). It treats the guide as guidance, not truth.

## How to start a round (the Orchestrator does this)
- **Subagent:** a new Task/Agent subagent whose whole prompt is [templates/REVIEW_REQUEST.md](../templates/REVIEW_REQUEST.md) filled in. No summary of our reasoning, no "we think it's fine".
- **Or a separate session:**
```bash
claude -p "Read agents/shared/CLAUDE_REVIEWER.md and follow it. Review PR #<n> (round <r>): gh pr view <n>; gh pr view <n> --comments; gh pr diff <n>. Head SHA <sha>." 
```
- Review **in the Developer's worktree at the exact head SHA**, read-only (no edits, commits or installs), or in a detached worktree: `git worktree add --detach ../wt/review-<n>-<sha12> <sha>`, removed after the verdict. Never a clone or copy.
- While a review runs, the Developer makes no changes in that worktree.

## Posting inline findings
Use `wt.py review-post <pr> <findings.json>` ([format](../templates/REVIEW_POSTS.md)); it also adds the rows to TRACKER.md. The commands below are the fallback.

A finding that exists only in the summary is a broken review: the author must see it in **Files changed**. Write `/tmp/review.json`:
```json
{
  "commit_id": "<full head SHA reviewed>",
  "event": "COMMENT",
  "body": "## Claude Reviewer verdict: CHANGES REQUESTED (round 1)\n\n<summary>\n\n— Claude Reviewer (AI)",
  "comments": [
    {"path": "app/exports/csv_writer.py", "line": 42, "side": "RIGHT",
     "body": "**[P2] R-58-1: <title>**\n\n<problem, why it matters, suggested fix>\n\n— Claude Reviewer (AI)"}
  ]
}
```
```bash
gh api repos/<owner>/<repo>/pulls/<n>/reviews --method POST --input /tmp/review.json
gh api --paginate repos/<owner>/<repo>/pulls/<n>/comments --jq '.[] | "\(.id) \(.path):\(.line) \(.body | split("\n")[0])"'   # every R-id must be listed
```
- `line` is the line number in the **new** file and must be inside the PR's diff (`gh pr diff <n>`); otherwise GitHub rejects the whole review.
- **Line not in the diff, or a missing test:** comment on the file if the PR touches it: `gh api repos/<owner>/<repo>/pulls/<n>/comments --method POST --input /tmp/file.json` with the fields `commit_id`, `path`, `"subject_type": "file"`, `body`. If the PR doesn't touch the file, use the closest related changed line and name the real `file:line`.
- **Finding about the PR text:** put it on the changed line the text describes, so it has a thread that can be closed.
- Re-running: list the threads first and never post the same R-id twice.

**Reply, then close (Reviewer only, on the recheck):** `wt.py review-reply <pr> <R-id> "…" [--resolve]`. Fallback:
```bash
gh api repos/<owner>/<repo>/pulls/<n>/comments/<comment-id>/replies --method POST --input /tmp/reply.json   # {"body": "Verified in <sha>: …"}
gh api graphql -F n=<n> -f o=<owner> -f r=<repo> -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100){nodes{id isResolved comments(first:1){nodes{databaseId body}}}}}}}'
gh api graphql -f id=<thread-id> -f query='mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{isResolved}}}'
```

## Rounds
1. After `wt.py pr-check` PASS, the Developer posts `## Ready for review (round 1)` ([templates and examples](../templates/REVIEW_POSTS.md)); Orchestrator starts the Reviewer with the request (round, head SHA, what changed, local checks, CI state).
2. Reviewer posts one GitHub review: an inline thread for **every** finding plus a summary with the verdict: `## Claude Reviewer verdict: APPROVED | CHANGES REQUESTED (round n)`.
3. **CHANGES REQUESTED:** a Developer fixes each finding (or answers `Not changing: <reason>`), replies in each thread with `Fixed in <sha>: …` and proof, **leaves it open**, re-runs checks, rebases if behind, then posts `## Ready for re-review (round n+1)` (before CI finishes; keep fixing CI after). Orchestrator starts a **new** fresh Reviewer, who verifies each fix at the new head, replies `Verified in <sha>: …`, **closes the thread**, and posts a new summary and verdict. Repeat.
4. **APPROVED with leftovers** (P3s, nits): fix or answer them first, then one more round. Only an APPROVED with nothing open goes to Doug.
5. **APPROVED, nothing open:** tell Doug right away (PR link + one line) and add it to the merge list ([MERGE_GATE](MERGE_GATE.md)).
6. When a fix round changes what the PR does, update the body, the guide and the engineering details, and run `wt.py pr-check` again.

**Small tasks:** one round by default; a second only after CHANGES REQUESTED. After 2 rounds with open P1/P2s, put a decision on Pending (keep going / narrow / park).

- A finding only Doug can settle (direction, scope, product) becomes a numbered decision on Pending. The Reviewer can't overturn a decision Doug made, only ask him to reconsider, through the Orchestrator.
- Small agreeable fixes that don't change direction: apply them with a short non-blocking notice to Doug.
- The Reviewer may end its verdict with a short "Process:" line suggesting improvements to these instructions; the Orchestrator applies or escalates it.
