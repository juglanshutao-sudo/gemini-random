# Review & Remediation Log — P09 (20270102-g52b)

## Independent Adversarial Review (R4 Security QA)
- **[P1]** Non-default `Port 8631`, `Listen 0.0.0.0`, `Allow from all`, and `Allow 0.0.0.0/0` directives bypassed network exposure rules.
- **[P2]** Unclosed file handles raised `ResourceWarning`.

## V2 Remediation & Verification
- Expanded listener and ACL parsers to detect any numeric `Port <N>`, wildcard `Listen 0.0.0.0` / `*:631` / `[::]:631`, and `Allow all` / `Allow from all` / `Allow 0.0.0.0/0` / `Allow @LOCAL`.
- Verified with `python3 -W error::ResourceWarning -m unittest` and SARIF 2.1.0 CLI smoke test (`rc=2`, 6 rules / 6 results).
