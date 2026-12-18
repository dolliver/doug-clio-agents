---
description: Run one issue through the quick task run sheet (if prompt files are available)
---
Issue: #${input:issue}. Ask "Small task or full project?" (recommend small task).
Then follow `agents/small-task/QUICK_RUN_SHEET.md` step by step: lease with `agents/scripts/wt-up`, reproduce with a failing test, stop for my ack with the perspective from `agents/shared/VALIDATE_FIRST.md`, fix, run 3–5 edge-case variations before and after, run checks, write the body and two comments at the level of `agents/templates/examples/`, `wt.py pr-lint` them, post, and get `wt.py pr-check` PASS before `## Ready for review`.
