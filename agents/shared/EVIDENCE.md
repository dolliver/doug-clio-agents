# Evidence for everything

Back to [AGENTS.md](../../AGENTS.md). Level to aim for: [EVIDENCE_GOOD](../templates/examples/EVIDENCE_GOOD.md).

**Rule:** every claim cites evidence. Every suggestion, decision (D-n), Pending on Doug item, status line, PR claim and Reviewer finding says the finding in words, then its ID: "Recommend 2b: both exports use the broken helper (E3)". A claim without evidence is marked **UNVERIFIED** and can't be the basis of a recommendation.

## Two files per project folder
| File | For | Holds | Never |
|---|---|---|---|
| `EVIDENCE.md` (E1, E2 …) | a person deciding if the bug is real and the fix works; 2-minute read | findings only: the real request and answer, the wrong code, the before/after table, regressions, what is open | failed attempts, typos, install problems, lint, git, commits, warnings, bare exit codes |
| `evidence_tracking_log.md` (L1, L2 …) | agents, and anyone checking us | every run in order, automatic and append-only; raw output in `evidence/` | hand edits; being quoted in a PR |

Two more files build on these: [`TEST_PLAN.md`](../templates/small-task/TEST_PLAN.md) has the last result per test item, [`TRACKER.md`](../templates/TRACKER.md) the append-only history with one line per event. `wt.py api`, `evidence --expect` and `suite` update both; `--test T2` links a run to an item.

Each E-entry links the L-entries that prove it. `wt.py` writes both. It owns the parts of `EVIDENCE.md` between `<!-- wt:… -->` markers; text added outside them is kept.

## Verdicts are words, never an exit code
| Verdict | Means |
|---|---|
| **BUG REPRODUCED** | old code gives the wrong answer, or the test fails on its assertion, as it should |
| **NOT REPRODUCED** | old code already gives the right answer |
| **FIXED** · **STILL BROKEN** | wrong before, and now right · still wrong |
| **UNCHANGED** | correct before and after |
| **REGRESSION** | right before, wrong now |
| **BLOCKED** | it couldn't run: wrong command or path, import error, server down, request refused. Proves nothing, stays in the log |

## How
**1. The real API, before and after (required; unit tests alone are not enough).** Run the reported case first (it becomes "the bug"), then 3–5 [variations](CHECKS_AND_TESTS.md#edge-cases-pick-3-5-variations), among them another tenant and an invalid input.
```bash
agents/scripts/wt.py fresh 57 --phase before      # old code, new seeded database; a temporary base worktree if you already edited
agents/scripts/wt.py api 57 --phase before --case "Comma in a name" --step POST /contacts -H "X-Firm-Id: 1" -d '{"name":"Murphy, Walsh & Co"}'
agents/scripts/wt.py api 57 --phase before --case "Comma in a name" --expect '"Murphy, Walsh & Co"' --why "CSV needs quotes around a comma" GET /contacts/export -H "X-Firm-Id: 1"
#   … fix, then the same calls on the fix (--expect is remembered):
agents/scripts/wt.py fresh 57 --phase after
agents/scripts/wt.py api 57 --phase after --case "Comma in a name" --step POST /contacts …
```
- `--expect` is the **correct** answer: `total=100.01` or `items.0.id=3` (JSON path, `.length` works), `status=422`, some text, or `not:text`. Repeat it for several conditions. Work it out from the issue and the rules, not from what the fix returns.
- **Whole flow, not one call:** create → act → read, with `--step` on the set-up calls. After a write, read the record back with a GET in the same case; that is what was stored.
- The tool refuses a "before" when the code already differs, an "after" on a stale server, and a changed request or expected answer between the two.
- It needs `WT_SEED_CMD` ([PROJECT_SETUP §6](../PROJECT_SETUP.md)). Without one the database starts empty and the `--step` calls create the data.
- **No endpoint for this bug (job, CLI)?** Run the real entry point: `wt.py api 57 --phase before --case … --expect … --no-api "reminders are sent by a nightly job" -- python -m app.jobs.reminders`.

**2. Tests:** `wt.py evidence 57 "<claim>" --expect fail -- pytest -q tests/test_exports.py` on the old code, `--expect pass` on the fix. Run it inside the worktree. `--note "<file:line or link>"` logs something you read. Without `--expect` the run is only logged.

**3. Conclusions:**
```bash
agents/scripts/wt.py finding 57 cause "<why these lines are wrong; other callers and siblings>" --log L4 --code app/exports/csv_writer.py:14-16   # line numbers on the base branch
agents/scripts/wt.py suite 57                     # full suite; each failing test is run again on the base code, so "it failed before" is proved
agents/scripts/wt.py finding 57 open "<not verified, or another bug with its issue number>"
```
`finding` refuses noise and anything that rests on a BLOCKED run. `--replace E6` rewrites one.

## Rules
- **No secrets:** auth, cookie, key and token headers are redacted, and so are values after `KEY=`, `TOKEN=`, `SECRET=`, `PASSWORD=` and `Bearer`. Still never run commands that print env files.
- **IDs never alone, and only E-ids outside this folder.** Readers on GitHub can't open our files, so the PR says the finding and ends with an **Evidence summary** table: ID | What we ran or read | What it showed | What it means ([PR_PROCESS](PR_PROCESS.md)). Never cite an L-id in a PR.
- **Re-run, don't reuse:** after a code change, run `fresh` and the `after` cases again. `wt.py check` flags results that belong to older code.
- **Never fabricate.** A gap reads "Evidence unavailable — reason — next required action".
- A Reviewer re-runs one API case and one test.
- `wt.py check` fails on log noise in `EVIDENCE.md`, a write that was never read back, a changed or removed TRACKER row, a TEST_PLAN result without a TRACKER row, and, once a PR is recorded, fewer than 4 cases run before and after.
- Old one-file `EVIDENCE.md`? `wt.py migrate` moves it word for word into the log (ids marked `old E1`) and starts a new one that says what is missing.
