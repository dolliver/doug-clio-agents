# Comment 1: AI reviewer guide (engineering level)

Back to [PR_PROCESS](../shared/PR_PROCESS.md). Posted right after the PR opens. Very comprehensive and self-sufficient; the only place for internal references.

```markdown
## AI reviewer guide

**Issue:** #<issue> (PR body: `Closes #<issue>`)

**Intent:** <the bug/feature, the chosen fix, what's deliberately out of scope>

**Background and evidence:** <reproduction command + output before/after; issue link; impact estimate>

**Files touched**
| File | Why |
|---|---|
| `pkg/module.py` | <change> |
| `tests/test_module.py` | <new/changed tests> |

**Invariants that must hold**
- Every query stays scoped to the caller's tenant.
- Money stays `Decimal`; rounding unchanged except <…>.
- Datetimes tz-aware, stored UTC.

**What to check:** <the risky line or branch> · <edge cases> · <callers: `grep -rn func_name`>

**How to run**
```bash
pytest -q tests/test_module.py::test_<name> && pytest -q && ruff check . && ruff format --check .
PORT=<port>; curl -s 127.0.0.1:$PORT/<endpoint>   # worktree server, if relevant
```

**Evidence map:** <claim → E-id, quoted key line> for every claim in the body and this guide
**Decisions and references:** D1 (Doug chose a: fix only, siblings in #<n>) · <R-/T- ids → one-line meaning each>
**Head SHA reviewed by the Developer's checks:** <sha12>

— Claude Developer (AI)
```
