# Tool modes: Claude Code CLI or GitHub Copilot

Back to [AGENTS.md](../../AGENTS.md). The process is the same in both modes; only the mechanics change.

## Mode A: Claude Code CLI (default)
As designed: the Master and Main Sessions are `claude` sessions in terminal tabs ([SESSIONS](SESSIONS.md)); subagents via the Task/Agent tool; the Reviewer as a fresh subagent or `claude -p`. Reads `CLAUDE.md` automatically.

## Mode B: GitHub Copilot in VS Code / Codespaces
- Copilot Chat **agent mode** is one agent per chat. **Separate chat threads act as Main Sessions** (one per issue, named after the session id). The **Master is one chat** that keeps `<repo>/agent-control/BOARD.md`.
- **No true subagents.** Simulate them with separate chats (preferred for the Reviewer) or sequential steps in one chat. Honest limit: less parallelism, and the Main Session chat does some work itself; say so.
- **Reviewer:** a **new chat with no history**, given [templates/REVIEW_REQUEST.md](../templates/REVIEW_REQUEST.md), the diff (`git diff $(agents/scripts/wt.py base)...<branch>`) and the issue. Pick a different model in the model picker if available (Claude models may be selectable).
- **Identical:** worktrees, leases, ports, `agents/scripts/`, PRs via `gh`, signatures (`— Claude <Role> (AI)` becomes `— Copilot <Role> (AI)`), decisions and the Pending list, the merge gate.
- Terminal commands are run by Doug, or by agent mode with his approval per command.
- Copilot reads `.github/copilot-instructions.md` automatically; it points to the same `agents/` files.
- **If available** (not asserted; check the Copilot version in the Codespace): prompt files in `.github/prompts/*.prompt.md` (shipped: triage, quick-task, review), custom chat modes / custom agents, and opening a worktree folder as its own VS Code window so each chat works in its own worktree.

## Mapping
| Concept | Claude Code CLI | Copilot (VS Code) |
|---|---|---|
| Instructions file | `CLAUDE.md` (auto) | `.github/copilot-instructions.md` (auto) → same `agents/` |
| Master / Main Session | a `claude` session per terminal tab | a chat thread each, named by session id |
| Subagent | Task/Agent tool, parallel | separate chat, or sequential steps (if available: custom agents) |
| Reviewer (fresh context) | new subagent or `claude -p` | new chat, no history, review prompt + diff |
| Plan mode | Shift+Tab plan mode | Ask/Plan chat mode, or "plan only, don't edit" |
| Approving edits / commands | permission prompts; `.claude/settings.json` | Keep/Undo on edits; Continue on each terminal command |
| Stop / cancel | Esc (interrupt); stop the helper | Stop button in the chat |
| Headless run | `claude -p "…"` | none (run steps in a chat) |
| Coordination | `agent-control/` files | `agent-control/` files (same) |
