# Adversarial Review & V2 Remediation Log (P09)

## Reviewer
- **R4 (Security Auditors QA, subagent `c_1a4383a1ffcf55ca`)**: Flagged P0 active DTD/XXE risk and unhandled `ET.ParseError`, benign quote false positives in `OPN-002`, self-closing `<enabled/>` XML tag handling, prerelease version tags, and CLI error handling.

## V2 Remediations Applied & Verified
1. Added pre-parse DOCTYPE/ENTITY rejection, caught `ET.ParseError` cleanly in CLI, and validated `<opnsense>` root.
2. Tightened `OPN-002` XSS pattern to avoid flagging benign apostrophes/quotes, recognized self-closing `<enabled/>` tags, supported prerelease firmware strings, and added mutually exclusive CLI flags (`3/3` unit tests PASS; SARIF outputs `5` findings on insecure fixture).
