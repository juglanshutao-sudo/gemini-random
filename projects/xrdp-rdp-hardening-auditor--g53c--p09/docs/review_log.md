# Review Log — P09 (`20270102-g53c`)

## Independent Adversarial Review (R4)
- **[P1]** `port=tcp://0.0.0.0:3389` and IPv6 `[::]` were not flagged as wildcard binds; `ssl_protocols` lacked last-wins semantics; `-TLSv1.1` negation triggered false positive; `[Channels]` `cliprdr` redirection was not audited.

## V2 Remediation & Verification
- Added URI/IPv6 wildcard port parser, last-wins `ssl_protocols` evaluation ignoring `-`-prefixed negations, and `[Channels]` `cliprdr`/`rdpdr` auditing.
- Passed 2/2 unittests and SARIF CLI smoke test (`rc=2`, 5 results, 5 rules, `ruleIndex=True`).
