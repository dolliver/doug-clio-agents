# Evidence: <S-id>   (append-only; written by `agents/scripts/wt.py evidence`, never by hand)

Every claim cites an entry here (E-001, E-002 …). Raw outputs live in `evidence/E-<nnn>-<slug>.txt`. Secrets are redacted by the helper.

<!-- example entry
## E-<nnn>
- Timestamp: 2026-12-18T10:02:11Z · Role: Tester · Ran on: fix/57-csv-commas@3f9c1ab
- Claim: a comma in a contact's name shifts the columns
- Source: app/exports/csv_writer.py:14
- Command/test: `pytest -q tests/test_exports.py`
- Result: exit 1 (FAIL); raw output: evidence/E-003-a-comma-in-a-contact-s-name.txt
- Output excerpt: 4 failed, 2 passed
- Observation: the row has 4 values under 3 headings
- Confidence: high
- Implication: both exports are wrong, because they share the helper
-->
