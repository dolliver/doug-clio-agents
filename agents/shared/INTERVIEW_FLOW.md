# Interview flow (fits 1 hour)

Back to [AGENTS.md](../../AGENTS.md). Goal: show how I really work, at interview speed. Run sheet per issue → [QUICK_RUN_SHEET](../small-task/QUICK_RUN_SHEET.md).

## Run order
| # | Step | Box | Role |
|---|---|---|---|
| 0 | Ask if `agents/` is OK to add. Mode gate → small task. | 1 min | Doug |
| 1 | **Map the repo**: layout, entry points, models, tests, how to run them, CI. Three Researchers in parallel, at the same time as step 2. | 5 min | Researchers |
| 2 | **Triage issues** (`gh issue list`): one line each, impact (who, how bad, how often), effort, rank. Recommendation on Pending. | 5 min | Researcher |
| 3 | **Pick** by impact first, then effort. Doug answers "D1 a". | 1 min | Doug |
| 4 | **Research**: cause, possible fixes, reproduction, impact; one suggestion, then Doug's go. | 5 min | Researcher, Tester |
| 5 | **Fix in a worktree**: reproduction, fix, 3–5 variations before and after, suite, ruff. | 5 min, 10 at most | Developer |
| 6 | **PR**: body + AI reviewer guide + engineering details from the worked examples; `pr-lint`, post, `pr-check` PASS. | background, quick | Developer |
| 7 | **Review round** in a fresh session; fix if CHANGES REQUESTED. | background, as long as it needs | Reviewer |
| 8 | Doug's ack → merge (if wanted). | 1 min | Doug / Merge helper |
| 9 | **Pipeline it:** research the next issue while 6–7 run for this one. Feature: same loop, plus a 5-line plan and Doug's go first. | rest | all |
| 10 | Wrap-up: shipped, pending, what I'd do with more time. | 2 min | Doug |

## Talking points (narrate while helpers work)
- "My main session only orchestrates. Named Claude roles do the work in parallel: Researcher, Tester, Developer, Reviewer. Decisions queue up for me with a recommendation, so nothing blocks on me."
- "I treat agents like a strong team: I brief, they execute, I verify. I own the result."
- "First I check the bug is real and how bad it is. Not every issue deserves a fix right now; sometimes the right call is to park it."
- "Failing test first, so the fix is proven, not assumed."
- "One worktree per issue: parallel work, no cross-contamination, easy clean-up."
- "The Reviewer is a fresh session with clean context. It hasn't seen the developer's reasoning, so it can't share its blind spots. Rounds until APPROVED, then my own review."
- "The PR body is for a lead or PM: what, why, impact, risk. The engineering depth goes in two comments: one for an AI reviewer, one for engineers. Every post is signed by the role that wrote it."
- "Legal tech: tenant isolation, money as Decimal, time zones and deadlines, audit history. That's where I look first."
- "Everything is timeboxed. If a box runs out I decide: push on, narrow or park."
- "For bigger work I switch to full-project mode: discovery with numbered decisions, a plan in batches, a tracker and a hand-over file, so any session can pick it up. It's in `agents/full-project/` if you want to see it."
