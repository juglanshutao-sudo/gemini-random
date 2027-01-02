# Review Log — P06 (`20270102-g53c`)

## Independent Adversarial Review (R4)
- **[P1]** Parser was section-unaware and missed YAML multi-line/list `address:` ACL entries; `user: knot:root` missed root group privilege; `version: offline` caused a false positive.
- **[P2]** SARIF 2.1.0 output needed `LOW -> note` and `ruleIndex`.

## V2 Remediation & Verification
- Added section-aware state machine for `server:`, `acl:`, `mod-rrl:`, and `zone:` blocks, multi-line YAML list `address:` parsing, `user:group` root detection, and exact `version: off/none/""` matching.
- Passed 2/2 unittests and SARIF CLI smoke test (`rc=2`, 5 results, `levels=['error', 'note', 'warning']`, `ruleIndex=True`).
