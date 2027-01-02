# Quoted-Printable (RFC 2045) & MIME Q-Header (RFC 2047) Codec Engine

- **Batch / Slot**: `20270101-g47a` / `P14`
- **Category**: `E` | **Exploration R&D**: `False` | **Real-Demand**: `False`
- **Version**: `V3` (`completed_local_pending_remote_push`)
- **Independent Adversarial Review**: R5 (c_8683272480e71a09 Studios & Engines QA)

## Overview
Strict, zero-dependency Python implementation of RFC 2045 Quoted-Printable encoding/decoding (76-char soft line wrapping, trailing whitespace escaping, binary-safe bare LF preservation) and RFC 2047 Q-encoded MIME headers with automatic <=75-char encoded-word splitting.

## Verified V2/V3 Highlights
- R5 P0 fixes: replaced loose `int(hx, 16)` (which accepted `=+1`, `= 1`, `=\rD`) with strict `[0-9A-Fa-f]{2}` validation; preserved bare `\n` without `\r\n` binary corruption; enforced RFC 2047 <=75-char encoded-word chunking (`2/2` unit tests PASS).

## Reference Projects & Gap Analysis
- **[Python stdlib quopri](https://docs.python.org/3/library/quopri.html)** — Gap: Does not provide RFC 2047 <=75-char encoded-word splitting or strict non-ASCII/malformed-hex rejection modes.
- **[Python email.header](https://docs.python.org/3/library/email.header.html)** — Gap: Higher-level MIME wrapper; does not expose a standalone educational RFC 2045/2047 byte-level codec with strict mode.
- **[Rust quoted_printable crate](https://docs.rs/quoted_printable/)** — Gap: Rust ecosystem crate; this project delivers a pure-Python strict reference engine with RFC 2047 word-splitting.

## Verification
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
See `docs/review_log.md` for full independent adversarial review findings and V2 remediations.
