# Postfiatd transactor fee sequence signature safety assessment

Transactor preflight, fee claiming, sequence/ticket consumption, prior-tx/last-ledger checks and single/multi signature verification at a pinned postfiatd commit.

Files: `report.md`, `harness/transactor.py`, `evidence/harness.log`, `evidence/transcript.txt`, `evidence/SHA256SUMS`.

Run: `sha256sum -c evidence/SHA256SUMS && bash run_all.sh`
