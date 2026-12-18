# Raising a PR

Back to [AGENTS.md](../../AGENTS.md). Role: **Claude Developer**. Applies to small tasks and full projects.

## Who reads what (explicit)
- **PR body = engineering leader / project manager level.** What, why, impact, risk, how verified, rollout. A reader with none of our context understands it in 30 seconds. → [templates/PR_BODY.md](../templates/PR_BODY.md)
- **Comment 1, `## AI reviewer guide` = engineering level**, written for the Claude Reviewer (and any AI or human reviewer): intent, files, invariants, what to check, evidence, test commands, decisions and internal references. → [templates/AI_REVIEWER_GUIDE.md](../templates/AI_REVIEWER_GUIDE.md)
- **Comment 2, `## Engineering details` = engineering level**, for human engineers: root cause, design choices, trade-offs, edge cases, test matrix, follow-ups. → [templates/ENGINEERING_DETAILS.md](../templates/ENGINEERING_DETAILS.md)

## Link the original issue (every PR)
- The PR body has `Closes #N` (GitHub's closing keyword: merging closes the issue) or `Refs #N` for partial work, **near the top**, one line per issue. The title may end with `(#N)`.
- Both comments (`## AI reviewer guide`, `## Engineering details`) reference `#N` too.
- Record the PR: `wt.py update <key> pr=<url>`; the ledger row shows the issue `#N` and the PR URL. The project folder's README, STATUS and SUMMARY carry the issue link.
- Check before asking for review: `agents/scripts/wt.py pr-check <key>` (reads `gh pr view --json body`; must contain `#N`). `wt.py check` verifies every PR in the ledger via `gh pr view <pr> --json closingIssuesReferences,body`.

## Conflict check (every PR, every update)
- Before opening or updating a PR: `git fetch origin && git rebase origin/main` (or merge, if the repo prefers merges). Resolve conflicts **in the worktree**, re-run the full tests and lint, then push. `git push --force-with-lease` only on the feature branch, never on main.
- After any other PR merges: `gh pr list` and `gh pr view <n> --json mergeable,mergeStateStatus` for our open PRs; refresh the ones now conflicting (same steps).
- Never resolve a conflict by dropping the other side's change without understanding it. If unclear, put it on Pending on Doug.
- Parallel sessions: the Master checks the leases for overlapping files before starting sessions and flags the risk ([SESSIONS](SESSIONS.md)).

## Steps
1. **Rebase on `origin/main`** right before raising the PR, and with every later push, so it's never stale. Conflict-free; for a stacked PR, retarget to `main` if the parent merged.
2. **Nothing machine-specific in the repo:** no home paths, Codespace names, personal scripts or local cache paths in code, comments, docs or fixtures. Check: `git diff origin/main... | grep -E '^\+' | grep -nE '/home/|/workspaces/|/Users/'` prints nothing (unless the repo already uses that path).
3. Raise it **ready for review**, not draft, using the repo's PR template if it has one plus the house style (sections that would say "None" are left out):
```bash
git push -u origin HEAD
gh pr create --title "fix(scope): <subject> (#N)" --body-file /tmp/pr_body.md   # body starts with "Closes #N"
agents/scripts/wt.py update <key> pr=<url> && agents/scripts/wt.py pr-check <key>
```
4. **PR body rules (for leaders/PMs):**
   - Open with 1–3 plain sentences: the bigger goal, then this PR's piece of it (and what's left for other PRs).
   - **Say it, don't reference it:** state what a decision *was* and why, never "per D4".
   - **Banned in the body** (they go in the AI reviewer guide): decision IDs, review finding IDs (`R-…`), step/batch labels, initiative or tracker file names, reviewer verdict references, local paths.
   - **"How it was verified" cites E-ids and quotes the key output** (the evidence folder isn't in the repo). The AI reviewer guide and Engineering details map every claim to E-ids ([EVIDENCE](EVIDENCE.md)).
   - The test: could a lead who has never seen this issue understand what changed, why, the impact and the risk?
   - Check before posting (must print nothing, minus false positives such as `S3`): `grep -nE '/Users/|/home/|\b(D-?[0-9]+[a-z]?|R-[0-9A-Z-]+|P[0-9]-[A-Z][0-9])\b' /tmp/pr_body.md`
5. **Immediately** after raising it, before waiting for CI, post both comments, each ending with the signature ([GITHUB_MARKERS](GITHUB_MARKERS.md)):
```bash
gh pr comment <n> --body-file /tmp/ai_reviewer_guide.md
gh pr comment <n> --body-file /tmp/engineering_details.md
```
   The guide is very comprehensive and self-sufficient; it adds detail only, the PR stays understandable on its own. **All internal references live in the guide**, each mapped to what the body says in plain words.
6. Post `## Ready for review (round 1)` and hand to the review loop **right away**, one PR at a time ([REVIEW_LOOP](REVIEW_LOOP.md)). A background helper watches CI and fixes red.
7. Report to the Orchestrator: PR URL, head SHA, checks run, CI state.
