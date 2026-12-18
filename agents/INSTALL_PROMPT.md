# Install prompt

Back to [README](../README.md). Paste this into Claude or Copilot in the Codespace. It installs the kit, or updates an earlier install. The README shows the same block: change both together.

```text
Install or update the agent instructions (the "kit") in this Codespace.

Rules: change no application code. No commit, push, PR or issue edit. Never print secrets or env values. Never delete projects/, agent-control/ or worktrees. If a step fails, stop and show me the exact error.

<repo> below is the project's folder: the git repo under /workspaces that isn't doug-clio-agents and isn't a worktree. If there are several, ask me which one.

1. Get the kit, beside the repo and never inside it. If /workspaces/doug-clio-agents exists: git -C /workspaces/doug-clio-agents pull --ff-only. Otherwise: git clone https://github.com/dolliver/doug-clio-agents /workspaces/doug-clio-agents
2. In <repo>, record the output of git status --short and git worktree list.
3. If <repo>/agents does not exist: /workspaces/doug-clio-agents/agents/scripts/install-kit.sh <repo> --repo. If it exists: the same script with --update. Then, in <repo>: agents/scripts/wt.py migrate, then agents/scripts/wt-sync-kit --all. migrate ends with the acceptance check; a FAIL there is a finding for step 4, not a reason to stop.
4. Run agents/scripts/wt.py check. Compare git status --short and git worktree list with step 2: nothing new may show up. Explain every FAIL in plain words.
5. If <repo>/agents/PROJECT_SETUP.new.md exists, add the sections and settings that are new in it to agents/PROJECT_SETUP.md. Keep every value already filled in there. Then delete PROJECT_SETUP.new.md.
6. Read AGENTS.md, follow its "Session start", and list the exact paths you loaded.
7. Work out how this repo runs, as AGENTS.md describes, and show me the table per service. Start nothing yet.
8. Report briefly: installed or updated, the kit commit, the check result, the files loaded, and the decisions you need from me. Then wait.
```
