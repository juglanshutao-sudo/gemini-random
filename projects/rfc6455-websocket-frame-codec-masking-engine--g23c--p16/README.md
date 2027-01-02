# RFC 6455 WebSocket Frame Codec, Masking & Handshake Engine

- **Batch / Slot**: `20261231-g23c` / `P16`
- **Domain**: `G` | **Status**: `V3` | **Independent Reviewers**: `1`
- **Remote Push Status**: `completed_local_pending_remote_push`

## Overview & Key Results
Pure-Python RFC 6455 WebSocket frame encoder/decoder with 7/16/64-bit length encoding, XOR masking, Sec-WebSocket-Accept handshake, and strict §5.2/§5.5/§7.4 protocol validation.

## V2 Adversarial Review & Remediation Highlights
Added strict RFC 6455 validation rejecting fragmented/oversized (>125B) control frames, non-zero RSV bits, reserved opcodes, non-minimal 16/64-bit lengths, 64-bit MSB=1, and forbidden Close status codes (1-byte, 1005/1006/1015).
## Verified Reference Projects & Literature
- https://www.rfc-editor.org/info/rfc6455/
- https://datatracker.ietf.org/doc/rfc6455/history/
- https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API/Writing_WebSocket_servers

## Real-Demand Evidence
- N/A (R&D / Interactive / Systems project)

## Quick Verification
```bash
python3 -m unittest discover -s tests
```
