# Review Log — P14 (`20270102-g53c`)

## Independent Adversarial Review (R5)
- **[P1]** Invalid RFC 6901 `~` escapes (e.g., `~2` or trailing `~`) were not rejected; non-`str` `path`/`from` fields were not strictly validated; `_parse_index` accepted Unicode digits (`str.isdigit()`).

## V2 Remediation & Verification
- Added strict RFC 6901 escape validation (`~0`/`~1` only), `isinstance(..., str)` checks on `path`/`from`, and ASCII-only `^(?:0|[1-9][0-9]*)$` index parsing with regression tests.
- Passed 3/3 unittests (`-W error::ResourceWarning`).
