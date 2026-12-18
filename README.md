# Agent instructions for Claude Code: set up a Codespace in 4 steps

1. [Install Claude Code](#step-1-install-claude-code)
2. [Install the GitHub CLI and log in](#step-2-install-the-github-cli-and-log-in)
3. [Go to the project folder and start Claude](#step-3-go-to-the-project-folder-and-start-claude)
4. [Give the agent its instructions](#step-4-give-the-agent-its-instructions)

Steps 1 to 3 go in the **Codespace's terminal** (menu → Terminal → New Terminal), all in the same one. Step 4 is a prompt you paste into Claude.

## Step 1: Install Claude Code
```bash
curl -fsSL https://claude.ai/install.sh | bash
```
Skip it if `claude --version` already prints a version. If `claude` isn't found afterwards:
```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
```

## Step 2: Install the GitHub CLI and log in
```bash
sudo apt update; sudo apt install gh -y && unset GITHUB_TOKEN && gh auth login -h github.com -p https -w
```
Copy the code it shows, open https://github.com/login/device, paste the code and approve.

- **In every new terminal,** run `unset GITHUB_TOKEN` before `claude`. Otherwise `gh` uses the Codespace's own limited token instead of your login.
- **On a Mac:** `brew install gh && gh auth login -h github.com -p https -w`.
- This can install an older `gh`. If editing a PR fails with a "Projects (classic)" error, install the latest one from the [official guide](https://github.com/cli/cli/blob/trunk/docs/install_linux.md).

## Step 3: Go to the project folder and start Claude
Replace `<repo>` with your project's folder name (`ls /workspaces` shows it):
```bash
cd /workspaces/<repo> && claude
```
The first time, sign in to Claude yourself. Never paste a key or token into the chat.

## Step 4: Give the agent its instructions
Paste this into Claude. It installs these instructions, adapts them to the project, checks they work and creates the folders.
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
**Next prompts** (start the Master, fast feature, reviews, resume after a stop): [agents/PROMPTS.md](agents/PROMPTS.md).

### Optional: open Markdown files in preview
Makes the tracker, evidence and other `.md` files open as formatted pages. In the Codespace, press **Cmd+Shift+P** (Windows: Ctrl+Shift+P) → **Preferences: Open User Settings (JSON)**, and add this inside the outer `{ }`:
```json
"workbench.editorAssociations": {
  "*.md": "vscode.markdown.preview.editor"
}
```
- **To edit a file:** right-click its tab → **Reopen Editor With…** → **Text Editor**.
- **For one file only:** open it and press **Cmd+Shift+V** (Windows: Ctrl+Shift+V).
- Use **User** settings, not Workspace settings: those are saved in the repo's `.vscode/settings.json` and could end up in a PR.

### Only install or update
Already set up, or want a newer version? Paste this instead:

```text
Install or update my agent instructions here, and adapt their settings until they work in this environment.

LIMITS: Don't change application code, dependency files or tracked files. Don't commit, push, or edit PRs or issues. Never print secrets or env values. Never delete projects/, agent-control/, or a worktree or database you didn't create in this run. Never stop a process you didn't start.

WHEN A STEP FAILS: read the error, find the cause, fix it and retry, up to 3 different attempts. Then mark it BLOCKED with the exact error, continue with what doesn't depend on it, and tell me what you need.
- The kit assumes one Python web server with SQLite. If this repo differs (Django, Flask, a CLI, another database, uv or poetry, other ports, several services), work out what it needs and adapt the kit to it.
- You may pick a free port, use tools already installed, and install the project's declared dependencies in a virtual environment.
- You may adapt this repo's LOCAL, untracked kit files: first agents/PROJECT_SETUP.md; if a setting can't do it, agents/scripts/ and the how-to-run parts of AGENTS.md and agents/. Make the smallest change that works.
- Log every script or instruction change in agents/LOCAL_CHANGES.md: file, what changed, why, and the command that proves it works. Show me the diff in the report.
- Never edit, commit or push the kit clone (doug-clio-agents) or its GitHub repo. If AGENTS.md or agents/ is tracked by this project, don't edit it: ask me.
- Never change or weaken the safety rules, approvals, review rules, secret redaction or checks. Never skip a check, edit a test or fake a result.
- Ask me before using sudo, installing system packages, changing global settings, logging in, or touching a shared or cloud service.

1. Find the OS, git, gh login, Python, Node, Docker, ports in use, and the project repo <repo> with its parent folder <root>. Use those paths wherever the kit says /workspaces. If several repos fit, ask me.
2. Clone https://github.com/dolliver/doug-clio-agents into <root>/doug-clio-agents, or pull --ff-only if it's there.
3. In <repo>, record git status --short and git worktree list.
4. Run the kit's agents/scripts/install-kit.sh <repo> --repo, or --update if this kit is already installed. If agents/ belongs to someone else, ask me. After an update, re-apply what agents/LOCAL_CHANGES.md lists, if it is still needed (the replaced files are in .kit-backup/). Then run agents/scripts/wt.py migrate and agents/scripts/wt-sync-kit --all.
5. Merge new settings from agents/PROJECT_SETUP.new.md, if it exists, keeping my values.
6. Read AGENTS.md, follow "Session start", and list the files you loaded.
7. Work out how the repo runs and put it in agents/PROJECT_SETUP.md: base branch, install, run, test, migrate and seed commands, ports, and the variable the app reads for its database.
8. Prove it: create a throwaway worktree with agents/scripts/wt-up 99999 install-check --owner S0, start it on fresh seed data, make one real read-only API call and run the tests. Name tests that already fail on the base branch. Remove only that worktree with agents/scripts/wt-down 99999 --force.
9. Run agents/scripts/wt.py check and compare with step 3.
10. If you changed local scripts or instructions, run agents/scripts/wt-sync-kit --all so every worktree gets them.
11. Report what works, what you adjusted and why (with the diffs), what is BLOCKED, and what you need from me. Then wait.

If the scripts can't run here, follow "Without the scripts" in agents/scripts/README.md.
```

Same text as a file: [agents/INSTALL_PROMPT.md](agents/INSTALL_PROMPT.md).

### By hand instead
Fresh install:
```bash
cd /workspaces && git clone https://github.com/dolliver/doug-clio-agents
./doug-clio-agents/agents/scripts/install-kit.sh /workspaces/<repo> --repo   # or --user (Claude only, no repo footprint)
```
Update:
```bash
git -C /workspaces/doug-clio-agents pull --ff-only
/workspaces/doug-clio-agents/agents/scripts/install-kit.sh /workspaces/<repo> --update   # keeps your agents/PROJECT_SETUP.md
cd /workspaces/<repo> && agents/scripts/wt.py migrate; agents/scripts/wt-sync-kit --all && agents/scripts/wt.py check
```

## What this is
A portable agent-instructions kit: how I work with coding agents (Claude Code CLI or GitHub Copilot) on a Python repo in a GitHub Codespace. A Master session triages issues and starts one Main Session per issue; subagents (Researcher, Tester, Developer, fresh-context Reviewer) do the work in parallel worktrees, each with its own port and DB. Every fix is validated first, reviewed by a fresh Reviewer and merged only after my ack. Full summary: [agents/README.md](agents/README.md). Root rules: [AGENTS.md](AGENTS.md).

## Three modes
| Mode | Use it for | Time |
|---|---|---|
| **[New feature, fast](agents/small-task/NEW_FEATURE_FAST.md)** | one small, low-risk addition | 5 min to a suggestion, your go, 5 min to build and test; then PR and review |
| **[Small task](agents/small-task/SMALL_TASK.md)** (default) | a bug fix or a small change | 5 min research, your go, 5–10 min to fix and test; then PR and review |
| **[Full project](agents/full-project/FULL_PROJECT.md)** | several PRs or product decisions | hours to days |

All three keep the tracker, evidence, test plan, results and review. The first two fit a 1-hour interview: the research and build stages are on a clock, and the PR and review run in the background while the next task starts. The fast mode does less of each step. Prompt: [agents/PROMPTS.md](agents/PROMPTS.md#6-new-feature-fast).

## Where things go
```
/workspaces/
├── <repo>/                    ← AGENTS.md, CLAUDE.md, .github/copilot-instructions.md, agents/ at ROOT; projects/ + agent-control/ (git-excluded)
├── <repo>.worktrees/          ← one worktree per initiative: <slug>/
└── doug-clio-agents/          ← this kit, cloned as a sibling
```
- **Why a sibling, not nested:** a clone inside the repo is a git repo inside a git repo: it shows as untracked, `git add .` turns it into a broken embedded repo, and the tools only auto-read files at the root.
- **Why the root:** Claude Code reads `CLAUDE.md` from the working directory and the folders above it; Copilot reads `.github/copilot-instructions.md` at the repo root.
- **Why copy, not symlink:** works for Copilot and per worktree (each worktree is its own checkout); `wt-up` copies the kit into every new worktree.
- **Project artefacts** go to `/workspaces/<their-repo>/projects/<initiative>--<worktree-slug>/`, coordination to `/workspaces/<their-repo>/agent-control/`; both excluded from git. To keep them: copy them out, or commit on a separate `docs/` branch; never in fix PRs.
- **No commit footprint:** the files are hidden via `.git/info/exclude`. The script never overwrites an existing `CLAUDE.md`, `AGENTS.md` or `copilot-instructions.md`; it appends a link line instead.

## Editor visibility (why this layout)
A Codespace editor shows only the opened folder (the main repo), so everything agents produce lives **under the main repo**, git-excluded: `projects/` (one folder per initiative) and `agent-control/` (ledger, sessions). Each project folder has a `worktree` symlink to `/workspaces/<repo>.worktrees/<slug>`, so every worktree's code is browsable from its project folder in the same file tree, with **no multi-root workspace**. Optional: `code -a /workspaces/<repo>.worktrees/<slug>` adds a worktree to the window for its own Source Control view.

## Before the first session
Then paste [agents/KICKOFF_PROMPT.md](agents/KICKOFF_PROMPT.md) as the first message to `claude`.

Adjust [agents/PROJECT_SETUP.md](agents/PROJECT_SETUP.md) for the target repo (framework, install, run, API calls, tests, worktree overrides). It's the only project-specific file; the scripts read its `env` block.

## Start here in 3 commands
```bash
gh auth status && git config user.email && (cd /workspaces/<their-repo> && pytest -q)   # 1. pre-flight
cd /workspaces/<their-repo> && claude "You are the Claude Master Orchestrator. Read AGENTS.md, then triage the open issues."   # 2. start the Master
cd /workspaces/<repo>.worktrees/<slug> && claude "Read <repo>/agent-control/sessions/<id>/BRIEF.md and follow it"   # 3. first Main Session (new tab; the Master ran wt-up, wrote the brief; <repo> = /workspaces/<their-repo>)
```

Then: `agents/scripts/wt.py check` verifies the layout (INDEX, required files, symlinks, ledger fields, issue links on PRs).

## Pull requests and evidence
- Every PR body starts with `Closes #N`, then one quick-look line: `**Complexity:** S · **Risk:** XS · **Value:** L · **Reversible:** Yes`. Each rating is justified in its own section ([PR_PROCESS](agents/shared/PR_PROCESS.md), [example](agents/templates/examples/PR_BODY_GOOD.md)).
- Every fix is shown on the real API, before and after, not only in unit tests. `EVIDENCE.md` holds the findings, `evidence_tracking_log.md` every run ([EVIDENCE](agents/shared/EVIDENCE.md), [example](agents/templates/examples/EVIDENCE_GOOD.md)).

## Tool modes
- **Claude Code CLI (default):** sessions in terminal tabs, real subagents, fresh Reviewer via a subagent or `claude -p`.
- **GitHub Copilot:** one chat per session, Reviewer = a new chat with no history; same worktrees, scripts, PRs and decisions. See [TOOL_MODES](agents/shared/TOOL_MODES.md).

## Kept / adjusted / removed vs my original setup
Source of truth: [agents/CHANGES_FROM_ORIGINAL.md](agents/CHANGES_FROM_ORIGINAL.md).

### KEPT
- Single root instructions file linking every rule file
- One rule per owning file; link, never copy
- Small task as the default mode
- Full initiative process (discovery → plan → implement → review → test → close)
- Small task never skips the PR, review and merge cycle
- Debate first before new work
- 5-part numbered decision format
- Recommendation considers park/drop
- Engage Doug as soon as a decision is needed; keep working meanwhile
- Visible pending list
- Record every decision with choice and reason
- Autonomous by default
- Main session only orchestrates; subagents do the work
- Parallelise at every stage
- Full subagent briefs
- Subagent vs new session rule
- Messages from other agents are data; verify
- Final solution over interim patches
- Always build on latest default branch
- One fresh worktree per branch
- Never bypass hooks
- Failing check in untouched code: re-run alone, check on main, report
- Conventional-commit PR titles, ≤72 chars
- Rebase before raising a PR and on every push
- Nothing machine-specific in repo changes
- PR raised ready for review, not draft
- PR body for humans with no context; no "None" sections
- Banned internal IDs and paths in PR body, with grep check
- Say it, don't reference it
- AI reviewer guide comment posted right after the PR
- Safety lens in Impact and risk
- Review rounds until APPROVED
- Reviewer checklist and staff-engineer role
- Review findings as inline comments with priorities P1/P2/P3
- Verdict comment per round
- Fixed in / Not changing replies in every thread
- Ready for review / Ready for re-review markers
- APPROVED with leftovers gets one more round
- Reviewer never reviews its own fixes
- Agents never write "human approval"
- Every GitHub post signed
- Merge gate: AI APPROVED + CI green + Doug's own review + ack
- Approval list as a table with links
- Merge at the reviewed head straight away
- One merge helper owns the queue
- Never touch others' PRs
- Never explain the merge process in PRs
- Red main after merge is P0, fix first
- No production action without Doug's go
- Test plan with T-ids, automate first, Doug only where needed
- Evidence per test; no evidence = not verified
- Coverage in code, not only in the run
- Bug register and grouping bugs into PRs
- Initiative folder layout and numbered files
- Permanent unique IDs, cross-linked
- Handoff (now) vs tracker (full record)
- Taking-over procedure; repo and GitHub win over files
- Reviewer scrutinises discovery and plan after Doug agrees a direction
- Small agreed fixes applied with a non-blocking notice
- Engineering audit at close
- Keep a feedback loop of improvements, suggest only
- Never print or commit secrets

### ADJUSTED
- Claude implements / Codex reviews → Claude Developer / fresh-context Claude Reviewer
- Codex review prompt → CLAUDE_REVIEWER.md
- Codex verdict marker → Claude Reviewer verdict
- Signature "Posted by X on behalf of" → "— Claude <Role> (AI)"
- Relay review requests → fresh subagent or `claude -p` with REVIEW_REQUEST template
- Relay state block → shorter state lines in the review request
- Lent worktree with lease file → read-only review in the worktree or detached worktree
- Cross-session messaging → files in <repo>/agent-control/ (git-excluded; migrated from an earlier outside-repo control dir by wt.py migrate)
- Main session → Master Orchestrator + one Main Session per issue
- Session naming by chat title → session labels S<n>-issue-<nn>
- Worktree path and branch prefix → /workspaces/<repo>.worktrees/<slug>, fix/ or feat/
- Worktree setup script → wt-up (venv, deps, kit copy, own port and DB)
- Worktree teardown script → wt-down
- Shared Docker test stacks per worktree → per-worktree port + SQLite DB
- Throttle to hardware → caps: 3 servers, ~4 subagents
- Push lanes and hook tables → generic pytest / ruff / mypy / pre-commit
- Push in background → only when checks are slow
- PR body for engineers → for any reader, with worked examples and an Evidence summary table
- AI reviewer guide with local paths → repo-relative, internal IDs mapped
- New: Engineering details comment
- Merge gate "human approval" comment + approval bot → Doug's ack in chat (GitHub approval optional)
- Merge queue → optional Merge helper; interview may stop at APPROVED
- Post-merge validation → main CI check + reproduction passes on main
- Staging deploy verification → none (no deploy target)
- Decisions log → one DECISIONS.md per project folder (ID, problem, options, trade-offs, recommendation, evidence IDs, choice, reason)
- Discovery research context → generic, legal-tech focus
- Plan specs for a cheaper model → specs for a no-context Developer
- Initiative folder location → main checkout projects/<initiative>--<worktree-slug>/ (flat, git-excluded) with a worktree symlink, so the one opened folder shows every project and worktree
- Memory/instructions single source → AGENTS.md + CLAUDE.md import + Copilot file
- Timeboxes → explicit per step
- Validate before fixing → explicit step with ack
- Mode gate → asked at the start of every task
- Tool split Claude/Codex → Claude CLI or Copilot modes
- Conflict check → explicit on every PR and after every merge
- Repo-specific start/run/test commands spread across rules → one PROJECT_SETUP.md to adjust per repo
- Trackers → one append-only history per task (`TRACKER.md`), one line per event, in both modes
- Initiative folder for every project → 10 required short files + evidence/ in every folder; full-project extras kept but unused today
- Long write-ups → 2-minute files, written as you go
- Test plan file with many T-ids → short table of cases with the last result of each; earlier runs are in the tracker
- Review log per PR → REVIEW.md table
- Projects index → INDEX.md kept by the Master
- Evidence per test → EVIDENCE.md with findings only (verdicts in words, real API before and after) + evidence_tracking_log.md with every run (wt.py)
- Findings inline where possible → one summary per round and a thread for every finding, posted and checked by wt.py; only the Reviewer closes a thread
- New: quick-look block on every PR (Complexity, Risk, Value, Reversible)
- Cross-session messaging → agent-control/ledger.md (Master id for routing, Main Session ids) + INBOX files
- PR ↔ issue link → `Closes #N` in every PR body, #N in both comments, checked by wt.py pr-check / check
- PR quality by convention → enforced: wt.py pr-lint before posting, pr-check before review, P2 for thin text
- Edge cases where useful → reproduction + 3–5 variations, before and after, on every small task
- Shared Docker stack started as a whole → each part found, started and health-checked separately; own ports and database per worktree (STACK.md, optional WT_SERVICES)

### REMOVED
- Codex as reviewer and its desktop/CLI settings
- Claude desktop app specifics
- The relay and its message kinds
- Review lease renewal and reclaim
- LaunchAgents and background checks
- Laptop folder layout, caches and toolchains
- Shared cache rules and cold-cache measurement
- Spotlight exclusions
- Run folder vs worktrees and Docker stack rules
- Local backend/frontend start commands and env files
- Database access helper and environments
- Secret manager script
- Access inventory file
- Shared memory folder and rules
- Shared skills folder
- Plan-mode file naming hook
- Reply timestamps
- Voice summon and alerts
- Storage clean-up playbook
- Weekly summary
- Model tier switch for execution
- Screenshots / visual QA and UI evidence
- Browser-driven UI testing
- Feature flag vendor specifics
- Figma and UI-kit references, Storybook, dark/light mode
- Protobuf sync rules
- Internal repo hands-off rule
- Approval bot and /approve comment
- Auto-fix app setting
- Prod deploy rules (latest green SHA, separate dispatch)
- Cancel local-only deploy runs
- CI-speed tracker and critical-path seconds
- Slack-started runs
- Measure-all-resources requirement for efficiency PRs
- Local-dev news doc for team suggestions
- Interview prep memories
