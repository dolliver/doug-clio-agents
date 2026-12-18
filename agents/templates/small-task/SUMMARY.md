# <S-id> #<issue> <title>: summary   (Main Session keeps it current)

Full sentences that someone who wasn't in the session can follow. Explain the finding first, then give its ID.

- **Status and PR:** <validating | fixing | in review | waiting ack | merged | parked>, <PR URL>
- **What users saw:** <concrete example with real values; who and how many>
- **Root cause:** <plain words, file and function; why tests missed it>
- **What the evidence showed on the real API (copy from EVIDENCE.md):** <e.g. "Page 1 skipped the first 25 matters; the test got `m8` instead of `m1` (E21).">
- **Decision:** <what Doug chose, over what, and why (D-1)>
- **Fix:** <behaviour before → after, per file>
- **Tested:** <the reported case plus which variations, real results; failures that also happen on main>
- **Not covered, and risk left:** <…>
- **Found on the way:** <other bugs, with issue numbers>
- **Result:** <merged at sha / parked because …>
