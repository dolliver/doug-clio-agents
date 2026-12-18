# Decision template

Back to [DECISIONS](../shared/DECISIONS.md).

```
## D-<n>: <problem in plain words>
- Problem: <what and why it matters now>
- Options: a) <option> · b) <option> · c) park
- Trade-offs: a) <risk/cost> · b) <risk/cost> · c) <what we lose / when to revisit>
- Recommendation: <letter>, because <one line, numbers if any>
- Evidence IDs: <finding in words> (E<n>) (claims without an E-id are UNVERIFIED)
- User choice: <filled when Doug answers "D-<n> b">
- Reason: <Doug's reason, or the recommendation's if he just picked it>
```
Doug answers "D<n> b". Add a TRACKER row when you ask and when he answers: `wt.py track <key> --type DECISION --links D-<n> --result "option b" "Doug chose …, because …"`. Recorded in the project folder's `DECISIONS.md` (one `## D-<n>` block each; the ledger lists the D-ids) and in `agent-control/sessions/<S-id>/DECISIONS.md` when Doug answers via the Master.
