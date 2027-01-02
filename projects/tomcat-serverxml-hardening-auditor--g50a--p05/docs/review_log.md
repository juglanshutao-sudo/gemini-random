# Independent Adversarial Review & V2 Remediation Log — P05 (tomcat-serverxml-hardening-auditor--g50a--p05)

- **Batch**: `20270101-g50a`
- **Track**: `real_demand`
- **Independent Reviewers**: 1

## Review Findings & V2 Fixes

- R4 (Security Auditors QA): Found P0 wrong default AJP bind address (`0.0.0.0` instead of `127.0.0.1`) and XML comment version spoofing; P1 whitespace `secretRequired`, omitted `<Server port>`, EOL `10.0.x`, shared `parse_version` (`rc1` / distro `-1`), IPv6 wildcard (`0:0:0:0:0:0:0:0`), and SARIF `tool.driver.rules`. All remediated and unit-tested in V2.

## V2 Post-Remediation Verification

- Automated unit tests: **PASSED**
- Post-fix empirical/CLI verification: **PASSED**
