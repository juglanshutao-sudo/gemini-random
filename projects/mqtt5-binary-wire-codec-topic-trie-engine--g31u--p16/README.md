# MQTT 5.0 Binary Wire Codec & Topic-Filter Trie Engine

**Batch**: `20261231-g31u` | **Slot**: `P16` | **Category**: `G` | **Stage**: `V3`

## Overview
Zero-dependency MQTT 5.0 binary wire codec (Variable Byte Integers, PUBLISH frames, multi-value User Properties, standard properties) and §4.7 Topic-Filter Trie (`+`, `#`, `$SYS` isolation).

## Core Mechanism
Strict MQTT 5.0 protocol validator rejecting QoS=3, QoS=0 DUP=1, empty/wildcard PUBLISH topics, and non-canonical varints, while supporting duplicate User Properties (`List[Tuple[str, str]]`) and standard properties (`0x01/0x02/0x03/0x08/0x09/0x26`).

## Reference Projects & Gap Analysis
- https://github.com/empicano/mqtt5
- https://github.com/edusporto/lean-mqtt
- https://github.com/faststream-community/zMQTT

**Gap Analysis**: Lightweight Python MQTT codecs frequently overlook MQTT 5.0 duplicate User Properties, canonical varint checks, and `$SYS` wildcard isolation; this V2 codec enforces strict wire compliance with clean `ValueError` bounds checking.

## Verified V2 Results & Testing
- **Tests**: 3/3 `unittest` verifying round-trip multi-user & standard properties, malformed frame rejection, and `$SYS` trie isolation.

## V0–V3 Iteration & Review Summary
- **V0**: Registered slot `P16` on `lab/coordination` with zero overlap against all 464 historical directories.
- **V1**: Implemented core engine, tests, and initial artifacts (`batch/20261231-g31u`).
- **V2**: Addressed independent adversarial review findings (1 independent Systems & Interactive QA reviewer (R5)): Rejected reserved QoS=3, QoS=0 DUP=1, empty/wildcard PUBLISH topics, empty topic filters, and non-canonical varints; added strict bounds checks; changed `user_properties` to `List[Tuple[str, str]]` preserving duplicate keys; added standard properties `0x01`, `0x02`, `0x03`, `0x08`, `0x09`.
- **V3**: Finalized documentation, metadata (`project.json`), review log (`docs/review_log.md`), and full verification.

## Quick Start
```bash
python3 -m unittest discover -s tests -v
```
Entry point: `src/mqtt5.py`
