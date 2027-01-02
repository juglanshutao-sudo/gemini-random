# Review Log — P07 (`20270102-g53c`)

## Independent Adversarial Review (R4)
- **[P1]** Multi-endpoint `agentAddress` bypassed wildcard check; `com2sec` VACM community mappings and `sh`/`pass`/`pass_persist` exec directives were not audited; `rouser` without explicit secLevel was missed; `5.10-rc1` version format failed to parse; `mydefault`/`noauth_view` triggered substring false positives.

## V2 Remediation & Verification
- Tokenized `agentAddress` comma lists, added `com2sec`/`sh`/`pass`/`pass_persist` rules, handled implicit `rouser`/`rwuser` secLevel, normalized `-pre`/`-rc` version tags, and replaced loose substrings with exact token checks.
- Passed 2/2 unittests and SARIF CLI smoke test (`rc=2`, 7 results, 7 rules, `ruleIndex=True`).
