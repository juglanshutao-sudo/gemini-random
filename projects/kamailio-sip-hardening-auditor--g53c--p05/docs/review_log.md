# Review Log — P05 (`20270102-g53c`)

## Independent Adversarial Review (R4)
- **[P1]** `enable_tls` did not apply last-wins semantics; `/* ... */` C-style comments were not stripped before scanning.
- **[P1]** `listen` regex missed quoted or protocol-less wildcard binds; `loadmodule` missed full-path `.so` paths; `tcp_max_connections` scanned raw text.
- **[P2]** SARIF 2.1.0 output lacked `ruleIndex` and mapped `LOW` to `warning` instead of `note`.

## V2 Remediation & Verification
- Added C-style `/* */` comment stripper, last-wins `enable_tls` tracking, quoted/proto-less `listen` and path-aware `loadmodule` parsing, and full SARIF 2.1.0 `ruleIndex` + `note` mapping.
- Passed 3/3 unittests (`-W error::ResourceWarning`) and SARIF CLI smoke test (`rc=2`, 5 results, 5 rules, `ruleIndex=True`).
