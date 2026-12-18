# Initial Discovery

Back to [FULL_PROJECT](FULL_PROJECT.md). **When:** Doug says "discovery" for a feature or project. **Next phase:** [PLAN_IMPLEMENT](PLAN_IMPLEMENT.md), only when Doug says so.

## 1. Goal of this phase
Research the problem; define the scope; debate options, trade-offs, cost and priority; make the major decisions together; organise what we'll build. Cover product, UX, scope, architecture, technical design and trade-offs, deep enough to decide on. **Not here:** PR structure, batches or code instructions (they belong to the plan). Start from the problem at large, then narrow down.

## 2. Setup
Create the initiative folder with README, 01, 02, 03 ([FULL_PROJECT](FULL_PROJECT.md)); tell Doug the path. Read latest `origin/<default branch>` ([WORKTREES](../shared/WORKTREES.md)).

## 3. Investigate (read-only)
- **Code:** the whole codebase relevant to the problem: structure, data model and schema, data flow, tenant boundaries, tests, CI.
- **Data and behaviour:** run the app on a leased port and hit its API to see real behaviour; never modify shared data.
- Missing access: stop and tell Doug what and why. Never quietly skip research.
- **Claude Researchers in parallel**, one per topic, each writing to `research/` and `03_SOURCES.md` ([ORCHESTRATION](../shared/ORCHESTRATION.md)).

## 4. Research
- Product and technical options: how established players and fast-moving startups solve this, especially in the product's domain (for legal tech: matters, billing, deadlines, documents, permissions, audit).
- Weigh effort vs ROI: don't over-build, leave room to grow.
- Must-haves, optional extras, adjacent use cases unblocked, anything missing from Doug's description; ROI vs cost for each.
- Track every source as `S-01…`.

## 5. Write it down (as you go)
`01_DISCOVERY.md` (problem, users, use cases, must/should/could, scope in/out, findings, options) · `DECISIONS.md` (the one decision log) · `03_SOURCES.md` · `research/<topic>.md`. A finding that exists only in chat counts as lost.

## 6. Decisions
Guide Doug through every major decision in the **full D-xx form** ([DECISIONS](../shared/DECISIONS.md)). Always record his choice and reason; keep unsettled ones visible in README and on Pending.

## 7. Claude Reviewer scrutiny after Doug agrees a direction
Order: research → decisions and recommendations → **Doug agrees a direction** → a fresh Claude Reviewer scrutinises the discovery docs (facts, options, chosen direction), same loop as a PR ([REVIEW_LOOP](../shared/REVIEW_LOOP.md)). Fix or answer each finding; repeat until no open findings. Small agreeable fixes: apply with a non-blocking notice. Anything that changes the agreed direction: Doug decides; the Reviewer can't overturn him.

## 8. End of discovery
Update README (status, decision summary, open questions `OQ-…`); write `00_HANDOFF.md` with the resume prompt for planning. Don't start the plan until Doug says so.
