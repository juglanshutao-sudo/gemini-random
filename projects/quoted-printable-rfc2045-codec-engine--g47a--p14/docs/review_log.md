# Adversarial Review & V2 Remediation Log (P14)

## Reviewer
- **R5 (Studios & Engines QA, subagent `c_8683272480e71a09`)**: Caught two P0 bugs: `int(hx, 16)` accepting signed/whitespace hex like `=+1` or `= 1`, and bare `\n` being rewritten to `\r\n` in binary data; also flagged RFC 2047 >75-char encoded words.

## V2 Remediations Applied & Verified
1. Enforced strict two-character ASCII hex-digit validation (`0-9A-Fa-f`) in `qp_decode(..., strict=True)`.
2. Preserved bare `\n` faithfully across binary round-trips without `\r\n` corruption.
3. Implemented RFC 2047 `<= 75`-char multi-word splitting on UTF-8 codepoint boundaries (`2/2` unit tests PASS).
