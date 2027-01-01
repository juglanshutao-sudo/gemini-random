# Review & Remediation Log — P06 (20270102-g52b)

## Independent Adversarial Review (R4 Security QA)
- **[P0]** Bundled short flags like `-sa` or `-aw` bypassed individual flag regexes; quoted `PasswordAuth="yes"` was missed.
- **[P1]** Wildcard port bindings (`-p 22`, `-p *:22`, `-p :::22`) were missed; inline comments containing `-a` or banner text triggered false positives.
- **[P2]** Unclosed file handles raised `ResourceWarning`.

## V2 Remediation & Verification
- Implemented proper shell-style tokenization with comment stripping, bundled short-flag expansion, quoted UCI/init key-value parsing, and IPv4/IPv6 wildcard port detection.
- Verified with `python3 -W error::ResourceWarning -m unittest` and SARIF 2.1.0 CLI smoke test (`rc=2`, 6 rules / 6 results).
