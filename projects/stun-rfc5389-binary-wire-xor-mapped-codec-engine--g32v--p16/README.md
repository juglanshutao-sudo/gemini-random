# STUN RFC 5389 Binary Wire Codec & XOR-MAPPED-ADDRESS Engine

- **Batch / Slot**: `20261231-g32v` / `P16`
- **Category**: `G` (Interactive / Systems / AI)
- **Stage**: `V3` (Verified locally; pending remote push due to sandbox lacking GitHub PAT)
- **Entry Point**: `src/cli.py`

## Overview
Zero-dependency Python RFC 5389 STUN binary wire-protocol encoder/decoder implementing 20-byte headers, Magic Cookie 0x2112A442, XOR-MAPPED-ADDRESS (IPv4 & IPv6), MAPPED-ADDRESS, HMAC-SHA1 MESSAGE-INTEGRITY, CRC32 FINGERPRINT, and comprehension-required attribute checks.

## Core Mechanism
Strict network-byte-order TLV codec validating top-two-zero header bits, 4-byte attribute padding boundaries, MESSAGE-INTEGRITY/FINGERPRINT ordering constraints, and unknown comprehension-required attribute tracking.

## Reference Projects & Gap Analysis
- https://github.com/gortc/stun
- https://github.com/DEgITx/stun
- https://github.com/pion/stun/blob/main/README.md
- https://github.com/tgardiner/python-stun

**Gap Analysis**: Minimal Python STUN scripts rarely implement full IPv6 XOR-MAPPED-ADDRESS masking, FINGERPRINT CRC32 XOR 0x5354554e, or RFC 5389 comprehension-required unknown attribute handling. This codec covers both IPv4/IPv6 XOR masking and strict wire framing validation.

## V2 Remediation Highlights
Added MAPPED-ADDRESS (0x0001) IPv4/IPv6 support, strict 4-byte padding & MESSAGE-INTEGRITY/FINGERPRINT trailing-order validation, and unknown_comprehension_required reporting.

## Quick Start & Verification
```bash
python3 -m unittest discover -s tests -v
```
