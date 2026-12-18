# Safety

Back to [AGENTS.md](../../AGENTS.md).

## Pre-flight (Master, once, ~2 min)
`gh auth status` · `claude --version` · `pytest -q` passes (or failures noted) on main · `git config user.name && git config user.email` · free ports (`agents/scripts/wt-status`) · `.gitignore` covers the kit's local files (below).

## Git
- Never commit to `main`/`master`. No force push. No merge without Doug's ack ([MERGE_GATE](MERGE_GATE.md)).
- Never close, edit, relabel or comment on the interviewer's issues or others' PRs without asking.
- No new dependencies without asking; follow the repo's lockfile. Don't touch CI config or files outside the issue's scope. Small diffs.

## Secrets
- Never print, echo, log or commit an API key or any env value. Refer to variables by name.
- Add to `.gitignore` (or `.git/info/exclude` if we shouldn't touch `.gitignore`): `.env`, `.wt/`, `*.db`, `.venv/`, `projects/`, `agent-control/` (`wt.py` and `install-kit.sh` add these to `.git/info/exclude`, shared by every worktree, so artefacts and coordination can't be committed).
- The Claude Reviewer checks every diff for secrets (P1).

## Resources (a Codespace is ~2–4 cores, 8 GB)
- At most **3** worktrees with running servers; at most about **4** concurrent subagents (rate limits, cost). Caps: `MAX_RUNNING` in PROJECT_SETUP §6. Every server gets a unique private port from the registry; a duplicate is marked CONFLICTED and reassigned, and no live smoke test runs until the port is uniquely leased. The Main Session stays available for steering.
- Stop servers when a task is done. **Kill switch:** `agents/scripts/wt-down --all`.
- **Stuck rule:** a helper past its timebox is stopped and reported, not left running.

## Ports
Forwarded ports stay **private**. Never make them public.

## Optional `.claude/settings.json`
The kit ships one (allow: pytest, ruff, git read and worktree commands, gh issue/pr view and create, the kit's scripts; deny: force push, push to main/master, `rm -rf` outside `/workspaces`, `gh repo delete`, repo settings). Doug decides whether to include it.

## Allow-all permissions
- Sessions run with `--dangerously-skip-permissions` by Doug's choice ([SESSIONS](SESSIONS.md)). This is acceptable only in a disposable Codespace, not on a laptop.
- With no prompts, the rules above are the only guard: every agent re-checks Git, Secrets and Repo-boundary rules before running destructive commands.
- Ask the interviewer first: "OK if agents run without approval prompts in this Codespace?" If not, use `--permission-mode acceptEdits`.

## Honesty
Report failures plainly. Never claim a test passed without showing its output. Mark guesses as guesses. "Not verified" is a valid status.

## Infrastructure
No `apply`, `deploy`, `destroy` or change to a cloud, cluster or real credential. Read-only checks only; a `plan` needs Doug's OK → [STACK §4](STACK.md#4-infrastructure).

## Permissions text (verbatim in every launch brief)
"All permissions are enabled for this session/subagent. Preserve repository safety rules: no force push, no destructive reset/checkout, no secrets in output, no broad recursive deletion, and no edits to generated, cached, or database files." If allow-all can't be configured (tool, policy or org setting), report that exact limitation and never claim success.
