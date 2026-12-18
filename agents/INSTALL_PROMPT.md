# Install prompt

Back to [README](../README.md). Paste this into Claude or Copilot in the Codespace. It installs the kit, or updates an earlier install. The README shows the same block: change both together.

```text
Install or update my agent instructions here, and adapt their settings until they work in this environment.

LIMITS: Don't change application code, dependency files or tracked files. Don't commit, push, or edit PRs or issues. Never print secrets or env values. Never delete projects/, agent-control/, or a worktree or database you didn't create in this run. Never stop a process you didn't start.

WHEN A STEP FAILS: read the error, find the cause, fix it and retry, up to 3 different attempts. Then mark it BLOCKED with the exact error, continue with what doesn't depend on it, and tell me what you need.
- You may change agents/PROJECT_SETUP.md, pick a free port, use tools already installed, and install the project's declared dependencies in a virtual environment.
- Ask me before changing any script or check, using sudo, installing system packages, changing global settings, logging in, or touching a shared or cloud service.
- Never skip a check, weaken a safety rule, edit a test or fake a result.

1. Find the OS, git, gh login, Python, Node, Docker, ports in use, and the project repo <repo> with its parent folder <root>. Use those paths wherever the kit says /workspaces. If several repos fit, ask me.
2. Clone https://github.com/dolliver/doug-clio-agents into <root>/doug-clio-agents, or pull --ff-only if it's there.
3. In <repo>, record git status --short and git worktree list.
4. Run the kit's agents/scripts/install-kit.sh <repo> --repo, or --update if this kit is already installed. If agents/ belongs to someone else, ask me. Then run agents/scripts/wt.py migrate and agents/scripts/wt-sync-kit --all.
5. Merge new settings from agents/PROJECT_SETUP.new.md, if it exists, keeping my values.
6. Read AGENTS.md, follow "Session start", and list the files you loaded.
7. Work out how the repo runs and put it in agents/PROJECT_SETUP.md: base branch, install, run, test, migrate and seed commands, ports, and the variable the app reads for its database.
8. Prove it: create a throwaway worktree with agents/scripts/wt-up 99999 install-check --owner S0, start it on fresh seed data, make one real read-only API call and run the tests. Name tests that already fail on the base branch. Remove only that worktree with agents/scripts/wt-down 99999 --force.
9. Run agents/scripts/wt.py check and compare with step 3.
10. Report what works, what you adjusted and why, what is BLOCKED, and what you need from me. Then wait.

If the scripts can't run here, follow "Without the scripts" in agents/scripts/README.md.
```
