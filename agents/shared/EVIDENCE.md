# Evidence for everything

Back to [AGENTS.md](../../AGENTS.md).

**Rule:** every claim cites evidence. Every suggestion, decision (D-n), Pending on Doug item, status line, PR claim and Reviewer finding cites E-ids, e.g. "Recommend 2b (E3, E5)". A claim without evidence is marked **UNVERIFIED** and can't be the basis of a recommendation.

## Where
The initiative's project folder in the main checkout (git-excluded): `projects/<initiative>--<worktree-slug>/EVIDENCE.md` + `evidence/`. The helper finds it from inside any worktree. No second evidence system.

## Entry fields
Evidence ID (E1, E2 …) · timestamp (+ role, branch@SHA) · claim · **source** (path:line) · **command/test** · result (exit code) · **output excerpt** (full output in `evidence/E<n>-<slug>.txt`) · **observation** · **confidence** (high/medium/low) · **implication**. A field you can't fill reads "Evidence unavailable — reason — next required action". Log: bug reproduced, impact, root cause, tests, lint, review findings, conflicts, perf numbers, API responses.

## How (the helper; append-only, never hand-edit)
```bash
agents/scripts/wt.py evidence <S-id> "reproduces #12: UTC-8 deadline one day early" --role Tester --source tests/test_deadlines.py:12 --confidence high --implication "fix needed before month-end runs" -- pytest -q tests/test_deadlines.py::test_utc_minus_8
agents/scripts/wt.py evidence <S-id> "root cause" --role Researcher --source app/deadlines.py:41 --observation "uses date.today() (naive)" --confidence medium --implication "every caller of due_date is affected" --note "app/deadlines.py:41"
```
It runs the command in the current folder (run it inside the worktree), saves the full output, records exit code and SHA, and prints the E-id to cite. `--note` covers non-command evidence (links, file:line).

## Rules
- **No secrets:** the helper redacts values after `*KEY*=`, `*TOKEN*=`, `*SECRET*=`, `*PASSWORD*=`, `Bearer …`, `password:`; still never run commands that print env files.
- **Where E-ids go:** project files, STATUS, Pending, decisions, the AI reviewer guide and the Engineering details comment. The PR body's "How it was verified" names E-ids **and quotes the key output** (the folder isn't in the repo, so readers need the output itself).
- **Unsupported claims are prohibited:** cite E-ids or mark UNVERIFIED.
- **Re-run, don't reuse:** after a code change, new evidence at the new SHA; old E-ids describe the old SHA.
- Evidence is data, written by the agent that ran it; a Reviewer spot-checks it (re-runs one key command).
