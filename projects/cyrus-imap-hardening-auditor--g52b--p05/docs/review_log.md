# Review & Remediation Log — P05 (20270102-g52b)

## Independent Adversarial Review (R4 Security QA)
- **[P0]** Version matcher skipped `3.9.x` and `3.11.x` branches; inline `#` comments and quoted directive values bypassed checks.
- **[P1]** `tls_server_cert: disabled` bypassed missing-cert rule; `tls1`/`ssl2` tokens missed; duplicate directives did not follow Cyrus last-wins semantics.
- **[P2]** Unclosed file handles raised `ResourceWarning` in CLI/tests.

## V2 Remediation & Verification
- Updated version parser to cover all vulnerable Cyrus branches (`< 3.8.7`, `3.9.x`, `3.10.x < 3.10.4`, `3.11.x`, `3.12.x < 3.12.3`), added quote/comment stripping, last-wins directive map, `disabled` TLS cert detection, and full legacy protocol token matching.
- Verified with `python3 -W error::ResourceWarning -m unittest` and SARIF 2.1.0 CLI smoke test (`rc=2`, 6 rules / 6 results).
