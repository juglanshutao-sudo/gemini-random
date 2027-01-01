# Review & Remediation Log — P07 (20270102-g52b)

## Independent Adversarial Review (R4 Security QA)
- **[P0]** Inline `#` comments and quoted values bypassed directive checks; `K` suffix was ignored and raw byte counts (e.g. `104857600`) were mistakenly interpreted as megabytes (false positive).
- **[P1]** Empty `TCPAddr` alongside `TCPSocket` (which binds all interfaces in clamd) bypassed wildcard network exposure check.
- **[P2]** Unclosed file handles raised `ResourceWarning`.

## V2 Remediation & Verification
- Added strict byte-size unit parser (`K`/`M`/`G`/raw bytes), quote and inline-comment stripping, empty `TCPAddr` wildcard detection when `TCPSocket` is active, and context-managed file I/O.
- Verified with `python3 -W error::ResourceWarning -m unittest` and SARIF 2.1.0 CLI smoke test (`rc=2`, 5 rules / 5 results).
