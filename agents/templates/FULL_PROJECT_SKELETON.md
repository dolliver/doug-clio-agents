# Full-project folder skeleton

Back to [FULL_PROJECT](../full-project/FULL_PROJECT.md). Created by `agents/scripts/wt-up <issue> <slug> --mode full (or wt-project <initiative> <slug> --mode full)`. Kept for real projects; not expected in the interview.
```
/workspaces/<repo>/projects/<initiative>--<worktree-slug>/     (main checkout, git-excluded)
  README.md STATUS.md SUMMARY.md FINDINGS.md TEST_PLAN.md TRACKER.md EVIDENCE.md evidence_tracking_log.md DECISIONS.md REVIEW.md   (required, same as small)
  00_HANDOFF.md  01_DISCOVERY.md  03_SOURCES.md  04_PLAN.md                                                (full-project extras)
  evidence/  worktree -> /workspaces/<repo>.worktrees/<slug>   (+ specs/ research/ tests/runs/ review/ _work/ as needed)
```
Templates: [HANDOFF](HANDOFF.md) · [TRACKER](TRACKER.md) (append-only) · [TEST_PLAN](small-task/TEST_PLAN.md) (last results) · decisions in the full D-xx form ([DECISIONS](../shared/DECISIONS.md)). Each file starts with a status line and links to the others.
