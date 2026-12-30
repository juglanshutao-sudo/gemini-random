# BitTorrent Bencode (BEP-3) Canonical Wire Codec & Info-Hash Engine

- **Batch / Slot**: `20261231-g29r` / `P16`
- **Category**: `G` (Interactive / Systems)
- **Stage / Status**: `V3` (`completed_local_pending_remote_push`)
- **Entry Point**: `src/bencode.py`

## Overview

Strict BEP-3 canonical Bencode encoder, decoder, and SHA-1 torrent info_hash engine rejecting all non-canonical integer, length, key-ordering, duplicate-key, trailing-byte, and depth-bomb payloads.

## Core Mechanism

Regex-enforced BEP-3 integer/length grammar (^(?:0|-?[1-9][0-9]*)$), UTF-8 key collision detection in encode, exact max_depth boundary enforcement, and deterministic SHA-1 info_hash.

## Key V2 Adversarial Review Remediations

Closed Python int() strict bypasses (i+5e, i 5e, i1_0e, 1_0:...), prevented silent duplicate key emission on str/bytes key collisions in encode, and fixed max_depth off-by-one.

## Verified Reference Projects & Gap Analysis

- https://github.com/chihaya/chihaya/issues/520
- https://github.com/acatton/flatbencode
- https://github.com/throttled/throttled

**Gap Addressed**: Built as a self-contained, zero-ambiguity, strictly validated implementation with automated unit tests and independent adversarial review remediation logs.

## Verification

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
