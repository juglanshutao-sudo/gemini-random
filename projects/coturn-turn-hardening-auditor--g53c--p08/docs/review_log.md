# Review Log — P08 (`20270102-g53c`)

## Independent Adversarial Review (R4)
- **[P1]** Boolean values like `no-cli=0` or `mobility=false` were misread as enabled; `--no-auth` prefix was missed; single `denied-peer-ip` entry bypassed full RFC1918/loopback/link-local SSRF check; missing `cert`/`pkey` check when TLS enabled.

## V2 Remediation & Verification
- Added unified key=value boolean parser stripping leading `--`, required comprehensive SSRF denied-peer-ip coverage (127.0.0.0/8, 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16), and enforced `cert`/`pkey` check.
- Passed 2/2 unittests and SARIF CLI smoke test (`rc=2`, 8 results, 8 rules, `ruleIndex=True`).
