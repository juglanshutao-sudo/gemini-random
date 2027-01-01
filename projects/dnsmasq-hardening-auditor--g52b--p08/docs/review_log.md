# Review & Remediation Log — P08 (20270102-g52b)

## Independent Adversarial Review (R4 Security QA)
- **[P0]** Naive `"rel2"` substring check allowed `2.91rel2` to bypass CVE detection and falsely flagged `2.92rel10`.
- **[P1]** Comma-separated `listen-address=127.0.0.1,0.0.0.0` bypassed wildcard detection; inline `#` comments and `enable-tftp=false` caused false positives.
- **[P2]** Unclosed file handles raised `ResourceWarning`.

## V2 Remediation & Verification
- Replaced substring check with structured `(major, minor, rel)` tuple comparison (`< (2, 92, 2)`), added comma-split `listen-address` parsing, inline comment stripping, explicit boolean `enable-tftp` evaluation, and context-managed file I/O.
- Verified with `python3 -W error::ResourceWarning -m unittest` and SARIF 2.1.0 CLI smoke test (`rc=2`, 6 rules / 6 results).
