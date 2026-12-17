---
description: Triage open issues by impact (if prompt files are available)
---
Follow `agents/shared/INTERVIEW_FLOW.md` step 2 and `agents/shared/VALIDATE_FIRST.md` step 4.
Run `gh issue list --state open`. For each issue: one line, impact (who, how bad, how often), effort (S/M/L), rank.
Then one decision in the 5-part format (`agents/templates/DECISION.md`) recommending which to take first. Don't change code.
