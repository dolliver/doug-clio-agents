# Raising a PR

Back to [AGENTS.md](../../AGENTS.md). Role: **Claude Developer**. Applies to small tasks and full projects.

## Who reads what
Every reader is on GitHub and **can't open our project folder, evidence log or chat**. Each of the three texts must make sense alone.
- **PR body = anyone, from a project manager to a new engineer.** What users saw, what changed, why, risk, how it was tested. → [template](../templates/PR_BODY.md) · [worked example](../templates/examples/PR_BODY_GOOD.md) · [bad example](../templates/examples/PR_BODY_BAD.md)
- **Comment 1, `## AI reviewer guide` = the reviewer, AI or human.** → [template](../templates/AI_REVIEWER_GUIDE.md) · [worked example](../templates/examples/AI_REVIEWER_GUIDE_GOOD.md)
- **Comment 2, `## Engineering details` = human engineers.** → [template](../templates/ENGINEERING_DETAILS.md) · [worked example](../templates/examples/ENGINEERING_DETAILS_GOOD.md)

**Read the worked example before writing.** It is the expected level for a *small* fix.

## Quick-look block
Every PR body has this line right after `Closes #N` and before "Human, read this":

`**Complexity:** S · **Risk:** XS · **Value:** L · **Reversible:** Yes`

- Complexity, Risk, Value: one of XS, S, M, L, XL. Reversible: Yes, No, or `Partially (<short why>)`.
- **Only the four values here.** Each reason goes in its section, starting with the same rating: `**Complexity S:** …` in What changed, `**Value L:** …` in Why, `**Risk XS:** …` in Impact and risk, `**Reversible: Yes.** …` in Rollback.

| | Complexity (to understand and review) | Risk (if it's wrong) | Value (who benefits, how badly they were hit) |
|---|---|---|---|
| XS | a line or two, one place | read-only or text, one caller | cosmetic, rarely seen |
| S | one function or file | one endpoint, easy to notice | a nuisance with a workaround |
| M | several files, one module | shared helper, money or dates | common task gives a wrong result for some users |
| L | several modules, or a migration | data migration, tenant isolation, auth | many users blocked, wrong money, a missed deadline |
| XL | new design or cross-service | irreversible data change, all tenants | data leak, data loss, everyone down |

**Rate honestly.** If two sizes fit, take the higher Risk. Ratings are independent: a one-line change to a shared helper can be Complexity XS, Risk M. Reversible = reverting the commit undoes everything; data already written or sent means Partially or No.

## Quality bar (checked by `wt.py pr-lint`; don't skip it)
1. **All sections, in this order:** `Closes #N` · quick-look block · Human, read this · What changed · Why · Impact and risk · How it was tested · Evidence summary · Rollback.
2. **Ratings first, reasons later:** the [quick-look block](#quick-look-block), each rating justified in its own section.
3. **Start with the user.** What they saw, with one real example and numbers, before any file name.
4. **Explain, then cite.** An evidence ID never stands alone: "Page 1 skipped the first 25 matters; the test got `m8` instead of `m1` (local evidence E21)". Not "pagination corrected (E21)".
5. **End with the Evidence summary table** in the body, and in every comment that uses IDs: ID | What we ran or read | What it showed (key output quoted) | What it means. Every ID used above is in it.
6. **Show before and after, on the real API first.** "How it was tested" starts with `### Real API, before and after`: request, answer before, answer after, for the reported case and at least three variations. No endpoint for this bug: one line `No API: <why, and what was run instead>`. Then at least four test rows: the reported bug plus three variations (aim for 3–5, [picker list](CHECKS_AND_TESTS.md#edge-cases-pick-3-5-variations)), each with input, old result, new result and test name.
7. **Be honest about gaps.** Name every failing test and show it fails on `main` too, or don't call it unrelated. Say what wasn't tested and which obvious variation was skipped, and why.
8. **Quote EVIDENCE.md only.** Never cite an L-id or the tracking log.
9. **No stubs.** Never "See the PR comment", "See the body" or "recorded in E24". Say it where you are.
10. **Infrastructure changes** also state the resources affected, rollout order, data-loss risk and rollback ([STACK §4](STACK.md#4-infrastructure)).
11. **Docs-only PRs** (no code, config or dependency file): instead of test rows, write one line in "How it was tested": `Docs only: <why no behaviour can change, and what you checked>`, and lint with `--docs-only`. `pr-check` accepts it only if every changed file is documentation.
12. **Scale with the change; no padding.** Every line adds a fact. The linter only warns about length; never add words to silence it.

## Link the original issue (every PR)
- The PR body has `Closes #N` (GitHub's closing keyword: merging closes the issue) or `Refs #N` for partial work, **near the top**, one line per issue. The title may end with `(#N)`.
- Both comments (`## AI reviewer guide`, `## Engineering details`) reference `#N` too.
- Record the PR: `wt.py update <key> pr=<url>`; the ledger row shows the issue `#N` and the PR URL. The project folder's README, STATUS and SUMMARY carry the issue link.
- Check before asking for review: `agents/scripts/wt.py pr-check <key>` (issue link plus the whole quality bar, on the live body and comments). `wt.py check` does the same for every PR in the ledger.

## Conflict check (every PR, every update)
- Before opening or updating a PR: `git fetch origin && git rebase $(agents/scripts/wt.py base)` (or merge, if the repo prefers merges). Resolve conflicts **in the worktree**, re-run the full tests and lint, then push. `git push --force-with-lease` only on the feature branch, never on main.
- After any other PR merges: `gh pr list` and `gh pr view <n> --json mergeable,mergeStateStatus` for our open PRs; refresh the ones now conflicting (same steps).
- Never resolve a conflict by dropping the other side's change without understanding it. If unclear, put it on Pending on Doug.
- Parallel sessions: the Master checks the leases for overlapping files before starting sessions and flags the risk ([SESSIONS](SESSIONS.md)).

## Steps
1. **Rebase on `origin/<default branch>`** right before raising the PR, and with every later push, so it's never stale. Conflict-free; for a stacked PR, retarget to `main` if the parent merged.
2. **Nothing machine-specific in the repo:** no home paths, Codespace names, personal scripts or local cache paths in code, comments, docs or fixtures. Check: `git diff $(agents/scripts/wt.py base)... | grep -E '^\+' | grep -nE '/home/|/workspaces/|/Users/'` prints nothing (unless the repo already uses that path).
3. **Write all three texts first**, from the templates, in files outside the repo. If the repo has its own PR template, keep its required parts and add our sections. Re-read `gh pr diff` or `git diff $(agents/scripts/wt.py base)...` while writing, so the text matches the code. Rules beyond the quality bar:
   - Say what a decision *was* and why, never "per D-4". No finding IDs (`R-…`), step or batch labels, tracker file names, reviewer verdicts, merge process or local paths in the body.
   - Each text ends with the signature ([GITHUB_MARKERS](GITHUB_MARKERS.md)).
4. **Lint until all three PASS, before anything is posted:**
```bash
agents/scripts/wt.py pr-lint body    /tmp/pr_body.md    --issue <N>
agents/scripts/wt.py pr-lint guide   /tmp/pr_guide.md   --issue <N>
agents/scripts/wt.py pr-lint details /tmp/pr_details.md --issue <N>
```
   A FAIL means a reader would be missing something: fix the text. Never fill a row or section with an invented fact to get a PASS. If a fact is missing, go and get it, or say plainly that it wasn't checked.
5. **Post** the PR (ready for review, not draft) and both comments straight away, without waiting for CI:
```bash
git push -u origin HEAD
gh pr create --title "fix(scope): <subject> (#N)" --body-file /tmp/pr_body.md
gh pr comment <n> --body-file /tmp/pr_guide.md
gh pr comment <n> --body-file /tmp/pr_details.md
agents/scripts/wt.py update <key> pr=<url>
```
6. **`agents/scripts/wt.py pr-check <key>` must print PASS.** It fetches the live body and both comments and runs the same lint.
7. **Only then** post `## Ready for review (round 1)` ([template](../templates/REVIEW_POSTS.md)) and hand to the review loop right away, one PR at a time ([REVIEW_LOOP](REVIEW_LOOP.md)). A background helper watches CI and fixes red.
8. When a later push changes behaviour or results, update the texts and run `pr-check` again.
9. Report to the Orchestrator: PR URL, head SHA, checks run, `pr-check` result, CI state.
