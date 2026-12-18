# Start sheet: the prompts to paste, in order

Back to [README](../README.md). Use them top to bottom in a new environment. In someone else's repo, ask before installing these files.

## 0. All in one: install, adapt, validate, get ready
The quickest start in a new environment. It replaces prompts 1 to 3.
```text
Set up my agent instructions in this repo, prove they work, and leave everything ready to start.

1. INSTALL: clone https://github.com/dolliver/doug-clio-agents beside this repo (or pull --ff-only if it's there). Read its agents/INSTALL_PROMPT.md and follow every step and limit in it.
2. ADAPT: work out this repo's Python version, framework, package manager, database, services and ports. Where the kit doesn't fit, adapt the local untracked copies: agents/PROJECT_SETUP.md first, then agents/scripts/ or the how-to-run parts of AGENTS.md. Log each change in agents/LOCAL_CHANGES.md. Never edit the doug-clio-agents clone or its GitHub repo, application code or tracked files, and never weaken a safety rule or check.
3. VALIDATE in a throwaway worktree (issue 99999), using one background subagent: its own port in the ledger, its own database, one real API call returning seeded data, and the tests, naming any that already fail. Remove that worktree afterwards.
4. STRUCTURE: confirm these exist and are hidden from git: projects/INDEX.md, agent-control/ledger.md, agent-control/sessions/. Register yourself as the Master with agents/scripts/wt.py register-session --master. Run agents/scripts/wt.py check; it must end with ACCEPTANCE: PASS.
5. REPORT: what works, what you adapted (with diffs), what is BLOCKED, the tests that already fail, and the folder tree.
6. Then list the open issues and suggest the first 2 or 3, with value, risk and size. When I pick one, create its worktree and project folder with agents/scripts/wt-up <issue> <short-name> --owner S1 and start by reproducing the bug. Don't fix, commit, push or open a PR before I say so.

If a step fails, try up to 3 different fixes, then mark it BLOCKED with the exact error and carry on with what doesn't depend on it.
```

## Or step by step
| When | Prompt |
|---|---|
| New environment, or a new kit version | 1 |
| Right after the install, or if the setup looks wrong | 2 |
| Ready to work | 3 |
| PRs are up | 4 |
| Agents stopped, or the chat is nearly full | 5 |

## 1. Install or update
Paste the block from [INSTALL_PROMPT](INSTALL_PROMPT.md) (also at the top of the README). It already includes a short setup check.

## 2. First-time setup check
```text
First-time setup check. Use one background subagent and stay free for me. Give it the absolute paths of AGENTS.md and every file its "Session start" lists, plus agents/shared/STACK.md, agents/shared/WORKTREES.md and agents/scripts/README.md. It must report which files it loaded.

The subagent:
1. Fills in agents/PROJECT_SETUP.md from the repo's own files: install, run, test, migrate and seed commands, and the variable the app reads for its database. Never print values from env files.
2. Runs agents/scripts/wt-up 99999 env-check --owner S0, then agents/scripts/wt.py fresh 99999 --phase before.
3. Proves it is isolated: its own port in agent-control/ledger.md, its own database, one real read-only API call returning seeded data on that port, and the main checkout's database unchanged.
4. Runs the tests and names any that fail. These are existing failures, since no code has changed.
5. Runs agents/scripts/wt-down 99999 --force, then agents/scripts/wt.py check. Keep the project folder as the record.

Don't change application code or tracked files, commit, push or open PRs. If a step fails, adapt the kit to this repo and retry up to 3 times: settings first, then the local untracked copies of agents/scripts/ or the how-to-run parts of AGENTS.md. Log each change in agents/LOCAL_CHANGES.md. Never edit the doug-clio-agents clone or its GitHub repo, and never weaken a safety rule or check. After 3 tries, mark it BLOCKED with the exact error. Report what works, what you changed and what you need from me.
```

## 3. Start the Master
Paste the prompt from [KICKOFF_PROMPT](KICKOFF_PROMPT.md). For a short session, add:
```text
Time is short. Suggest the 2 or 3 issues with the most value for the least risk, say why, and wait for my choice before starting.
```

## 4. Review the open PRs
```text
Start the review loop for PRs <numbers>. Use a fresh Claude Reviewer subagent for each, following agents/shared/REVIEW_LOOP.md and agents/shared/CLAUDE_REVIEWER.md. Post a summary verdict and one inline comment per finding. The Developer fixes and replies in the thread; a fresh Reviewer rechecks and closes it. Then give me a table: PR, verdict, open threads, what you need from me. Don't merge anything.
```

## 5. Pick up after a stop
Paste this before `/clear` or an automatic compact:
```text
Save the state before we continue. Don't restart any agents yet. Check git status in each worktree, the open PRs, agent-control/ledger.md and each TRACKER.md. Write the true current state into each STATUS.md, then give me a table: PR, done, half done, next step.
```
Then, in the fresh chat:
```text
You are the Claude Master Orchestrator, resuming. Read AGENTS.md and follow its "Session start". Then read agent-control/ledger.md, projects/INDEX.md and each active project's STATUS.md. Check them against git and the open PRs, tell me what differs, and propose the next step. Start nothing until I agree.
```
