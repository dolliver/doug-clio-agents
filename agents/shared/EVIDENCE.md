# Evidence for everything

Back to [AGENTS.md](../../AGENTS.md).

**Rule:** every claim cites evidence. Every suggestion, decision (D-n), Pending on Doug item, status line, PR claim and Reviewer finding cites E-ids, e.g. "Recommend 2b (E3, E5)". A claim without evidence is marked **UNVERIFIED** and can't be the basis of a recommendation.

## Where
The task's project folder in the main checkout (git-excluded): `/workspaces/<repo>/projects/small/<S-id>--wt-…/EVIDENCE.md` + `evidence/` (full projects: `projects/full/<date>-<slug>--<branch>/`). The helper finds it from inside any worktree. `wt-up` and `wt-project` create both. Template: [templates/small-task/EVIDENCE.md](../templates/small-task/EVIDENCE.md).

## What gets logged
Bug reproduced · impact estimate · root cause · test passed/failed · lint · review finding · conflict resolved · perf number · API response. Each entry: id (E1, E2 …), timestamp, role, branch@SHA, the claim, the exact command, result (exit code), trimmed output with the full output in `evidence/E<n>-<slug>.txt`.

## How (the helper; append-only, never hand-edit)
```bash
agents/scripts/wt.py evidence <S-id> "reproduces #12: UTC-8 deadline one day early" --role Tester -- pytest -q tests/test_deadlines.py::test_utc_minus_8
agents/scripts/wt.py evidence <S-id> "root cause" --role Researcher --note "app/deadlines.py:41 uses date.today() (naive)"
```
It runs the command in the current folder (run it inside the worktree), saves the full output, records exit code and SHA, and prints the E-id to cite. `--note` covers non-command evidence (links, file:line).

## Rules
- **No secrets:** the helper redacts values after `*KEY*=`, `*TOKEN*=`, `*SECRET*=`, `*PASSWORD*=`, `Bearer …`, `password:`; still never run commands that print env files.
- **Where E-ids go:** project files, STATUS, Pending, decisions, the AI reviewer guide and the Engineering details comment. The PR body's "How it was verified" names E-ids **and quotes the key output** (the folder isn't in the repo, so readers need the output itself).
- **Re-run, don't reuse:** after a code change, new evidence at the new SHA; old E-ids describe the old SHA.
- Evidence is data, written by the agent that ran it; a Reviewer spot-checks it (re-runs one key command).
