# Adversarial Review & V2 Remediation Log (P06)

## Reviewer
- **R4 (Security Auditors QA, subagent `c_1a4383a1ffcf55ca`)**: Caught P0 bug where naive `//` comment stripping truncated `https://` URLs; also flagged `/* */` block comments, telemetry exporter false positives, JSON boolean quoting, and CLI error handling.

## V2 Remediations Applied & Verified
1. Replaced naive comment stripping with a state-machine quote-aware HCL/JSON comment stripper that preserves `https://` inside strings while stripping `#`, `//`, and multi-line `/* ... */` comments.
2. Scoped JSON boolean & telemetry rules accurately, added mutually exclusive CLI flags and graceful I/O error handling (`3/3` unit tests PASS; SARIF outputs `5` findings on insecure fixture, `0` on hardened fixture).
