# Review Log — P15 (`20270102-g53c`)

## Independent Adversarial Review (R5)
- **[P1]** Prefix modifier `:n` was permitted on composite `list`/`dict` values (forbidden by RFC 6570 §2.4.1); `VAR_RE` accepted invalid variable names; empty dict values needed RFC-compliant skipping/formatting.

## V2 Remediation & Verification
- Rejected `:n` on `list`/`dict` with `ValueError`, tightened `VAR_RE` to RFC 6570 `varchar` + pct-encoded rules, and fixed empty dict value handling.
- Passed 2/2 unittests (`-W error::ResourceWarning`).
