# Adversarial Review & V2 Remediation Log (P08)

## Reviewer
- **R4 (Security Auditors QA, subagent `c_1a4383a1ffcf55ca`)**: Flagged P0 active DTD/XXE risk and unhandled `ET.ParseError`, missing `<pfsense>` root validation, disabled firewall rules triggering false positives, port-range bypasses (e.g. `440-450`), and `sshdkeyonly=both` permitting password fallback.

## V2 Remediations Applied & Verified
1. Added pre-parse DOCTYPE/ENTITY rejection (`ValueError`), caught `ET.ParseError` cleanly in CLI (exit code `1`), and validated `<pfsense>` root element.
2. Ignored `<disabled>` firewall rules, parsed numeric port ranges (`start-end`), flagged `sshdkeyonly=both`, and added mutually exclusive CLI flags (`3/3` unit tests PASS; SARIF outputs `5` findings on insecure fixture).
