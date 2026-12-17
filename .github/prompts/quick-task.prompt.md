---
description: Run one issue through the quick task run sheet (if prompt files are available)
---
Issue: #${input:issue}. Ask "Small task or full project?" (recommend small task).
Then follow `agents/small-task/QUICK_RUN_SHEET.md` step by step: lease with `agents/scripts/wt-up`, reproduce with a failing test, stop for my ack with the perspective from `agents/shared/VALIDATE_FIRST.md`, fix, run checks, open the PR with the body and two comments from `agents/templates/`.
