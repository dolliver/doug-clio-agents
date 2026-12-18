# New feature, fast (about 5 + 5 minutes)

Back to [AGENTS.md](../../AGENTS.md). The short version of [SMALL_TASK](SMALL_TASK.md) for **one small feature**. It shows the whole pipeline with the same files and checks, at lower volume and against a clock.

**Clock A, 5 min:** assess, research, suggest. **Stop for Doug's choice; the clock stops too.** **Clock B, 5 min:** build, test, record. The PR and review come after and are not in the 10 minutes (about 5–10 more; start the next task meanwhile). The setup in [PROJECT_SETUP](../PROJECT_SETUP.md) must already work.

**What stays the same:** the three tiers, one worktree per task, the same workers (Researcher, Tester, Developer, Reviewer, Merge helper), the same files, the PR process and the merge gate. **What changes:** quicker decisions, Doug asked sooner, and very short research.

**The Main Session never blocks.** It only briefs, decides, reports and answers Doug. Every command, search, edit and test runs in a background subagent. If Doug steers mid-clock, pass it to the running subagent straight away; don't wait for the stage to end.

## Does it fit? (30 seconds)
All yes → fast. Any no → [SMALL_TASK](SMALL_TASK.md), or offer a smaller slice that fits.
- One behaviour: an endpoint, a field, a filter, an export or a rule
- About 3 code files and 100 changed lines, following a pattern already in the repo
- No change to login, permissions, money calculations, deletion or existing data; no new dependency
- At most one additive migration (a new nullable column or a new table)
- You can say how to prove it in one API call

## Clock A: assess, research, suggest (5 min)
Before the clock: the Master runs `wt-up <issue> <slug> --owner S<n>` (no issue yet: Doug agrees the issue text first). Note the start time: `wt.py track <key> --type NOTE --result "Clock A started" "<feature in one sentence>"`.

| Min | Step | Who | Output |
|---|---|---|---|
| 0–1 | Restate the request, what's out of scope, and the fit check. **First message to Doug by minute 1:** this restatement, plus the one question that would change the design, if there is one. Don't wait for the answer: state your assumption and go on | Main Session | SUMMARY.md: 3 lines, ISSUE row |
| 0.5–3 | **Three subagents in parallel, 2.5 min each:** | | |
| | (a) **The repo:** closest existing pattern, files to touch, tenant and permission checks | Researcher 1 | FINDINGS.md: up to 5, with file:line |
| | (b) **Possible solutions:** 2–3 ways to build it, the trade-off of each, what the framework already offers; official docs only if needed | Researcher 2 | FINDINGS.md: up to 3 options |
| | (c) **Proof:** 4 test cases, written as rows T1–T4 in TEST_PLAN.md; the existing tests run once, naming the ones that already fail | Tester | TEST_PLAN.md, EVIDENCE.md |
| 3–4 | Suggest as soon as (a) and (b) agree; don't use up the clock | Main Session | DECISIONS.md: D-1, on Pending |

**Decide quickly:** choices that are small and easy to undo (names, file placement, response shape that follows the pattern) are yours: take the default, log a DECISION row, tell Doug in one line. Ask Doug at once, one question at a time, about scope, data, permissions or anything hard to undo.

**The suggestion, on one screen:**
```text
Feature: <one sentence>. Not included: <…>
Pattern to follow: <file:line>
D-1: a) <smallest version>  b) <alternative>. I recommend a, because <…>. The trade-off is <…>.
Files: <up to 3>. Migration: none | one additive. Risk: XS | S, because <…>
Proof: T1 works · T2 another tenant can't see or change it · T3 invalid input · T4 empty or boundary
Clock A: <m:ss>. Say "go a" to start clock B.
```

## Clock B: build, test, record (5 min, starts at Doug's "go")
| Min | Step | Who |
|---|---|---|
| 0–1 | DECISION row; brief the Tester and the Developer in one message | Main Session |
| 0–1.5 | Write T1–T4 as tests and see them fail for the right reason. `wt.py fresh <key> --phase before`, then the 4 `wt.py api <key> --phase before --test T<n>` calls in one go | Tester |
| 0–3 | At the same time: the smallest change that follows the pattern, then commit and the IMPL row | Developer |
| 3–4 | Tests pass; `wt.py fresh <key> --phase after`; the same 4 calls with `--phase after` | Tester |
| 4–5 | `wt.py suite <key>`, lint, `wt.py check` | Tester |
| 5 | Read EVIDENCE.md, finish SUMMARY.md, report | Main Session |

Tester and Developer share the worktree: the Tester owns the test files, the Developer owns the app files. `--test T1` works only if row T1 is already in TEST_PLAN.md. `wt.py suite` may spend its first run installing the base code, so start it as soon as the code is committed if the suite is slow.

**A new endpoint answers 404 on the old code.** Add the expected status to every call, or the "before" run counts as BLOCKED and proves nothing:
```bash
agents/scripts/wt.py api <key> --phase before --case "works for the right user" --test T1 --expect status=200 --expect documents=1 GET /matters/1/document-count -H "X-Firm-Id: 1"
```

**Reading the verdicts for a feature:** on the old code, `BUG REPRODUCED` only means "not built yet", so write it that way in SUMMARY and the PR. If T2 expects 404, it "passes" before the feature exists and proves nothing. Judge T2 on the **after** run, next to T1 succeeding for the right tenant.

**Report at the end:** what works now, the 4 cases before and after, tests that already failed, what was left out, and clocks A and B.

## Then: PR and review (the full process)
Nothing is dropped here. The subagents run it while the Main Session stays free: `pr-lint` → push → PR and both comments → `pr-check` → one fresh Claude Reviewer → Doug's ack → merge ([PR_PROCESS](../shared/PR_PROCESS.md), [REVIEW_LOOP](../shared/REVIEW_LOOP.md), [MERGE_GATE](../shared/MERGE_GATE.md)).

## What gets smaller, and what never does
| Smaller | Never skipped |
|---|---|
| 2 short research tracks instead of a full investigation | Doug chooses before any code |
| Up to 5 findings, 2 options, 1 decision | Own worktree, port and database |
| 4 cases: the feature + 3 variations, not 6 | Failing test first; real API before and after |
| SUMMARY of about 8 lines | Another tenant tested; full suite run |
| One review round unless changes are requested | TRACKER, EVIDENCE, TEST_PLAN, DECISIONS; `wt.py check` PASS |

## Show every step
The point is to show the whole pipeline in small. Post one line to Doug at each step, when it happens, with the clock and the file that proves it:
```text
[A 0:50] 1/9 Assessed: fits. Assumption: <…>            SUMMARY.md
[A 2:40] 2/9 Researched: pattern at <file:line>, 2 options   FINDINGS.md
[A 3:20] 3/9 Suggested: option a. Waiting for your go    DECISIONS.md D-1
[B 1:20] 4/9 Tests fail as expected, "before" recorded   TEST_PLAN.md T1–T4
[B 2:50] 5/9 Built: <n> lines in <n> files, commit <sha>  TRACKER.md
[B 3:50] 6/9 Proved on the real API, "after" recorded    EVIDENCE.md
[B 4:50] 7/9 Full suite: no new failures; check PASS     evidence_tracking_log.md
[PR]     8/9 PR opened, pr-check PASS                    PR link
[PR]     9/9 Reviewed: <verdict>, <n> threads closed     REVIEW.md, PR link
```
A step that is skipped or cut still gets its line: `skipped, because <…>`. When Doug says **"walk me through it"**, go through the nine lines in order, opening each file: what we asked, what we found, what we chose and why, how we proved it, what's left.

## When the clock runs out
Never save time by skipping a test, hiding a failure or claiming something that wasn't run.
1. **Clock A ends:** suggest with what you have, and mark the unknowns UNVERIFIED.
2. **Clock B at 3 min with no working code:** cut scope to T1 + T2 behaviour and say what you dropped.
3. **Clock B ends:** stop. Report done, not done, and the next step. Doug picks: a) 5 more minutes, b) a smaller slice, c) switch to small task.
4. **You find risk** (permissions, money, existing data): stop at once and switch to small task.

Log every overrun: `wt.py track <key> --type NOTE --result "over time" "<step, how long, why>"`.
