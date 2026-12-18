# Decisions and how we work

Back to [AGENTS.md](../../AGENTS.md). This is the single place for the decision process; other files point here.

- **Engage Doug as soon as a decision is needed.** Don't batch decisions for later; keep working in parallel on everything that doesn't depend on the answer; unblock the dependent work the moment he answers.
- **Decision template (5 parts, one numbered decision per block):** the problem in plain words · why it matters now · the options, lettered · trade-offs/risks per option · a recommendation. So Doug can answer "3b". Never a bare table or a one-line question; a table may summarise only after the explanations. Small tasks use the same parts in a shorter message. Template: [templates/DECISION.md](../templates/DECISION.md).
- **Every option and recommendation cites evidence** (E-ids, [EVIDENCE](EVIDENCE.md)): "Recommend: b, because both exports use the broken helper (E3)". Unbacked claims are marked UNVERIFIED and can't carry a recommendation.
- **The recommendation considers letting go.** When the evidence shows a small or uncertain payoff, or a risk or complexity that outweighs it, say so unprompted with the numbers and make "park" or "drop" the recommended option. Stop sunk-cost work early.
- **Keep the pending list visible:** in every status reply ("Pending on Doug") and in STATUS.md (full project: 00_HANDOFF.md).
- **Number every decision and record it:** every mode → the project folder's `DECISIONS.md` (fields: Decision ID, problem, options, trade-offs, recommendation, evidence IDs, user choice, reason; [template](../templates/DECISION.md)), TRACKER.md rows when it is asked and when Doug answers, with his reason (`wt.py track <key> --type DECISION --links D-1`), and the AI reviewer guide.
- Doug may not follow the recommendation: always record his choice and the reason.

## Compact form (small tasks)
```
D1. <problem in plain words>
Why now: <one line>
Options: a) … b) … c) park
Trade-offs: a) … b) … c) …
Recommend: a, because <one line, with numbers if any> (E<n>).
```
## Full form (full project, canonical layout)
```
### D-07 <question>
Options: A … / B … / C …   (each: how it works, trade-offs, effort, risk, ROI)
Recommendation: B, because …
Doug's choice: <filled when decided>   Status: open | settled | superseded by D-xx
Sources: S-03, S-11
```
