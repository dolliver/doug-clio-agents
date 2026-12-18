# TRACKER.md: the append-only history (small task and full project)

Back to [SMALL_TASK](../small-task/SMALL_TASK.md) · [FULL_PROJECT](../full-project/FULL_PROJECT.md). Worked example: [TRACKER_GOOD](examples/TRACKER_GOOD.md).

One line per event, oldest first. **Rows are never edited, reordered or removed**; a correction is a new row that names the old one. `wt-up` creates the file and `wt.py` adds rows under a lock, so several sessions can write at once.

```markdown
| # | When (UTC) | Type | Who | What happened | Result | Links |
|---|---|---|---|---|---|---|
| 7 | 2026-12-18T10:31:02Z | TEST | Tester | Quotes in a name, after the fix: the API answered HTTP 200, …; right is … | STILL BROKEN | RUN-2, T2, E2, L11, commit 2b8e6d4 |
```
Plain words first; ids go in Links and never stand alone.

| Type | Row for | Written by |
|---|---|---|
| ISSUE | the issue in plain words at the start, and again when the understanding changes | you; the cause by `wt.py finding <key> cause` |
| TEST | every run of every test item, BLOCKED ones too. A re-run is a new row with a new RUN id | `wt.py api`, `evidence --expect`, `suite` |
| IMPL | each implementation step: what changed and why | you, after the commit; files and SHA are filled in |
| DECISION | what was asked; later, what Doug chose and why | you, with `--links D-1` |
| PR | opened, updated | `wt.py update <key> pr=<url>` (again after a later push) |
| REVIEW, FIX | each round's verdict with counts, each finding, fix, recheck and closed thread | `wt.py review-post`, `review-reply` |
| MERGE | merged | `wt.py update <key> status=merged` |
| NOTE | parked, reopened, worktree removed, regressions, open points, anything else | `wt.py update`, `down`, `finding`; you |

```bash
agents/scripts/wt.py track 57 --type ISSUE --result "accepted" --links "#57" "A contact whose name has a comma lands in the wrong columns of the CSV export"
agents/scripts/wt.py track 57 --type IMPL --result "done" "The shared CSV helper now uses Python's csv module, so both exports quote values"
agents/scripts/wt.py track 57 --type DECISION --result "option A" --links D-1 "Doug chose to fix the shared helper, because both exports use it"
agents/scripts/wt.py track 57 --type NOTE --result "corrected" --corrects 2 "the parties export is affected too, not only contacts"
```

## What goes where
| File | Job |
|---|---|
| `TRACKER.md` | the history: one line per event, links to the rest |
| [`TEST_PLAN.md`](small-task/TEST_PLAN.md) | the test items and only the **last** result of each |
| `STATUS.md` (full project: also `00_HANDOFF.md`) | what is true now, and what is pending on Doug |
| `EVIDENCE.md` | the findings |
| `evidence_tracking_log.md` | raw commands, retries and output |

`wt.py check` fails if an earlier row was changed or removed (`agent-control/trackers/` holds a copy with a running hash; put the original text back from there) and if `TEST_PLAN.md` shows a result that has no row here. No scripts? Add the row by hand **at the end**.

**Rows already written by hand?** They stay word for word. `wt.py migrate` copies their test items and last results into `TEST_PLAN.md`, marked `from earlier notes`, and starts recording the hash. New RUN, T, E and L ids continue after the highest one in `TRACKER.md`, `TEST_PLAN.md` and `EVIDENCE.md`, so an id never gets a second meaning.
